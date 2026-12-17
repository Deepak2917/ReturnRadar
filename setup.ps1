$ErrorActionPreference = "Stop"
Write-Host "=== ReturnRadar Setup (Windows) ===" -ForegroundColor Cyan

# 1. Locate Python 3.11+
$pythonExe = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    $pythonExe = "py"
} elseif (Test-Path "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe") {
    $pythonExe = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonExe = "python"
} else {
    Write-Error "Python 3.11+ not found. Please install Python 3.11 or 3.13."
}

& $pythonExe --version
node --version
npm --version

# 2. Create virtual environment if missing
if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Host "Creating Python virtual environment (.venv)..." -ForegroundColor Yellow
    & $pythonExe -m venv .venv
}

Write-Host "Installing backend dependencies..." -ForegroundColor Yellow
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

# 3. Install frontend dependencies
Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
Push-Location frontend
npm install
Pop-Location

# 4. Initialize database and seed synthetic demonstration dataset
Write-Host "Initializing SQLite database and synthetic dataset..." -ForegroundColor Yellow
.\.venv\Scripts\python.exe scripts\seed_database.py

# 5. Validate configuration (never prints .env contents)
if (-not (Test-Path ".\.env")) {
    Write-Warning ".env file not found. Copy .env.example to .env and add PARAM_API_KEY, PARAM_API_URL, PARAM_MODEL_ID."
}
if (-not (Test-Path ".\PARAM_API_SPEC.md")) {
    Write-Warning "PARAM_API_SPEC.md not found. Add official BharatGen Param 2 Embedding API spec before running live semantic indexing."
}

.\.venv\Scripts\python.exe scripts\test_connection.py
Write-Host "Setup complete! Run .\start.ps1 to launch ReturnRadar." -ForegroundColor Green
