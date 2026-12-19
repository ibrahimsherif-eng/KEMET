"""Display metadata derived only from known labels or registered facts."""
from typing import Literal

from heritage_ai.rag.identity import subjects
from heritage_ai.rag.knowledge import Artifact

Category = Literal["statue", "mask", "stela", "shrine", "other", "sarcophagus",
                   "papyrus", "jewelry", "pottery", "tool", "relief", "inscription"]


def category_for(name: str) -> Category:
    name = name.casefold()
    if "mask" in name:
        return "mask"
    if "stela" in name or "stele" in name:
        return "stela"
    if "shrine" in name:
        return "shrine"
    if "statue" in name or "head" in name:
        return "statue"
    return "other"


def display_order(artifacts: dict[str, Artifact]) -> list[Artifact]:
    """Use one visitor order without changing the detector's dataset indices."""
    return sorted(artifacts.values(), key=lambda item: (not item.facts, item.name))


def display_record(artifact: Artifact, preview_url: str | None) -> dict:
    facts = {fact.topic: fact for fact in artifact.facts}
    overview = facts.get("overview")
    period = facts.get("period")
    inscription = facts.get("inscription")
    return {**artifact.model_dump(), "preview_url": preview_url,
            "category": category_for(artifact.name),
            "has_subject": artifact.id in subjects(),
            "description": overview.text if overview else None,
            "description_ar": overview.text_ar if overview else None,
            "period": period.text if period else None,
            "period_ar": period.text_ar if period else None,
            "inscription": inscription.text if inscription else None,
            "inscription_ar": inscription.text_ar if inscription else None}
