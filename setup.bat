@echo off
setlocal enabledelayedexpansion
echo ============================================
echo   LEKHIVRA - Document Intelligence Platform
echo   Windows Setup
echo ============================================

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not on PATH. Install Python 3.11+ and retry.
    exit /b 1
)

python --version

if not exist ".venv" (
    echo [1/4] Creating virtual environment .venv...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create .venv
        exit /b 1
    )
) else (
    echo [1/4] Using existing .venv
)

echo [2/4] Installing dependencies from requirements.txt...
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Dependency installation failed.
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        echo [3/4] Creating .env from .env.example...
        copy .env.example .env >nul
    )
) else (
    echo [3/4] Existing .env preserved.
)

echo [4/4] Initializing SQLite database, storage folders, and sample documents...
.\.venv\Scripts\python.exe -c "from config.settings import ensure_storage_dirs; from database.models import init_db; from services.sample_data import generate_sample_files; from ocr.engine import get_engine_diagnostics; ensure_storage_dirs(); init_db(); generate_sample_files(); d = get_engine_diagnostics(); print('Database initialized. Tesseract available:', d['available'], '| Languages:', d['languages'])"
if %errorlevel% neq 0 (
    echo [ERROR] Initialization failed.
    exit /b 1
)

echo.
echo [SUCCESS] LEKHIVRA setup complete! Run run.bat to start the application.
endlocal
