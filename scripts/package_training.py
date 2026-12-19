"""Produce a small source bundle and a Colab notebook; exclude all data and secrets."""
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def notebook():
    cells = []

    def add(kind, text):
        cell = {"cell_type": kind, "id": f"cell-{len(cells):02d}", "metadata": {},
                "source": text.splitlines(keepends=True)}
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add("markdown", """# Kemet · train GEM on a cloud GPU
Use a hosted Colab runtime, never a local runtime. Choose **Runtime → Change runtime type → GPU**.
GPU availability and runtime length are not guaranteed, including on paid plans.

1. Upload `GEM.v1i.yolov8.zip` to the root of your Google Drive (`MyDrive/`).
2. Run the cells below; upload the small `kemet-training-source.zip` when prompted.
3. Training artifacts are saved to Drive to survive runtime disconnects.

The original export has confirmed cross-split duplicates. Preparation groups byte-identical
images and matching Roboflow filename stems. This does not eliminate all near-duplicates
or establish capture-session independence. Inspect the split and use independent visitor
photos before claiming real-world accuracy. No trained accuracy is claimed by this notebook.
The local similarity review found visually near-identical train/validation examples.
Treat this run as an exploratory baseline, not an independent accuracy benchmark.
""")
    add("code", '%pip install -q "ultralytics>=8.3,<9" "PyYAML>=6,<7"\n')
    add("code", """from google.colab import files, drive
from pathlib import Path, PurePosixPath
import io, sys, zipfile, json
import torch
assert torch.cuda.is_available(), "Select a Colab GPU runtime before continuing."
print("Remote GPU:", torch.cuda.get_device_name(0))
uploaded = files.upload()  # Choose kemet-training-source.zip, NOT the dataset
source = uploaded["kemet-training-source.zip"]
ROOT = Path("/content/heritage-guide")
ROOT.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(source)) as archive:
    for member in archive.infolist():
        path = PurePosixPath(member.filename)
        assert not path.is_absolute() and ".." not in path.parts
        assert "\\\\" not in member.filename and ":" not in member.filename
    archive.extractall(ROOT)
sys.path.insert(0, str(ROOT))
drive.mount("/content/drive")
""")
    add("code", """from heritage_ai.pipeline.prepare import prepare
from heritage_ai.pipeline.audit import inspect_zip
DATA_ZIP = Path("/content/drive/MyDrive/GEM.v1i.yolov8.zip")
assert DATA_ZIP.is_file(), "Upload the GEM ZIP to this Drive path first."
report, rows = inspect_zip(DATA_ZIP)
print(json.dumps({k: report[k] for k in ["image_counts",
    "cross_split_exact_duplicate_groups", "cross_split_filename_groups"]}, indent=2))
assert not report["invalid_labels"] and not report["missing_labels"]
DATA_YAML = prepare(DATA_ZIP, Path("/content/gem-grouped"))
print("Prepared dataset:", DATA_YAML)
# Preparation intentionally refuses an existing output directory. Reuse DATA_YAML
# when rerunning later cells within the same runtime.
""")
    add("code", """from ultralytics import YOLO
from datetime import datetime, timezone
import subprocess
OUTPUT = Path("/content/drive/MyDrive/Kemet/runs")
OUTPUT.mkdir(parents=True, exist_ok=True)
run_name = "gem-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
(OUTPUT / f"{run_name}-environment.txt").write_text(
    subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True))
model = YOLO("yolo11n.pt")
model.train(data=str(DATA_YAML), epochs=50, imgsz=640, batch=8,
            device=0, workers=2, seed=42, deterministic=True,
            project=str(OUTPUT), name=run_name, save=True, save_period=5)
BEST = Path(model.trainer.best)
print("Best checkpoint:", BEST)
""")
    add("markdown", """## Evaluate once on the held-out test split
Tune model settings and thresholds on validation only. The test set measures the final choice.
Detection mAP is not an unknown-object rejection metric. Build a separate negative-image
set and report false identifications before deploying recognition to visitors.
""")
    add("code", """best_model = YOLO(str(BEST))
metrics = best_model.val(data=str(DATA_YAML), split="test", device=0,
                         project=str(OUTPUT), name=run_name + "-test")
(OUTPUT / f"{run_name}-test.json").write_text(json.dumps(metrics.results_dict, indent=2))
files.download(str(BEST))
""")
    add("markdown", """## Connect the checkpoint to the local guide
Place downloaded `best.pt` in `local/models/gem-best.pt`. Install the optional CV dependencies
in the app environment with `python -m pip install -e ".[cv]"` and set
`HERITAGE_MODEL_PATH=local/models/gem-best.pt` in `.env`. Start the server from the project root.
Inference defaults to CPU; it does not use your laptop GPU.

## Resume after a disconnected runtime
Rerun setup and preparation in the new runtime. In place of the training cell, run:
```python
YOLO("/content/drive/MyDrive/Kemet/runs/YOUR-RUN/weights/last.pt").train(resume=True)
```
Keep the `/content/gem-grouped` dataset path unchanged for resume.
""")
    return {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3",
            "language": "python", "name": "python3"}, "language_info": {"name": "python"},
            "accelerator": "GPU"}, "nbformat": 4, "nbformat_minor": 5}


if __name__ == "__main__":
    output = ROOT / "notebooks"
    output.mkdir(exist_ok=True)
    (output / "train_gem_colab.ipynb").write_text(
        json.dumps(notebook(), indent=2, ensure_ascii=False), encoding="utf-8")
    with ZipFile(output / "kemet-training-source.zip", "w", ZIP_DEFLATED) as archive:
        for directory in ("heritage_ai", "configs", "knowledge"):
            for path in (ROOT / directory).rglob("*"):
                if path.is_file() and path.suffix in {".py", ".yaml", ".json"}:
                    archive.write(path, path.relative_to(ROOT))
    print("Created notebooks/train_gem_colab.ipynb and notebooks/kemet-training-source.zip")
