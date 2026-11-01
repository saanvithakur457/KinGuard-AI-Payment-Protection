@echo off
REM One command setup + run (Windows). Usage: run.bat
cd /d "%~dp0"
if not exist venv python -m venv venv
call venv\Scripts\activate
pip install -q -r requirements.txt
if not exist .env copy .env.example .env
echo.
echo KinGuard is starting at http://127.0.0.1:5000
echo   Simulated demo (no keys needed): http://127.0.0.1:5000/demo
echo   Add PayPal Sandbox + AI keys to .env, then restart, to see the real integrations.
echo.
python app.py
