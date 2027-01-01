@echo off
rem Opens AI Studio in your browser (this computer only). Close this window to stop it.
cd /d "%~dp0..\ai_engine"
..\.venv\Scripts\python.exe -m streamlit run ai_studio\app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
pause
