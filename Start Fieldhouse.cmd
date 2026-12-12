@echo off
title Fieldhouse - College Football
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Fieldhouse could not find its Python environment.
    echo See README.md for project setup instructions.
    pause
    exit /b 1
)
echo.
echo Starting Fieldhouse...
echo Open http://127.0.0.1:8000/ in your browser.
echo Keep this window open while using Fieldhouse.
echo To stop the server, press Ctrl+C or close this window.
echo.
".venv\Scripts\python.exe" -m uvicorn main_api:app --app-dir API --host 127.0.0.1 --port 8000
echo.
echo The Fieldhouse server has stopped. If port 8000 is already in use,
echo Fieldhouse may already be running: try opening the address above.
pause
