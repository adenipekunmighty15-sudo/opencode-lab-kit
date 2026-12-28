# opencode-lab-kit

[![Verify opencode-lab-kit](https://github.com/adenipekunmighty15-sudo/opencode-lab-kit/actions/workflows/verify.yml/badge.svg)](https://github.com/adenipekunmighty15-sudo/opencode-lab-kit/actions/workflows/verify.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![OpenCode](https://img.shields.io/badge/OpenCode-skills-4B4B4B?logo=terminal)](https://opencode.ai/)
[![MCP](https://img.shields.io/badge/MCP-Kali%20Lab-blue)](https://modelcontextprotocol.io/)
[![Platform](https://img.shields.io/badge/Windows-10%2F11-0078D6?logo=windows)](https://www.microsoft.com/windows)

**Seven ready-to-use OpenCode skills in one repository — from visible, beginner-friendly GUI automation to video understanding, slow step-by-step GitHub commits, and an isolated Dockerized Kali Linux MCP lab.**

> Built for beginners and ethical security learners. Everything is designed for **authorized labs and systems you own**. No exploitation, credential attacks, or traffic concealment.

---

## What's inside (first skill to last skill)

| # | Skill | What it gives you |
|---|---|---|
| 1 | [`slow-visual-demo`](skills/slow-visual-demo/SKILL.md) | Watches the screen with you: explains every action in plain English, opens apps/files automatically, gives a **3-2-1-START** countdown, moves in a visible **3-second** Verify → Narrate → Act → Settle cycle, and checks the active foreground window before typing so nothing lands in the wrong app or site. |
| 2 | [`autonomous-visual-operator`](skills/autonomous-visual-operator/SKILL.md) | Compatibility alias for `slow-visual-demo` (same helpers, same safety checks). |
| 3 | [`download-to-explorer`](skills/download-to-explorer/SKILL.md) | Every download lands in `$env:USERPROFILE\Downloads`, gets verified (size/checksum), and is shown selected in File Explorer. |
| 4 | [`watch`](skills/watch/SKILL.md) | Understands a local video or URL: extracts timestamped frames and captions (local engine or Gemini), then answers questions about what's in the video. Adapted for OpenCode from [bradautomates/claude-video](https://github.com/bradautomates/claude-video) (MIT). |
| 5 | [`kali-mcp-lab`](skills/kali-mcp-lab/SKILL.md) + [`kali-mcp-lab/`](kali-mcp-lab/README.md) | A complete, pinned, non-root Dockerized Kali Linux MCP server with 8 read-only diagnostic tools, an authorized-CIDR policy gate, stderr audit logs, tests, and OpenCode V2 + Docker MCP Gateway configuration. |
| 6 | [`slow-git-commits`](skills/slow-git-commits/SKILL.md) | Commits slowly and deliberately: one small, clearly named change per commit, pushed and verified one at a time so your GitHub history grows step by step (no history rewrites). |
| 7 | [`opencode-lab-kit`](skills/opencode-lab-kit/SKILL.md) | The **front-door skill** that routes your request to the right skill above. |

---

## Quick start: put the skills on your AI model

### Step 1 — Clone or download this repository

```powershell
git clone https://github.com/<YOUR-USERNAME>/opencode-lab-kit.git
cd opencode-lab-kit
```

Or press **Code → Download ZIP** on GitHub and extract it.

### Step 2 — Install into OpenCode (Windows, one command)

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

This copies all six skill folders into `$env:USERPROFILE\.config\opencode\skills\`. Nothing is modified outside that folder.

**macOS / Linux:**

```bash
bash ./install.sh
```

(copies into `~/.config/opencode/skills/`)

### Step 3 — Verify OpenCode sees the skills

In OpenCode, run `/reload` (if running) and ask:

> *"Use the opencode-lab-kit skill to list the skills you have available."*

OpenCode loads skills automatically from its skills directory — no `/plugin` command and no slash-command wrapper needed.

### Step 3b — Set up `watch` dependencies on Windows (optional)

To let `watch` decode local videos and URLs, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-watch-deps.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\smoke-test-watch.ps1
```

See [`docs/watch-windows-setup.md`](docs/watch-windows-setup.md) for the manual steps, engine choices (local vs Gemini), and troubleshooting.

### Step 4 — Connect the Kali MCP server to the AI model (optional)

The skills give the AI *instructions*; the MCP server gives it *tools*. To attach the tools:

```powershell
cd kali-mcp-lab
docker build -t kali-mcp-lab:latest .
docker network create --internal kali-lab-net
```

Copy [`kali-mcp-lab/opencode.jsonc.example`](kali-mcp-lab/opencode.jsonc.example) into `$env:USERPROFILE\.config\opencode\opencode.jsonc` (or `.\opencode.jsonc` in your project), set `KALI_MCP_AUTHORIZED_CIDRS` to your lab subnet, then verify:

```powershell
opencode mcp list
```

Expected: `✓ kali-lab connected`. In OpenCode use `/mcps` to see the 8 tools registered under `kali_lab_*`.

Full details (including Docker Desktop MCP Gateway and Claude Desktop integration) are in [`kali-mcp-lab/README.md`](kali-mcp-lab/README.md).

### Step 5 — Using it with Claude Desktop or other MCP clients

The six `SKILL.md` files are **OpenCode-native skills**. The Kali MCP server itself speaks standard MCP over **stdio**, so any MCP client — including Claude Desktop — can connect to it directly:

```json
{
  "mcpServers": {
    "kali-lab": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i", "--network", "kali-lab-net",
        "-e", "KALI_MCP_AUTHORIZED_CIDRS=172.28.0.0/16",
        "kali-mcp-lab:latest"
      ]
    }
  }
}
```

Save into Claude Desktop's `claude_desktop_config.json` (Windows: `%APPDATA%\Claude\claude_desktop_config.json`), then restart Claude Desktop. For Claude Desktop's own skills format, copy the desired `SKILL.md` into your Claude skills folder; for OpenCode, `install.ps1` handles it.

---

## Example prompts once installed

- *"Use slow-visual-demo to show me step by step, slowly, how to open Notepad and type a note."*
- *"Use the watch skill on `C:\Videos\walkthrough.mp4` and summarize what happens at each timestamp."*
- *"Use kali-mcp-lab to build and connect the isolated Kali MCP server for my authorized lab subnet."*
- *"Run `kali_lab.nmap_service_scan` on `172.28.0.10` for ports 22,80,443 and generate a Markdown remediation report."*
- *"Download the official installer, verify it, and show it in File Explorer."*
- *"Use slow-git-commits to commit slowly so I have more commit history on my GitHub."*

---

## Testing the MCP project locally (no Docker required)

```powershell
cd kali-mcp-lab
python -m py_compile server.py
python -m unittest discover -s tests -v
```

The 5 tests verify tool registration, nmap output parsing, JSON/Markdown reporting, and that out-of-scope targets and unacknowledged lab checks are denied.

To smoke-test the `watch` skill on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\smoke-test-watch.ps1
```

---

## Publishing and advertising your fork on GitHub

Want to share this kit from **your own** GitHub account? Do this once you're signed in to GitHub CLI (`gh auth login`):

```powershell
# 1. Create the public repo and push
git init
git add .
git commit -m "Initial release: opencode-lab-kit"
gh repo create opencode-lab-kit --public --source=. --remote=origin --push

# 2. Add discoverable topics and a clear description
gh repo edit --description "Seven OpenCode skills: visible GUI automation, safe downloads, video understanding, and an isolated Kali Linux MCP lab."
gh repo edit --add-topic opencode --add-topic mcp --add-topic skills --add-topic kali-linux --add-topic cybersecurity --add-topic docker --add-topic beginners --add-topic ethical-hacking

# 3. Publish a release so people can pin a version
gh release create v1.0.0 --title "opencode-lab-kit v1.0.0" --notes "Seven OpenCode skills + isolated Kali Linux MCP server for authorized labs."

# 4. Open the repo in your browser
gh repo view --web
```

**Make it easy for people to find and use:**
1. Enable **Issues** and **Discussions** in repo Settings so learners can ask questions.
2. Pin the README / release in **Discussions → Pinned**.
3. Add a short demo GIF or screenshot of the 3-second visible typing to the README.
4. Share it in OpenCode, Docker MCP Toolkit, and ethical-hacking communities with the one-line pitch: *"Seven OpenCode skills in one repo — visible step-by-step GUI demo, safe downloads, video understanding, and an isolated authorized-lab Kali MCP server."*
5. Add your GitHub repo link to your GitHub profile README (`<username>/<username>/README.md`) so visitors see it immediately.

---

## Safety and authorization

- Network tools default to `127.0.0.1/32` and refuse anything outside `KALI_MCP_AUTHORIZED_CIDRS` or `KALI_MCP_HOST_MAP`.
- The Kali container runs as a non-root user, with no Docker socket, no host bind mounts, no host environment secrets, `shell=False` argv-only command execution, bounded output, and execution timeouts.
- Only read-only, non-disruptive diagnostics are included — no exploitation, password cracking, or credential theft.
- Keep API keys and tokens out of chat and out of git. `watch` reads its optional key from `$env:USERPROFILE\.config\watch\.env` (git-ignored).

## Credits & license

- MIT License — see [LICENSE](LICENSE).
- `skills/watch` is adapted from [bradautomates/claude-video](https://github.com/bradautomates/claude-video) (MIT, v0.3.2) for OpenCode.
- `kali-mcp-lab` uses the official [MCP Python SDK](https://pypi.org/project/mcp/) (`mcp==2.4.1`).
