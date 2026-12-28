@echo off
cd /d "%~dp0"
title Nevera.ia
echo === DEMARRAGE DE NEVERA ===
if not exist ".venv\Scripts\python.exe" (
  echo Environnement Python introuvable.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
echo.
echo Le serveur s'est arrete.
pause
