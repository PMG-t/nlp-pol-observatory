@echo off
title Osservatorio NLP-POL - backend
cd /d "%~dp0.."

".venv\Scripts\python.exe" -c "import observatory, uvicorn" >nul 2>&1
if errorlevel 1 (
    echo Installazione delle dipendenze backend...
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -e ".\backend[dev]"
)

".venv\Scripts\python.exe" -m uvicorn observatory.main:app --host 127.0.0.1 --port 8000
if errorlevel 1 pause
