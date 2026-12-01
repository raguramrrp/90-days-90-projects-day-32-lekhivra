@echo off
setlocal
echo Starting LEKHIVRA - Document Intelligence Platform...

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Please run setup.bat first.
    pause
    exit /b 1
)

echo Application URL: http://localhost:8501
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] LEKHIVRA exited with an error. Check the console output above.
    pause
    exit /b 1
)
endlocal
