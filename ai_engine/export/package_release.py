"""Bundle weights, mobile artifacts, labels, configs and evidence into releases/<version>/.

Usage:  python -m export.package_release --experiment baseline_v1 --version 0.1.0
Refuses to overwrite an existing version.
"""
import argparse
import datetime as dt
import hashlib
import json
import shutil
from pathlib import Path

from training.common import ROOT


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def package(experiment, version, root=ROOT):
    out = root / "releases" / version
    if out.exists():
        raise SystemExit(f"Release {version} already exists; choose a new version.")
    files = {
        "weights/best.pt": root / "models" / experiment / "best.pt",
        "weights/experiment.json": root / "models" / experiment / "experiment.json",
        "labels.txt": root / "export" / "artifacts" / experiment / "labels.txt",
        "config/inference.yaml": root / "configs" / "inference.yaml",
        "config/class_mapping.yaml": root / "configs" / "class_mapping.yaml",
        "evidence/model_evaluation.md": root / "reports" / "model_evaluation.md",
        "evidence/metrics_test.json": root / "reports" / "metrics_test.json",
        "evidence/export_parity_report.md": root / "reports" / "export_parity_report.md",
        "evidence/parity_expected.json": root / "export" / "parity_expected.json",
        "evidence/regression_baseline.json": root / "tests" / "regression" / "baseline.json",
        "MODEL_INTEGRATION_README.md": root / "MODEL_INTEGRATION_README.md",
    }
    for f in sorted((root / "export" / "artifacts" / experiment).glob("nirai.*")):
        files[f"mobile/{f.name}"] = f
    for name in ("inference_guide.md", "integration_guide.md", "model_evaluation.md"):
        if (root.parent / "docs" / "ai" / name).is_file():
            files[f"docs/{name}"] = root.parent / "docs" / "ai" / name
    for name in ("inference.yaml", "class_mapping.yaml"):
        files[f"python/configs/{name}"] = root / "configs" / name
    for pattern in ("inference/*.py", "training/__init__.py", "training/common.py", "requirements.txt",
                    "tests/regression/images/*.jpg", "tests/regression/cases.yaml"):
        for f in sorted(root.glob(pattern)):
            files[f"python/{f.relative_to(root).as_posix()}"] = f
    missing = [str(p) for p in files.values() if not p.is_file()]
    if missing:
        raise SystemExit("Cannot release, missing:\n  " + "\n  ".join(missing))
    manifest = {"version": version, "experiment": experiment, "status": "baseline - not field validated",
                "created": dt.datetime.now().isoformat(timespec="seconds"), "sha256": {}}
    for rel, src in files.items():
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        manifest["sha256"][rel] = sha(dst)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--experiment", required=True)
    ap.add_argument("--version", required=True)
    a = ap.parse_args()
    print(package(a.experiment, a.version))
