@echo off
setlocal
title Clipper Backend Setup
cd /d "%~dp0"
set "PATH=%PATH%;%LOCALAPPDATA%\Programs\Ollama"
set NEWINSTALL=0

echo ==================================================
echo   Clipper BACKEND Setup  (sirf ek baar chalana hai)
echo ==================================================
echo.

rem ---------- Python 3.10 - 3.12 ----------
set "PY="
py -3.12 -c "" >nul 2>&1 && set "PY=py -3.12"
if not defined PY py -3.11 -c "" >nul 2>&1 && set "PY=py -3.11"
if not defined PY py -3.10 -c "" >nul 2>&1 && set "PY=py -3.10"
if not defined PY python -c "import sys; sys.exit(0 if sys.version_info[0]==3 and 10<=sys.version_info[1]<=12 else 1)" >nul 2>&1 && set "PY=python"
if defined PY goto python_ok
echo [!] Python 3.10-3.12 nahi mila. winget se install ho raha hai...
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto python_manual
set NEWINSTALL=1
goto check_ffmpeg
:python_manual
echo winget kaam nahi kar raha. Python 3.12 khud install karein: https://www.python.org/downloads/
echo ("Add python.exe to PATH" tick karein) Phir setup.bat dobara chalayein.
pause
exit /b 1
:python_ok
echo [OK] Python

rem ---------- ffmpeg ----------
:check_ffmpeg
where ffmpeg >nul 2>&1
if not errorlevel 1 goto ffmpeg_ok
echo [!] ffmpeg nahi mila. winget se install ho raha hai...
winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto ffmpeg_manual
set NEWINSTALL=1
goto check_ollama
:ffmpeg_manual
echo ffmpeg khud install karein: https://www.gyan.dev/ffmpeg/builds/  (PATH mein add karein) Phir setup.bat dobara chalayein.
pause
exit /b 1
:ffmpeg_ok
echo [OK] ffmpeg

rem ---------- Ollama ----------
:check_ollama
where ollama >nul 2>&1
if not errorlevel 1 goto ollama_ok
echo [!] Ollama nahi mila. winget se install ho raha hai...
winget install -e --id Ollama.Ollama --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto ollama_manual
set NEWINSTALL=1
goto after_checks
:ollama_manual
echo Ollama khud install karein: https://ollama.com/download   Phir setup.bat dobara chalayein.
pause
exit /b 1
:ollama_ok
echo [OK] Ollama

:after_checks
if "%NEWINSTALL%"=="0" goto do_setup
echo.
echo Naye programs install hue hain. Ye window band karein aur setup.bat DOBARA double-click karein.
pause
exit /b 0

:do_setup
echo.
echo [1/3] Python packages install ho rahe hain (kuch minute lagenge)...
if not exist venv %PY% -m venv venv
if errorlevel 1 goto fail
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto fail

echo.
echo [2/3] AI model (llama3.2:3b) download ho raha hai...
ollama list >nul 2>&1
if not errorlevel 1 goto ollama_up
start "" /min ollama serve
timeout /t 8 /nobreak >nul
:ollama_up
ollama pull llama3.2:3b
if errorlevel 1 goto fail

echo.
echo [3/3] Whisper (speech-to-text) model download ho raha hai...
python -c "import config; from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8', download_root=str(config.MODELS_DIR)); print('Whisper model tayyar')"
if errorlevel 1 echo [!] Whisper model abhi download nahi hua. Pehli transcription par khud ho jayega.

echo.
echo ==================================================
echo   Backend setup mukammal!  Ab run.bat chalayein.
echo ==================================================
pause
exit /b 0

:fail
echo.
echo [X] Setup mein error aaya. Upar wala error message copy karke bhej dein.
pause
exit /b 1
