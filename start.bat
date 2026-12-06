@echo off
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set OPENBLAS_NUM_THREADS=1
if not exist .venv\Scripts\python.exe (
  echo Run setup.bat first.
  pause
  exit /b 1
)
rem setup.bat chose a local model: the app talks to it through the Local AI gateway (not started twice if :8001 is taken)
findstr /b /c:"MVP_TRANSLATOR=local" .env >nul 2>&1 && (netstat -ano | findstr /r /c:":8001 .*LISTENING" >nul || start "Local AI gateway" /min .venv\Scripts\python.exe -m src.localai)
.venv\Scripts\python.exe -m src.web %*
if errorlevel 1 pause
