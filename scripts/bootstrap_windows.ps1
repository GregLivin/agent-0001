$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "MY CREW / Agent-0001 - Windows setup" -ForegroundColor Cyan

$Python = Get-Command py -ErrorAction SilentlyContinue
if (-not $Python) { throw "Python launcher 'py' was not found. Install Python 3.11 or newer first." }
$Node = Get-Command node -ErrorAction SilentlyContinue
$Npm = Get-Command npm -ErrorAction SilentlyContinue
if (-not $Node -or -not $Npm) { throw "Node.js and npm are required. Install a supported Node.js LTS release first." }

Write-Host "Python:"; py -3 --version
Write-Host "Node:"; node --version
Write-Host "npm:"; npm --version

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    py -3 -m venv .venv
}
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example. Add your provider settings locally; do not commit this file." -ForegroundColor Yellow
} else {
    Write-Host "Existing .env preserved." -ForegroundColor Green
}

Push-Location "dashboard\frontend"
npm ci
Pop-Location

Write-Host "Setup complete. Read docs/DEVELOPMENT_SETUP.md before starting the services." -ForegroundColor Green
