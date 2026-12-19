"""Create local reference photos from the prepared TRAIN split only."""
import argparse
import json
import shutil
from pathlib import Path

import yaml

from heritage_ai.common.config import ROOT
from heritage_ai.rag.knowledge import slug


def build_previews(dataset: Path, output: Path):
    spec = yaml.safe_load((dataset / "data.yaml").read_text(encoding="utf-8"))
    rows = json.loads((dataset / "manifest.json").read_text(encoding="utf-8"))
    best = {}
    for row in rows:
        if row["prepared_split"] != "train" or len(row["classes"]) != 1:
            continue
        cls = row["classes"][0]
        label = dataset / "train/labels" / f"{row['prepared_stem']}.txt"
        lines = label.read_text().splitlines()
        if len(lines) != 1:
            continue
        _, x, y, width, height = map(float, lines[0].split())
        score = width * height - .3 * (abs(x - .5) + abs(y - .5))
        if cls not in best or score > best[cls][0]:
            best[cls] = (score, row)
    output.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for cls, (_, row) in best.items():
        artifact_id = slug(spec["names"][cls])
        suffix = Path(row["image"]).suffix.lower()
        image = dataset / "train/images" / f"{row['prepared_stem']}{suffix}"
        target = output / f"{artifact_id}{suffix}"
        shutil.copyfile(image, target)
        manifest[artifact_id] = {"file": target.name, "source_image": row["image"],
                                 "source": "GEM Roboflow dataset v1; uploader lists MIT"}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Created {len(manifest)} training reference photos in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "local/previews")
    args = parser.parse_args()
    build_previews(args.dataset, args.output)
