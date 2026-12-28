---
name: kali-mcp-lab
description: Build, connect, and operate an isolated, on-demand Kali Linux MCP server in Docker for OpenCode. Use when the user wants a sandboxed Kali container with MCP tools for authorized lab network discovery, service inspection, HTTP header and TLS checks, read-only web misconfiguration checks, or structured lab reports. Includes OpenCode V2 MCP configuration and Docker MCP Gateway guidance. Refuses targets outside explicitly authorized lab CIDRs and permits only read-only, non-disruptive checks.
---

# Kali MCP Lab (OpenCode)

## What this skill is

This skill turns OpenCode into a careful operator of an **isolated Kali Linux container** that starts only when needed and disappears when finished. It uses the Model Context Protocol (MCP) so OpenCode can call named security-diagnostic tools instead of running loose shell commands.

**Simple version:** You get a temporary, sandboxed Kali toolbox for your own authorized lab — with a built-in guard that refuses to touch anything outside the lab network you configure.

## When to use this skill

Use when the user asks to:
- Build or configure a Dockerized Kali Linux MCP server for OpenCode.
- Connect a local or Docker MCP Gateway Kali server to OpenCode (`opencode.jsonc`, `opencode mcp list`, `/mcps`).
- Run authorized lab discovery, service/version checks, HTTP header or TLS inspection, read-only misconfiguration checks, or generate structured lab reports.
- Learn how the Docker Desktop MCP Toolkit / MCP Gateway works with OpenCode.

**Do NOT use** for unauthorized networks, systems, or accounts; for exploitation, credential attacks, or hiding traffic; or when Docker is unavailable and the user only wants theory.

## Where the project lives

`<your-clone>\kali-mcp-lab\`

| File | Plain-English purpose |
|---|---|
| `Dockerfile` | Builds the Kali container, installs a few read-only tools, and runs as a non-root user. |
| `server.py` | The MCP server: registers 8 tools, enforces the authorized-network gate, runs commands safely, and logs to stderr. |
| `requirements.txt` | Pins the official MCP Python SDK (`mcp==2.4.1`). |
| `README.md` | Full build, OpenCode config, Gateway config, testing, and troubleshooting guide. |
| `opencode.jsonc.example` | Copy-ready OpenCode V2 MCP configuration. |
| `tests/test_server.py` | In-memory tests of tool registration, parsing, reporting, and authorization denial. |

## Safety rules (never skip)

1. **Authorized targets only.** Every target must be an IP inside `KALI_MCP_AUTHORIZED_CIDRS` (default `127.0.0.1/32`) or a hostname pinned in `KALI_MCP_HOST_MAP`. Never widen the CIDR to a home, office, or public network.
2. **Read-only, non-disruptive tools only.** No exploitation, password cracking, or credential attacks.
3. **No escapes.** Never mount the Docker socket or host filesystem into the Kali container, never run `--privileged`, and never disable the policy gate.
4. **Beginner-friendly narration.** Announce what each step does and why in plain English before running it; explain the result afterward. Follow `slow-visual-demo` when the user is watching the screen.

## Step-by-step workflow

1. **Explain the plan in plain English** — "I'll build an isolated Kali container, set the lab network as the only allowed target range, and connect it to OpenCode."
2. **Check prerequisites:** `docker --version`, an internal lab network (`docker network create --internal kali-lab-net`), and the authorized subnet from `docker network inspect kali-lab-net`.
3. **Build:** `docker build -t kali-mcp-lab:latest .` inside the project folder.
4. **Configure OpenCode V2:** copy `opencode.jsonc.example` into `$env:USERPROFILE\.config\opencode\opencode.jsonc` (or the project's `opencode.jsonc`), setting `KALI_MCP_AUTHORIZED_CIDRS` to the lab subnet and pinning lab hostnames in `KALI_MCP_HOST_MAP`. Config applies live; use `/reload` if needed — do not tell the user to restart OpenCode.
5. **Verify:** `opencode mcp list` should show `✓ kali-lab connected`, and `/mcps` shows the 8 tools.
6. **Test safely:** run against a local intentionally vulnerable lab container (e.g., DVWA on `kali-lab-net`), or run the Docker-free tests with `python -m pytest -q` in the project folder.
7. **Gateway option:** if the user wants Docker MCP Gateway lifecycle management, verify `docker mcp --help`, `docker mcp catalog --help`, and `docker mcp gateway run --help` first — custom catalog commands and gateway URLs differ between Docker Desktop versions. Never invent a port or flag.

## Available MCP tools

`kali_status`, `discover_hosts`, `nmap_service_scan`, `inspect_http_headers`, `inspect_tls`, `web_misconfiguration_check` (requires `confirm_lab=True`), `analyze_scan_output`, `generate_report`.

In OpenCode Code Mode these appear as `tools.kali_lab.<tool_name>(...)`.

## Companion skills

- `slow-visual-demo` — beginner-friendly, visible step-by-step execution when someone is watching the screen.
- `watch` — understand a video walkthrough (extract frames and captions) if the user wants to learn from one.
