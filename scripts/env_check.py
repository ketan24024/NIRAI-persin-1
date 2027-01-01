import ctypes, os, platform, shutil, sys
import cv2, torch, ultralytics

print("os", platform.platform())
print("cpu", platform.processor(), "| logical processors", os.cpu_count())
if os.name == "nt":
    class M(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ("total", "avail", "tp", "ap", "tv", "av", "ext")]
    m = M(); m.length = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    print("ram total/free GB", round(m.total / 2**30, 1), round(m.avail / 2**30, 1))
print("disk free GB", round(shutil.disk_usage(".").free / 2**30, 1))
print("python", sys.version.split()[0], "| torch", torch.__version__, "| ultralytics", ultralytics.__version__,
      "| opencv", cv2.__version__)
print("cuda available", torch.cuda.is_available(),
      torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
print("nvidia-smi on PATH", bool(shutil.which("nvidia-smi")))
