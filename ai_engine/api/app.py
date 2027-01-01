"""HTTP and WebSocket interface to a CameraPipeline. PROPOSED contract, not yet agreed with Persons 2 and 4.

  GET /health               service and camera state, counters, timings
  GET /model/info           model version, classes, thresholds
  GET /detections/latest    last result; 503 if the model has not produced one
  GET /frame/latest.jpg     the frame that result came from (header X-Frame-Id); ?annotated=true draws boxes
  WS  /ws/detections        {"type": "detections", ...} per new result, {"type": "status", ...} when idle
"""
import asyncio
from contextlib import asynccontextmanager

import cv2
from fastapi import FastAPI, HTTPException, Response, WebSocket, WebSocketDisconnect

from inference.visualizer import draw

NO_RESULT = "no detection result yet; this does not mean there are no plants"


def create_app(pipeline, model_info, status_every=1.0):
    @asynccontextmanager
    async def lifespan(app):
        pipeline.start()
        yield
        pipeline.stop()

    app = FastAPI(title="NIRAI inference service", version="0.2-draft", lifespan=lifespan)

    def health_body():
        latest = pipeline.latest()
        bad = (not pipeline.model_ok or pipeline.state in ("disconnected", "failed", "stopped")
               or (pipeline.live and bool(latest) and latest["stale"]))
        return {"status": "degraded" if bad else "ok", "camera_state": pipeline.state,
                "last_error": pipeline.last_error, "stats": pipeline.stats()}

    @app.get("/health")
    def health():
        return health_body()

    @app.get("/model/info")
    def info():
        return model_info

    @app.get("/detections/latest")
    def latest():
        result = pipeline.latest()
        if result is None:
            raise HTTPException(503, NO_RESULT)
        return result

    @app.get("/frame/latest.jpg")
    def frame(annotated: bool = False):
        result, image = pipeline.latest_with_frame()
        if result is None:
            raise HTTPException(503, NO_RESULT)
        if annotated:
            image = draw(image, result)
        data = cv2.imencode(".jpg", image)[1].tobytes()
        return Response(data, media_type="image/jpeg",
                        headers={"X-Frame-Id": result["frame_id"], "Cache-Control": "no-store"})

    @app.websocket("/ws/detections")
    async def stream(ws: WebSocket):
        await ws.accept()
        sent, quiet = None, 0.0
        try:
            while True:
                result = pipeline.latest()
                if result and result["frame_id"] != sent:
                    sent, quiet = result["frame_id"], 0.0
                    await ws.send_json({"type": "detections", **result})
                elif quiet >= status_every:
                    quiet = 0.0
                    await ws.send_json({"type": "status", "stale": bool(result and result["stale"]),
                                        **health_body()})
                await asyncio.sleep(0.02)
                quiet += 0.02
        except (WebSocketDisconnect, RuntimeError):
            return

    return app
