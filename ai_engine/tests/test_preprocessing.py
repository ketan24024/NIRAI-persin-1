"""UNIT tests: frame validation, letterbox and box transforms."""
import numpy as np
import pytest

from inference.postprocessing import unletterbox
from inference.preprocessing import InvalidFrameError, letterbox, preprocess, validate_frame


@pytest.mark.parametrize("bad", [None, "img.jpg", np.zeros((100, 100), np.uint8), np.zeros((100, 100, 4), np.uint8),
                                 np.zeros((100, 100, 3), np.float32), np.zeros((10, 100, 3), np.uint8),
                                 np.zeros((0, 0, 3), np.uint8)])
def test_invalid_frames_rejected(bad):
    with pytest.raises(InvalidFrameError):
        validate_frame(bad)


@pytest.mark.parametrize("w,h", [(1280, 720), (720, 1280), (512, 512), (101, 333)])
def test_box_round_trip(w, h):
    _, meta = letterbox(np.zeros((h, w, 3), np.uint8), 416)
    box = np.array([w * .1, h * .2, w * .6, h * .9])
    fwd = box * meta.scale + [meta.pad_x, meta.pad_y, meta.pad_x, meta.pad_y]
    np.testing.assert_allclose(unletterbox(fwd, meta)[0], box, atol=1e-6)


def test_tensor_is_rgb_nchw_unit_range():
    im = np.zeros((200, 400, 3), np.uint8)
    im[:, :, 0] = 255                                   # pure blue in BGR
    x, meta = preprocess(im, 416)
    assert x.shape == (1, 3, 416, 416) and x.dtype == np.float32
    assert (meta.pad_x, meta.pad_y) == (0, 104)
    assert x[0, 2, 208, 208] == 1.0 and x[0, 0, 208, 208] == 0.0
    assert x[0, 0, 0, 0] == pytest.approx(114 / 255)
