"""Catalog labels and named subjects are separate from verified object identities."""
from functools import lru_cache

import yaml

from heritage_ai.common.config import ROOT
from heritage_ai.nlp.pipeline import tokenize
from heritage_ai.rag.knowledge import Artifact, Fact, load_knowledge


@lru_cache
def subjects() -> dict[str, Fact]:
    artifacts, sources = load_knowledge()
    result = {}
    for row in yaml.safe_load((ROOT / "knowledge/subjects.yaml").read_text(encoding="utf-8")):
        labels = row.pop("labels")
        fact = Fact(topic="subject", **row)
        if fact.source_id not in sources:
            raise ValueError(f"Unregistered subject source: {fact.source_id}")
        for key in labels:
            if key not in artifacts or key in result or artifacts[key].facts:
                raise ValueError(f"Review subject mapping: {key}")
            result[key] = fact
    return result


def identity_question(question: str, artifact: Artifact) -> bool:
    """Match identity, avoiding maker, date or material questions about the object."""
    text = " ".join(tokenize(question)).replace("’", "'")
    if text in {
        "who", "who's this", "who's that", "who is this", "who is that", "who is it",
        "who is he", "who is she", "who was he", "who was she", "what's this", "what's that",
        "what is this", "what is it", "what is that", "what am i looking at", "who is depicted",
        "who does this represent", "who does this statue depict", "who is depicted here",
        "who is in the picture", "who is this person", "who is this figure", "who is this god",
        "who is this statue of", "who is this statue", "what is this called", "identify this",
        "name of this artifact", "what is the name of this artifact", "what is this statue",
        "مين", "ده مين", "دي مين", "مين ده", "مين دي", "من هو", "من هي", "ده ايه", "دي ايه",
        "ما هذا", "ما هذه", "من هذا", "من هذه", "من ده", "من هو هذا", "من هي هذه",
        "من يمثل هذا التمثال", "مين اللي في الصورة", "ده تمثال مين", "التمثال ده لمين",
    }:
        return True
    if not artifact.facts and text in {
        "who is this artifact", "who is shown here", "what is this artifact",
        "can you tell me who this is", "tell me about this", "ما هذا التمثال", "مين ده بالظبط",
        "tell me more", "tell me about this artifact", "tell me more about this artifact",
        "what do we know about this object", "describe this", "اشرح هذه القطعة",
        "ما المعلومات المتاحة", "نبذة عن القطعة",
    }:
        return True
    for prefix in ("who is ", "who was ", "who's ", "tell me about ", "من هو ", "من هي ",
                   "مين هو ", "مين ", "حدثني عن "):
        if text.startswith(prefix):
            name = text[len(prefix):]
            return bool(name) and any(
                f" {name} " in " " + " ".join(tokenize(label)) + " "
                for label in (artifact.name, artifact.name_ar))
    return False


def catalog_reply(artifact: Artifact, language: str, fact: Fact | None) -> dict:
    ar = language == "ar"
    label = (f"اسم القطعة في الفهرس «{artifact.name_ar or artifact.name}»." if ar
             else f'The catalog lists this as “{artifact.name}”.')
    limit = ("لم يتم توثيق هوية القطعة نفسها بعد." if ar else
             "The exact museum object is still unverified.")
    if not fact:
        return {"answer": f"{label} {limit}", "grounded": False,
                "answer_scope": "catalog", "citations": []}
    source = load_knowledge()[1][fact.source_id]
    detail = fact.text_ar if ar else fact.text
    return {"answer": f"{detail} {label} {limit}", "grounded": True,
            "answer_scope": "subject", "citations": [source.model_dump(mode="json")]}
