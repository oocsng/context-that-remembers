@echo off
rem One-time install. Safe to run again after updating the project.
cd /d "%~dp0"

rem Official Windows Python only: an MSYS2 "python" on PATH cannot install the packages.
set "CHECK=import sys, sysconfig; sys.exit(0 if sys.version_info >= (3, 10) and sysconfig.get_platform().startswith('win') else 1)"
set "PY=py -3"
%PY% -c "%CHECK%" >nul 2>&1
if errorlevel 1 set "PY=python"
%PY% -c "%CHECK%" >nul 2>&1
if errorlevel 1 (
  echo Python 3.10 or newer from python.org is required: https://www.python.org/downloads/
  echo Install it, then run setup.bat again.
  goto fail
)
node -e "process.exit(parseInt(process.versions.node) < 24 ? 1 : 0)" >nul 2>&1
if errorlevel 1 (
  echo Node.js 24 or newer is required: https://nodejs.org/
  goto fail
)

if not exist .venv\Scripts\python.exe %PY% -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail

cd redraw
call npm ci
if errorlevel 1 goto fail
call npm run models
if errorlevel 1 goto fail
cd ..

.venv\Scripts\python.exe scripts\setup_env.py
if errorlevel 1 goto fail

echo.
echo Setup finished. Double-click start.bat to run the app.
pause
exit /b 0

:fail
echo.
echo Setup failed. Read the message above.
pause
exit /b 1
