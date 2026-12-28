# Windows setup for the `watch` skill

The `watch` skill needs three command-line tools on `PATH`:

| Tool | Used for | Verified version |
|---|---|---|
| `yt-dlp` | Downloading video/audio from URLs and reading metadata | 2026.12.12 |
| `ffmpeg` | Decoding video into timestamped frame images | 8.0.1 (static Windows build) |
| `ffprobe` | Reading duration, resolution, and codec info | 8.0.1 (static Windows build) |

## Option A — Automated (recommended)

From the root of this repository:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-watch-deps.ps1
```

The script installs `yt-dlp` via `pip`, downloads the official static FFmpeg archive into `$env:USERPROFILE\Downloads`, extracts `ffmpeg.exe` and `ffprobe.exe` into `$env:USERPROFILE\Downloads\ffmpeg-win32`, adds that folder to your user `PATH`, and runs `setup.py --check`.

Open a **new** terminal after installation so Windows picks up the updated `PATH`.

## Option B — Manual

1. Install `yt-dlp`:

   ```powershell
   python -m pip install yt-dlp
   ```

   On Python for Windows, the user Scripts folder is usually
   `$env:APPDATA\Python\Python<version>\Scripts`; add it to your `PATH` if `yt-dlp --version` is not recognized.

2. Download the static Windows FFmpeg build (contains both `ffmpeg.exe` and `ffprobe.exe`):

   ```powershell
   curl.exe -L --fail -C - -o "$env:USERPROFILE\Downloads\win32.zip" `
     "https://github.com/zackees/ffmpeg_bins/raw/main/v8.0/win32.zip"
   ```

3. Extract into a permanent folder, for example `$env:USERPROFILE\Downloads\ffmpeg-win32`, and add that folder to your user `PATH`:

   ```powershell
   $dest = "$env:USERPROFILE\Downloads\ffmpeg-win32"
   Expand-Archive "$env:USERPROFILE\Downloads\win32.zip" "$dest" -Force
   Move-Item "$dest\win32\ffmpeg.exe" "$dest\ffmpeg.exe" -Force
   Move-Item "$dest\win32\ffprobe.exe" "$dest\ffprobe.exe" -Force
   Remove-Item "$dest\win32" -Force
   [Environment]::SetEnvironmentVariable('Path',
     (([Environment]::GetEnvironmentVariable('Path','User') -split ';') + $dest | Where-Object { $_ }) -join ';', 'User')
   ```

4. Verify:

   ```powershell
   python "$env:USERPROFILE\.config\opencode\skills\watch\scripts\setup.py" --check
   ```

   Exit code `0` means the base `watch` skill is ready.

## Choosing an analysis engine

- **Local engine** (default when no `GEMINI_API_KEY` is set): extracts timestamped frames and captions on your machine, then OpenCode reads the frames with its image-viewing tool. A multimodal OpenCode model is needed to interpret the images.
- **Gemini engine** (`--engine gemini`): uploads local video to Google for visual analysis. Add a free key from https://aistudio.google.com/apikey to `$env:USERPROFILE\.config\watch\.env` as `GEMINI_API_KEY=...`. Do not commit that file.
- **Transcription fallback**: no key is required for native video captions. Optional WhisperX (`setup.py --install-whisperx`), Groq, or OpenAI fallbacks are documented in [`skills/watch/SKILL.md`](../skills/watch/SKILL.md).

## Smoke test

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\smoke-test-watch.ps1
```

This generates a 3-second test video and runs the `watch` local engine against it, printing the frame paths.

## Troubleshooting

- **`setup.py --check` still reports missing binaries:** open a fresh terminal; Windows shells cache `PATH` at launch.
- **Slow or interrupted ZIP download:** rerun `curl.exe -L --fail -C -` on the same URL to resume.
- **Frame files exist but the model cannot view images:** switch to a multimodal model or configure `GEMINI_API_KEY` and use `--engine gemini`.
