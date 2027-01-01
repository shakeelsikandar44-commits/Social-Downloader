@echo off
rem Windows: is file par double-click karein
cd /d "%~dp0server"
python -m pip install -q -U -r requirements.txt || (pause & exit /b 1)
start "" cmd /c "timeout /t 4 >nul & start http://localhost:8000"
python -m uvicorn main:app --host 0.0.0.0 --port 8000
pause
