@echo off
echo ============================================
echo   FHIR Migration Dashboard (Standalone)
echo ============================================
echo.
echo This version works WITHOUT Docker!
echo Uses mock data for demonstration.
echo.

start http://localhost:8501
streamlit run dashboard_standalone.py
