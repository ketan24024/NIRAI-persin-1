"""NIRAI AI Studio: Person 1's local development interface (not the robot app).

  streamlit run ai_studio/app.py --server.address 127.0.0.1      # from ai_engine/
"""
import json
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import streamlit as st  # noqa: E402

from ai_studio import core  # noqa: E402
from inference.predictor import Predictor  # noqa: E402
from training.common import ROOT, list_images  # noqa: E402


@st.cache_resource(show_spinner="Loading model...")
def predictor(path):
    return Predictor(path)


def service(url, path, timeout=2):
    """(status code or None, body bytes, headers)"""
    try:
        with urllib.request.urlopen(url.rstrip("/") + path, timeout=timeout) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, b"", e.headers
    except (OSError, ValueError):
        return None, b"", None


def model_picker(label="Model"):
    models = core.list_models()
    index = next(i for i, m in enumerate(models) if m["approved"])
    names = [m["id"] for m in models]
    chosen = st.selectbox(label, names, index=index)
    return next(m for m in models if m["id"] == chosen)


def dashboard():
    current = next(m for m in core.list_models() if m["approved"])
    a, b, c = st.columns(3)
    a.metric("Approved model", current["id"])
    b.metric("Trained on dataset", current["dataset_version"] or "unknown")
    code, body, _ = service("http://127.0.0.1:8000", "/health", 0.5)
    c.metric("Inference service", json.loads(body)["status"] if code == 200 else "not running")
    metrics = ROOT / "reports" / "ai" / "baseline_metrics.json"
    if metrics.is_file():
        st.subheader("Baseline test metrics (Release 0.2.0)")
        st.table(json.loads(metrics.read_text())["test"]["threshold_free"]["per_class"])
    st.subheader("Recent experiments")
    rows = [{"experiment": e["experiment"], "dataset": e["dataset_version"], "epochs": e["epochs_completed"]}
            for e in core.recent_experiments()]
    if rows:
        st.table(rows)
    else:
        st.info("No experiments yet.")
    st.warning("The model misses about half the weeds at the shipped threshold. Not field validated.")


def dataset_manager():
    with st.expander("Import a dataset"):
        source = st.text_input("Folder with images/ and labels/ (train, val, test)")
        name = st.text_input("New dataset name")
        if st.button("Import", disabled=not (source and name)):
            try:
                st.success(f"Imported to {core.import_dataset(source, name)}")
            except (ValueError, OSError) as e:
                st.error(str(e))
    datasets = core.list_datasets()
    if not datasets:
        st.info("No datasets found in data/processed or data/imported.")
        return
    chosen = st.selectbox("Dataset", datasets, index=len(datasets) - 1,
                          format_func=lambda p: f"{p.parent.name}/{p.name}")
    if st.button("Check dataset and count classes"):
        s = core.dataset_summary(chosen)
        st.write(f"Version: {s['version']}")
        st.table(s["splits"])
        if s["errors"]:
            st.error("\n".join(s["errors"][:20]))
        else:
            st.success("No invalid files or labels.")
        st.write(f"Exact duplicates: {len(s['duplicates'])}")
        st.session_state["manifest"] = (chosen.name, core.export_manifest(chosen))
    if st.session_state.get("manifest", ("",))[0] == chosen.name:
        st.download_button("Download manifest", st.session_state["manifest"][1], f"{chosen.name}_manifest.csv")
    st.subheader("Preview labels")
    split = st.selectbox("Split", core.SPLITS)
    images = list_images(chosen / "images" / split)
    if images:
        i = st.number_input("Image number", 1, len(images), 1)
        st.image(core.preview(chosen, split, images[i - 1].name), channels="BGR", caption=images[i - 1].name)
    st.caption("Edit annotations in CVAT or Roboflow, export in YOLO format, then import as a new dataset.")


def training_centre():
    st.info("Training runs as a separate process. This computer has no NVIDIA GPU, so a full run takes hours. "
            "Do not train while the inference service is in use.")
    datasets = core.list_datasets()
    if datasets:
        dataset = st.selectbox("Dataset", datasets, index=len(datasets) - 1,
                               format_func=lambda p: f"{p.parent.name}/{p.name}")
        start_from = st.selectbox("Start from", ["releases/0.2.0/weights/best.pt", "yolo11n.pt"])
        a, b, c = st.columns(3)
        epochs = a.number_input("Epochs", 1, 300, 30)
        imgsz = b.selectbox("Image size", [320, 416, 512, 640], index=1)
        batch = c.selectbox("Batch", [2, 4, 8, 16], index=2)
        busy = service("http://127.0.0.1:8000", "/health", 0.5)[0] == 200
        if busy:
            st.error("The inference service is running. Stop it before training.")
        if st.button("Start training", disabled=busy):
            try:
                st.success(f"Started {core.start_training(dataset, epochs, imgsz, batch, start_from)}")
            except (RuntimeError, OSError) as e:
                st.error(str(e))
    jobs = core.list_jobs()
    if jobs:
        job = st.selectbox("Job", jobs, index=len(jobs) - 1)
        status = core.job_status(job)
        st.write(f"Status: **{status}**")
        st.code(core.job_log(job) or "(no output yet)")
        a, b = st.columns(2)
        a.button("Refresh")
        if b.button("Cancel job", disabled=status != "running"):
            core.cancel_job(job)
            st.rerun()


def detection_studio():
    model = model_picker()
    upload = st.file_uploader("Image", type=["jpg", "jpeg", "png"])
    if not upload:
        st.info("Upload a JPG or PNG.")
        return
    image = cv2.imdecode(np.frombuffer(upload.getvalue(), np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        st.error("The file could not be decoded as an image.")
        return
    try:
        result = predictor(model["path"]).predict(image, Path(upload.name).stem)
    except Exception as e:
        st.error(f"{type(e).__name__}: {e}")
        return
    from inference.visualizer import draw
    annotated = draw(image, result)
    a, b = st.columns(2)
    a.image(image, channels="BGR", caption="original")
    b.image(annotated, channels="BGR", caption=f"{len(result['detections'])} detections")
    st.json(result)
    st.download_button("Download result JSON", json.dumps(result, indent=2), f"{result['frame_id']}.json")
    st.download_button("Download annotated image", cv2.imencode(".jpg", annotated)[1].tobytes(),
                       f"{result['frame_id']}_annotated.jpg", "image/jpeg")


def video_and_live():
    offline, live = st.tabs(["Video file", "Live (inference service)"])
    with offline:
        model = model_picker()
        upload = st.file_uploader("Video", type=["mp4", "avi"])
        if upload and st.button("Run detection on video"):
            work = Path(tempfile.mkdtemp(prefix="nirai_video_"))
            source = work / f"input{Path(upload.name).suffix}"
            source.write_bytes(upload.getvalue())
            bar = st.progress(0.0)
            try:
                stats = core.detect_video(source, work / "annotated.mp4", model["path"],
                                          predictor(model["path"]), bar.progress)
                st.write(stats)
                st.download_button("Download annotated video", (work / "annotated.mp4").read_bytes(),
                                   "annotated.mp4", "video/mp4")
            except Exception as e:
                st.error(f"{type(e).__name__}: {e}")
    with live:
        st.caption("Start the service first: scripts\\run_service.bat. It connects to the camera.")
        url = st.text_input("Service address", "http://127.0.0.1:8000")
        watch = st.toggle("Watch")
        code, body, _ = service(url, "/health")
        if code != 200:
            st.warning("Disconnected: the service is not reachable.")
            return
        health = json.loads(body)
        stats = health["stats"]
        a, b, c = st.columns(3)
        a.metric("Camera", health["camera_state"])
        b.metric("Receive FPS", stats["receive_fps"] or "-")
        c.metric("Receive to result, p95 ms", stats["receive_to_result_ms"]["p95"] or "-")
        code, image, headers = service(url, "/frame/latest.jpg?annotated=true")
        if code == 200:
            st.image(image, caption=headers.get("X-Frame-Id"))
        else:
            st.info("No detection result yet.")
        st.json(health, expanded=False)
        if watch:
            time.sleep(0.5)
            st.rerun()


def model_registry():
    models = core.list_models()
    st.table([{"model": m["id"], "approved": "yes" if m["approved"] else "", "dataset": m["dataset_version"],
               "epochs": m["epochs"], "file": Path(m["path"]).relative_to(ROOT).as_posix()} for m in models])
    chosen = model_picker("Details for")
    st.json(chosen["config"] or {}, expanded=False)
    note = st.text_input("Why is this model being approved?")
    a, b = st.columns(2)
    if a.button("Approve", disabled=chosen["approved"] or not note):
        core.approve(chosen["id"], note=note)
        st.rerun()
    if b.button("Roll back last approval"):
        try:
            core.rollback()
            st.rerun()
        except ValueError as e:
            st.error(str(e))
    st.caption("Approval takes effect when the inference service is restarted. Thresholds come from "
               "configs/inference.yaml.")


PAGES = {"Dashboard": dashboard, "Dataset Manager": dataset_manager, "Training Centre": training_centre,
         "Detection Studio": detection_studio, "Video / Live Camera": video_and_live,
         "Model Registry": model_registry}

st.set_page_config(page_title="NIRAI AI Studio", layout="wide")
page = st.sidebar.radio("Page", list(PAGES))
st.title(page)
PAGES[page]()
