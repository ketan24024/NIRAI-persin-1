# Run the inference service and AI Studio (Windows, Python 3.13)

Open PowerShell in the cloned folder and run these once:

    py -3.13 -m venv .venv
    .venv\Scripts\python.exe -m pip install -r ai_engine\requirements.txt -r ai_engine\requirements-service.txt
    mkdir ai_engine\releases\0.2.0\weights
    copy release\weights\best.pt ai_engine\releases\0.2.0\weights\
    copy release\weights\experiment.json ai_engine\releases\0.2.0\weights\

Demo with saved images (no camera needed):

    scripts\run_service.bat ..\release\python\tests\regression\images

Real camera (address from Person 3; not yet tested with the ESP32-CAM):

    scripts\run_service.bat "http://<camera ip>:81/stream"

AI Studio:

    scripts\run_studio.bat

Then open http://127.0.0.1:8000/health or the Live tab. A folder of images plays once and then stops, and its
result is marked old ("stale"). Dataset v2.5 is in ai_engine/data/processed/v2.5 (private use; keep the credits in
docs/ai/attribution.md). No model has been trained on it yet.
API: docs/ai/inference_service_api.md. Do not run scripts\setup_windows.bat in this copy.
