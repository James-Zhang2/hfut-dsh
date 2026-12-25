param([switch]$WithHarness)
$ErrorActionPreference = 'Stop'
$dest = Join-Path $env:LOCALAPPDATA 'hfut-dsh'
$python = Join-Path $dest 'venv\Scripts\python.exe'
$launcher = Join-Path $dest 'dsh-hfut.cmd'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
$prefix = Join-Path $dest 'cli'
if ($WithHarness) {
    if (!(Get-Command bun -ErrorAction SilentlyContinue)) { throw 'Install Bun first.' }
    if (!(Get-Command node -ErrorAction SilentlyContinue)) { throw 'Install Node.js 24.9+ first.' }
    New-Item -ItemType Directory -Force -Path $prefix | Out-Null
    Set-Content "$prefix/package.json" '{"private":true}' -Encoding ascii
    bun add --cwd "$prefix" --ignore-scripts @deepseek-ai/dsh@0.2.2-rc.5
    if ($LASTEXITCODE -ne 0) { throw 'Harness installation failed.' }
    Set-Content "$prefix/dsh.cmd" '@node "%~dp0node_modules\@deepseek-ai\dsh\lib\bin.js" %*' -Encoding ascii
} elseif (!(Test-Path "$prefix/dsh.cmd") -and !(Get-Command dsh -ErrorAction SilentlyContinue)) {
    throw 'Install @deepseek-ai/dsh first or use -WithHarness.'
}
python -m venv (Join-Path $dest 'venv')
if ($LASTEXITCODE -ne 0) { throw 'Python 3.11+ required.' }
& $python -m pip install 'playwright>=1.51,<2'
if ($LASTEXITCODE -ne 0) { throw 'Playwright installation failed.' }
Copy-Item (Join-Path $PSScriptRoot "edge_login.py") $dest -Force
Copy-Item (Join-Path $PSScriptRoot 'dsh-hfut') (Join-Path $dest 'run.py') -Force
Set-Content -Path $launcher -Encoding ascii -Value '@echo off', 'setlocal', 'set "PATH=%~dp0cli;%PATH%"', '"%~dp0venv\Scripts\python.exe" -I -X utf8 "%~dp0run.py" %*'
Write-Host "Installed: $launcher"
