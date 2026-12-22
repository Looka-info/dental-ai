@echo off
setlocal
cd /d "%~dp0"
if not exist "data\pip-temp" mkdir "data\pip-temp"
set "TEMP=%CD%\data\pip-temp"
set "TMP=%TEMP%"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not exist "data\cuda\torch\__init__.py" (
  "%PY%" -m pip install --no-compile --no-cache-dir --target data\cuda --no-deps --index-url https://download.pytorch.org/whl/cu130 torch==2.10.0+cu130 || exit /b 1
)
if not exist data\dental.zip (
  echo Missing data\dental.zip. See docs\CONDITIONS.md for dataset rights and download instructions.
  exit /b 1
)
if not exist models\gpu\conditions.pt (
 echo Missing models\gpu\conditions.pt. Run train_gpu.bat first.
 exit /b 1
)
"%PY%" -u ml\prepare_boxes.py || exit /b 1
"%PY%" -u ml\detector.py
exit /b %errorlevel%


