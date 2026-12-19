"""Compose detection and reference evidence without turning scores into certainty."""
from heritage_ai.rag.catalog import category_for
from heritage_ai.rag.knowledge import load_knowledge


def interpret(predictions: list[dict], similar: list[dict], analysis: dict) -> dict:
    artifacts, sources = load_knowledge()
    grouped = {}
    for prediction in predictions:
        artifact_id = prediction["artifact_id"]
        if artifact_id not in artifacts:
            continue
        previous = grouped.get(artifact_id)
        if previous is None or prediction["confidence"] > previous["confidence"]:
            grouped[artifact_id] = prediction
    ranked = sorted(grouped.values(), key=lambda p: p["confidence"], reverse=True)[:5]
    candidates = []
    for prediction in ranked:
        artifact = artifacts[prediction["artifact_id"]]
        candidates.append({**prediction, "category": category_for(artifact.name),
                           "name": artifact.name, "name_ar": artifact.name_ar,
                           "evidence": "The detector found a region for this catalog class.",
                           "warning": "Detector score is not a calibrated identity probability.",
                           "facts": [f.model_dump() for f in artifact.facts],
                           "sources": [sources[f.source_id].model_dump(mode="json")
                                       for f in artifact.facts]})
    status = ("model_candidates" if candidates else
              "visual_references" if similar else "insufficient_evidence")
    return {"status": status, "predictions": ranked, "candidates": candidates,
            "similar": similar, "analysis": analysis,
            "category": candidates[0]["category"] if candidates else None,
            "note": "Detector scores and reference distances cannot confirm identity. "
                    "Historical facts are shown only for registered records."}
