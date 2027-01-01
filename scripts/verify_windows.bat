@echo off
rem Runs the AI module checks in the project's own .venv and saves a log. Changes no data, model or release.
cd /d "%~dp0..\ai_engine"
set PY=..\.venv\Scripts\python.exe
set OUT=reports\final
set LOG=%OUT%\windows_verification.txt
if not exist %PY% (echo .venv not found & pause & exit /b 1)
if not exist %OUT% mkdir %OUT%
if exist reports\phase4\verification_windows.md if not exist %OUT%\verification_windows_previous.md copy reports\phase4\verification_windows.md %OUT%\verification_windows_previous.md >nul
echo NIRAI Windows verification %DATE% %TIME% > %LOG%
call :run "%PY% -V"
call :run "%PY% -m pip check"
call :run "%PY% -m pytest -q -rs -p no:cacheprovider"
call :run "%PY% -m export.verify_release --release releases/0.2.0"
call :run "%PY% -m training.validate_dataset data/processed/v2.4"
echo.
echo Finished. Log: ai_engine\%LOG%
type %LOG% | findstr /C:"EXIT"
pause
exit /b 0
:run
echo.>> %LOG%
echo ===== %~1 >> %LOG%
echo Running %~1
%~1 >> %LOG% 2>&1
echo EXIT %ERRORLEVEL% : %~1 >> %LOG%
exit /b 0
