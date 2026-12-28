# Install and verify the Windows command-line dependencies for the OpenCode "watch" skill.
# Downloads land in $env:USERPROFILE\Downloads and are shown in File Explorer.
param(
  [string]$Python = 'python',
  [switch]$SkipYtDlp
)
$ErrorActionPreference = 'Stop'

$downloads = Join-Path $env:USERPROFILE 'Downloads'
$zip = Join-Path $downloads 'win32.zip'
$dest = Join-Path $downloads 'ffmpeg-win32'
$expectedSize = 72065209
$ffmpegUrl = 'https://github.com/zackees/ffmpeg_bins/raw/main/v8.0/win32.zip'
$skillDir = Join-Path $env:USERPROFILE '.config\opencode\skills\watch'
$setup = Join-Path $skillDir 'scripts\setup.py'

New-Item -ItemType Directory -Force -Path $downloads | Out-Null

# 1. yt-dlp via pip
if (-not $SkipYtDlp) {
  $haveYtDlp = $false
  try { & $Python -m pip show yt-dlp 2>$null | Out-Null; $haveYtDlp = ($LASTEXITCODE -eq 0) } catch {}
  if (-not $haveYtDlp) {
    Write-Host 'Installing yt-dlp...'
    & $Python -m pip install --upgrade yt-dlp
    if ($LASTEXITCODE -ne 0) { throw 'yt-dlp installation failed.' }
  } else {
    Write-Host 'yt-dlp is already installed.'
  }
}

# 2. Static FFmpeg + ffprobe (only if missing)
$haveBoth = (Test-Path (Join-Path $dest 'ffmpeg.exe')) -and (Test-Path (Join-Path $dest 'ffprobe.exe'))
if (-not $haveBoth) {
  for ($attempt = 1; $attempt -le 40; $attempt++) {
    $size = if (Test-Path $zip) { (Get-Item $zip).Length } else { 0 }
    if ($size -ge $expectedSize) { break }
    Write-Host "Downloading FFmpeg archive (attempt $attempt, have $size of $expectedSize bytes)..."
    curl.exe -L --fail -C - --connect-timeout 30 --speed-limit 500 --speed-time 60 -o $zip $ffmpegUrl
    Start-Sleep -Seconds 2
  }
  $finalSize = if (Test-Path $zip) { (Get-Item $zip).Length } else { 0 }
  if ($finalSize -lt $expectedSize) {
    throw "FFmpeg archive incomplete ($finalSize of $expectedSize bytes). Rerun this script to resume."
  }
  Start-Process explorer.exe -ArgumentList '/select,', $zip

  New-Item -ItemType Directory -Force -Path $dest | Out-Null
  Expand-Archive -Path $zip -DestinationPath $dest -Force
  foreach ($name in @('ffmpeg.exe', 'ffprobe.exe')) {
    $nested = Join-Path $dest (Join-Path 'win32' $name)
    if (Test-Path $nested) { Move-Item $nested (Join-Path $dest $name) -Force }
  }
  if (Test-Path (Join-Path $dest 'win32')) { Remove-Item (Join-Path $dest 'win32') -Recurse -Force }
  Start-Process explorer.exe -ArgumentList $dest
}

# 3. Persist the folder in the user PATH
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
$entries = @($userPath -split ';' | Where-Object { $_.Trim() -ne '' })
if ($entries -notcontains $dest) {
  [Environment]::SetEnvironmentVariable('Path', (($entries + $dest) -join ';'), 'User')
  Write-Host "Added $dest to user PATH."
}
$env:PATH = "$dest;$env:PATH"

# 4. Verify with the skill's own checker
if (-not (Test-Path $setup)) {
  throw "watch skill not found at $skillDir. Run install.ps1 from the repository root first."
}
& $Python $setup --check
if ($LASTEXITCODE -ne 0) { throw 'setup.py --check failed.' }
Write-Host 'watch dependencies are ready. Open a new terminal so Windows reloads PATH.'
