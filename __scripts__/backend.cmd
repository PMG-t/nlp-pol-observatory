@echo off
title Osservatorio NLP-POL - backend
cd /d "%~dp0.."

".venv\Scripts\python.exe" -c "import observatory, uvicorn, sqlalchemy, psycopg, alembic" >nul 2>&1
if errorlevel 1 (
    echo Installazione delle dipendenze backend...
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -e ".\backend[dev]"
)

docker compose up -d --wait postgres >nul 2>&1
if errorlevel 1 echo PostgreSQL non avviato: l'esplorazione funziona, le analisi salvate no. Avvia Docker Desktop.

".venv\Scripts\python.exe" -m uvicorn observatory.main:app --host 127.0.0.1 --port 8000
if errorlevel 1 pause
