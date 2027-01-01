"""SIMULATED camera for testing: serves the images of a folder as an MJPEG stream on 127.0.0.1.

  python -m tools.fake_camera data/processed/v2.4/images/test --fps 10      # then use http://127.0.0.1:8081/stream
This is not the ESP32-CAM and says nothing about its real behaviour.
"""
import argparse
import itertools
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from training.common import list_images


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--fps", type=float, default=10)
    ap.add_argument("--port", type=int, default=8081)
    a = ap.parse_args()
    frames = [p.read_bytes() for p in list_images(a.folder) if p.suffix.lower() in (".jpg", ".jpeg")]
    if not frames:
        raise SystemExit("no JPEG images in folder")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            try:
                for data in itertools.cycle(frames):
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(data)
                                     + data + b"\r\n")
                    time.sleep(1 / a.fps)
            except (ConnectionError, BrokenPipeError):
                pass

        def log_message(self, *args):
            pass

    print(f"SIMULATED camera: http://127.0.0.1:{a.port}/stream ({len(frames)} images at {a.fps} fps)")
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
