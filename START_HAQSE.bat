@echo off
cd /d "%~dp0"
echo Installing / checking HaqSe requirements...
py -m pip install -r requirements.txt
if errorlevel 1 (
  echo Could not install dependencies. Check Python and internet connection.
  pause
  exit /b 1
)
echo Starting HaqSe at http://127.0.0.1:8000
py -m uvicorn main:app --reload
pause
