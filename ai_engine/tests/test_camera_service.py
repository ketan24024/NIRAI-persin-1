import io
import threading
import time

import cv2
import numpy as np
import pytest

from camera_service.pipeline import CameraPipeline, LatestFrame
from camera_service.sources import iter_jpegs, open_source


def jpeg(value=100, size=128):
    return cv2.imencode(".jpg", np.full((size, size, 3), value, np.uint8))[1].tobytes()


def frame(size=128):
    return np.full((size, size, 3), 90, np.uint8)


class Model:
    def __init__(self, fail=False):
        self.fail = fail

    def predict(self, image, frame_id, timestamp_ms=None):
        if self.fail:
            raise RuntimeError("boom")
        if image.shape[0] < 64:
            from inference.preprocessing import InvalidFrameError
            raise InvalidFrameError("too small")
        h, w = image.shape[:2]
        return {"frame_id": frame_id, "timestamp_ms": timestamp_ms, "image_width": w, "image_height": h,
                "coordinate_space": "original_image_pixels", "detections": []}


def wait(cond, seconds=5):
    end = time.time() + seconds
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.01)
    return False


def pipeline(frames, **kw):
    kw.setdefault("live", False)
    return CameraPipeline(kw.pop("model", Model()), lambda: iter(frames), "m-1", **kw)


def test_mjpeg_stream_is_split_into_jpegs_across_chunk_boundaries():
    a, b = jpeg(10), jpeg(200)
    data = b"--x\r\nContent-Type: image/jpeg\r\n\r\n" + a + b"\r\n--x\r\n\r\n" + b + b"\r\n"
    assert list(iter_jpegs(io.BytesIO(data), chunk=7)) == [a, b]


def test_latest_frame_keeps_only_the_newest_and_counts_drops():
    slot = LatestFrame()
    for i in range(3):
        slot.put(i)
    assert slot.get(0.1) == 2 and slot.dropped == 2 and slot.get(0.01) is None


def test_result_carries_receiver_frame_id_and_model_version():
    p = pipeline([frame()])
    p.start()
    assert wait(lambda: p.state == "finished")
    r = p.latest()
    p.stop()
    assert r["frame_id"] == "receiver-frame-0000001" and r["model_version"] == "m-1"
    assert r["schema_version"] == "0.2-draft" and r["received_at"].endswith("Z") and r["stale"] is False


def test_old_result_is_marked_stale():
    p = pipeline([frame()], stale_after=0.05)
    p.start()
    assert wait(lambda: p.latest())
    time.sleep(0.1)
    assert p.latest()["stale"] is True
    p.stop()


def test_malformed_and_invalid_frames_are_counted_not_reported():
    p = pipeline([None, frame(16)])
    p.start()
    assert wait(lambda: p.state == "finished")
    s = p.stats()
    p.stop()
    assert s["malformed"] == 1 and s["invalid"] == 1 and p.latest() is None


def test_model_error_gives_no_result_and_is_reported():
    p = pipeline([frame()], model=Model(fail=True))
    p.start()
    assert wait(lambda: p.stats()["model_errors"] == 1)
    p.stop()
    assert p.latest() is None and "boom" in p.last_error


def test_live_source_reconnects_after_disconnect():
    calls = []

    def source():
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError("camera gone")
        yield frame()
        time.sleep(0.5)

    p = CameraPipeline(Model(), source, "m-1", live=True, reconnect_delay=0.05)
    p.start()
    assert wait(lambda: p.latest())
    p.stop()
    assert len(calls) >= 2 and p.stats()["reconnects"] >= 1


def test_folder_and_video_sources_yield_frames(tmp_path):
    (tmp_path / "a.jpg").write_bytes(jpeg())
    (tmp_path / "b.jpg").write_bytes(b"not a jpeg")
    got = list(open_source(str(tmp_path), fps=0))
    assert got[0].shape == (128, 128, 3) and got[1] is None
    video = tmp_path / "v.avi"
    w = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 5, (128, 128))
    for _ in range(3):
        w.write(frame())
    w.release()
    assert len(list(open_source(str(video), fps=0))) == 3


def test_missing_source_is_an_error():
    with pytest.raises(ValueError):
        list(open_source("no/such/thing", fps=0))
