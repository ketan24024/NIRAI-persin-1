@echo off
rem Records the environment and re-runs tests, release checks and the test-set evaluation. Changes no data or model.
cd /d "%~dp0..\ai_engine"
set PY=..\.venv\Scripts\python.exe
set OUT=reports\ai
set LOG=%OUT%\windows_audit.txt
if not exist %PY% (echo .venv not found & pause & exit /b 1)
if not exist %OUT%\previous mkdir %OUT%\previous
copy /y reports\model_evaluation.md %OUT%\previous\ >nul
copy /y reports\metrics_test.json %OUT%\previous\ >nul
xcopy /y /i /q reports\error_gallery %OUT%\previous\error_gallery >nul
echo NIRAI Windows audit %DATE% %TIME% > %LOG%
call :run "%PY% ..\scripts\env_check.py"
call :run "%PY% -m pytest -q -rs -p no:cacheprovider"
call :run "%PY% -m export.verify_release --release releases/0.2.0"
call :run "%PY% -m training.evaluate --model releases/0.2.0/weights/best.pt --data data/processed/v2.4/data.yaml --split test"
copy /y reports\metrics_test.json %OUT%\windows_metrics_test.json >nul
copy /y %OUT%\previous\model_evaluation.md reports\ >nul
copy /y %OUT%\previous\metrics_test.json reports\ >nul
xcopy /y /q %OUT%\previous\error_gallery\* reports\error_gallery\ >nul
echo Finished. Log: ai_engine\%LOG%
findstr /C:"EXIT" %LOG%
pause
exit /b 0
:run
echo.>> %LOG%
echo ===== %~1 >> %LOG%
echo Running %~1
%~1 >> %LOG% 2>&1
echo EXIT %ERRORLEVEL% : %~1 >> %LOG%
exit /b 0
