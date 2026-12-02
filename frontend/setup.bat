@echo off
setlocal
title Clipper Frontend Setup
cd /d "%~dp0"
echo ==================================================
echo   Clipper FRONTEND Setup  (sirf ek baar chalana hai)
echo ==================================================
echo.
where node >nul 2>&1
if not errorlevel 1 goto node_ok
echo [!] Node.js nahi mila. winget se install ho raha hai...
winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto node_manual
echo.
echo Node.js install ho gaya. Ye window band karein aur setup.bat DOBARA double-click karein.
pause
exit /b 0
:node_manual
echo Node.js LTS khud install karein: https://nodejs.org   Phir setup.bat dobara chalayein.
pause
exit /b 1
:node_ok
echo [OK] Node.js
echo.
echo [1/2] Packages install ho rahe hain...
call npm install
if errorlevel 1 goto fail
echo.
echo [2/2] Build ho raha hai (RAM bachane ke liye dev mode ki jagah build)...
call npm run build
if errorlevel 1 goto fail
echo.
echo ==================================================
echo   Frontend setup mukammal!  Ab run.bat chalayein.
echo   (Backend alag se chalna chahiye: ClipTool-backend\run.bat)
echo ==================================================
pause
exit /b 0
:fail
echo.
echo [X] Setup mein error aaya. Upar wala error message copy karke bhej dein.
pause
exit /b 1
