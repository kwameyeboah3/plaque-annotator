"""Exercise the released desktop app through its ordinary local HTTP interface."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import re
import socket
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
import zlib

ROOT = Path(__file__).resolve().parents[1]
POSITIVE = [{"label": "cored", "x": 8, "y": 10, "w": 16, "h": 24},
            {"label": "noncored", "x": 40, "y": 35, "w": 15, "h": 13}]


def sample(path):
    path.parent.mkdir(parents=True, exist_ok=True)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    raw = (b"\0" + b"\xc8" * 64) * 64
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 64, 64, 8, 0, 0, 0, 0)) +
                     chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


@contextmanager
def server(executable, images, project):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    base = "http://127.0.0.1:" + str(port)
    app = [str(executable.resolve())] if executable else [sys.executable, str(ROOT / "windows/Plaque_Annotator_v7_Dataset_V3.py")]
    proc = subprocess.Popen(app + ["--images", str(images), "--project", str(project), "--no-browser", "--port", str(port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for _ in range(300):
            if proc.poll() is not None:
                raise RuntimeError(proc.stderr.read().decode(errors="replace")[-1500:])
            try:
                with urlopen(base + "/", timeout=2) as response:
                    page = response.read().decode()
                break
            except URLError:
                time.sleep(.1)
        else:
            raise TimeoutError("Local annotation service did not start")
        token = json.loads(re.search(r'window\.__csrf=("[^"]+");', page).group(1))

        def call(path, payload=None):
            req = Request(base + path, data=None if payload is None else json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json", "X-CSRF-Token": token})
            with urlopen(req, timeout=10) as res:
                return json.load(res)
        yield call
    finally:
        if sys.platform == "win32" and executable and proc.poll() is None:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, check=False)
        else:
            proc.terminate()
        proc.communicate(timeout=15)


def run(executable):
    out = ROOT / ".qa-results"
    out.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        images = Path(tmp) / "images"
        project = Path(tmp) / "project"
        for name in ("validation/mixed.png", "train/negative.png", "test/uncertain.png"):
            sample(images / name)
        with server(executable, images, project) as call:
            for tile in call("/api/list")["items"]:
                boxes = POSITIVE if tile["filename"] == "mixed.png" else []
                status = "needs_review" if tile["filename"] == "uncertain.png" else "reviewed"
                assert call("/api/save", dict(id=tile["id"], width=64, height=64, boxes=boxes, status=status))["ok"]
        with server(executable, images, project) as call:
            mixed = next(i for i in call("/api/list")["items"] if i["filename"] == "mixed.png")
            assert call("/api/annotation?id=" + mixed["id"])["boxes"] == POSITIVE
            result = call("/api/export", {"format": "all"})
            assert result["images"] == 2
            folder = Path(result["output"])
            labels = {p.relative_to(folder).as_posix(): p.read_text() for p in folder.glob("*/labels/*/*.txt")}
            assert len(labels) == 4 and labels["plaque_types/labels/train/negative.txt"] == ""
            assert [row.split()[0] for row in labels["plaque_types/labels/val/mixed.txt"].splitlines()] == ["0", "1"]
            (out / "desktop-labels.json").write_text(json.dumps(labels))
    print("Desktop save, restart, mixed classes, verified negative and export passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--executable", type=Path)
    run(parser.parse_args().executable)
