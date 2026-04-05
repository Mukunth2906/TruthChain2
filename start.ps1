# TruthChain Launcher for Windows PowerShell
$ErrorActionPreference = "Stop"
$RootDir = $PSScriptRoot

function Kill-Port {
    param ($Port)
    $Connections = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
    if ($Connections) {
        Write-Host "Killing processes on port $Port"
        $Connections | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
    }
}

Kill-Port 8001
Kill-Port 8002
Kill-Port 8003
Kill-Port 5173

Set-Location "$RootDir\backend"

if (-not (Test-Path "venv")) {
    Write-Host "Creating Python venv..."
    python -m venv venv
}

Write-Host "Activating venv and installing dependencies..."
& ".\venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
& ".\venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt

Write-Host "Launching 3 TruthChain nodes..."

$env:NODE_PORT = "8001"
$env:PEERS = "http://localhost:8002,http://localhost:8003"
Start-Process -NoNewWindow -FilePath ".\venv\Scripts\python.exe" -ArgumentList "-m uvicorn node:app --host 0.0.0.0 --port 8001"

$env:NODE_PORT = "8002"
$env:PEERS = "http://localhost:8001,http://localhost:8003"
Start-Process -NoNewWindow -FilePath ".\venv\Scripts\python.exe" -ArgumentList "-m uvicorn node:app --host 0.0.0.0 --port 8002"

$env:NODE_PORT = "8003"
$env:PEERS = "http://localhost:8001,http://localhost:8002"
Start-Process -NoNewWindow -FilePath ".\venv\Scripts\python.exe" -ArgumentList "-m uvicorn node:app --host 0.0.0.0 --port 8003"

Start-Sleep -Seconds 2

Set-Location "$RootDir\frontend"
if (-not (Test-Path "node_modules")) {
    Write-Host "Installing frontend dependencies..."
    npm install
}

Write-Host "Starting frontend dev server..."
npm run dev
