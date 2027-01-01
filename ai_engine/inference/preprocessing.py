"""Frame validation and letterbox preprocessing.

Input : OpenCV-style uint8 image, H x W x 3, BGR channel order.
Output: float32 tensor 1 x 3 x S x S, RGB, scaled to 0..1, plus the LetterboxMeta needed to map boxes back.
"""
from dataclasses import dataclass

import cv2
import numpy as np

PAD_VALUE = 114


class InvalidFrameError(ValueError):
    """The frame cannot be processed. Treat the result as UNKNOWN, never as 'no weeds'."""


@dataclass(frozen=True)
class LetterboxMeta:
    scale: float
    pad_x: int
    pad_y: int
    width: int      # original frame
    height: int


def validate_frame(image, min_side=64, max_side=8192):
    if not isinstance(image, np.ndarray):
        raise InvalidFrameError(f"expected numpy array, got {type(image).__name__}")
    if image.dtype != np.uint8:
        raise InvalidFrameError(f"expected uint8, got {image.dtype}")
    if image.ndim != 3 or image.shape[2] != 3:
        raise InvalidFrameError(f"expected H x W x 3, got shape {image.shape}")
    h, w = image.shape[:2]
    if min(h, w) < min_side or max(h, w) > max_side:
        raise InvalidFrameError(f"unsupported size {w}x{h}")


def letterbox(image, size):
    """Resize keeping aspect ratio, then pad with grey to size x size."""
    h, w = image.shape[:2]
    scale = min(size / w, size / h)
    nw, nh = round(w * scale), round(h * scale)
    if (nw, nh) != (w, h):
        image = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_LINEAR)
    left, top = (size - nw) // 2, (size - nh) // 2
    canvas = np.full((size, size, 3), PAD_VALUE, np.uint8)
    canvas[top:top + nh, left:left + nw] = image
    return canvas, LetterboxMeta(scale, left, top, w, h)


def preprocess(image, size):
    canvas, meta = letterbox(image, size)
    tensor = canvas[:, :, ::-1].transpose(2, 0, 1)[None]
    return np.ascontiguousarray(tensor, np.float32) / 255.0, meta
