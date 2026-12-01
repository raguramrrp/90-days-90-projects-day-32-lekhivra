@echo off
setlocal
echo Running LEKHIVRA automated test suite...

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Please run setup.bat first.
    exit /b 1
)

.\.venv\Scripts\python.exe -m pytest -v
if %errorlevel% neq 0 (
    echo [ERROR] Some tests failed.
    exit /b 1
)

echo [SUCCESS] All LEKHIVRA tests passed.
endlocal
