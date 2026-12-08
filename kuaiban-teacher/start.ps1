$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonPath = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Please create .venv and install backend/requirements.txt first. See README.md.' }
if (-not (Test-Path -LiteralPath 'frontend/dist/index.html')) { throw 'Please run npm install and npm run build in frontend first.' }
& $pythonPath -m backend.app
