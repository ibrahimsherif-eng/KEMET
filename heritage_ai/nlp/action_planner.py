from heritage_ai.rag.retrieve import normalize


def plan(question: str) -> list[dict]:
    tokens = normalize(question).split()
    # Only explicit viewer commands bypass Gemini. Words like "turn" or "دور"
    # can occur in historical questions.
    if tokens and tokens[0] in {"please", "رجاء"}:
        tokens = tokens[1:]
    if tokens and tokens[-1] == "please":
        tokens = tokens[:-1]
    if not tokens or " ".join(tokens[1:]) not in {
        "", "it", "the model", "the view", "view", "the statue", "the artifact",
        "النموذج", "العرض", "التمثال", "القطعة",
    }:
        return []
    if tokens[0] in {"rotate", "turn", "دور", "تدوير"}:
        return [{"type": "rotate", "degrees": 90}]
    if tokens[0] in {"reset", "اعادة"}:
        return [{"type": "return_to_idle"}]
    return []
