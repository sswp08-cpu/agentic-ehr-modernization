@echo off
echo ============================================
echo   FHIR Migration Dashboard Launcher
echo ============================================
echo.

:: Check if streamlit is installed
python -c "import streamlit" 2>nul
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements-dashboard.txt
)

echo Starting Streamlit dashboard...
echo.
echo Dashboard will open at: http://localhost:8501
echo Press Ctrl+C to stop
echo.

:: Open browser after 2 seconds
start "" timeout /t 2 /nobreak >nul & start http://localhost:8501

streamlit run dashboard.py
