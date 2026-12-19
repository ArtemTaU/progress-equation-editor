"""Supervised single-browser export and validated static-render checkpoints."""

from __future__ import annotations

import fcntl
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading

from ..validation.files import EditorialError, write_bytes
from ..validation.images import MAX_IMAGE_BYTES, inspect_bytes

RENDER_TIMEOUT = 45
FORMATS = ("png", "svg")
MAX_CHECKPOINT_FILES = 32


def _storage() -> Path:
    path = Path("/tmp") / f"progress-editor-charts-{os.getuid()}"
    path.mkdir(mode=0o700, exist_ok=True)
    metadata = path.lstat()
    if not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid() or metadata.st_mode & 0o077:
        raise EditorialError("Chart workspace must be a private directory owned by the operator")
    return path


def _fingerprint(figure_json: str) -> str:
    browser = os.environ.get("BROWSER_PATH") or shutil.which("google-chrome") or shutil.which("chromium")
    runtime = [version(name) for name in ("plotly", "kaleido", "choreographer", "pillow")]
    for item in (browser, os.environ.get("FONTCONFIG_FILE")):
        path = Path(item) if item else None
        if path and path.is_file():
            metadata = path.stat()
            runtime.extend((str(path.resolve()), metadata.st_size, metadata.st_mtime_ns))
    with Path(__file__).open("rb") as source:
        runtime.append(hashlib.file_digest(source, "sha256").hexdigest())
    return hashlib.sha256((json.dumps(runtime) + "\n" + figure_json).encode()).hexdigest()


def _group_signal(pid: int, signum: int) -> None:
    try:
        os.killpg(pid, signum)
    except ProcessLookupError:
        pass


def _terminate_requested(signum, frame):
    raise EditorialError("Static chart export was interrupted")


def _run_worker(folder: Path, missing: list[str]) -> str | None:
    env = os.environ.copy()
    for variable in (
        "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
        "BLIS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS",
    ):
        env[variable] = "2"
    worker = subprocess.Popen(
        [sys.executable, "-m", __name__, str(folder), *missing],
        env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, start_new_session=True,
    )
    old_handler = None
    if threading.current_thread() is threading.main_thread():
        old_handler = signal.signal(signal.SIGTERM, _terminate_requested)
    try:
        status = worker.wait(timeout=RENDER_TIMEOUT)
        if status != 0:
            failure = folder / "error"
            cause = failure.read_text() if failure.is_file() else f"exit {status}"
            return f"Kaleido static export failed ({cause}). Check available RAM and local Chromium"
        return None
    except subprocess.TimeoutExpired:
        return f"Kaleido static export exceeded {RENDER_TIMEOUT} seconds"
    except EditorialError as exc:
        return str(exc)
    finally:
        if old_handler is not None:
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
        try:
            _group_signal(worker.pid, signal.SIGTERM)
            try:
                worker.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
            finally:
                # The worker may already be gone while a renderer is still alive.
                _group_signal(worker.pid, signal.SIGKILL)
                worker.wait()
        finally:
            if old_handler is not None:
                signal.signal(signal.SIGTERM, old_handler)


def _checked(payload: bytes, suffix: str, width: int, height: int, png_scale: float = 1) -> bytes:
    info = inspect_bytes(payload, f"chart.{suffix}")
    sizes = {(width, height)}
    if suffix == "png":
        sizes.add((round(width * png_scale), round(height * png_scale)))
    if info is None or (info.width, info.height) not in sizes:
        raise EditorialError("Static chart has incorrect canvas dimensions")
    return payload


def export_static(figure_json: str, width: int, height: int, *, png_scale: float = 1) -> dict[str, bytes]:
    """Reuse complete local checkpoints and serialize access to Chromium."""
    private = _storage()
    key = _fingerprint(f"{png_scale}\n{figure_json}")
    lock = os.open(private / "browser.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock, "r+b") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise EditorialError("Another static chart export is running. Resume when it completes") from None
        outputs = {}
        for suffix in FORMATS:
            path = private / f"{key}.{suffix}"
            if path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_IMAGE_BYTES:
                try:
                    outputs[suffix] = _checked(path.read_bytes(), suffix, width, height, png_scale)
                except EditorialError:
                    pass
        missing = [fmt for fmt in FORMATS if fmt not in outputs]
        if not missing:
            return dict(sorted(outputs.items()))
        with tempfile.TemporaryDirectory(prefix="render-", dir=private) as temp:
            folder = Path(temp)
            (folder / "figure.json").write_text(figure_json, encoding="utf-8")
            (folder / "png-scale").write_text(str(png_scale), encoding="utf-8")
            failure = _run_worker(folder, missing)
            for suffix in missing:
                output = folder / f"ready.{suffix}"
                if output.is_file():
                    payload = _checked(output.read_bytes(), suffix, width, height, png_scale)
                    write_bytes(private / f"{key}.{suffix}", payload)
                    outputs[suffix] = payload
            cached = sorted(
                (path for path in private.iterdir() if path.suffix[1:] in FORMATS and len(path.stem) == 64),
                key=lambda path: path.lstat().st_mtime_ns, reverse=True,
            )
            for old in cached[MAX_CHECKPOINT_FILES:]:
                old.unlink()
            if failure:
                raise EditorialError(failure)
            if set(outputs) != set(FORMATS):
                raise EditorialError("Static chart export did not return both required formats")
    return dict(sorted(outputs.items()))


async def _worker(folder: Path, formats: list[str]) -> None:
    from io import BytesIO

    from choreographer.browsers.chromium import Chromium
    from kaleido import Kaleido
    from PIL import Image

    class SupervisedChromium(Chromium):
        def get_popen_args(self):
            arguments = dict(super().get_popen_args())
            # Retain the worker's private process group for unconditional cleanup.
            arguments["start_new_session"] = False
            return arguments

        def get_cli(self):
            return [
                *super().get_cli(),
                "--disable-background-networking", "--disable-crash-reporter", "--disable-crashpad",
                "--disable-software-rasterizer", "--no-zygote", "--single-process", "--renderer-process-limit=1",
                "--num-raster-threads=1", "--disable-threaded-compositing",
            ]

    figure = json.loads((folder / "figure.json").read_text(encoding="utf-8"))
    png_scale = float((folder / "png-scale").read_text(encoding="utf-8"))
    width, height = (figure["layout"][name] for name in ("width", "height"))
    browser = Kaleido(
        n=1, timeout=16, mathjax=False, browser_cls=SupervisedChromium,
        enable_gpu=False, enable_extensions=False, tmp_dir=str(folder),
    )
    async with browser:
        for suffix in formats:
            scales = (png_scale, 1) if suffix == "png" and png_scale > 1 else (1,)
            for scale in scales:
                payload = await browser.calc_fig(
                    figure, opts={"format": suffix, "width": width, "height": height, "scale": scale}
                )
                if suffix == "png" and len(payload) > MAX_IMAGE_BYTES:
                    with Image.open(BytesIO(payload)) as image:
                        optimized = BytesIO()
                        image.save(optimized, "PNG", optimize=True)
                        payload = optimized.getvalue()
                    if len(payload) > MAX_IMAGE_BYTES and scale != 1:
                        continue
                if suffix == "svg":
                    payload = payload.strip()
                write_bytes(folder / f"ready.{suffix}", _checked(payload, suffix, width, height, png_scale))
                break


if __name__ == "__main__":
    import asyncio

    job = Path(sys.argv[1])
    try:
        asyncio.run(_worker(job, sys.argv[2:]))
    except Exception as exc:
        # Keep tracebacks and input data out of CLI errors.
        (job / "error").write_text(type(exc).__name__)
        sys.exit(1)
