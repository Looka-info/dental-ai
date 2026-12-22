@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -Command "if(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object {$_.CommandLine -match ' -m ml[.]oriented'}){exit 1}"
if errorlevel 1 (
 echo A training process is already active. See models\oriented\train.log
 exit /b 1
)
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not exist data\boxes_train.npz (
 "%PY%" -u ml\prepare_boxes.py || exit /b 1
)
"%PY%" -u -m ml.oriented
exit /b %errorlevel%
