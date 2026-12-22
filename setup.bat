@echo off
cd /d "%~dp0"
python -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
.venv\Scripts\python.exe -m pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu || exit /b 1
cd frontend
call npm.cmd ci --cache "%LOCALAPPDATA%\npm-cache" || exit /b 1
echo Ready. Run start.bat

