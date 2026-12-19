import math
import os
from pathlib import Path
from threading import Lock

from PIL import Image

from heritage_ai.common.config import ROOT, config
from heritage_ai.rag.knowledge import load_knowledge, slug


def validate_labels(names: dict[int, str]) -> None:
    expected = {index: artifact.name
                for index, artifact in enumerate(load_knowledge()[0].values())}
    if names != expected:
        raise ValueError("Checkpoint must match all GEM labels and their class ordering exactly.")


class Recognizer:
    """Loads only an explicitly configured local checkpoint; never silently downloads one."""

    def __init__(self):
        self.settings = config("cv")
        self.path = os.getenv("HERITAGE_MODEL_PATH", "")
        if self.path and not Path(self.path).is_absolute():
            self.path = str(ROOT / self.path)
        self.model = None
        self.lock = Lock()
        self.error = None

    @property
    def configured(self) -> bool:
        return bool(self.path and Path(self.path).is_file())

    def status(self) -> str:
        if self.error:
            return "error"
        if self.model is not None:
            return "ready"
        return "configured" if self.configured else "not_configured"

    def predict(self, image: Image.Image) -> list[dict]:
        if not self.configured:
            raise RuntimeError("No trained GEM checkpoint is configured.")
        with self.lock:
            if self.model is None:
                try:
                    from ultralytics import YOLO
                    self.model = YOLO(self.path)
                    if self.model.task != "detect":
                        raise ValueError("Checkpoint must be an object detection model.")
                    validate_labels(self.model.names)
                    self.error = None
                except Exception:
                    self.model = None
                    self.error = "Checkpoint load failed. Check dependencies and class names."
                    raise RuntimeError(self.error) from None
            try:
                result = self.model.predict(
                    image, imgsz=self.settings["image_size"], conf=self.settings["confidence"],
                    device=self.settings["device"], verbose=False,
                )[0]
                self.error = None
            except Exception:
                self.error = "Checkpoint inference failed. Check the model and CPU runtime."
                raise RuntimeError(self.error) from None
            predictions = []
            for box in result.boxes:
                score = float(box.conf.item())
                if not math.isfinite(score) or score < self.settings["confidence"]:
                    continue
                class_id = int(box.cls.item())
                predictions.append({
                    "artifact_id": slug(self.model.names[class_id]),
                    "confidence": score,
                    "box": [float(v) for v in box.xyxyn[0].tolist()],
                })
            return sorted(predictions, key=lambda item: item["confidence"], reverse=True)
