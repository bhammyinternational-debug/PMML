@echo off
cd /d E:\app
echo Installing PMML Project Dependencies...
pip install -r requirements.txt
echo.
echo Installing pydantic-settings specifically...
pip install pydantic-settings
echo.
echo Installation complete!
echo.
echo To run the application:
echo   python run.py
echo.
pause
