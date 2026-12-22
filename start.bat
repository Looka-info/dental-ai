@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe call setup.bat
if errorlevel 1 exit /b 1
start "DentalGuard API" .venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8765
cd frontend
start "DentalGuard Web" node node_modules\next\dist\bin\next dev --webpack -H 127.0.0.1 -p 3000
powershell -NoProfile -Command "for($i=0;$i -lt 60;$i++){try{Invoke-RestMethod http://127.0.0.1:3000/api/v1/health -ErrorAction Stop;exit 0}catch{Start-Sleep 1}};exit 1"
if errorlevel 1 exit /b 1
start "" http://127.0.0.1:3000
