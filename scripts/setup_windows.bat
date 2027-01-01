@echo off
rem Installs the service and AI Studio packages into .venv, runs the tests, measures speed with a
rem SIMULATED camera, and creates a LOCAL Git repository (nothing is pushed). Changes no data or release.
cd /d "%~dp0..\ai_engine"
set PY=..\.venv\Scripts\python.exe
set LOG=reports\ai\setup_log.txt
if not exist %PY% (echo .venv not found & pause & exit /b 1)
echo NIRAI setup %DATE% %TIME% > %LOG%
call :run "%PY% -m pip install -r requirements-service.txt"
call :run "%PY% -m pip check"
call :run "%PY% -m pytest -q -rs -p no:cacheprovider"
call :run "%PY% -m export.verify_release --release releases/0.2.0"
call :run "%PY% -m tools.measure_service --seconds 30"
cd ..
if exist .git goto done
where git >nul 2>&1 || (echo Git not found on PATH: skipped the repository. & goto done)
git init >nul && git add -A && git commit -q -m "Baseline: Person 1 AI module with inference service and AI Studio" && git tag baseline-2027-01-01
if errorlevel 1 echo Git commit failed. Set your name and email with git config, then run this again after deleting the .git folder.
:done
echo.
echo Finished. Log: ai_engine\%LOG%
findstr /B /C:"EXIT" ai_engine\%LOG%
pause
exit /b 0
:run
echo.>> %LOG%
echo ===== %~1 >> %LOG%
echo Running %~1
%~1 >> %LOG% 2>&1
echo EXIT %ERRORLEVEL% : %~1 >> %LOG%
exit /b 0
