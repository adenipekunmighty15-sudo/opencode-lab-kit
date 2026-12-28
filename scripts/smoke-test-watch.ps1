# End-to-end smoke test for the OpenCode "watch" skill local engine.
# Generates a 3-second test video and verifies frame extraction produces a valid report.
param(
  [string]$Python = 'python',
  [string]$OutDir = (Join-Path $env:TEMP 'opencode-lab-kit\watch-smoke')
)
$ErrorActionPreference = 'Stop'

$skillDir = Join-Path $env:USERPROFILE '.config\opencode\skills\watch'
$watch = Join-Path $skillDir 'scripts\watch.py'
if (-not (Test-Path $watch)) {
  throw "watch skill not found at $skillDir. Run install.ps1 from the repository root first."
}
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
  throw 'ffmpeg not found on PATH. Run scripts/install-watch-deps.ps1 and open a new terminal.'
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$video = Join-Path $OutDir 'smoke.mp4'

Write-Host 'Generating 3-second test video...'
& ffmpeg -hide_banner -loglevel error -y -f lavfi -i 'testsrc2=size=320x180:rate=10' -t 3 -c:v libx264 -pix_fmt yuv420p $video
if ($LASTEXITCODE -ne 0) { throw 'ffmpeg failed to generate the test video.' }

Write-Host 'Running watch local engine...'
& $Python $watch $video --question 'What is visible in this test video?' --engine local --detail efficient --no-whisper --out-dir $OutDir
if ($LASTEXITCODE -ne 0) { throw "watch failed with exit code $LASTEXITCODE." }
Write-Host "Smoke test passed. Work dir: $OutDir"
