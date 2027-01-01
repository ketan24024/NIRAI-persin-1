# NIRAI AI Studio: user guide

Local development tool for the AI engineer. It is not the Flutter robot app and it never controls hardware.

## Start
1. Once: double-click `scripts\setup_windows.bat`.
2. Each time: double-click `scripts\run_studio.bat`. The browser opens at `http://localhost:8501`.

## Pages
| Page | What you do there |
|---|---|
| Dashboard | See the approved model, its dataset version, service status and recent experiments |
| Dataset Manager | Import a YOLO-format folder, check labels, count classes, preview boxes, download a manifest |
| Training Centre | Start or cancel a training job, read its log |
| Detection Studio | Upload an image, see boxes and JSON, download both |
| Video / Live Camera | Annotate an MP4/AVI file, or watch the running inference service |
| Model Registry | See model versions, approve one, roll back |

## Rules the app follows
- Nothing is overwritten. Imports, training runs and configs need a new name.
- Release 0.2.0 stays the approved model until you approve another one with a written reason.
- Approving a model takes effect when the inference service is restarted.
- Training cannot start while another job or the inference service on port 8000 is running.
- Labels are edited in CVAT or Roboflow, then imported as a new dataset.

## Not included
Editing boxes, changing thresholds (see `ai_engine/configs/inference.yaml`), test-set evaluation
(use `training.evaluate`) and export (use `export.export_model`).

A model's approval is your decision, not proof of field performance. Compare on the validation split and
evaluate the test split once, at the end.
