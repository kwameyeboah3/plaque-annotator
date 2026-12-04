"""Check browser-produced archives using an independent reader and the desktop output."""
import csv
import json
from pathlib import Path
from zipfile import ZipFile

out = Path(__file__).resolve().parents[1] / ".qa-results"
desktop = json.loads((out / "desktop-labels.json").read_text())
with ZipFile(out / "yolo.zip") as z:
    assert z.testzip() is None
    web = {p: z.read(p).decode() for p in z.namelist() if "/labels/" in p}
    assert desktop == web
    assert not any("uncertain" in name for name in z.namelist())
    assert "plaque_types/images/train/negative.png" in z.namelist()
with ZipFile(out / "coco.zip") as z:
    assert z.testzip() is None
    r = json.loads(z.read("plaque_types/annotations/instances_val.json"))
    assert [b["category_id"] for b in r["annotations"]] == [1, 2]
    assert [b["bbox"] for b in r["annotations"]] == [[8, 10, 16, 24], [40, 35, 15, 13]]
    assert "plaque_types/" + r["images"][0]["file_name"] in z.namelist()
    n = json.loads(z.read("detection/annotations/instances_train.json"))
    assert len(n["images"]) == 1 and not n["annotations"]
with (out / "boxes.csv").open(newline="") as f:
    assert [r["label"] for r in csv.DictReader(f)] == ["cored", "noncored", "negative"]
print("Desktop and browser YOLO labels are byte-for-byte identical. COCO and CSV checks passed.")
