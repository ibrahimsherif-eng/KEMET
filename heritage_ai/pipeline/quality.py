"""Decode every prepared image on CPU; persist failures before spending cloud GPU time."""
import argparse
import json
from pathlib import Path

from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path, default=Path("docs/reports/image-integrity.json"))
    args = parser.parse_args()
    failures = []
    checked = 0
    for split in ("train", "valid", "test"):
        for path in sorted((args.dataset / split / "images").iterdir()):
            try:
                with Image.open(path) as image:
                    image.load()
            except (OSError, ValueError) as error:
                failures.append({"file": str(path.relative_to(args.dataset)), "error": str(error)})
            checked += 1
            if checked % 4000 == 0:
                print(f"Decoded {checked} images", flush=True)
    report = {"images_checked": checked, "failures": failures}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report), flush=True)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
