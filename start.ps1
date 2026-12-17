$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Error "Virtual environment not found. Run .\setup.ps1 first."
}

Write-Host "Starting ReturnRadar Backend (http://127.0.0.1:8000)..." -ForegroundColor Cyan
$backendProc = Start-Process -FilePath ".\.venv\Scripts\python.exe" `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--host", "127.0.0.1", "--port", "8000" `
    -PassThru -NoNewWindow

Start-Sleep -Seconds 2

Write-Host "Starting ReturnRadar Frontend (http://127.0.0.1:5173)..." -ForegroundColor Cyan
$frontendProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory "$root\frontend" `
    -PassThru -NoNewWindow

Write-Host ""
Write-Host "ReturnRadar is running:" -ForegroundColor Green
Write-Host "  Application URL : http://127.0.0.1:5173"
Write-Host "  Backend API URL : http://127.0.0.1:8000"
Write-Host "  Swagger Docs    : http://127.0.0.1:8000/docs"
Write-Host ""
Write-Host "Press Ctrl+C to stop both services." -ForegroundColor Yellow

try {
    Wait-Process -Id $backendProc.Id, $frontendProc.Id
} finally {
    if (-not $backendProc.HasExited) { Stop-Process -Id $backendProc.Id -Force }
    if (-not $frontendProc.HasExited) { Stop-Process -Id $frontendProc.Id -Force }
}
