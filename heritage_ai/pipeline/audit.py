"""Read a Roboflow YOLO ZIP without extracting it or importing a GPU library."""
import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

import yaml

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def validate_label(text: str, class_count: int) -> list[int]:
    classes = []
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 5:
            raise ValueError("Expected YOLO detection rows: class x y width height")
        values = [float(value) for value in fields]
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Non-finite bounding box")
        cls, x, y, width, height = values
        if not cls.is_integer() or not 0 <= cls < class_count:
            raise ValueError("Invalid class index")
        if not (0 < width <= 1 and 0 < height <= 1 and 0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError("Invalid normalized box coordinates")
        tolerance = 0.0001
        if (x - width / 2 < -tolerance or x + width / 2 > 1 + tolerance
                or y - height / 2 < -tolerance or y + height / 2 > 1 + tolerance):
            raise ValueError("Bounding box extends outside image")
        classes.append(int(cls))
    return classes


def safe_members(archive: ZipFile):
    total = 0
    for member in archive.infolist():
        path = PurePosixPath(member.filename)
        if (path.is_absolute() or ".." in path.parts or "\\" in member.filename
                or ":" in member.filename or (member.external_attr >> 16) & 0o170000 == 0o120000):
            raise ValueError(f"Unsafe archive path: {member.filename}")
        total += member.file_size
        if member.file_size > 64 * 1024**2 or total > 12 * 1024**3:
            raise ValueError("Archive exceeds size limits")
        yield member


def inspect_zip(path: Path) -> tuple[dict, list[dict]]:
    with ZipFile(path) as archive:
        members = list(safe_members(archive))
        metadata = [m for m in members if m.filename == "data.yaml"]
        if not metadata:
            raise ValueError("Expected a Roboflow export with data.yaml at ZIP root")
        raw_configs = [archive.read(m) for m in metadata]
        if len(set(raw_configs)) != 1:
            raise ValueError("Conflicting duplicate data.yaml files")
        spec = yaml.safe_load(raw_configs[0])
        names = spec["names"]
        if isinstance(names, dict):
            names = [names[i] for i in range(len(names))]
        if spec.get("nc", len(names)) != len(names) or len(set(names)) != len(names):
            raise ValueError("Invalid class names / nc")
        by_name = {m.filename: m for m in members}
        duplicates = [name for name, count in Counter(m.filename for m in members).items()
                      if count > 1 and name != "data.yaml"]
        if duplicates:
            raise ValueError(f"Duplicate ZIP entries: {duplicates[:5]}")
        counts = {s: Counter() for s in ("train", "valid", "test")}
        hashes, origins = defaultdict(set), defaultdict(set)
        rows, errors, missing = [], [], []
        backgrounds = Counter()
        for member in members:
            parts = PurePosixPath(member.filename).parts
            if len(parts) != 3 or parts[0] not in counts or parts[1] != "images":
                continue
            if PurePosixPath(parts[2]).suffix.lower() not in IMAGE_SUFFIXES:
                continue
            split = parts[0]
            label_path = f"{split}/labels/{PurePosixPath(parts[2]).stem}.txt"
            if label_path not in by_name:
                missing.append(member.filename)
                continue
            label_text = archive.read(by_name[label_path]).decode("utf-8")
            try:
                labels = validate_label(label_text, len(names))
            except ValueError as error:
                errors.append({"image": member.filename, "error": str(error)})
                continue
            counts[split].update(labels)
            if not labels:
                backgrounds[split] += 1
            digest = hashlib.sha256(archive.read(member)).hexdigest()
            origin = parts[2].split(".rf.")[0]
            hashes[digest].add(split)
            origins[origin].add(split)
            rows.append({"image": member.filename, "label": label_path, "split": split,
                         "sha256": digest, "origin": origin, "classes": sorted(set(labels))})
        summary = {
            "archive": path.name, "classes": names,
            "image_counts": dict(Counter(row["split"] for row in rows)),
            "instances_per_class": {s: {name: counts[s][i] for i, name in enumerate(names)}
                                    for s in counts},
            "background_images": dict(backgrounds),
            "duplicate_metadata_entries": len(metadata) - 1,
            "unique_image_hashes": len(hashes),
            "cross_split_exact_duplicate_groups": sum(len(s) > 1 for s in hashes.values()),
            "cross_split_filename_groups": sum(len(s) > 1 for s in origins.values()),
            "invalid_labels": errors, "missing_labels": missing,
            "limitations": ["Byte hashes cannot find all resized or visually similar images.",
                            "Filename groups do not establish capture-session independence.",
                            "Historical identity and image rights require manual review."],
        }
        return summary, rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path("docs/reports/dataset-audit.json"))
    args = parser.parse_args()
    summary, _ = inspect_zip(args.archive)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in summary.items()
                      if key not in {"classes", "instances_per_class", "invalid_labels",
                                     "missing_labels", "limitations"}}, indent=2))
    print(f"Invalid labels: {len(summary['invalid_labels'])}; "
          f"missing labels: {len(summary['missing_labels'])}")


if __name__ == "__main__":
    main()
