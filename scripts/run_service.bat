@echo off
rem run_service.bat              -> SIMULATED camera from saved test images (no hardware needed)
rem run_service.bat <source>     -> a real stream address, a video file or an image folder
rem Check http://127.0.0.1:8000/health in a browser. Close this window to stop.
cd /d "%~dp0..\ai_engine"
set PY=..\.venv\Scripts\python.exe
if not "%~1"=="" (
  %PY% -m api --source "%~1"
) else (
  start "SIMULATED camera" %PY% -m tools.fake_camera data/processed/v2.4/images/test
  timeout /t 3 >nul
  %PY% -m api --source http://127.0.0.1:8081/stream
)
pause
