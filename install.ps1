$ErrorActionPreference = 'Stop'
$dest = Join-Path $env:LOCALAPPDATA 'hfut-dsh'
$python = Join-Path $dest 'venv\Scripts\python.exe'
$launcher = Join-Path $dest 'dsh-hfut.cmd'
if (!(Get-Command dsh -ErrorAction SilentlyContinue)) { throw 'Install @deepseek-ai/dsh first.' }
New-Item -ItemType Directory -Force -Path $dest | Out-Null
python -m venv (Join-Path $dest 'venv')
if ($LASTEXITCODE -ne 0) { throw 'Python 3.11+ required.' }
& $python -m pip install 'playwright>=1.51,<2'
if ($LASTEXITCODE -ne 0) { throw 'Playwright installation failed.' }
Copy-Item (Join-Path $PSScriptRoot "edge_login.py") $dest -Force
Copy-Item (Join-Path $PSScriptRoot 'dsh-hfut') (Join-Path $dest 'run.py') -Force
Set-Content -Path $launcher -Encoding ascii -Value '@echo off', '"%~dp0venv\Scripts\python.exe" -I -X utf8 "%~dp0run.py" %*'
Write-Host "Installed: $launcher"
