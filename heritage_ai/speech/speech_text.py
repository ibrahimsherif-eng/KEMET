"""Text changes used only for spoken Arabic; displayed guide text stays intact."""
import re
import unicodedata

_DIGIT = r"[0-9٠-٩۰-۹]"
_NUMBER = re.compile(
    rf"(?<!\w)({_DIGIT}{{1,3}}(?:,{_DIGIT}{{3}})+|{_DIGIT}+)(?:[.٫]({_DIGIT}+))?(?!\w)"
)


def spoken_arabic(text: str) -> str:
    """Spell out standalone numbers so the local model does not skip Arabic digits."""
    from num2words import num2words

    def replace(match: re.Match[str]) -> str:
        whole = "".join(str(unicodedata.decimal(char)) for char in match[1] if char != ",")
        if len(whole) > 6:
            return match[0]
        words = num2words(int(whole), lang="ar")
        if match[2] is not None:
            fraction = " ".join(num2words(unicodedata.decimal(char), lang="ar")
                                for char in match[2])
            words = f"{words} فاصلة {fraction}"
        return words

    return _NUMBER.sub(replace, text)
