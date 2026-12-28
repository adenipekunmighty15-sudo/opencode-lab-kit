<#
.SYNOPSIS
    Validate the opencode-lab-kit repository before publishing.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$failed = 0

Write-Host '== Checking SKILL.md frontmatter =='
Get-ChildItem (Join-Path $root 'skills') -Recurse -Filter 'SKILL.md' | Sort-Object FullName | ForEach-Object {
    $lines = Get-Content $_.FullName -TotalCount 10
    $hasName = ($lines -match '^name:\s+\S+').Count -gt 0
    $hasDesc = ($lines -match '^description:\s+\S+').Count -gt 0
    if ($hasName -and $hasDesc) {
        Write-Host "  OK  $($_.FullName.Substring($root.Length + 1))"
    } else {
        Write-Host "  BAD $($_.FullName.Substring($root.Length + 1)) (missing name/description)" -ForegroundColor Red
        $script:failed++
    }
}

Write-Host '== Checking Python syntax =='
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Write-Host '  SKIP: python not on PATH' -ForegroundColor Yellow
} else {
    $pyFiles = Get-ChildItem $root -Recurse -File -Filter '*.py'
    foreach ($f in $pyFiles) {
        & $py.Source -m py_compile $f.FullName
        if ($LASTEXITCODE -ne 0) {
            Write-Host "  BAD $($f.FullName.Substring($root.Length + 1))" -ForegroundColor Red
            $failed++
        }
    }
    Write-Host "  OK  $($pyFiles.Count) Python files compiled"
}

Write-Host '== Checking Kali MCP tests =='
$tests = Join-Path $root 'kali-mcp-lab\tests'
if ($py -and (Test-Path $tests)) {
    Push-Location (Join-Path $root 'kali-mcp-lab')
    try {
        & $py.Source -m unittest discover -s tests -v
        if ($LASTEXITCODE -ne 0) { $failed++ }
    } finally { Pop-Location }
}

Write-Host '== Checking for personal paths or obvious secrets =='
$hits = Get-ChildItem $root -Recurse -File |
    Where-Object {
        $_.Extension -in @('.md', '.py', '.ps1', '.sh', '.jsonc', '.example') -and
        $_.FullName -ne $PSCommandPath
    } |
    Select-String -Pattern 'C:\\Users\\USER|AIza[0-9A-Za-z_-]{20,}|ghp_[0-9A-Za-z]{20,}|github_pat_'
if ($hits) {
    $hits | ForEach-Object { Write-Host "  BAD $($_.Path.Substring($root.Length + 1)):$($_.LineNumber): $($_.Line.Trim())" -ForegroundColor Red }
    $failed += $hits.Count
} else {
    Write-Host '  OK  no personal paths or token patterns'
}

Get-ChildItem $root -Recurse -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

if ($failed -gt 0) { throw "Verification failed with $failed problem(s)." }
Write-Host 'ALL CHECKS PASSED' -ForegroundColor Green
