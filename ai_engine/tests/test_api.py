import time

import numpy as np
from fastapi.testclient import TestClient

from api.app import create_app
from camera_service.pipeline import CameraPipeline
from tests.test_camera_service import Model, frame, wait

INFO = {"model_version": "m-1", "classes": ["crop", "weed"]}


def client(frames, **kw):
    p = CameraPipeline(kw.pop("model", Model()), lambda: iter(frames), "m-1", live=False, **kw)
    return p, TestClient(create_app(p, INFO))


def test_health_model_info_and_latest_detections():
    p, c = client([frame()])
    with c:
        assert wait(lambda: p.state == "finished")
        assert c.get("/health").json()["camera_state"] == "finished"
        assert c.get("/model/info").json() == INFO
        r = c.get("/detections/latest").json()
        assert r["model_version"] == "m-1" and r["detections"] == []


def test_no_result_yet_is_503_not_an_empty_detection_list():
    _, c = client([])
    with c:
        assert c.get("/detections/latest").status_code == 503
        assert c.get("/frame/latest.jpg").status_code == 503


def test_health_is_degraded_on_model_error():
    p, c = client([frame()], model=Model(fail=True))
    with c:
        assert wait(lambda: p.stats()["model_errors"] == 1)
        assert c.get("/health").json()["status"] == "degraded"


def test_latest_frame_matches_the_result_frame_id():
    p, c = client([frame()])
    with c:
        assert wait(lambda: p.latest())
        r = c.get("/frame/latest.jpg")
        assert r.headers["content-type"] == "image/jpeg"
        assert r.headers["x-frame-id"] == p.latest()["frame_id"]


def test_websocket_sends_detections_then_status():
    p, c = client([frame()])
    with c:
        assert wait(lambda: p.latest())
        with c.websocket_connect("/ws/detections") as ws:
            first = ws.receive_json()
            second = ws.receive_json()
        assert first["type"] == "detections" and first["frame_id"] == "receiver-frame-0000001"
        assert second["type"] == "status" and "camera_state" in second
