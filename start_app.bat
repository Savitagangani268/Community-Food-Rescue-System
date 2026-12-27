@echo off
title Community Food Rescue - Launcher
cd /d "%~dp0"

echo ============================================================
echo   Starting Community Food Rescue Web Server...
echo ============================================================
echo.

:: 1. Launch Flask Server in a dedicated window
start "Community Food Rescue - Flask Server" cmd /k ".\venv\Scripts\python run.py"

echo Waiting 3 seconds for server to initialize...
timeout /t 3 /nobreak >nul

:: 2. Launch Cloudflare Tunnel in a dedicated window
echo Launching Cloudflare Public Tunnel...
start "Community Food Rescue - Cloudflare Tunnel" cmd /k ".\cloudflared.exe tunnel --url http://127.0.0.1:5000"

echo.
echo ============================================================
echo   SUCCESS: Server and Tunnel are running!
echo   
echo   - Local Access:     http://127.0.0.1:5000
echo   - Network Access:   http://192.168.1.16:5000
echo   - Public Web Link:  Check the 'Cloudflare Tunnel' window
echo                       for your https://*.trycloudflare.com link
echo ============================================================
echo.
pause
