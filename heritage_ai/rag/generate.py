from heritage_ai.common.config import config
from heritage_ai.rag.identity import catalog_reply, identity_question, subjects
from heritage_ai.rag.knowledge import load_knowledge
from heritage_ai.rag.retrieve import retrieve


def answer(artifact_id: str, question: str, language: str) -> dict:
    artifacts, sources = load_knowledge()
    artifact = artifacts[artifact_id]
    if identity_question(question, artifact):
        if not artifact.facts:
            return catalog_reply(artifact, language, subjects().get(artifact_id))
        facts = [f for f in artifact.facts if f.topic == "overview"] or artifact.facts[:1]
    else:
        facts = retrieve(artifact, question, config("rag")["top_k"])
    if not facts:
        message = (
            f"لم أجد في سجل «{artifact.name_ar or artifact.name}» إجابة موثقة لهذا السؤال."
            if language == "ar" else
            "I don’t have a verified answer to that question in this artifact’s record yet."
        )
        if not artifact.facts and language != "ar":
            label = artifact.name_ar if language == "ar" else artifact.name
            message = f"{label}. {message}"
        return {"answer": message, "citations": [], "grounded": False}
    citations = list(dict.fromkeys(fact.source_id for fact in facts))
    return {
        "answer": "\n\n".join(f.text_ar if language == "ar" else f.text for f in facts),
        "citations": [sources[key].model_dump(mode="json") for key in citations],
        "grounded": True,
    }
