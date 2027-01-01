# Installation and execution (Windows, CPU)

```powershell
cd D:\PROJECTS\cmr\NIRAI
py -3.13 -m venv .venv                       # only if .venv does not exist
.venv\Scripts\python.exe -m pip install -r ai_engine\requirements.txt
.venv\Scripts\python.exe -m pip install ai-edge-litert==2.5.0   # only for .tflite inference
cd ai_engine
..\.venv\Scripts\python.exe -m inference.predictor --model releases\0.2.0\weights\best.pt --image photo.jpg --save out.jpg
```

Verify everything: double-click `scripts\verify_windows.bat`; the log is `ai_engine\reports\final\windows_verification.txt`.
