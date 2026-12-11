@echo off
rem Double-click this file to install DESRMS (Python and PostgreSQL must be installed first)
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 setup_desrms.py
) else (
    python setup_desrms.py
)
echo.
pause
