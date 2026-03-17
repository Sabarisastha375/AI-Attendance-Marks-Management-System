@echo off
echo ====================================================
echo   Starting AI Face Detection Server (Python 3.11)
echo ====================================================
echo.

cd /d "%~dp0"
call venv311\Scripts\activate.bat
python app.py

pause
