import re

from heritage_ai.nlp.pipeline import normalize as normalize_text
from heritage_ai.rag.knowledge import Artifact, Fact

TOPICS = {
    "material": ("material", "made", "gold", "stone", "مادة", "مصنوع", "ذهب", "مواد",
                 "صنعت", "مصنوعة", "مم", "مما", "خامة", "خامات", "مادتها", "خامتها",
                 "موادها", "خاماتها", "مصنوعه", "معمولة", "معموله", "معمول", "اتصنعت"),
    "period": ("period", "when", "dynasty", "old", "date", "عصر", "متى", "اسرة", "قديم",
               "امتى", "امتي", "حقبة", "فترة", "زمن", "تاريخها", "عصرها", "سنة"),
    "purpose": ("بتستخدم", "تستخدم", "استخدمت", "بتستعمل", "تستعمل", "بيستخدم",
                "استخدامها", "وظيفتها", "فايدتها", "غرضها", "لايه"),
    "origin": ("origin", "originally", "where", "found", "منين", "اين", "مكان", "فين"),
    "iconography": ("wear", "wearing", "wears", "holding", "carry", "يحمل", "يرتدي"),
    "symbolism": ("symbol", "symbolism", "meaning", "represent", "رمز", "معنى", "يرمز"),
    "overview": ("overview", "tell", "about", "describe", "summary", "اشرح", "نبذة", "عن",
                 "معلومات", "متاحة", "احكيلي", "احكي", "عرفني", "كلمني", "وصفها"),
}


def normalize(text: str) -> str:
    """Keep punctuation as a word boundary for topic and study action matching."""
    return re.sub(r"[^\w\s]", " ", normalize_text(text))


TOPIC_WORDS = {topic: frozenset(normalize(key) for key in keys)
               for topic, keys in TOPICS.items()}


def arabic_fact_question(question: str) -> bool:
    """Short requests for an object's attributes require a registered passage."""
    words = normalize(question).split()
    if len(words) > 10 or not re.search("[ء-ي]", question):
        return False
    terms = {word.removeprefix("ال") for word in words}
    return bool(terms & (TOPIC_WORDS["material"] | TOPIC_WORDS["purpose"]
                         | TOPIC_WORDS["period"] | {"صنعها", "صنعه", "صانعها", "صنع"}))


def retrieve(artifact: Artifact, question: str, top_k: int) -> list[Fact]:
    """Find supported topics in one selected record, independent of provider ranking."""
    phrase = " ".join(normalize(question).split())
    words = set(phrase.split())
    # Arabic definite articles should not prevent matching material/period topics.
    words |= {word[2:] for word in words if word.startswith("ال") and len(word) > 3}
    if re.search(r"\b(?:مين|من) (?:(?:اللي|الذي|التي) )?"
                 r"(?:صنع|نحت|عمل|صانع)(?:ها|ه)?\b", phrase):
        return [f for f in artifact.facts if f.topic == "maker"][:top_k]
    if re.search(r"\b(?:اتعملت|اتعمل|صنعها|تصنيعها|صنع|تتكون|بتتكون) من\b", phrase):
        words.add("مادة")
    if words & TOPIC_WORDS["purpose"]:
        # Some records describe function in the overview. Require explicit evidence.
        return [f for f in artifact.facts if f.topic == "purpose" or (
            f.topic == "overview" and re.search(
                r"\b(?:يغطي|تغطي|استخدم|استخدمت|وظيفته|وظيفتها)\b", normalize(f.text_ar))
        )][:top_k]
    requested = [topic for topic, keys in TOPIC_WORDS.items() if words.intersection(keys)]
    specific = [topic for topic in requested if topic != "overview"]
    ambiguous = {"made", "صنعت", "مصنوع", "مصنوعة", "اتصنعت", "معمول", "معمولة",
                 "معموله", "مصنوعه"}
    other_topic = "period" in specific or ("origin" in specific and "صنعت" in words)
    if other_topic and "material" in specific and not words & (TOPIC_WORDS["material"] - ambiguous):
        specific.remove("material")
    if specific == ["material"] and re.search("[ء-ي]", phrase) and not any(
            f.topic == "material" for f in artifact.facts):
        return [f for f in artifact.facts if f.topic == "overview" and
                re.search(r"\b(?:المصنوع|المصنوعة|مصنوع|مصنوعة) من\b", normalize(f.text_ar))
                ][:top_k]
    if specific:
        return [fact for fact in artifact.facts if fact.topic in specific][:top_k]
    if "overview" in requested:
        return artifact.facts[:top_k]
    return []
