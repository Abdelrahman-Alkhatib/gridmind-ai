@echo off
rem The first start downloads the packages listed in requirements.txt and package.json.
cd /d "%~dp0backend"
if not exist .venv (py -3 -m venv .venv || (pause & exit /b 1))
.venv\Scripts\python -m pip install -q -r requirements.txt || (pause & exit /b 1)
start "GridMind service" .venv\Scripts\python -m uvicorn app.main:app --port 8000
cd /d "%~dp0frontend"
if not exist node_modules call npm install || (pause & exit /b 1)
start "" /b cmd /c "ping -n 5 127.0.0.1 >nul & start http://localhost:5173"
call npm run dev
