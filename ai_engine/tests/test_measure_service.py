import json

from test_camera_service import Model, frame

from tools.measure_service import measure


def test_measurement_reports_rates_and_labels_the_source_as_simulated(tmp_path):
    out = measure(Model(), lambda: iter([frame() for _ in range(5)]), tmp_path / "m.json", live=False)
    saved = json.loads((tmp_path / "m.json").read_text())
    assert saved == out
    assert saved["source"] == "SIMULATED (saved images), not a camera"
    assert saved["processed"] >= 1 and saved["received"] == 5
    assert saved["inference_ms"]["mean"] is not None and saved["system"]["cpu_count"] > 0
