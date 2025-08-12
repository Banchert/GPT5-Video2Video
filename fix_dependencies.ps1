# GPT5 Video Translate - Fix Dependencies (PowerShell)
# Run this script as Administrator if needed

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "GPT5 Video Translate - Fix Dependencies" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Deactivate virtual environment
Write-Host "[1/5] Deactivating virtual environment..." -ForegroundColor Yellow
if (Test-Path ".venv\Scripts\deactivate.ps1") {
    & ".venv\Scripts\deactivate.ps1"
}
Write-Host ""

# Step 2: Remove existing virtual environment
Write-Host "[2/5] Removing existing virtual environment..." -ForegroundColor Yellow
if (Test-Path ".venv") {
    Write-Host "Removing .venv directory..." -ForegroundColor Gray
    Remove-Item -Recurse -Force ".venv"
    Write-Host "Virtual environment removed." -ForegroundColor Green
} else {
    Write-Host "No existing virtual environment found." -ForegroundColor Gray
}
Write-Host ""

# Step 3: Create new virtual environment
Write-Host "[3/5] Creating new virtual environment..." -ForegroundColor Yellow
try {
    python -m venv .venv
    Write-Host "Virtual environment created successfully." -ForegroundColor Green
} catch {
    Write-Host "Error: Failed to create virtual environment" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host ""

# Step 4: Activate virtual environment
Write-Host "[4/5] Activating virtual environment..." -ForegroundColor Yellow
try {
    & ".venv\Scripts\Activate.ps1"
    Write-Host "Virtual environment activated." -ForegroundColor Green
} catch {
    Write-Host "Error: Failed to activate virtual environment" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host ""

# Step 5: Install dependencies
Write-Host "[5/5] Installing fixed dependencies..." -ForegroundColor Yellow

Write-Host "Upgrading pip..." -ForegroundColor Gray
python -m pip install --upgrade pip

Write-Host "Installing pydantic and pydantic-core first..." -ForegroundColor Gray
pip install pydantic==2.5.2 pydantic-core==2.14.5

Write-Host "Installing other dependencies..." -ForegroundColor Gray
pip install -r requirements-fixed.txt

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to install dependencies" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Dependencies installation completed!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "To start the application:" -ForegroundColor White
Write-Host "1. Activate virtual environment: .venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host "2. Run the application: python -m gpt5_video_translate" -ForegroundColor Gray
Write-Host ""
Read-Host "Press Enter to continue"
