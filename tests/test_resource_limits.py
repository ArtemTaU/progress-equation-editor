"""Regression checks for supervised cleanup and partial static exports."""

import fcntl
import json
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image
import pytest

from progress_equation_editor.charts import static
from progress_equation_editor.validation.files import EditorialError


@pytest.mark.parametrize("fails_early", [False, True])
def test_export_timeout_and_error_cleanup(tmp_path, monkeypatch, fails_early):
    command = subprocess.Popen
    program = """
import os
from pathlib import Path
import subprocess
import sys
import time
with subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"]) as child:
    Path("child.pid").write_text(str(child.pid))
    if sys.argv[1] == "True":
        os._exit(3)
    time.sleep(20)
"""

    def redirect(args, **kwargs):
        return command([sys.executable, "-c", program, str(fails_early)], cwd=tmp_path, **kwargs)

    monkeypatch.setattr(static.subprocess, "Popen", redirect)
    monkeypatch.setattr(static, "RENDER_TIMEOUT", 1)
    failure = static._run_worker(tmp_path, ["png"])
    expected = "exit 3" if fails_early else "exceeded 1 seconds"
    assert expected in failure
    pid = int((tmp_path / "child.pid").read_text())
    status = Path(f"/proc/{pid}/stat")
    for _ in range(20):
        try:
            if status.read_text().split(") ", 1)[1][0] == "Z":
                break
        except FileNotFoundError:
            break
        time.sleep(0.05)
    else:
        pytest.fail("The renderer child survived supervisor cleanup")


def test_partial_checkpoint_reuses_completed_format(tmp_path, monkeypatch):
    attempted = []

    def export(folder, missing):
        attempted.append(missing)
        if "png" in missing:
            Image.new("RGB", (10, 10), "white").save(folder / "ready.png")
            return "Simulated SVG error"
        (folder / "ready.svg").write_text('<svg width="10" height="10"/>')
        return None

    monkeypatch.setattr(static, "_storage", lambda: tmp_path)
    monkeypatch.setattr(static, "_run_worker", export)
    figure = json.dumps({"layout": {"width": 10, "height": 10}})
    with pytest.raises(EditorialError, match="Simulated SVG error"):
        static.export_static(figure, 10, 10)
    outputs = static.export_static(figure, 10, 10)
    assert set(outputs) == {"png", "svg"}
    assert static.export_static(figure, 10, 10) == outputs
    assert attempted == [["png", "svg"], ["svg"]]


def test_second_export_cannot_open_another_browser(tmp_path, monkeypatch):
    monkeypatch.setattr(static, "_storage", lambda: tmp_path)
    with (tmp_path / "browser.lock").open("w+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(EditorialError, match="Another static chart export is running"):
            static.export_static("{}", 10, 10)
