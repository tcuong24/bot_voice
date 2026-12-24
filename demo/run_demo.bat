@echo off
chcp 65001 >nul
title Demo giong doc - ngrok
cd /d "%~dp0.."

set "NGROK=%LOCALAPPDATA%\Microsoft\WinGet\Packages\Ngrok.Ngrok_Microsoft.Winget.Source_8wekyb3d8bbwe\ngrok.exe"
if not exist "%NGROK%" set "NGROK=ngrok"

:: Chi bat server neu cong 8770 chua co ai dung
netstat -ano | findstr /c:"127.0.0.1:8770 " | findstr LISTENING >nul
if errorlevel 1 start "Demo server" /min .venv\Scripts\python.exe demo\server.py

echo Link cong khai nam o dong "Forwarding". Dong cua so nay la link tat.
"%NGROK%" http 8770
pause
