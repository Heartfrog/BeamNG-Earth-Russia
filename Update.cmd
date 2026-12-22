@echo off
setlocal
cd /d "%~dp0"
if exist "trial-state\pending.json" (
  echo Close BeamNG.drive and stop the add-on before updating.
  goto done
)
if not exist ".git" (
  echo This folder is a ZIP download. Clone the repository with Git to enable updates.
  goto done
)
git pull --ff-only origin main
if errorlevel 1 goto done
echo Update complete. Start Russia.cmd will load the new files.
:done
pause
