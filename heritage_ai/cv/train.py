"""Explicit training entry point. Defaults to CPU; cloud notebook opts into remote GPU."""
import argparse
from pathlib import Path

from heritage_ai.common.config import config


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--epochs", type=int)
    parser.add_argument("--batch", type=int)
    parser.add_argument("--project", default="local/runs")
    args = parser.parse_args()
    if not args.data.is_file():
        parser.error("Dataset YAML does not exist; run the preparation command first.")
    from ultralytics import YOLO
    settings = config("cv")
    training = settings["training"]
    model = YOLO(training["model"])
    model.train(data=str(args.data.resolve()), device=args.device,
                epochs=args.epochs or training["epochs"],
                batch=args.batch or training["batch"], imgsz=settings["image_size"],
                seed=training["seed"], workers=training["workers"],
                project=args.project, name="gem-baseline", deterministic=True)


if __name__ == "__main__":
    main()
