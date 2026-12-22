@echo off
cd /d "%~dp0"
powershell -NoProfile -Command "Get-Content models/oriented/train.log -Tail 5; Get-Content models/oriented/error.log -Tail 5; nvidia-smi --query-gpu=name,memory.used,utilization.gpu --format=csv"
pause
