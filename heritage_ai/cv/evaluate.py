import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--output", type=Path, default=Path("docs/reports/cv.json"))
    args = parser.parse_args()
    if not args.model.is_file() or not args.data.is_file():
        parser.error("Both model checkpoint and dataset YAML must exist.")
    from ultralytics import YOLO

    metrics = YOLO(str(args.model)).val(data=str(args.data.resolve()), split="test",
                                      device=args.device, project="local/runs", name="test")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics.results_dict, indent=2), encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
