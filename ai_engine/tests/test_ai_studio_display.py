from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from ai_studio import core

APP = str(Path(__file__).resolve().parents[1] / "ai_studio" / "app.py")


def shown(at):
    return " ".join(str(e) for e in at.main)


def test_dashboard_does_not_print_streamlit_internals():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert "DeltaGenerator" not in shown(at)


def test_dataset_check_does_not_print_streamlit_internals():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.sidebar.radio[0].set_value("Dataset Manager").run()
    if not at.selectbox:
        pytest.skip("no dataset on this computer")
    next(b for b in at.button if b.label.startswith("Check")).click().run()
    assert not at.exception and "DeltaGenerator" not in shown(at)


def test_job_log_removes_terminal_codes_and_keeps_the_last_progress_line(tmp_path):
    d = tmp_path / "runs" / "studio_jobs"
    d.mkdir(parents=True)
    (d / "j.log").write_bytes(b"\x1b[K 10%\r\x1b[K 100% done\nSaved to \x1b[1mmodels\x1b[0m\n")
    assert core.job_log("j", tmp_path) == " 100% done\nSaved to models"
