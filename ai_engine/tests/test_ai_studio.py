import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

from ai_studio import core
from training.common import ROOT


def dataset(root, bad=False):
    for s in ("train", "val", "test"):
        (root / "images" / s).mkdir(parents=True)
        (root / "labels" / s).mkdir(parents=True)
        value = {"train": 10, "val": 100, "test": 200}[s]
        cv2.imwrite(str(root / "images" / s / f"{s}.png"), np.full((128, 128, 3), value, np.uint8))
        (root / "labels" / s / f"{s}.txt").write_text("7 0.5 0.5 0.2 0.2\n" if bad else "1 0.5 0.5 0.2 0.2\n")
    return root


def test_import_dataset_copies_versions_and_summarises(tmp_path):
    out = core.import_dataset(dataset(tmp_path / "src"), "demo", root=tmp_path / "ai")
    s = core.dataset_summary(out)
    assert s["splits"]["train"] == {"images": 1, "crop_boxes": 0, "weed_boxes": 1}
    assert s["errors"] == [] and len(s["version"]) == 12
    assert "split,image,sha256" in core.export_manifest(out).splitlines()[0]
    assert core.list_datasets(tmp_path / "ai") == [out]


def test_import_refuses_invalid_labels_and_existing_names(tmp_path):
    with pytest.raises(ValueError):
        core.import_dataset(dataset(tmp_path / "bad", bad=True), "x", root=tmp_path / "ai")
    assert not (tmp_path / "ai" / "data" / "imported" / "x").exists()
    src = dataset(tmp_path / "ok")
    core.import_dataset(src, "x", root=tmp_path / "ai")
    with pytest.raises(FileExistsError):
        core.import_dataset(src, "x", root=tmp_path / "ai")
    with pytest.raises(ValueError):
        core.import_dataset(src, "../escape", root=tmp_path / "ai")


def test_registry_approve_and_rollback(tmp_path):
    for name in ("a", "b"):
        (tmp_path / "models" / name).mkdir(parents=True)
        (tmp_path / "models" / name / "best.pt").write_bytes(b"x")
    rel = tmp_path / "releases" / "0.2.0" / "weights"
    rel.mkdir(parents=True)
    (rel / "best.pt").write_bytes(b"x")
    assert core.approved_model(tmp_path) == rel / "best.pt"
    assert [m["id"] for m in core.list_models(tmp_path)] == ["release-0.2.0", "a", "b"]
    core.approve("b", tmp_path)
    assert core.approved_model(tmp_path) == tmp_path / "models" / "b" / "best.pt"
    core.rollback(tmp_path)
    assert core.approved_model(tmp_path) == rel / "best.pt"
    with pytest.raises(ValueError):
        core.approve("nope", tmp_path)


def test_training_job_runs_in_background_and_reports_result(tmp_path):
    ok = core.start_job("ok", [sys.executable, "-c", "print('hi')"], tmp_path)
    assert core.wait_job(ok, tmp_path, 10) == "completed"
    assert "hi" in core.job_log("ok", tmp_path)
    core.start_job("bad", [sys.executable, "-c", "raise SystemExit(3)"], tmp_path)
    assert core.wait_job("bad", tmp_path, 10) == "failed"


def test_one_job_at_a_time_and_cancel(tmp_path):
    core.start_job("long", [sys.executable, "-c", "import time; time.sleep(30)"], tmp_path)
    with pytest.raises(RuntimeError):
        core.start_job("second", [sys.executable, "-c", "pass"], tmp_path)
    core.cancel_job("long", tmp_path)
    assert core.wait_job("long", tmp_path, 10) == "cancelled"


def test_training_config_is_new_and_baseline_untouched(tmp_path):
    (tmp_path / "configs").mkdir()
    ds = core.import_dataset(dataset(tmp_path / "src"), "demo", root=tmp_path)
    cfg = core.training_config("studio_x", ds, epochs=2, imgsz=416, batch=4, model="yolo11n.pt", root=tmp_path)
    assert cfg.name == "studio_x.yaml" and "data/imported/demo/data.yaml" in cfg.read_text()
    with pytest.raises(FileExistsError):
        core.training_config("studio_x", ds, epochs=2, imgsz=416, batch=4, model="yolo11n.pt", root=tmp_path)


def test_video_detection_writes_annotated_video(tmp_path):
    src = tmp_path / "in.avi"
    w = cv2.VideoWriter(str(src), cv2.VideoWriter_fourcc(*"MJPG"), 5, (128, 128))
    for _ in range(3):
        w.write(np.full((128, 128, 3), 90, np.uint8))
    w.release()
    stats = core.detect_video(src, tmp_path / "out.mp4", ROOT / "releases" / "0.2.0" / "weights" / "best.pt")
    assert stats["frames"] == 3 and (tmp_path / "out.mp4").stat().st_size > 0


@pytest.mark.parametrize("page", ["Dashboard", "Dataset Manager", "Training Centre", "Detection Studio",
                                  "Video / Live Camera", "Model Registry"])
def test_every_page_renders_without_error(page):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "ai_studio" / "app.py"), default_timeout=60).run()
    at.sidebar.radio[0].set_value(page).run()
    assert not at.exception and at.title[0].value == page
