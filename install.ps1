<#
.SYNOPSIS
    Install all opencode-lab-kit skills into the current user's OpenCode skills directory.
.DESCRIPTION
    Copies SKILL.md + helper scripts for each bundled skill into
    $env:USERPROFILE\.config\opencode\skills\<skill-name>.
    Existing skills are updated only when -Force is passed.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install.ps1
    powershell -ExecutionPolicy Bypass -File .\install.ps1 -Force
#>
[CmdletBinding()]
param([switch]$Force)

$ErrorActionPreference = 'Stop'
$repoSkills = Join-Path $PSScriptRoot 'skills'
$targetRoot = Join-Path $env:USERPROFILE '.config\opencode\skills'

if (-not (Test-Path $repoSkills)) { throw "Missing skills folder: $repoSkills" }
New-Item -ItemType Directory -Force -Path $targetRoot | Out-Null

$names = Get-ChildItem $repoSkills -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') } |
    Sort-Object Name | Select-Object -ExpandProperty Name

if (-not $names) { throw "No folders with SKILL.md found in $repoSkills" }

foreach ($name in $names) {
    $src = Join-Path $repoSkills $name
    $dst = Join-Path $targetRoot $name
    if ((Test-Path $dst) -and -not $Force) {
        Write-Host "SKIP: $name already installed (use -Force to update)" -ForegroundColor Yellow
        continue
    }
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    Copy-Item -Path $src -Destination $dst -Recurse -Force
    Get-ChildItem $dst -Recurse -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    $count = (Get-ChildItem $dst -Recurse -File).Count
    Write-Host "INSTALLED: $name -> $dst ($count files)" -ForegroundColor Green
}

Write-Host "`nDone. In OpenCode run /reload, then ask: 'Use opencode-lab-kit to list my skills.'" -ForegroundColor Cyan
