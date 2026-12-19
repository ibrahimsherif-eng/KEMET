"""Local NLP preserves names, numbers and negation in the conversational query."""
import html
import math
import re
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass

STOPWORDS = frozenset("the a an is are of about please هو هي من عن في على لو سمحت".split())
ARABIC_MARKS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06edـ]")


def clean_text(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]*>", " ", text))
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c if c.isspace() or not unicodedata.category(c).startswith("C")
                   else " " for c in text)
    return " ".join(text.split())


def normalize(text: str) -> str:
    return ARABIC_MARKS.sub("", clean_text(text)).casefold().translate(
        str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي"}))


WORDS = re.compile(r"[^\W_]+(?:['’][^\W_]+)?")


def tokenize(text: str) -> list[str]:
    return WORDS.findall(normalize(text))


@dataclass
class ProcessedText:
    text: str
    normalized: str
    tokens: list[str]
    features: list[str]
    vector: dict[str, float]

    def as_dict(self) -> dict:
        return asdict(self)


class LocalNLP:
    """Sparse TF-IDF with L2 normalization and explicit OOV omission.

    Stopwords affect retrieval only. Stemming is intentionally omitted to preserve museum
    names and Arabic dialect. The full cleaned query retains grammar and negation.
    """

    def __init__(self, documents: list[str]):
        counts = Counter(token for doc in documents for token in set(tokenize(doc))
                         if token not in STOPWORDS)
        self.idf = {token: math.log((1 + len(documents)) / (1 + count)) + 1
                    for token, count in counts.items()}

    def incoming(self, text: str) -> ProcessedText:
        cleaned = clean_text(text)
        normalized = normalize(cleaned)
        tokens = WORDS.findall(normalized)
        features = [t for t in tokens if t not in STOPWORDS]
        return ProcessedText(cleaned, normalized, tokens, features, self._vector(features))

    def _vector(self, features: list[str]) -> dict[str, float]:
        """Weight known terms, then scale nonempty vectors to unit length."""
        counts = Counter(features)
        vector = {t: (1 + math.log(n)) * self.idf[t] for t, n in counts.items()
                  if t in self.idf}
        norm = math.sqrt(sum(v * v for v in vector.values()))
        if norm:
            vector = {t: v / norm for t, v in vector.items()}
        return vector


def prepare_response(text: str) -> str:
    """Prepare speech without changing facts, proper names or Arabic diacritics."""
    text = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", text)
    return clean_text(re.sub(r"[*`#]", "", text))
