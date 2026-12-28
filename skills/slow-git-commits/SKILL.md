---
name: slow-git-commits
description: Make slow, small, clearly named commits pushed one at a time so a GitHub repository builds a rich, readable commit history. Use when the user asks to "commit slowly", "have more commits history", "push step by step", or build a detailed GitHub history; works with local git or the GitHub CLI/API when no local .git exists.
---

# slow-git-commits — Build a rich GitHub commit history, one small commit at a time

This skill makes OpenCode commit **slowly and deliberately**: one small, self-contained change per commit, pushed immediately and verified before moving to the next. The user can watch each commit appear on GitHub instead of getting one giant "update everything" commit.

Use this skill whenever the user wants more commits in their GitHub history, asks to commit slowly, or wants a step-by-step publishing trail.

## Why small commits

- Every change has its own clear message, so the GitHub **Commits** page tells a readable story.
- If something breaks, one commit is easy to inspect, revert, or explain.
- Each push is verified, so you never end up guessing what actually landed on GitHub.

## The Slow Commit Cycle

For **every single commit**, follow this cycle in plain English. Do not batch multiple commits silently:

1. **ANNOUNCE** — Say which numbered commit this is (e.g. "Commit 3 of 7") and what single change it contains.
2. **EXPLAIN** — Say why this change is worth its own commit, in beginner-friendly words.
3. **VERIFY** — Check the current repo/branch, the local file(s), and what is already on GitHub before writing anything.
4. **ACT** — Make or write **one** logical change and push **one** commit.
5. **CONFIRM** — Read back the commit SHA from GitHub and verify the remote file matches the local file (hash or diff).
6. **REPORT** — Show the short SHA, commit message, and link to the commit or commits page.
7. **CONTINUE** — Tell the user exactly what the next commit will be before starting it.

This matches the commentary style of `slow-visual-demo`: never silent execution, never a bare "done", and always announce what comes next.

## Commit size and message rules

- **One purpose per commit.** Prefer one file or one tightly related change. Do not mix a new feature, a bug fix, and documentation in one commit.
- **Never create empty or cosmetic-only commits** just to inflate the count. Each commit must leave the repository better or more complete than before.
- **Messages:** short, specific, imperative, and descriptive (roughly 40–72 characters). Say *what* changed and *why*, not "update" or "fix stuff".
- **Good:** `Add Windows FFmpeg installer script for watch skill`, `Bump checkout action to v6 for Node 24`, `Document local engine setup in README`.
- **Bad:** `Update files`, `Initial release`, `System.Collections.Hashtable.Msg`.
- **PowerShell gotcha:** when using `gh api -X PUT ... -f message=$msg`, store the message in a plain string variable first (`$msg = '...'`; `-f "message=$msg"`). Passing a hashtable property such as `$f.Msg` directly after `-f message=` can produce the literal commit message `System.Collections.Hashtable.Msg`. Always read back the commit message after pushing.

## Workflow A — Local git repository

For each planned commit:

```powershell
git status --short
git diff -- <specific file>
git add -- <specific file or files for this one change>
git commit -m "Clear, specific description of this one change"
git push origin <branch>
```

Verify with `git log -1 --oneline` and `git status --short` (clean working tree) before starting the next commit.

## Workflow B — No local `.git` (GitHub CLI / Contents API)

Some folders are published through `gh` without a local `.git` directory. Push **one file per commit** with `gh api`:

```powershell
$gh = 'C:\Users\USER\Downloads\gh_2.108.0_windows_amd64\bin\gh.exe'
$repo = '<owner>/<repo>'
$remote = 'path/in/repo.md'
$local = 'C:\path\to\repo\path\in\repo.md'
$msg = 'Add concise description of this single change'

$b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($local))
$sha = & $gh api "repos/$repo/contents/$remote" --jq '.sha' 2>$null
$args = @('-X', 'PUT', "repos/$repo/contents/$remote", '-f', "message=$msg", '-f', "content=$b64", '-f', 'branch=main')
if ($sha) { $args += @('-f', "sha=$sha") }
& $gh api @args --jq '.commit.sha'
```

- Retry on transient TLS handshake timeouts (`net/http: TLS handshake timeout`) with a short pause; never claim failure until several retries are exhausted.
- Confirm the commit message with `gh api "repos/$repo/commits/<sha>" --jq '.commit.message'` so a quoting mistake is caught immediately.
- Confirm content with `curl.exe -fsSL https://raw.githubusercontent.com/<owner>/<repo>/main/<remote> -o <temp>` and compare `Get-FileHash` against the local file.

## Visibility and pace

- Let the user watch: open the commits page in **Google Chrome** (this machine's preferred browser):

  ```powershell
  Start-Process -FilePath 'C:\Program Files\Google\Chrome\Application\chrome.exe' -ArgumentList 'https://github.com/<owner>/<repo>/commits'
  ```

- Pause briefly between commits so each one is visible in the browser or CLI output.
- For more than ~10 commits, first present a numbered commit plan and confirm it with the user; then execute the plan one commit at a time, reporting each SHA.
- When the last commit is pushed, run the repository's verification script (for `opencode-lab-kit`: `powershell -ExecutionPolicy Bypass -File .\scripts\verify.ps1`), check the GitHub Actions run, and tell the user what comes next.

## Hard safety rules

1. **Never force-push, rebase, or rewrite existing history** unless the user explicitly asks and confirms the risk. Build forward with new commits instead.
2. **Never commit secrets**: API keys, tokens, `.env` files, credentials, or personal paths. Verify with a secret scan before pushing.
3. **Never blindly `git add -A` or push unrelated files.** Review the exact file list for each commit.
4. **Confirm target repo and branch** before the first commit; never push to the wrong remote.
5. **Verify every push** (commit SHA, message, and file content). Never claim a push succeeded without checking.
6. **Respect the user's pace:** if they ask to stop, pause, or make only one commit, stop after that commit and report the state.

## Companion skills

- `slow-visual-demo` — for the plain-English step-by-step commentary rhythm and "always tell the user what comes next" rule.
- `download-to-explorer` — whenever a download is part of the work; save to Downloads, verify, and show in File Explorer.
