"""Vietnamese surface helpers without heavy dependencies: diacritics and casing."""
import random
import re
import unicodedata

_D = str.maketrans("đĐ", "dD")
_WORD = re.compile(r"[^\W\d_]+")


def strip_accents(text):
    """Remove tone marks and vowel diacritics, and map đ to d."""
    s = unicodedata.normalize("NFD", text.translate(_D))
    return unicodedata.normalize("NFC", "".join(c for c in s if not unicodedata.combining(c)))


def _accented(word):
    return any(c in "đĐ" or unicodedata.decomposition(c) for c in word if ord(c) > 127)


def strip_random(text, p=0.3, levels=(0.25, 0.5, 1.0), rng=random):
    """Augmentation: with probability p strip a random 25/50/100% of the words (ViSoBERT, Table 8)."""
    if rng.random() >= p:
        return text
    q = rng.choice(levels)
    return " ".join(strip_accents(w) if rng.random() < q else w for w in text.split(" "))


def accent_ratio(text):
    """Share of alphabetic words carrying a Vietnamese diacritic (0 when there are none)."""
    words = _WORD.findall(text)
    return sum(map(_accented, words)) / len(words) if words else 0.0


def upper_ratio(text):
    """Share of upper-case letters among letters, read on the case-preserving view."""
    letters = [c for c in text if c.isalpha()]
    return sum(c.isupper() for c in letters) / len(letters) if letters else 0.0
