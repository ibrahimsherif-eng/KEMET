"""Conservative exact commands; ambiguous questions still use grounded text generation."""
from heritage_ai.nlp.pipeline import tokenize

COMMANDS = {
    "greet": ("hello", "hi", "مرحبا", "اهلا", "hey kemet", "hello kemet", "hi kemet",
              "يا كيمت", "اهلا كيمت", "اهلا يا كيمت", "مرحبا كيمت", "ازيك يا كيمت"),
    "help": ("help", "مساعدة"),
    "next": ("next", "next artifact", "التالي", "القطعة التالية"),
    "previous": ("previous", "previous artifact", "السابق", "القطعة السابقة"),
    "repeat": ("repeat", "كرر", "عيد"),
    "pause": ("stop", "pause", "وقف", "وقف المحادثة"),
    "identify": ("open camera", "identify", "افتح الكاميرا"),
}


def detect_command(text: str) -> str | None:
    normalized = tokenize(text)
    return next((command for command, phrases in COMMANDS.items()
                 if any(normalized == tokenize(phrase) for phrase in phrases)), None)
