$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$env:USERPROFILE\Documents\agent-0001").Path

Write-Host "Stopping Agent-0001..." -ForegroundColor Cyan

$servers = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -in @("node.exe", "python.exe") -and
    $_.CommandLine -and
    $_.CommandLine.Contains($Root) -and
    (
        $_.CommandLine -match "uvicorn agent\.api\.main:app" -or
        $_.CommandLine -match "next.*(dev|start)" -or
        $_.CommandLine -match "next\\dist\\server\\lib\\start-server\.js"
    )
}

foreach ($server in $servers) {
    Write-Host "Stopping PID $($server.ProcessId): $($server.Name)"
    Stop-Process -Id $server.ProcessId -Force -ErrorAction SilentlyContinue
}

Start-Sleep -Seconds 2

Write-Host "Agent-0001 shutdown command completed." -ForegroundColor Green
