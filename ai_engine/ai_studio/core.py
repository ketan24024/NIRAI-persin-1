"""Logic behind AI Studio. No user-interface code here.

Rules: nothing is overwritten; releases are read-only; training runs in a separate process.
"""
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import cv2
import yaml

from inference.visualizer import draw
from training.common import ROOT, class_names, list_images, load_yaml, parse_label
from training.validate_dataset import label_path, validate

SPLITS = ("train", "val", "test")
RELEASE = "release-0.2.0"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


# ---------------------------------------------------------------- datasets
def list_datasets(root=ROOT):
    found = [p for base in ("processed", "imported") if (root / "data" / base).is_dir()
             for p in (root / "data" / base).iterdir() if (p / "images" / "train").is_dir()]
    return sorted(found)


def _version(folder):
    h = sorted(hashlib.sha256(p.read_bytes()).hexdigest() + p.parent.name
               for p in list_images(folder / "images"))
    return hashlib.sha256("".join(h).encode()).hexdigest()[:12]


def dataset_summary(folder):
    folder = Path(folder)
    info = folder / "dataset_info.json"
    splits, errors = {}, []
    for s in SPLITS:
        images = list_images(folder / "images" / s)
        counts = [0] * len(class_names())
        for p in images:
            lab = label_path(p)
            if not lab.exists():
                errors.append(f"{s}/{p.name}: no label file")
                continue
            rows, errs = parse_label(lab, len(counts))
            errors += [f"{s}/{lab.name}: {e}" for e in errs]
            for r in rows:
                counts[r[0]] += 1
        splits[s] = {"images": len(images), **{f"{n}_boxes": c for n, c in zip(class_names(), counts)}}
    report = validate(folder / "images")
    errors += [e for e in report["errors"] if e not in errors]
    version = json.loads(info.read_text())["dataset_version"] if info.is_file() else None
    return {"name": folder.name, "version": version, "splits": splits, "errors": errors,
            "duplicates": report["exact_duplicates"]}


def preview(folder, split, name):
    p = Path(folder) / "images" / split / name
    image = cv2.imread(str(p))
    h, w = image.shape[:2]
    rows, _ = parse_label(label_path(p), len(class_names())) if label_path(p).exists() else ([], [])
    dets = [{"class_id": c, "class_name": class_names()[c], "confidence": 1.0,
             "bbox_xyxy": [(x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h]}
            for c, x, y, bw, bh in rows]
    return draw(image, {"detections": dets})


def import_dataset(source, name, root=ROOT):
    """Copy a YOLO-layout folder (images|labels/{train,val,test}) into data/imported/<name>."""
    source = Path(source)
    if not NAME.fullmatch(name):
        raise ValueError("name may use letters, digits, . _ - only")
    out = root / "data" / "imported" / name
    if out.exists():
        raise FileExistsError(f"dataset '{name}' already exists")
    if not all((source / "images" / s).is_dir() and (source / "labels" / s).is_dir() for s in SPLITS):
        raise ValueError("expected images/ and labels/ folders, each with train, val and test")
    s = dataset_summary(source)
    if s["errors"] or s["duplicates"] or not all(v["images"] for v in s["splits"].values()):
        raise ValueError(f"dataset not imported: errors {s['errors'][:5]}, duplicates {s['duplicates'][:5]}")
    for kind in ("images", "labels"):
        shutil.copytree(source / kind, out / kind)
    (out / "data.yaml").write_text(
        f"path: data/imported/{name}\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n"
        + "".join(f"  {i}: {n}\n" for i, n in enumerate(class_names())), encoding="utf-8")
    (out / "dataset_info.json").write_text(json.dumps(
        {"dataset_version": _version(out), "name": name, "imported": dt.datetime.now().isoformat("T", "seconds")},
        indent=2), encoding="utf-8")
    return out


def export_manifest(folder):
    folder = Path(folder)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["split", "image", "sha256", "boxes"])
    for s in SPLITS:
        for p in list_images(folder / "images" / s):
            lab = label_path(p)
            n = len(parse_label(lab, len(class_names()))[0]) if lab.exists() else 0
            w.writerow([s, p.name, hashlib.sha256(p.read_bytes()).hexdigest(), n])
    return buf.getvalue()


# ---------------------------------------------------------------- model registry
def _registry(root):
    p = root / "models" / "registry.json"
    return json.loads(p.read_text()) if p.is_file() else {"history": []}


def _save_registry(root, data):
    (root / "models").mkdir(parents=True, exist_ok=True)
    (root / "models" / "registry.json").write_text(json.dumps(data, indent=2), encoding="utf-8")


def list_models(root=ROOT):
    history = _registry(root)["history"]
    current = history[-1]["id"] if history else RELEASE
    entries = [(RELEASE, root / "releases" / "0.2.0" / "weights")]
    entries += [(p.name, p) for p in sorted((root / "models").glob("*"))
                if not p.name.startswith("_") and (p / "best.pt").is_file()]
    out = []
    for name, folder in entries:
        if not (folder / "best.pt").is_file():
            continue
        exp = folder / "experiment.json"
        e = json.loads(exp.read_text()) if exp.is_file() else {}
        out.append({"id": name, "path": str(folder / "best.pt"), "approved": name == current,
                    "dataset_version": e.get("dataset_version"), "epochs": e.get("epochs_completed"),
                    "config": e.get("config")})
    return out


def approve(model_id, root=ROOT, note=""):
    if model_id not in {m["id"] for m in list_models(root)}:
        raise ValueError(f"unknown model: {model_id}")
    data = _registry(root)
    data["history"].append({"id": model_id, "time": dt.datetime.now().isoformat("T", "seconds"), "note": note})
    _save_registry(root, data)


def rollback(root=ROOT):
    data = _registry(root)
    if not data["history"]:
        raise ValueError("nothing to roll back")
    data["history"].pop()
    _save_registry(root, data)


def approved_model(root=ROOT):
    return Path(next(m["path"] for m in list_models(root) if m["approved"]))


def model_version(path):
    path = Path(path).resolve()
    parts = path.parts
    if "releases" in parts:
        return f"nirai-yolo11n-{parts[parts.index('releases') + 1]}"
    return path.parent.name


# ---------------------------------------------------------------- background jobs (training)
def _jobs(root):
    d = root / "runs" / "studio_jobs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def job_status(name, root=ROOT):
    d = _jobs(root)
    if (d / f"{name}.cancelled").exists():
        return "cancelled"
    done = d / f"{name}.exit"
    if done.exists() and done.read_text().strip():
        return "completed" if done.read_text().strip() == "0" else "failed"
    info = d / f"{name}.json"
    if not info.exists():
        return "idle"
    pid = json.loads(info.read_text())["pid"]
    import psutil
    if psutil.pid_exists(pid) and psutil.Process(pid).status() != psutil.STATUS_ZOMBIE:
        return "running"
    time.sleep(0.2)
    return job_status(name, root) if done.exists() and done.read_text().strip() else "failed"


def list_jobs(root=ROOT):
    return sorted(p.stem for p in _jobs(root).glob("*.json"))


def start_job(name, command, root=ROOT):
    if not NAME.fullmatch(name):
        raise ValueError("invalid job name")
    running = [j for j in list_jobs(root) if job_status(j, root) == "running"]
    if running:
        raise RuntimeError(f"job '{running[0]}' is still running")
    d = _jobs(root)
    if (d / f"{name}.json").exists():
        raise FileExistsError(f"job '{name}' already exists")
    runner = [sys.executable, str(Path(__file__).with_name("run_job.py")), str(d / f"{name}.exit"), *command]
    flags = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}  # progress bars crash a redirected Windows console
    with open(d / f"{name}.log", "wb") as log:
        proc = subprocess.Popen(runner, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, **flags)
    (d / f"{name}.json").write_text(json.dumps(
        {"pid": proc.pid, "command": command, "started": dt.datetime.now().isoformat("T", "seconds")}))
    return name


def wait_job(name, root=ROOT, timeout=60):
    end = time.time() + timeout
    while job_status(name, root) == "running" and time.time() < end:
        time.sleep(0.1)
    return job_status(name, root)


def cancel_job(name, root=ROOT):
    if job_status(name, root) != "running":
        return
    (_jobs(root) / f"{name}.cancelled").write_text("")
    pid = json.loads((_jobs(root) / f"{name}.json").read_text())["pid"]
    import psutil
    parent = psutil.Process(pid)
    for p in parent.children(recursive=True) + [parent]:
        try:
            p.send_signal(signal.SIGTERM)
        except psutil.NoSuchProcess:
            pass


def job_log(name, root=ROOT, lines=40):
    p = _jobs(root) / f"{name}.log"
    if not p.exists():
        return ""
    text = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", p.read_bytes().decode("utf-8", "replace"))
    kept = [line.rstrip("\r").split("\r")[-1] for line in text.split("\n")]
    return "\n".join([line for line in kept if line][-lines:])


def training_config(name, dataset, epochs, imgsz, batch, model, root=ROOT):
    path = root / "configs" / "experiments" / f"{name}.yaml"
    if path.exists():
        raise FileExistsError(f"{path.name} already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    base = {"experiment": name, "model": model,
            "data": (Path(dataset) / "data.yaml").relative_to(root).as_posix(), "imgsz": imgsz,
            "epochs": epochs, "batch": batch, "seed": 42, "device": "auto", "workers": 0, "cache": False,
            "patience": 25, "close_mosaic": min(10, epochs)}
    path.write_text(yaml.safe_dump(base, sort_keys=False), encoding="utf-8")
    return path


def start_training(dataset, epochs, imgsz, batch, model, root=ROOT):
    name = f"studio_{dt.datetime.now():%Y%m%d-%H%M%S}"
    cfg = training_config(name, dataset, epochs, imgsz, batch, model, root)
    return start_job(name, [sys.executable, "-u", "-m", "training.train", "--config", str(cfg), "--name", name], root)


def recent_experiments(root=ROOT, n=5):
    files = sorted((root / "models").glob("*/experiment.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [json.loads(p.read_text()) for p in files[:n]]


# ---------------------------------------------------------------- detection on video files
def detect_video(source, out, model_path, predictor=None, progress=None):
    from inference.predictor import Predictor
    predictor = predictor or Predictor(model_path)
    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise ValueError(f"cannot read video: {source}")
    out = Path(out)
    if out.exists():
        raise FileExistsError(f"{out} already exists")
    fps = cap.get(cv2.CAP_PROP_FPS) or 10
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    writer, n, boxes, times = None, 0, 0, []
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            start = time.perf_counter()
            result = predictor.predict(frame, f"frame-{n:06d}")
            times.append((time.perf_counter() - start) * 1000)
            boxes += len(result["detections"])
            if writer is None:
                writer = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps,
                                         (frame.shape[1], frame.shape[0]))
            writer.write(draw(frame, result))
            n += 1
            if progress and total:
                progress(min(1.0, n / total))
    finally:
        cap.release()
        if writer:
            writer.release()
    if not n:
        raise ValueError("no frames in video")
    return {"frames": n, "detections": boxes, "mean_ms": round(sum(times) / n, 1)}
