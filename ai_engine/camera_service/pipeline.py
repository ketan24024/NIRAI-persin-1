"""Receive frames and run the model, always on the newest frame.

States: idle, connecting, running, disconnected, finished (a file source ended), failed, stopped.
A result is only produced by a successful inference. Old results are flagged stale, never refreshed.
"""
import collections
import datetime as dt
import statistics
import threading
import time

from inference.preprocessing import InvalidFrameError

SCHEMA_VERSION = "0.2-draft"


class LatestFrame:
    """One-slot queue: a newer frame replaces an unprocessed one."""

    def __init__(self):
        self._item, self._cond, self.dropped = None, threading.Condition(), 0

    def put(self, item):
        with self._cond:
            self.dropped += self._item is not None
            self._item = item
            self._cond.notify()

    def get(self, timeout):
        with self._cond:
            if self._item is None:
                self._cond.wait(timeout)
            item, self._item = self._item, None
            return item

    def empty(self):
        with self._cond:
            return self._item is None


def _summary(values):
    if not values:
        return {"mean": None, "p95": None}
    v = sorted(values)
    return {"mean": round(statistics.fmean(v), 1), "p95": round(v[min(len(v) - 1, int(0.95 * len(v)))], 1)}


class CameraPipeline:
    def __init__(self, predictor, source_factory, model_version, live=True, stale_after=2.0, reconnect_delay=1.0):
        self.predictor, self.source_factory, self.model_version = predictor, source_factory, model_version
        self.live, self.stale_after, self.reconnect_delay = live, stale_after, reconnect_delay
        self.state, self.last_error, self.model_ok = "idle", None, True
        self.counts = collections.Counter(received=0, processed=0, malformed=0, invalid=0, model_errors=0,
                                          reconnects=0)
        self._slot, self._stop, self._lock = LatestFrame(), threading.Event(), threading.Lock()
        self._latest, self._threads, self._source_done = None, [], threading.Event()
        self._infer_ms, self._total_ms = collections.deque(maxlen=200), collections.deque(maxlen=200)
        self._arrivals = collections.deque(maxlen=60)

    def start(self):
        self._threads = [threading.Thread(target=t, daemon=True) for t in (self._capture, self._infer)]
        for t in self._threads:
            t.start()

    def stop(self):
        self._stop.set()
        for t in self._threads:
            t.join(timeout=3)
        self.state = "stopped"

    def _capture(self):
        n = 0
        while not self._stop.is_set():
            self.state = "connecting"
            try:
                for frame in self.source_factory():
                    if self._stop.is_set():
                        return
                    self.state = "running"
                    if frame is None:
                        self.counts["malformed"] += 1
                        continue
                    n += 1
                    self.counts["received"] += 1
                    self._arrivals.append(time.monotonic())
                    self._slot.put((f"receiver-frame-{n:07d}", time.time(), time.monotonic(), frame))
                if not self.live:
                    break
                raise ConnectionError("source ended")
            except Exception as e:
                self.last_error = f"{type(e).__name__}: {e}"
                if not self.live:
                    self.state = "failed"
                    break
                self.state = "disconnected"
                self.counts["reconnects"] += 1
                self._stop.wait(self.reconnect_delay)
        self._source_done.set()

    def _infer(self):
        while not self._stop.is_set():
            item = self._slot.get(0.05)
            if item is None:
                if self._source_done.is_set() and self._slot.empty():
                    if self.state != "failed":
                        self.state = "finished"
                    return
                continue
            frame_id, wall, mono, frame = item
            start = time.monotonic()
            try:
                result = self.predictor.predict(frame, frame_id, int(wall * 1000))
            except InvalidFrameError as e:
                self.counts["invalid"] += 1
                self.last_error = f"InvalidFrameError: {e}"
                continue
            except Exception as e:
                self.counts["model_errors"] += 1
                self.model_ok = False
                self.last_error = f"{type(e).__name__}: {e}"
                continue
            end = time.monotonic()
            self.model_ok = True
            self.counts["processed"] += 1
            self._infer_ms.append((end - start) * 1000)
            self._total_ms.append((end - mono) * 1000)
            received = dt.datetime.fromtimestamp(wall, dt.timezone.utc).isoformat(timespec="milliseconds")
            result = {**result, "schema_version": SCHEMA_VERSION, "model_version": self.model_version,
                      "received_at": received.replace("+00:00", "Z")}
            with self._lock:
                self._latest = (result, frame, mono)

    def latest_with_frame(self):
        """(result, frame) of the last successful inference, or (None, None)."""
        with self._lock:
            if self._latest is None:
                return None, None
            result, frame, mono = self._latest
        age = time.monotonic() - mono
        return {**result, "age_ms": int(age * 1000), "stale": age > self.stale_after}, frame

    def latest(self):
        return self.latest_with_frame()[0]

    def stats(self):
        a = list(self._arrivals)
        fps = round((len(a) - 1) / (a[-1] - a[0]), 1) if len(a) > 1 and a[-1] > a[0] else None
        return {**self.counts, "dropped": self._slot.dropped, "receive_fps": fps,
                "inference_ms": _summary(self._infer_ms), "receive_to_result_ms": _summary(self._total_ms)}
