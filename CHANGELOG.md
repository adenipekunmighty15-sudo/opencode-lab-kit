# Changelog

All notable changes to `opencode-lab-kit` are recorded here, newest first.

## 2026-12-28

### Added
- `docs/watch-windows-setup.md` — Windows setup guide for `yt-dlp`, `ffmpeg`, `ffprobe`, engine choice, and troubleshooting.
- `scripts/install-watch-deps.ps1` — idempotent installer that downloads the official static FFmpeg build into `Downloads`, extracts it, updates the user `PATH`, and runs `setup.py --check`.
- `scripts/smoke-test-watch.ps1` — generates a 3-second video and verifies the `watch` local frame-extraction pipeline.
- `.github/workflows/verify.yml` — GitHub Actions CI running frontmatter checks, Python compilation, 5 Kali MCP unit tests, and a secrets/personal-path scan on every push and pull request.

### Changed
- `skills/slow-visual-demo/SKILL.md` — added Section 14: always tell the user what was completed and what comes next after every task.
- `skills/download-to-explorer/SKILL.md` — added rule 7: always announce what comes next after each download or step.
- `.github/workflows/verify.yml` — bumped `actions/checkout` and `actions/setup-python` to v6 (Node 24 runners).

## 2026-12-27

### Added
- `skills/watch` — adapted [bradautomates/claude-video](https://github.com/bradautomates/claude-video) (MIT, v0.3.2) into an OpenCode-native skill: timestamped frames, caption/transcript extraction, Gemini and local engines, and Windows/Python scripts.
- `skills/autonomous-visual-operator` — compatibility alias for `slow-visual-demo`.
- `skills/kali-mcp-lab` and `kali-mcp-lab/` — isolated, non-root Dockerized Kali Linux MCP server with 8 read-only diagnostic tools, an authorized-CIDR policy gate, audit logging, and unit tests.
- `skills/opencode-lab-kit` — front-door router skill.
- `install.ps1`, `install.sh`, `scripts/verify.ps1`, `LICENSE`, `README.md`.

### Safety
- All network checks are restricted to explicitly authorized lab CIDRs.
- No exploitation, credential cracking, or traffic-concealment tooling is included.
