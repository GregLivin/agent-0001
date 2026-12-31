$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$Frontend = Join-Path $Root "dashboard\frontend"
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Logs = Join-Path $Root "logs"

New-Item -ItemType Directory -Force -Path $Logs | Out-Null

function Test-Endpoint([string]$Url) {
    try {
        $Response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
        return ($Response.StatusCode -eq 200)
    } catch {
        return $false
    }
}

function Open-Buddy {
    $Candidates = @(
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe"
    )
    $EdgeCommand = Get-Command msedge.exe -ErrorAction SilentlyContinue
    $Edge = if ($EdgeCommand) { $EdgeCommand.Source } else {
        $Candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    }

    if ($Edge) {
        Start-Process -FilePath $Edge -ArgumentList '--new-window --app="http://localhost:3000/"'
    } else {
        Start-Process "http://localhost:3000/"
    }
}

$Mutex = New-Object System.Threading.Mutex($false, "Local\Agent0001RuntimeLauncher")
$Acquired = $false

try {
    try {
        $Acquired = $Mutex.WaitOne(0)
    } catch [System.Threading.AbandonedMutexException] {
        $Acquired = $true
    }

    # Another shortcut launch is already handling startup.
    if (!$Acquired) {
        Write-Host "Buddy startup is already in progress. Waiting for it..."
        $Ready = $false

        for ($i = 0; $i -lt 60; $i++) {
            if ((Test-Endpoint "http://127.0.0.1:8000/health") -and
                (Test-Endpoint "http://localhost:3000/")) {
                $Ready = $true
                break
            }
            Start-Sleep -Seconds 2
        }

        if (!$Ready) { throw "Existing Buddy startup did not become ready." }
        Open-Buddy
        return
    }

    Write-Host "Starting Agent-0001..." -ForegroundColor Cyan

    if (!(Test-Path $Python)) { throw "Python environment missing." }
    if (!(Test-Path (Join-Path $Frontend "node_modules"))) {
        throw "Frontend dependencies missing."
    }

    # Start API only if it is not already healthy.
    if (!(Test-Endpoint "http://127.0.0.1:8000/health")) {
        $Listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
        if ($Listener) { throw "Port 8000 is occupied by an unverified process." }

        Start-Process -FilePath $Python `
            -ArgumentList @("-m", "uvicorn", "agent.api.main:app", "--host", "127.0.0.1", "--port", "8000") `
            -WorkingDirectory $Root `
            -WindowStyle Hidden `
            -RedirectStandardOutput (Join-Path $Logs "api.log") `
            -RedirectStandardError (Join-Path $Logs "api-error.log")
    }

    # Start frontend only if it is not already healthy.
    if (!(Test-Endpoint "http://localhost:3000/")) {
        $Listener = Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue
        if ($Listener) { throw "Port 3000 is occupied by an unverified process." }

        Start-Process -FilePath $env:ComSpec `
            -ArgumentList @("/c", "npm run dev -- --hostname 127.0.0.1") `
            -WorkingDirectory $Frontend `
            -WindowStyle Hidden `
            -RedirectStandardOutput (Join-Path $Logs "frontend.log") `
            -RedirectStandardError (Join-Path $Logs "frontend-error.log")
    }

    # Do not open the dashboard until both services answer.
    $Ready = $false
    for ($i = 0; $i -lt 60; $i++) {
        if ((Test-Endpoint "http://127.0.0.1:8000/health") -and
            (Test-Endpoint "http://localhost:3000/")) {
            $Ready = $true
            break
        }
        Start-Sleep -Seconds 2
    }

    if (!$Ready) {
        Write-Host "Backend log:" -ForegroundColor Red
        Get-Content (Join-Path $Logs "api-error.log") -Tail 30 -ErrorAction SilentlyContinue
        Write-Host "Frontend log:" -ForegroundColor Red
        Get-Content (Join-Path $Logs "frontend-error.log") -Tail 30 -ErrorAction SilentlyContinue
        throw "Buddy did not become ready. Review logs."
    }

    Open-Buddy
    Write-Host "Agent-0001 is ready." -ForegroundColor Green
}
finally {
    if ($Acquired) {
        $Mutex.ReleaseMutex()
    }
    $Mutex.Dispose()
}
