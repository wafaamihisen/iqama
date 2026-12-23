@echo off
REM ============================================================
REM  Iqama - one-click start for Windows
REM  Double-click this file. First run takes 1-3 minutes.
REM  Then the website opens at http://127.0.0.1:8000
REM ============================================================
cd /d "%~dp0backend"

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo [X] Python is not installed. Install it from python.org then run this file again.
  pause
  exit /b 1
)

echo.
echo [1/4] Installing required Python packages...
python -m pip install -r requirements.txt --disable-pip-version-check -q
if errorlevel 1 (
  echo [X] Package installation failed. Check your internet connection and try again.
  pause
  exit /b 1
)

echo [2/4] Preparing the database...
python manage.py migrate --noinput -v0
if errorlevel 1 ( pause & exit /b 1 )

echo [3/4] Adding demo apartments and users...
python manage.py seed

echo [4/4] Starting the server. Keep this window open while you use the site.
echo.
echo    Website:  http://127.0.0.1:8000
echo    Users:    admin / owner1 / guest1 / worker1
echo    Password: iqama12345
echo.
echo    To stop the server: close this window, or press Ctrl+C
echo.
start "" "http://127.0.0.1:8000"
python manage.py runserver 127.0.0.1:8000
pause
