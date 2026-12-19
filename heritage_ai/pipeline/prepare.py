"""Extract a validated export, keeping known duplicate/source groups together."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import yaml

from heritage_ai.pipeline.audit import inspect_zip


def grouped_splits(rows: list[dict], seed: int = 42) -> dict[str, str]:
    # Union both original filenames AND exact hashes; either can link separate groups.
    parents = list(range(len(rows)))

    def find(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    seen = {}
    for index, row in enumerate(rows):
        for key in (f"hash:{row['sha256']}", f"origin:{row['origin']}"):
            if key in seen:
                parents[find(index)] = find(seen[key])
            else:
                seen[key] = index
    group_keys = {}
    for index, row in enumerate(rows):
        root = find(index)
        group_keys[root] = min(group_keys.get(root, row["sha256"]), row["sha256"])
    assigned = {}
    for index, row in enumerate(rows):
        key = f"{seed}:{group_keys[find(index)]}"
        bucket = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) / 0x100000000
        assigned[row["image"]] = "train" if bucket < .8 else "valid" if bucket < .9 else "test"
    return assigned


def prepare(archive_path: Path, output: Path):
    if output.exists():
        raise ValueError("Output already exists. Choose a new path; nothing is overwritten.")
    report, rows = inspect_zip(archive_path)
    if report["invalid_labels"] or report["missing_labels"]:
        raise ValueError("Fix invalid or missing labels before preparing the dataset.")
    if not rows:
        raise ValueError("No images found")
    assigned = grouped_splits(rows)
    coverage = {s: set() for s in ("train", "valid", "test")}
    for row in rows:
        coverage[assigned[row["image"]]].update(row["classes"])
    missing = {s: sorted(set(range(len(report["classes"]))) - ids) for s, ids in coverage.items()}
    if any(missing.values()):
        raise ValueError(f"Grouped split lacks classes. Curate or collect more images: {missing}")
    output.mkdir(parents=True)
    manifest = []
    with ZipFile(archive_path) as archive:
        for index, row in enumerate(rows):
            split = assigned[row["image"]]
            suffix = Path(row["image"]).suffix
            stem = f"{index:06d}-{row['sha256'][:12]}"
            for kind, source, extension in (("images", row["image"], suffix),
                                            ("labels", row["label"], ".txt")):
                target = output / split / kind / f"{stem}{extension}"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(source))
            manifest.append({**row, "prepared_split": split, "prepared_stem": stem})
    spec = {"path": str(output.resolve()), "train": "train/images", "val": "valid/images",
            "test": "test/images", "names": report["classes"], "nc": len(report["classes"])}
    (output / "data.yaml").write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (output / "audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return output / "data.yaml"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(prepare(args.archive, args.output))
