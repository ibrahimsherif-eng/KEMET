"""Local ranking limits the catalog sent to the text provider."""
from functools import lru_cache

import numpy as np

from heritage_ai.common.config import config
from heritage_ai.nlp.embeddings import embeddings
from heritage_ai.nlp.pipeline import LocalNLP, tokenize


@lru_cache(maxsize=2)
def lexical_index(documents: tuple[str, ...]):
    nlp = LocalNLP(list(documents))
    return nlp, tuple(nlp.incoming(doc).vector for doc in documents)


def catalog_documents(records) -> tuple[str, ...]:
    """One bilingual document per record, in catalog order."""
    return tuple(" ".join([a.name, a.name_ar or ""] +
                         [f.text + " " + f.text_ar for f in a.facts]) for a in records)


def lexical_scores(query: dict[str, float], vectors) -> list[float]:
    """Dot products of unit-length sparse vectors. Empty queries score zero."""
    return [sum(weight * doc.get(term, 0) for term, weight in query.items())
            for doc in vectors]


def named_artifacts(records, question: str) -> list[str]:
    """Prefer complete labels over nested names and never match II inside III."""
    query = " " + " ".join(tokenize(question)) + " "
    matches = []
    for artifact in records:
        for name in (artifact.name, artifact.name_ar):
            if not name:
                continue
            label = " " + " ".join(tokenize(name)) + " "
            if label in query:
                matches.append((label, artifact.id))
    return list(dict.fromkeys(aid for label, aid in matches
                              if not any(label != other and label in other
                                         for other, _ in matches)))


def context_for(artifacts: dict, current: str, question: str, history: list[dict]):
    records = list(artifacts.values())
    documents = catalog_documents(records)
    nlp, vectors = lexical_index(documents)
    processed = nlp.incoming(question)
    # Selected record preserves follow-up context without embedding the entire conversation.
    # Loading the optional CPU model can stall the first visitor question. The compact
    # catalog uses lexical ranking by default; semantic ranking is an explicit option.
    dense = (embeddings.encode([*documents, processed.text])
             if config("rag").get("semantic_retrieval", False) else None)
    if dense is not None:
        scores = np.asarray(dense[:-1] @ dense[-1]).tolist()
    else:
        scores = lexical_scores(processed.vector, vectors)
    ranked = sorted(range(len(records)), key=lambda i: scores[i], reverse=True)
    selected = [current]
    # Exact names take precedence over approximate similarity, including unsourced labels.
    for aid in named_artifacts(records, processed.text):
        if aid not in selected:
            selected.append(aid)
    for i in ranked:
        if len(selected) >= 4:
            break
        if scores[i] > 0 and records[i].id not in selected:
            selected.append(records[i].id)
    catalog = [{"id": aid, "name": artifacts[aid].name, "name_ar": artifacts[aid].name_ar,
                "facts": [{"index": i, "topic": f.topic, "text": f.text, "text_ar": f.text_ar}
                          for i, f in enumerate(artifacts[aid].facts)]} for aid in selected[:4]]
    conversation = [{"role": t["role"], "text": nlp.incoming(t["text"]).text[:1200]}
                    for t in history[-8:]]
    return processed, catalog, conversation
