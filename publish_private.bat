@echo off
setlocal
cd /d "%~dp0"
python -c "import huggingface_hub" 2>nul
if errorlevel 1 python -m pip install "huggingface_hub==2.6.0"
hf auth whoami
if errorlevel 1 (
  hf auth login || goto failed
)
python publish_private.py || goto failed
echo Private model verified.
pause
exit /b 0
:failed
echo Publication incomplete. Verify Hugging Face access before retrying.
pause
exit /b 1
