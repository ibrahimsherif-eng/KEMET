import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def config(name: str) -> dict:
    with (ROOT / "config.yaml").open(encoding="utf-8") as stream:
        return yaml.safe_load(stream)[name]


def model_path(variable: str) -> Path | None:
    value = os.getenv(variable, "").strip()
    if not value:
        return None
    path = Path(value)
    return path if path.is_absolute() else ROOT / path

