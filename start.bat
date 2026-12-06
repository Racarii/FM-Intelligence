@echo off
cd /d "%~dp0"
echo Starting FM27 Tactical Scout on http://127.0.0.1:8727 ...
".venv\Scripts\python.exe" run.py
pause
