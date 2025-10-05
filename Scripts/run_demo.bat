@echo off
echo ======================================
echo UAV Deconfliction System Demo
echo ======================================
echo.

REM Check Python version
python --version
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
pip install -q -r requirements.txt

REM Run the main script
echo.
echo Running deconfliction system...
echo ======================================
python uav_deconfliction.py

REM Run tests
echo.
echo Running test suite...
echo ======================================
python test_deconfliction.py

echo.
echo ======================================
echo Demo complete! Check output files:
echo   - conflict_2d.png
echo   - conflict_3d.png
echo   - safe_2d.png
echo   - safe_3d.png
echo   - conflict_report.json
echo   - safe_report.json
echo ======================================

REM Deactivate virtual environment
call venv\Scripts\deactivate.bat
pause