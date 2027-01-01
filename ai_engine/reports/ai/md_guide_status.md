# Status against the Person 1 guide (1 January 2027)

Tests: 135 passed in the cloud workspace (Linux, simulated camera). Windows laptop, 1 January 2027: 135 passed,
release check passed (`setup_log.txt`, `service_performance.json`).

| Definition-of-done item | State | Evidence or what is missing |
|---|---|---|
| Repository and baseline audited | done | `baseline_audit.md` |
| Dataset sources, licences, class definitions | done; licence choices open | `docs/ai/dataset_selection.md`, `attribution.md`, `annotation_guide.md` |
| Labels and splits audited | done | `reports/v2.5/change_report.md`; test pairs 4 and 14 stay frozen |
| Reproducible training config and records | done | `configs/baseline_training.yaml`, `models/*/experiment.json` |
| Per-class metrics and error analysis | done | `baseline_audit.md`, `docs/ai/model_evaluation.md` |
| Versions and checkpoints preserved | done | release 0.2.0 unchanged; AI Studio registry |
| AI Studio | built, tested in the cloud | `ai_studio/`, `docs/ai/ai_studio_user_guide.md` |
| Inference engine loads once, processes frames | built | `api/`, `camera_service/` |
| Receiver handles the **agreed** stream and failures | partly | MJPEG/still JPEG and reconnect tested; real stream not defined |
| API/WebSocket documented and **agreed** | partly | `docs/ai/inference_service_api.md`; not agreed |
| Frame ids, timestamps, sizes, coordinates | done | receiver-assigned until the camera provides ids |
| Normal and failure path tests | done | `tests/` |
| Performance measured | partly | laptop: 9.6 fps, mean 69 ms, p95 91 ms; simulated, no camera or Wi-Fi |
| Persons 2, 3, 4 have documentation | written, not sent | `docs/ai/integration_notes_2027-01-01.md` |
| No unsupported field or robot claim | done | |

Other guide deliverables: dataset manifest = `data/versions/v2.5_manifest.csv`; model comparison =
`docs/ai/model_evaluation.md`; no new experiments were run, so 0.2.0 is unchanged; no field data collected
(no `field_data_summary.md`). The laptop has no NVIDIA GPU, so the service runs on CPU.

Simulated speed in the cloud (2 CPU cores, not your laptop): 10 fps in and out, no dropped frames,
receive-to-result mean 65 ms, p95 70 ms.
