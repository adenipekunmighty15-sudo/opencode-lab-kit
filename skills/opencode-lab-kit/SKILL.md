---
name: opencode-lab-kit
description: Front-door skill for the opencode-lab-kit bundle. Use when the user wants to install, understand, or choose between the bundled OpenCode skills: slow-visual-demo (visible, beginner-friendly GUI automation), autonomous-visual-operator (alias identity), download-to-explorer (safe Windows downloads), watch (understand videos via frames and captions), kali-mcp-lab (isolated Dockerized Kali Linux MCP server for authorized lab work), and slow-git-commits (small, step-by-step GitHub commits). Also use when publishing, advertising, or connecting this kit to an AI model such as OpenCode or Claude Desktop.
---

# opencode-lab-kit — All skills, one front door

This is the single skill to load first. It tells you which bundled skill to use and how to connect the kit to an AI model.

## Skill map (first one to last one)

| # | Skill | What it does | Say this to the AI |
|---|---|---|---|
| 1 | `slow-visual-demo` | Visible, 3-second-step GUI automation with plain-English narration, a 3-2-1-START countdown, automatic app/file opening, and a foreground-window guard so typing never lands in the wrong app | *"Use slow-visual-demo to show me step by step how to ..."* |
| 2 | `autonomous-visual-operator` | Compatibility alias for `slow-visual-demo` (same scripts, same behavior) | *"Use autonomous-visual-operator to ..."* |
| 3 | `download-to-explorer` | Every downloaded file goes to `$env:USERPROFILE\Downloads`, is verified, and is shown selected in File Explorer | Automatic whenever a download happens on Windows |
| 4 | `watch` | Understands a local video or URL by extracting timestamped frames and captions, then answering questions about what is in it | *"Use the watch skill on example.mp4 and summarize what is visible, with timestamps."* |
| 5 | `kali-mcp-lab` | Builds, connects, and operates an isolated, on-demand Kali Linux MCP server in Docker for authorized lab diagnostics, with a strict CIDR authorization gate | *"Use kali-mcp-lab to set up the Docker Kali MCP server for my authorized lab."* |
| 6 | `slow-git-commits` | Makes one small, clearly named commit at a time and pushes/verifies each separately so GitHub builds a rich, readable commit history | *"Use slow-git-commits to commit slowly so I have more commit history on GitHub."* |

## How to route a request

1. **Someone is watching the screen and wants to see each click/keystroke slowly** → load `slow-visual-demo`. Verify the active window before every input (`scripts/focus-guard.ps1`), narrate in plain English, and use the 3-second Verify → Narrate → Act → Settle cycle.
2. **A file is being downloaded on Windows** → follow `download-to-explorer` automatically: save to Downloads, verify size/checksum, and show it with `explorer.exe /select,`.
3. **A video needs to be understood** → load `watch`. Run its `setup.py --json` first; if `ffmpeg`, `ffprobe`, or `yt-dlp` are missing, explain the install step before proceeding.
4. **An authorized lab needs Kali MCP tools** → load `kali-mcp-lab`. Never widen `KALI_MCP_AUTHORIZED_CIDRS` beyond the lab subnet; never mount the Docker socket or host filesystem.
5. **The user wants more GitHub commit history or to commit step by step** → load `slow-git-commits`. Make one small, verified commit at a time; never force-push or rewrite existing history without explicit confirmation.
6. **The user wants to install, publish, or advertise the kit** → follow the root `README.md` in this repository.

## Hard rules across the whole kit

- **Authorized lab / own systems only.** No unauthorized targets, exploitation, credential attacks, or traffic-concealment setups.
- **Narrate every action in plain English**, including background file edits, installs, and commands.
- **Verify before acting**: active window for GUI input, authorized CIDR for network tools, checksums for downloads.
- **No secrets in chat or commits**: never print API keys or tokens; keep private config in `$env:USERPROFILE\.config\watch\.env`.

## Quick install on OpenCode

From a cloned `opencode-lab-kit` folder on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

This copies all seven skills (`opencode-lab-kit` plus the six bundled skills) into `$env:USERPROFILE\.config\opencode\skills\`. OpenCode picks them up on the next prompt; use `/reload` if needed. Then optionally connect the Kali MCP server with `kali-mcp-lab` or the `opencode.jsonc.example` file.
