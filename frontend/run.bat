@echo off
title Clipper Frontend (port 3000)
cd /d "%~dp0"
if not exist .next goto need_setup
echo Frontend chal raha hai: http://localhost:3000
echo (Backend alag chalna chahiye: ClipTool-backend\run.bat)
echo Band karne ke liye ye window band karein.
start "" cmd /c "timeout /t 6 /nobreak >nul && start http://localhost:3000"
call npm start
pause
exit /b 0
:need_setup
echo Pehle setup.bat chalayein (sirf ek baar), phir run.bat.
pause
exit /b 1
