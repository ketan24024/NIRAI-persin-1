"""Report the environment and run a real CPU computation.

Usage: .venv\\Scripts\\python.exe scripts\\check_env.py     (exit 0 only if ready and nothing points at C:)
Writes ai_engine/reports/environment_report.json
"""
import json
import os
import platform
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    import cv2
    import numpy
    import psutil
    import torch
    import torchvision
    import ultralytics

    mem = psutil.virtual_memory()
    r = {"python": platform.python_version(), "platform": platform.platform(),
         "torch": torch.__version__, "torchvision": torchvision.__version__,
         "ultralytics": ultralytics.__version__, "opencv": cv2.__version__, "numpy": numpy.__version__,
         "cuda_build": torch.version.cuda, "cpu_logical_cores": os.cpu_count(),
         "torch_threads": torch.get_num_threads(), "ram_total_gb": round(mem.total / 2**30, 1),
         "ram_available_gb": round(mem.available / 2**30, 1), "cpu_compute_ok": False,
         "venv": sys.prefix, "temp": tempfile.gettempdir(),
         "pip_cache": os.environ.get("PIP_CACHE_DIR"), "free_gb": round(shutil.disk_usage(ROOT).free / 1e9, 1)}
    try:
        a = torch.ones((512, 512))
        product_ok = float((a @ a).sum()) == 512.0 ** 3
        keep = torchvision.ops.nms(torch.tensor([[0., 0., 1., 1.]]), torch.tensor([1.]), 0.5)
        r["cpu_compute_ok"] = product_ok and keep.numel() == 1
    except Exception as e:
        r["cpu_error"] = f"{type(e).__name__}: {e}"
    r["paths_on_c"] = [k for k in ("venv", "temp", "pip_cache") if str(r[k] or "").upper().startswith("C:")]
    (ROOT / "ai_engine" / "reports" / "environment_report.json").write_text(json.dumps(r, indent=2))
    print(json.dumps(r, indent=2))
    ok = r["cpu_compute_ok"] and not r["paths_on_c"]
    print("RESULT:", "CPU READY" if ok else "NOT READY")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
