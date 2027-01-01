"""Frame sources: MJPEG stream, repeated still JPEG, video file or image folder.

The ESP32-CAM endpoint is NOT yet confirmed by Person 3; the address is always given by the caller.
Each source yields a BGR frame, or None for a frame that arrived but could not be decoded.
MJPEG is split on the JPEG start/end markers, so frames with embedded thumbnails are not supported.
"""
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np

from training.common import list_images

SOI, EOI = b"\xff\xd8", b"\xff\xd9"


def iter_jpegs(stream, chunk=65536, max_bytes=8_000_000):
    buf = b""
    read = getattr(stream, "read1", stream.read)
    while True:
        data = read(chunk)
        if not data:
            return
        buf += data
        while True:
            start = buf.find(SOI)
            if start < 0:
                buf = buf[-1:]
                break
            end = buf.find(EOI, start + 2)
            if end < 0:
                buf = buf[start:]
                break
            yield buf[start:end + 2]
            buf = buf[end + 2:]
        if len(buf) > max_bytes:
            buf = b""


def decode(data):
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None


def open_source(spec, mode="mjpeg", fps=10, timeout=5):
    """Yield frames from spec. fps paces files and snapshot polling (0 = as fast as possible)."""
    pause = 1 / fps if fps else 0
    if spec.startswith(("http://", "https://")):
        if mode == "snapshot":
            while True:
                with urllib.request.urlopen(spec, timeout=timeout) as r:
                    yield decode(r.read(8_000_000))
                time.sleep(pause)
        with urllib.request.urlopen(spec, timeout=timeout) as r:
            for data in iter_jpegs(r):
                yield decode(data)
        raise ConnectionError("stream ended")
    path = Path(spec)
    if path.is_dir():
        for p in list_images(path):
            yield decode(p.read_bytes())
            time.sleep(pause)
        return
    cap = cv2.VideoCapture(str(path)) if path.is_file() else None
    if cap is None or not cap.isOpened():
        raise ValueError(f"source not found or unreadable: {spec}")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                return
            yield frame
            time.sleep(pause)
    finally:
        cap.release()
