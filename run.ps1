# KootTog PowerShell One-Click Launcher
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  Starting KootTog Engine & Demo Consumer App" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""

# Check python
try {
    $pyVersion = python --version 2>&1
    Write-Host "Using $pyVersion" -ForegroundColor Gray
} catch {
    Write-Error "Python is not installed or not found in PATH."
    Exit 1
}

# Install requirements
Write-Host "[1/3] Ensuring dependencies..." -ForegroundColor Yellow
python -m pip install -q -r requirements.txt

# Launch Backend
Write-Host "[2/3] Launching KootTog Control Plane on http://localhost:8080..." -ForegroundColor Yellow
Start-Process -FilePath "python" -ArgumentList "-m uvicorn backend.main:app --host 127.0.0.1 --port 8080 --reload" -WindowStyle Normal

# Launch Demo Storefront
Write-Host "[3/3] Launching KootStore Consumer App on http://localhost:5000..." -ForegroundColor Yellow
Start-Process -FilePath "python" -ArgumentList "demo_app.py" -WindowStyle Normal

# Wait and launch browser
Start-Sleep -Seconds 2
Write-Host "Opening Dashboard in default browser..." -ForegroundColor Green
Start-Process "http://localhost:8080"

Write-Host ""
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  KootTog Control Plane:  http://localhost:8080" -ForegroundColor Green
Write-Host "  A/B Simulator:         http://localhost:8080/simulator" -ForegroundColor Green
Write-Host "  Audit Trail & .env:    http://localhost:8080/audit" -ForegroundColor Green
Write-Host "  Demo Consumer App:     http://localhost:5000" -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Cyan
