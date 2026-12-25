@echo off
title Osservatorio NLP-POL - frontend
cd /d "%~dp0..\frontend"

if not exist "node_modules\next" (
    echo Installazione delle dipendenze frontend...
    call npm ci
)

echo Apri http://127.0.0.1:3000
call npm run dev
if errorlevel 1 pause
