$ErrorActionPreference = "Stop"

$Root = "$env:USERPROFILE\Documents\agent-0001"
$Frontend = Join-Path $Root "dashboard\frontend"
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Logs = Join-Path $Root "logs"

New-Item -ItemType Directory -Force -Path $Logs | Out-Null

function Test-Endpoint($Url) {
    try {
        $r = Invoke-WebRequest -Uri $Url -TimeoutSec 3 -UseBasicParsing
        return $r.StatusCode -ge 200 -and $r.StatusCode -lt 500
    } catch {
        return $false
    }
}

Write-Host "Starting Agent-0001..." -ForegroundColor Cyan

if (!(Test-Path $Python)) { throw "Python environment missing." }
if (!(Test-Path (Join-Path $Frontend "node_modules"))) {
    throw "Frontend dependencies missing. Run npm install."
}

# Restart the frontend so it loads the latest project files.
$listeners = Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue

foreach ($listener in $listeners) {
    $processId = $listener.OwningProcess
    if ($processId -gt 0) {
        Write-Host "Stopping old frontend process $processId..."
        Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
    }
}

Start-Sleep -Seconds 2

# Start backend only when it is not healthy.
if (!(Test-Endpoint "http://127.0.0.1:8000/health")) {
    $apiListener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
    if ($apiListener) {
        throw "Port 8000 is occupied by an unhealthy process."
    }

    Start-Process -FilePath $Python `
        -ArgumentList @("-m","uvicorn","agent.api.main:app","--host","127.0.0.1","--port","8000") `
        -WorkingDirectory $Root `
        -WindowStyle Hidden `
        -RedirectStandardOutput "$Logs\api.log" `
        -RedirectStandardError "$Logs\api-error.log"
}

# Start fresh frontend.
Start-Process -FilePath "$env:ComSpec" `
    -ArgumentList @("/c","npm run dev") `
    -WorkingDirectory $Frontend `
    -WindowStyle Hidden `
    -RedirectStandardOutput "$Logs\frontend.log" `
    -RedirectStandardError "$Logs\frontend-error.log"

# Wait for services.
$ready = $false

for ($i = 0; $i -lt 60; $i++) {
    if ((Test-Endpoint "http://127.0.0.1:8000/health") -and
        (Test-Endpoint "http://localhost:3000")) {
        $ready = $true
        break
    }
    Start-Sleep -Seconds 2
}

if (!$ready) {
    throw "Agent-0001 did not become ready. Check the logs folder."
}

# Find Edge.
$Edge = (Get-Command msedge.exe -ErrorAction SilentlyContinue).Source

if (!$Edge) {
    $candidates = @(
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe"
    )
    $Edge = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}

if (!$Edge) { throw "Microsoft Edge was not found." }

Start-Process -FilePath $Edge -ArgumentList '--new-window --app="http://localhost:3000/"'

Write-Host "Agent-0001 latest dashboard launched." -ForegroundColor Green
