"""Nearest reference images, with explicitly uncalibrated visual distance."""
import json
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

from heritage_ai.common.config import ROOT
from heritage_ai.rag.knowledge import load_knowledge


def signature(image: Image.Image) -> np.ndarray:
    rgb = cv2.resize(np.asarray(image.convert("RGB")), (96, 96), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    hist = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256]).flatten()
    hist /= max(float(hist.sum()), 1)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    structure = cv2.resize(gray, (12, 12), interpolation=cv2.INTER_AREA).astype(np.float32)
    structure -= structure.mean()
    structure /= max(float(np.linalg.norm(structure)), 1)
    return np.concatenate([hist * 0.55, structure.flatten() * 0.45]).astype(np.float32)


def reference_index() -> tuple[tuple[str, np.ndarray], ...]:
    manifest = ROOT / "local/previews/manifest.json"
    return _reference_index(manifest.stat().st_mtime_ns if manifest.is_file() else None)


@lru_cache(maxsize=2)
def _reference_index(manifest_version: int | None) -> tuple[tuple[str, np.ndarray], ...]:
    records, _ = load_knowledge()
    entries = []
    folder = ROOT / "local/previews"
    manifest = folder / "manifest.json"
    if not manifest.is_file():
        return ()
    try:
        previews = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    if not isinstance(previews, dict):
        return ()
    for artifact_id in records:
        entry = previews.get(artifact_id)
        if not isinstance(entry, dict) or not isinstance(entry.get("file"), str):
            continue
        path = (folder / entry["file"]).resolve()
        if not path.is_relative_to(folder.resolve()) or not path.is_file():
            continue
        try:
            with Image.open(path) as image:
                entries.append((artifact_id, signature(image)))
        except (OSError, ValueError):
            continue
    return tuple(entries)


def nearest(image: Image.Image, limit: int = 3) -> list[dict]:
    query = signature(image)
    results = []
    for artifact_id, reference in reference_index():
        # No calibrated probability; only relative distances inside this tiny index.
        distance = float(np.linalg.norm(query - reference))
        results.append({"artifact_id": artifact_id, "distance": round(distance, 4),
                        "evidence": "Similar global color distribution and coarse structure",
                        "warning": "Reference-photo resemblance does not prove identity."})
    return sorted(results, key=lambda row: row["distance"])[:limit]
