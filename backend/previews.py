import json
from pathlib import Path

from heritage_ai.common.config import ROOT


def preview_path(artifact_id: str) -> Path | None:
    folder = ROOT / "local/previews"
    manifest = folder / "manifest.json"
    if not manifest.is_file():
        return None
    records = json.loads(manifest.read_text(encoding="utf-8"))
    record = records.get(artifact_id)
    if not record:
        return None
    path = (folder / record["file"]).resolve()
    if not path.is_relative_to(folder.resolve()) or not path.is_file():
        return None
    return path


def preview_url(artifact_id: str) -> str | None:
    return f"/api/artifacts/{artifact_id}/image" if preview_path(artifact_id) else None
