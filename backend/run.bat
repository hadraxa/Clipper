@echo off
title Clipper Backend (port 8000)
cd /d "%~dp0"
set "PATH=%PATH%;%LOCALAPPDATA%\Programs\Ollama"
if not exist venv\Scripts\activate.bat goto need_setup

rem AI (Ollama) chalu karo agar band hai
ollama list >nul 2>&1
if not errorlevel 1 goto ollama_up
start "" /min ollama serve
:ollama_up

call venv\Scripts\activate.bat
echo Backend chal raha hai: http://localhost:8000/api/health
echo Band karne ke liye ye window band karein.
uvicorn main:app --port 8000
pause
exit /b 0

:need_setup
echo Pehle setup.bat chalayein (sirf ek baar), phir run.bat.
pause
exit /b 1
