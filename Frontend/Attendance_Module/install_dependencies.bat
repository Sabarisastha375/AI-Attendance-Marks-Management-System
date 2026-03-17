@echo off
echo ========================================
echo   Installing face_recognition - PRECOMPILED WHEEL (No VC++ needed!)
echo ========================================
echo.

REM Create and activate clean venv
rmdir /s /q venv 2>nul
python -m venv venv
call venv\Scripts\activate.bat

echo Python: %PYTHON_VERSION%
echo.

REM Install dependencies WITHOUT compilation
pip install --upgrade pip wheel

REM Precompiled dlib wheel for Python 3.12 Windows AMD64
echo Installing precompiled dlib...
pip install --find-links https://github.com/jloh02/dlib-windows/releases dlib --no-cache-dir

REM Core packages
pip install opencv-python numpy mysql-connector-python flask flask-cors face_recognition

echo ========================================
echo   SUCCESS! Test import:
python -c "import face_recognition; print('✅ face_recognition', face_recognition.__version__)"
echo ========================================
echo Run: python app.py
pause
