import json
import re
from functools import lru_cache

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from heritage_ai.common.config import ROOT


class Fact(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str
    text: str = Field(min_length=1)
    text_ar: str = Field(min_length=1)
    source_id: str


class Source(BaseModel):
    title: str
    publisher: str
    url: HttpUrl
    retrieved_at: str


class Artifact(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    name_ar: str = ""
    museum_id: str | None = None
    facts: list[Fact] = Field(default_factory=list)


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


@lru_cache
def load_knowledge() -> tuple[dict[str, Artifact], dict[str, Source]]:
    folder = ROOT / "knowledge"
    labels = yaml.safe_load((folder / "catalog.yaml").read_text(encoding="utf-8"))
    arabic = json.loads((folder / "labels_ar.json").read_text(encoding="utf-8"))
    if set(arabic) != set(labels):
        raise ValueError("Arabic labels must match the exact catalog")
    artifacts = {slug(name): Artifact(id=slug(name), name=name, name_ar=arabic[name])
                 for name in labels}
    if len(artifacts) != len(labels):
        raise ValueError("Duplicate catalog labels")
    sources = {
        key: Source.model_validate(value)
        for key, value in yaml.safe_load(
            (folder / "sources.yaml").read_text(encoding="utf-8")
        ).items()
    }
    for path in sorted((folder / "artifacts").glob("*.yaml")):
        artifact = Artifact.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        if artifact.id not in artifacts or artifacts[artifact.id].name != artifact.name:
            raise ValueError(f"Unknown or mismatched artifact in {path.name}")
        for fact in artifact.facts:
            if fact.source_id not in sources:
                raise ValueError(f"Missing source for {artifact.id}: {fact.source_id}")
        artifacts[artifact.id] = artifact
    return artifacts, sources
