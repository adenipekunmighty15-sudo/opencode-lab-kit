#!/usr/bin/env python3
"""Isolated, authorized-lab-only Kali Linux MCP server for OpenCode / Docker MCP Gateway.

Security model
--------------
* Every network target must resolve to an IP inside KALI_MCP_AUTHORIZED_CIDRS
  (default: 127.0.0.1/32). Optional KALI_MCP_HOST_MAP pins lab hostnames to
  specific authorized IPs so DNS rebinding cannot bypass the gate.
* Tools invoke a fixed allowlist of binaries with argv lists (shell=False).
* Host environment variables and host files are never passed into commands.
* stdout is reserved strictly for MCP JSON-RPC; all audit logs go to stderr.
* Read-only, non-disruptive checks only. No exploitation or credential attacks.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import logging
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any

from mcp.server import MCPServer

LOG = logging.getLogger("kali-mcp-lab")

# --------------------------------------------------------------------------- #
# Policy / configuration
# --------------------------------------------------------------------------- #

MAX_OUTPUT_BYTES = 64 * 1024
MAX_SCAN_HOSTS = 4096
MAX_PORTS = 40
TOOL_TIMEOUT_MAX = 300
ALLOWED_BINARIES = frozenset({"nmap", "curl", "openssl", "ip", "ps", "df", "uname"})
SAFE_ENV_KEYS = ("PATH", "HOME", "LANG", "LC_ALL", "TERM", "SSL_CERT_FILE")


class AuthorizationError(ValueError):
    """Raised when a target or parameter is outside the authorized lab scope."""


class Policy:
    """Runtime guardrails loaded from environment variables."""

    def __init__(self) -> None:
        raw_cidrs = os.getenv("KALI_MCP_AUTHORIZED_CIDRS", "127.0.0.1/32")
        self.networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
        for item in raw_cidrs.split(","):
            item = item.strip()
            if item:
                self.networks.append(ipaddress.ip_network(item, strict=False))
        if not self.networks:
            raise RuntimeError("KALI_MCP_AUTHORIZED_CIDRS must contain at least one CIDR")

        raw_hosts = os.getenv("KALI_MCP_HOST_MAP", "{}")
        self.host_map: dict[str, str] = json.loads(raw_hosts)
        for host, ip in self.host_map.items():
            if not HOSTNAME_RE.fullmatch(host):
                raise RuntimeError(f"Invalid hostname in KALI_MCP_HOST_MAP: {host!r}")
            addr = ipaddress.ip_address(ip)
            if not self._in_scope(addr):
                raise RuntimeError(f"Host-map IP {ip} is not inside authorized CIDRs")

        try:
            self.timeout = max(1, min(TOOL_TIMEOUT_MAX, int(os.getenv("KALI_MCP_COMMAND_TIMEOUT", "60"))))
        except ValueError as exc:
            raise RuntimeError("KALI_MCP_COMMAND_TIMEOUT must be an integer") from exc

    def _in_scope(self, addr: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
        return any(addr in net for net in self.networks)

    def resolve_target(self, target: str) -> tuple[str, str]:
        """Return (connect_ip, display_host), refusing anything out of scope."""
        if not isinstance(target, str) or not (1 <= len(target) <= 253):
            raise AuthorizationError("Target must be a hostname or IP (1-253 characters)")
        if not HOSTNAME_RE.fullmatch(target):
            raise AuthorizationError(
                "Target contains disallowed characters; use a plain IP or lab hostname"
            )
        try:
            literal = ipaddress.ip_address(target)
        except ValueError:
            literal = None

        if literal is not None:
            if not self._in_scope(literal):
                raise AuthorizationError(
                    f"Target {target} is outside authorized networks "
                    f"({', '.join(str(n) for n in self.networks)})"
                )
            return str(literal), target

        if target in self.host_map:
            mapped = ipaddress.ip_address(self.host_map[target])
            if not self._in_scope(mapped):
                raise AuthorizationError(f"Mapped target {target} is outside authorized networks")
            return str(mapped), target

        # Never trust arbitrary DNS resolution for authorization decisions.
        raise AuthorizationError(
            f"Unknown lab host {target!r}. Add it to KALI_MCP_HOST_MAP with an IP "
            f"inside {', '.join(str(n) for n in self.networks)}, or use an IP directly."
        )

    def validate_network(self, cidr: str) -> str:
        try:
            net = ipaddress.ip_network(cidr, strict=False)
        except ValueError as exc:
            raise AuthorizationError("Network must be valid CIDR notation") from exc
        if not any(net.subnet_of(allowed) for allowed in self.networks):
            raise AuthorizationError(
                f"Network {cidr} is not a subnet of authorized networks "
                f"({', '.join(str(n) for n in self.networks)})"
            )
        if net.num_addresses > MAX_SCAN_HOSTS:
            raise AuthorizationError(f"Network too large (max {MAX_SCAN_HOSTS} addresses)")
        return str(net)

    def summary(self) -> dict[str, Any]:
        return {
            "authorized_networks": [str(n) for n in self.networks],
            "pinned_lab_hosts": sorted(self.host_map),
            "command_timeout_seconds": self.timeout,
            "max_output_bytes": MAX_OUTPUT_BYTES,
            "approved_disruptive_checks": False,
        }


HOSTNAME_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?$")
PORT_RE = re.compile(r"^[1-9][0-9]{0,4}$")
PATH_RE = re.compile(r"^/[A-Za-z0-9._~/%?=&+-]*$")
POLICY = Policy()


# --------------------------------------------------------------------------- #
# Safe execution + structured audit logging
# --------------------------------------------------------------------------- #


def audit(event: str, **fields: Any) -> None:
    """Emit one JSON log line to stderr (never stdout)."""
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "user_uid": os.getuid() if hasattr(os, "getuid") else None,
        **fields,
    }
    LOG.info(json.dumps(record, default=str, sort_keys=True))


def safe_env() -> dict[str, str]:
    return {key: os.environ[key] for key in SAFE_ENV_KEYS if key in os.environ}


def run_command(
    tool_name: str,
    argv: list[str],
    timeout: int | None = None,
    stdin_bytes: bytes | None = None,
) -> dict[str, Any]:
    """Run one allowlisted binary with argv (never a shell) and bounded output."""
    if not argv or argv[0] not in ALLOWED_BINARIES:
        raise AuthorizationError("Command is not in the allowlist")
    if shutil.which(argv[0]) is None:
        return {
            "ok": False,
            "error": f"Required utility not installed in the container: {argv[0]}",
            "tool": tool_name,
        }
    effective_timeout = max(1, min(TOOL_TIMEOUT_MAX, timeout or POLICY.timeout))
    started = time.monotonic()
    audit("tool_start", tool=tool_name, argv=argv, timeout=effective_timeout)
    try:
        proc = subprocess.run(
            argv,
            shell=False,
            capture_output=True,
            timeout=effective_timeout,
            env=safe_env(),
            stdin=subprocess.PIPE if stdin_bytes is not None else subprocess.DEVNULL,
            input=stdin_bytes,
            check=False,
        )
    except subprocess.TimeoutExpired:
        audit("tool_timeout", tool=tool_name, argv=argv, timeout=effective_timeout)
        return {
            "ok": False,
            "error": f"{tool_name} timed out after {effective_timeout}s",
            "tool": tool_name,
            "duration_ms": int((time.monotonic() - started) * 1000),
        }
    except OSError as exc:
        audit("tool_os_error", tool=tool_name, error=str(exc))
        return {"ok": False, "error": f"Could not execute {argv[0]}: {exc}", "tool": tool_name}

    truncated = False
    stdout = proc.stdout[:MAX_OUTPUT_BYTES]
    stderr = proc.stderr[:MAX_OUTPUT_BYTES]
    if len(proc.stdout) > MAX_OUTPUT_BYTES or len(proc.stderr) > MAX_OUTPUT_BYTES:
        truncated = True
    result = {
        "ok": proc.returncode == 0,
        "tool": tool_name,
        "argv": argv,
        "returncode": proc.returncode,
        "stdout": stdout.decode("utf-8", errors="replace"),
        "stderr": stderr.decode("utf-8", errors="replace"),
        "truncated": truncated,
        "duration_ms": int((time.monotonic() - started) * 1000),
    }
    audit("tool_finish", tool=tool_name, returncode=proc.returncode, ok=result["ok"], truncated=truncated)
    return result


def guard(call: Any, *args: Any, tool_name: str | None = None, **kwargs: Any) -> dict[str, Any]:
    """Uniform error boundary so authorization failures never raise out of MCP."""
    name = tool_name or call.__name__.lstrip("_")
    try:
        return call(*args, **kwargs)
    except AuthorizationError as exc:
        audit("authorization_denied", tool=name, reason=str(exc))
        return {"status": "denied", "tool": name, "error": str(exc)}
    except Exception as exc:  # unexpected failure, logged without traceback leakage
        audit("tool_exception", tool=name, error=str(exc))
        return {"status": "error", "tool": name, "error": str(exc)}


def url_authority(ip: str, port: int) -> str:
    """Format an IPv4 or bracketed IPv6 host:port pair for URLs and OpenSSL."""
    return f"[{ip}]:{port}" if ":" in ip else f"{ip}:{port}"


def validate_port(port: int) -> int:
    if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
        raise AuthorizationError("Port must be an integer between 1 and 65535")
    return port


def validate_path(path: str) -> str:
    if not isinstance(path, str) or not PATH_RE.fullmatch(path):
        raise AuthorizationError("Path may only contain safe URL characters and must start with /")
    return path


def validate_ports_spec(spec: str) -> list[str]:
    """Convert 'top100' or '22,80,443,8000-8010' into safe nmap argv tokens."""
    if not isinstance(spec, str) or len(spec) > 120:
        raise AuthorizationError("ports must be 'top100' or a short comma-separated port list")
    if spec.strip().lower() == "top100":
        return ["--top-ports", "100"]
    tokens: list[str] = []
    count = 0
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            bounds = part.split("-")
            if len(bounds) != 2 or not all(PORT_RE.fullmatch(b) for b in bounds):
                raise AuthorizationError("Invalid port range")
            low, high = int(bounds[0]), int(bounds[1])
            if low >= high or high - low + 1 > MAX_PORTS:
                raise AuthorizationError("Invalid or oversized port range")
            count += high - low + 1
            tokens.append(f"{low}-{high}")
        else:
            if not PORT_RE.fullmatch(part) or int(part) > 65535:
                raise AuthorizationError("Invalid port number")
            count += 1
            tokens.append(part)
        if count > MAX_PORTS:
            raise AuthorizationError(f"At most {MAX_PORTS} ports may be specified")
    if not tokens:
        raise AuthorizationError("No ports specified")
    return ["-p", ",".join(tokens)]


def parse_nmap(text: str) -> dict[str, Any]:
    """Parse nmap normal output into a structured host/service inventory."""
    hosts: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in text.splitlines():
        m = re.match(r"^Nmap scan report for (.+)$", line.strip())
        if m:
            raw = m.group(1)
            host_match = re.match(r"^(.+)\s*\(([0-9.]+|[0-9a-fA-F:]+)\)$", raw)
            current = {
                "host": host_match.group(1) if host_match else raw,
                "ip": host_match.group(2) if host_match else raw,
                "state": None,
                "ports": [],
            }
            hosts.append(current)
            continue
        if current is None:
            continue
        state_match = re.match(r"^Host is (\w+)\.?$", line.strip())
        if state_match:
            current["state"] = state_match.group(1)
            continue
        port_match = re.match(
            r"^(\d+)/(tcp|udp)\s+(\w+)\s+([^\s]+)(?:\s+(.*))?$", line.strip()
        )
        if port_match:
            current["ports"].append(
                {
                    "port": int(port_match.group(1)),
                    "protocol": port_match.group(2),
                    "state": port_match.group(3),
                    "service": port_match.group(4),
                    "version": (port_match.group(5) or "").strip() or None,
                }
            )
    return {"hosts": hosts, "host_count": len(hosts), "open_port_count": sum(
        len([p for p in h["ports"] if p["state"] == "open"]) for h in hosts
    )}


# --------------------------------------------------------------------------- #
# MCP server and tools
# --------------------------------------------------------------------------- #

mcp = MCPServer("kali-mcp-lab")


@mcp.tool()
def kali_status() -> dict[str, Any]:
    """Inspect the isolated Kali container, installed utilities, and lab policy."""
    def _status() -> dict[str, Any]:
        utilities = {
            name: (shutil.which(name) or "missing")
            for name in ("nmap", "curl", "openssl", "ip", "nikto", "sslscan", "whatweb")
        }
        mem: dict[str, str] = {}
        try:
            for line in open("/proc/meminfo", encoding="utf-8"):
                if line.startswith(("MemTotal:", "MemAvailable:")):
                    key, value = line.split(":", 1)
                    mem[key] = value.strip()
        except OSError:
            pass
        addr = run_command("ip_addr", ["ip", "-brief", "address"])
        procs = run_command("ps", ["ps", "-eo", "pid,user,comm"])
        disk = run_command("df", ["df", "-h", "/"])
        return {
            "status": "ok",
            "platform": platform.platform(),
            "python": sys.version.split()[0],
            "user_uid": os.getuid() if hasattr(os, "getuid") else None,
            "cpu_count": os.cpu_count(),
            "memory": mem,
            "installed_utilities": utilities,
            "network_interfaces": addr.get("stdout", "").strip().splitlines()[:20],
            "processes": procs.get("stdout", "").strip().splitlines()[:30],
            "disk": disk.get("stdout", "").strip().splitlines()[:5],
            "policy": POLICY.summary(),
        }
    return guard(_status, tool_name="kali_status")


@mcp.tool()
def discover_hosts(network: str, timeout: int = 30) -> dict[str, Any]:
    """Discover live hosts on an explicitly authorized lab subnet using nmap -sn."""
    def _discover() -> dict[str, Any]:
        scope = POLICY.validate_network(network)
        result = run_command(
            "discover_hosts",
            ["nmap", "-sn", "--max-retries", "1", "--host-timeout", "30s", scope],
            timeout=timeout,
        )
        if not result.get("ok"):
            return {"status": "error", "tool": "discover_hosts", "detail": result}
        inventory = parse_nmap(result["stdout"])
        return {
            "status": "ok",
            "tool": "discover_hosts",
            "authorized_network": scope,
            "hosts": [{"ip": h["ip"], "state": h["state"]} for h in inventory["hosts"]],
            "host_count": inventory["host_count"],
            "raw_output": result["stdout"][:16000],
        }
    return guard(_discover, tool_name="discover_hosts")


@mcp.tool()
def nmap_service_scan(target: str, ports: str = "top100", timeout: int = 60) -> dict[str, Any]:
    """Run an unprivileged TCP connect service/version scan against one authorized lab host."""
    def _scan() -> dict[str, Any]:
        ip, display = POLICY.resolve_target(target)
        port_args = validate_ports_spec(ports)
        argv = [
            "nmap", "-sT", "-sV", "--open", "--max-retries", "1",
            "--host-timeout", "45s", *port_args, ip,
        ]
        result = run_command("nmap_service_scan", argv, timeout=timeout)
        if not result.get("ok"):
            return {"status": "error", "tool": "nmap_service_scan", "detail": result}
        return {
            "status": "ok",
            "tool": "nmap_service_scan",
            "target": display,
            "connect_ip": ip,
            "inventory": parse_nmap(result["stdout"]),
            "raw_output": result["stdout"][:24000],
        }
    return guard(_scan, tool_name="nmap_service_scan")


@mcp.tool()
def inspect_http_headers(
    target: str, port: int = 80, use_tls: bool = False, path: str = "/", timeout: int = 15
) -> dict[str, Any]:
    """Fetch HTTP response headers from an authorized lab service (read-only HEAD)."""
    def _headers() -> dict[str, Any]:
        ip, display = POLICY.resolve_target(target)
        validate_port(port)
        validate_path(path)
        scheme = "https" if use_tls else "http"
        url = f"{scheme}://{url_authority(ip, port)}{path}"
        argv = ["curl", "-sS", "-I", "--max-time", str(min(timeout, POLICY.timeout)),
                "--connect-timeout", "5"]
        if display != ip:
            argv.extend(["-H", f"Host: {display}"])
        argv.append(url)
        result = run_command("inspect_http_headers", argv, timeout=timeout)
        if not result.get("ok"):
            return {"status": "error", "tool": "inspect_http_headers", "detail": result}
        headers: dict[str, str] = {}
        for line in result["stdout"].splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip().lower()] = value.strip()
        return {
            "status": "ok",
            "tool": "inspect_http_headers",
            "target": display,
            "url": f"{scheme}://{display}:{port}{path}",
            "headers": headers,
            "security_header_notes": _header_notes(headers),
        }
    return guard(_headers, tool_name="inspect_http_headers")


def _header_notes(headers: dict[str, str]) -> list[str]:
    notes: list[str] = []
    checks = {
        "strict-transport-security": "Missing HSTS on HTTPS response",
        "content-security-policy": "Missing Content-Security-Policy",
        "x-content-type-options": "Missing X-Content-Type-Options: nosniff",
        "x-frame-options": "Missing clickjacking protection (X-Frame-Options)",
    }
    for key, note in checks.items():
        if key not in headers:
            notes.append(note)
    if headers.get("server"):
        notes.append(f"Server banner disclosed: {headers['server']} (consider suppressing)")
    return notes


@mcp.tool()
def inspect_tls(target: str, port: int = 443, timeout: int = 15) -> dict[str, Any]:
    """Inspect TLS protocol, cipher, and certificate details of an authorized lab service."""
    def _tls() -> dict[str, Any]:
        ip, display = POLICY.resolve_target(target)
        validate_port(port)
        argv = ["openssl", "s_client", "-connect", url_authority(ip, port), "-brief"]
        if display != ip:
            argv.extend(["-servername", display])
        result = run_command("inspect_tls", argv, timeout=timeout, stdin_bytes=b"")
        text = result["stdout"] + "\n" + result["stderr"]
        details: dict[str, str] = {}
        for label, pattern in (
            ("protocol", r"Protocol\s*:\s*(\S+)"),
            ("cipher", r"Cipher\s*:\s*(\S+)"),
            ("subject", r"subject=(.+)"),
            ("issuer", r"issuer=(.+)"),
            ("verify_return_code", r"Verify return code:\s*(\d+.*)"),
        ):
            m = re.search(pattern, text)
            if m:
                details[label] = m.group(1).strip()
        notes: list[str] = []
        if details.get("protocol") in ("TLSv1", "TLSv1.1", "SSLv3"):
            notes.append("Deprecated TLS/SSL protocol in use; disable it and require TLS 1.2+")
        if details.get("verify_return_code") and not details["verify_return_code"].startswith("0"):
            notes.append(f"Certificate verification failed: {details['verify_return_code']}")
        return {
            "status": "ok" if details else "error",
            "tool": "inspect_tls",
            "target": display,
            "connect_ip": ip,
            "details": details,
            "notes": notes,
            "raw_excerpt": text[:4000],
        }
    return guard(_tls, tool_name="inspect_tls")


@mcp.tool()
def web_misconfiguration_check(
    target: str,
    port: int = 80,
    use_tls: bool = False,
    confirm_lab: bool = False,
    timeout: int = 15,
) -> dict[str, Any]:
    """Read-only check for exposed config files on an intentionally vulnerable local lab app.

    Requires confirm_lab=True to acknowledge the target is an authorized lab asset.
    """
    def _check() -> dict[str, Any]:
        if confirm_lab is not True:
            raise AuthorizationError(
                "Set confirm_lab=True to confirm this target is an intentionally vulnerable "
                "lab application you are authorized to test."
            )
        ip, display = POLICY.resolve_target(target)
        validate_port(port)
        scheme = "https" if use_tls else "http"
        probes = ["/.env", "/.git/config", "/robots.txt", "/.well-known/security.txt"]
        findings: list[dict[str, Any]] = []
        for path in probes:
            url = f"{scheme}://{url_authority(ip, port)}{path}"
            argv = [
                "curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}",
                "--max-time", str(min(timeout, POLICY.timeout)), "--connect-timeout", "5",
            ]
            if display != ip:
                argv.extend(["-H", f"Host: {display}"])
            argv.append(url)
            result = run_command("web_misconfiguration_check", argv, timeout=timeout)
            code = result.get("stdout", "").strip()
            exposed = code == "200" and path in ("/.env", "/.git/config")
            findings.append({
                "path": path,
                "http_status": code if code.isdigit() else None,
                "severity": "high" if exposed else "info",
                "finding": "Sensitive file appears publicly readable" if exposed else "Not exposed / not present",
                "remediation": (
                    "Block access to dotfiles and VCS metadata at the web server or reverse proxy"
                    if exposed else None
                ),
            })
        return {
            "status": "ok",
            "tool": "web_misconfiguration_check",
            "target": display,
            "confirm_lab": True,
            "findings": findings,
        }
    return guard(_check, tool_name="web_misconfiguration_check")


@mcp.tool()
def analyze_scan_output(scan_text: str) -> dict[str, Any]:
    """Parse pasted nmap normal-format output into a structured host/service inventory."""
    def _analyze() -> dict[str, Any]:
        if not isinstance(scan_text, str) or len(scan_text) > 200_000:
            raise AuthorizationError("scan_text must be a string under 200,000 characters")
        inventory = parse_nmap(scan_text)
        return {"status": "ok", "tool": "analyze_scan_output", **inventory}
    return guard(_analyze, tool_name="analyze_scan_output")


@mcp.tool()
def generate_report(findings: list[dict[str, Any]], format: str = "markdown") -> dict[str, Any]:
    """Turn structured findings into a JSON or Markdown report with defensive remediation."""
    def _report() -> dict[str, Any]:
        if not isinstance(findings, list) or len(findings) > 500:
            raise AuthorizationError("findings must be a list of at most 500 objects")
        if format not in ("json", "markdown"):
            raise AuthorizationError("format must be 'json' or 'markdown'")
        counts: dict[str, int] = {}
        for item in findings:
            sev = str(item.get("severity", "info")).lower()
            counts[sev] = counts.get(sev, 0) + 1
        summary = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_findings": len(findings),
            "by_severity": counts,
            "findings": findings,
            "general_remediation": [
                "Patch exposed services and disable unused ports.",
                "Require TLS 1.2+ with valid certificates and HSTS.",
                "Set security response headers and block dotfile/VCS access.",
                "Restrict lab network access with firewall rules and segmentation.",
            ],
        }
        if format == "json":
            return {"status": "ok", "tool": "generate_report", "report": json.dumps(summary, indent=2)}
        lines = [
            "# Authorized Lab Assessment Report",
            "",
            f"Generated: {summary['generated_at']}",
            f"Total findings: {summary['total_findings']}",
            "",
            "## Severity counts",
            "",
        ]
        for sev, count in sorted(counts.items()):
            lines.append(f"- {sev}: {count}")
        lines.extend(["", "## Findings", ""])
        for i, item in enumerate(findings, 1):
            lines.append(
                f"{i}. **{item.get('severity', 'info')}** — {item.get('finding', 'Unnamed finding')}"
                + (f" (target: {item.get('target')})" if item.get("target") else "")
            )
            if item.get("remediation"):
                lines.append(f"   - Remediation: {item['remediation']}")
        lines.extend(["", "## General remediation", ""])
        lines.extend(f"- {tip}" for tip in summary["general_remediation"])
        return {"status": "ok", "tool": "generate_report", "report": "\n".join(lines)}
    return guard(_report, tool_name="generate_report")


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
        stream=sys.stderr,  # stdout is reserved for MCP JSON-RPC
        force=True,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Authorized-lab Kali Linux MCP server")
    parser.add_argument("--transport", choices=("stdio", "streamable-http"), default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--log-level", default=os.getenv("KALI_MCP_LOG_LEVEL", "INFO"))
    args = parser.parse_args(argv)
    configure_logging(args.log_level)
    audit(
        "server_start",
        transport=args.transport,
        authorized_networks=[str(n) for n in POLICY.networks],
        tools=sorted(tool.name for tool in mcp.list_tools()),
    )
    if args.transport == "streamable-http":
        mcp.run(transport=args.transport, host=args.host, port=args.port)
    else:
        mcp.run(transport=args.transport)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
