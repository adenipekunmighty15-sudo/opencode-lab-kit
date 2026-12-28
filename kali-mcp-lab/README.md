# kali-mcp-lab — Isolated Kali Linux MCP Server for OpenCode

An on-demand, non-root Kali Linux container that exposes **read-only, authorized-lab-only** security diagnostics to OpenCode through the Model Context Protocol (MCP). Docker starts the container when a tool is called and removes it when the session closes — no permanent installation and no changes to your host.

> **Authorization boundary:** This server refuses every target outside `KALI_MCP_AUTHORIZED_CIDRS` (default `127.0.0.1/32`). It contains no exploitation, password-cracking, or credential-theft tools. Use only on systems you own or have explicit written permission to test.

## Architecture

```text
OpenCode (MCP client)
   │  stdio (local) or Streamable HTTP (via Docker MCP Gateway)
   ▼
Docker Engine / Desktop ── on-demand container ──► kali-mcp-lab:latest
                                                     │ non-root user 'kalimcp'
                                                     │ fixed allowlist: nmap, curl, openssl, ip, ps, df
                                                     │ policy gate + argv-only subprocess + stderr audit log
                                                     ▼
                                           isolated internal Docker lab network
                                           (authorized CIDRs / pinned lab hosts only)
```

**What is isolated:** no Docker socket mount, no host filesystem bind mounts, no host environment secrets, `shell=False` everywhere, unprivileged UID, bounded output and timeouts, optional `--internal` network with no internet egress.

## Prerequisites

- **Docker Desktop** (Windows/macOS) or Docker Engine with the `docker` CLI on PATH.
- For the direct OpenCode connection (recommended), no MCP Toolkit is required.
- For the optional Docker MCP Gateway route: Docker Desktop with **MCP Toolkit** enabled. Gateway features and CLI flags vary by version — verify with `docker mcp --help` and the [Docker MCP Gateway docs](https://docs.docker.com/ai/mcp-catalog-and-toolkit/mcp-gateway/) before using custom catalogs.
- **OpenCode V2** (`opencode` on PATH), for `opencode mcp list` and `/mcps`.

## 1. Build the image

```powershell
docker build -t kali-mcp-lab:latest .
```

Create an isolated internal lab network (no internet access from inside it):

```powershell
docker network create --internal kali-lab-net
```

> Build-time `apt` and `pip` happen during `docker build`; `--internal` only restricts runtime traffic, so the image still builds cleanly.

## 2. Configure OpenCode (recommended: local stdio server)

OpenCode V2 config lives at `$env:USERPROFILE\.config\opencode\opencode.jsonc` (global) or `.\opencode.jsonc` (project). Config changes apply live; use `/reload` to force a full reload — **do not restart OpenCode**.

Copy `opencode.jsonc.example` into your config and adjust `KALI_MCP_AUTHORIZED_CIDRS` to match your lab subnet (inspect with `docker network inspect kali-lab-net`):

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "kali-lab": {
        "type": "local",
        "command": [
          "docker", "run", "--rm", "-i",
          "--network", "kali-lab-net",
          "--memory", "1g", "--cpus", "2", "--pids-limit", "256",
          "-e", "KALI_MCP_AUTHORIZED_CIDRS=172.28.0.0/16",
          "-e", "KALI_MCP_HOST_MAP={\"dvwa\":\"172.28.0.10\"}",
          "kali-mcp-lab:latest"
        ],
        "timeout": { "startup": 60000, "catalog": 30000, "execution": 300000 }
      }
    }
  }
}
```

Verify from a terminal:

```powershell
opencode mcp list
```

In OpenCode, `/mcps` shows connection state and tool counts; config edits reload automatically. Tools appear under the normalized server prefix, e.g. `tools.kali_lab.nmap_service_scan(...)` in Code Mode.

**Optional ICMP host discovery:** unprivileged `nmap -sn` sometimes needs raw-socket capability. Add `--cap-add NET_RAW` to the `docker run` command above (still non-root, and the CIDR policy still applies).

### CLI shortcut

```powershell
opencode mcp add kali-lab --global -- docker run --rm -i --network kali-lab-net `
  -e KALI_MCP_AUTHORIZED_CIDRS=172.28.0.0/16 kali-mcp-lab:latest
```

## 3. Optional: Docker MCP Gateway route

Docker MCP Gateway manages container lifecycle centrally and can start/stop servers on demand via profiles. Because custom catalog commands and gateway flags change between Docker Desktop releases, verify the exact syntax on your installation:

```powershell
docker mcp --help
docker mcp catalog --help
docker mcp gateway run --help
```

Then follow [Custom catalogs](https://docs.docker.com/ai/mcp-catalog-and-toolkit/catalog/#custom-catalogs) and [Use MCP Toolkit from the CLI](https://docs.docker.com/ai/mcp-catalog-and-toolkit/cli/) to register a custom catalog referencing a local OCI image built from this Dockerfile, add it to a profile, and enable it in Docker Desktop → **MCP Toolkit**.

Once the Gateway is serving Streamable HTTP on your machine, point OpenCode at the endpoint reported by Docker Desktop's **MCP Toolkit → Connect** tab (or by `docker mcp gateway run --help`):

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "kali-gateway": {
        "type": "remote",
        "url": "<GATEWAY_STREAMABLE_HTTP_URL>",
        "oauth": false
      }
    }
  }
}
```

Use `opencode mcp list` to confirm the connection. Do not hardcode a gateway port without verifying it first, and never pass the Docker socket to the Kali container.

## 4. Example tool calls in OpenCode

Ask in plain language, or call tools directly (names are prefixed with `kali_lab_` under Code Mode):

- *"Use kali_lab.kali_status to show the container environment and installed utilities."*
- *"Scan my authorized lab subnet 172.28.0.0/24 for live hosts with kali_lab.discover_hosts."*
- *"Run kali_lab.nmap_service_scan on 172.28.0.10 for ports 22,80,443."*
- *"Inspect HTTP headers with kali_lab.inspect_http_headers on host dvwa port 80."*
- *"Check TLS configuration with kali_lab.inspect_tls on 172.28.0.10 port 443."*
- *"Run the read-only misconfiguration check on the local DVWA lab with confirm_lab=true."*
- *"Parse this nmap output with kali_lab.analyze_scan_output and generate a Markdown remediation report."*

## Registered tools

| Tool | Purpose | Network access |
|---|---|---|
| `kali_status` | Container OS, user, utilities, interfaces, processes, policy | Local only |
| `discover_hosts` | `nmap -sn` on an authorized subnet | Authorized CIDR |
| `nmap_service_scan` | Unprivileged `nmap -sT -sV` on one authorized host | Authorized CIDR |
| `inspect_http_headers` | `curl -I` + security-header notes | Authorized CIDR |
| `inspect_tls` | `openssl s_client` protocol/cipher/certificate details | Authorized CIDR |
| `web_misconfiguration_check` | Read-only dotfile/VCS exposure check on a confirmed lab app | Authorized CIDR + `confirm_lab=True` |
| `analyze_scan_output` | Parse nmap text into JSON inventory | None |
| `generate_report` | JSON or Markdown report + remediation advice | None |

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `KALI_MCP_AUTHORIZED_CIDRS` | `127.0.0.1/32` | Comma-separated CIDRs allowed for any target |
| `KALI_MCP_HOST_MAP` | `{}` | JSON map of lab hostnames to fixed authorized IPs (prevents DNS rebinding) |
| `KALI_MCP_COMMAND_TIMEOUT` | `60` | Per-command timeout in seconds (clamped 1–300) |
| `KALI_MCP_LOG_LEVEL` | `INFO` | Structured JSON audit log level on stderr |

## Testing

1. **Python syntax:** `python -m py_compile server.py` (inside the container or an environment with `mcp==2.4.1`).
2. **In-memory MCP client test (no Docker required):** install `mcp==2.4.1` and `pytest`, then run `python -m pytest -q` in this folder. `tests/test_server.py` calls the server object directly through the SDK's `Client(mcp)` to verify tool registration, reporting tools, and authorization denial.
3. **Build & run locally:**
   ```powershell
   docker build -t kali-mcp-lab:latest .
   docker run --rm -i --network none -e KALI_MCP_AUTHORIZED_CIDRS=127.0.0.1/32 kali-mcp-lab:latest
   ```
   Send an MCP `initialize` / `tools/list` request over stdin (or use `uv run mcp dev server.py`).
4. **Authorized lab test:** start a deliberately vulnerable app on `kali-lab-net` (e.g., DVWA or OWASP Juice Shop), set its IP in `KALI_MCP_HOST_MAP`, then run the tools above against it only.
5. **Confirm `opencode mcp list`** reports `✓ kali-lab connected`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `docker: command not found` | Install/start Docker Desktop; verify `docker --version`. |
| `Cannot connect to the Docker daemon` | Start Docker Desktop and wait until the whale icon is steady. |
| `opencode mcp list` shows no `kali-lab` | Check `opencode.jsonc` under `mcp.servers`, run `/reload`, then `opencode mcp list`. |
| `Target ... is outside authorized networks` | Add the exact lab subnet to `KALI_MCP_AUTHORIZED_CIDRS` (and pin hostnames in `KALI_MCP_HOST_MAP`). Do not widen to your home/LAN network. |
| `Unknown lab host ...` | Add `"host":"ip"` to `KALI_MCP_HOST_MAP` with an IP inside the authorized CIDR. |
| `nmap -sn` permission error | Add `--cap-add NET_RAW` to `docker run` (no `--privileged`). |
| Container exits immediately | Run `docker run --rm -i ... kali-mcp-lab:latest` to read the stderr audit log; check that `ENTRYPOINT` can find `/opt/venv/bin/python`. |
| Malformed JSON-RPC / client desync | Do not print to stdout from any tool; this server logs only to stderr. |
| Gateway port/endpoint mismatch | Check Docker Desktop → MCP Toolkit → Connect and `docker mcp gateway run --help`; Gateway versions differ. |

## License

MIT
