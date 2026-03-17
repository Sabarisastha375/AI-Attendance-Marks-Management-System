@echo off
echo ========================================
echo   Installing Dependencies for AI Attendance
echo ========================================
echo.

REM Check Python version
python --version
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip
echo.

REM Install OpenCV
echo Installing OpenCV...
pip install opencv-python
echo.

REM Install MediaPipe (replaces face_recognition which has Windows compatibility issues)
echo Installing MediaPipe...
pip install mediapipe
echo.

REM Install other dependencies
echo Installing Flask and other modules...
pip install flask flask-cors mysql-connector-python numpy
echo.

echo ========================================
echo   Installation Complete!
echo ========================================
echo.
echo To run the app, use:
echo   python app.py
echo.
pause
