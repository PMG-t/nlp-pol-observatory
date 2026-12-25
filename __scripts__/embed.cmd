@echo off
title Osservatorio NLP-POL - embedding
cd /d "%~dp0.."

docker compose up -d --wait postgres >nul 2>&1
if errorlevel 1 (
    echo PostgreSQL non avviato: apri Docker Desktop e riprova.
    pause
    exit /b 1
)

rem Calcola solo cio' che manca; Ctrl+C ferma salvando i blocchi inviati.
".venv\Scripts\python.exe" -m observatory.semantic.job
pause
