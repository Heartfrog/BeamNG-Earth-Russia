@echo off
setlocal
cd /d "%~dp0"
if not exist ".env312\Scripts\python.exe" (
  py -3.12 -m venv .env312
  if errorlevel 1 goto failed
)
".env312\Scripts\python.exe" -c "import numpy,PIL,duckdb,fsspec,certifi,truststore" 2>nul
if errorlevel 1 (
  ".env312\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
".env312\Scripts\python.exe" -u launcher.py start
goto done
:failed
echo Setup failed. Check Python 3.12 x64 and the error above.
:done
pause
