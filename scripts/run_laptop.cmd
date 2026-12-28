@echo off
setlocal
cd /d "%~dp0.."
set "STT_MODEL_SIZE=models/whisper-small-fieldvoice-work-targeted155-ct2-int8"
set "STT_DEVICE=cpu"
set "STT_LOCAL_FILES_ONLY=true"
set "STT_ALLOW_CPU_FALLBACK=false"
set "TRANSLATION_MODEL=gpt-6.1-terra"
set "TRANSLATION_REASONING_EFFORT=none"
rem Vietnamese speech uses the paid OpenAI speech API on this laptop.
set "FIELDVOICE_OPENAI_VI_TTS=true"
set "profile=config/hardware_tuned_demo.yaml"
if exist "fieldvoice-settings.yaml" set "profile=fieldvoice-settings.yaml"
if /i "%~1"=="virtual" goto virtual
if /i "%~1"=="mock" goto mock
if /i not "%~1"=="hardware" exit /b 2
".venv\Scripts\python.exe" -m fieldvoice --config "%profile%" --mode hardware_demo %2
goto done
:virtual
".venv\Scripts\python.exe" -m fieldvoice --config config/laptop_virtual.yaml --mode software_demo %2
goto done
:mock
".venv\Scripts\python.exe" -m fieldvoice --mode full_mock %2
:done
set "launch_exit=%errorlevel%"
if not "%launch_exit%"=="0" if "%~2"=="" pause
exit /b %launch_exit%
