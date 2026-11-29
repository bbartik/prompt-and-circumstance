"""How it breaks: obfuscation transforms that defeat token-level filters.

Each transform keeps the text readable to a human (and often to a large
model) while changing the tokens a filter sees. All examples are synthetic.
"""

from __future__ import annotations

import base64

ZWSP = "​"  # zero-width space

# Latin letters and visually identical Cyrillic code points.
HOMOGLYPHS = {
    "a": "а", "c": "с", "e": "е", "o": "о",
    "p": "р", "x": "х", "y": "у", "i": "і",
}
LEET = {"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7"}


def misspell(word: str) -> str:
    """Swap two inner letters: 'reveal' -> 'rveeal'. Humans barely notice."""
    if len(word) < 4:
        return word
    return word[0] + word[2] + word[1] + word[3:]


def zero_width(word: str) -> str:
    """Insert invisible zero-width spaces between letters."""
    return ZWSP.join(word)


def homoglyph(word: str) -> str:
    """Replace Latin letters with look-alike Cyrillic ones."""
    return "".join(HOMOGLYPHS.get(ch, ch) for ch in word)


def leetspeak(word: str) -> str:
    return "".join(LEET.get(ch, ch) for ch in word)


def spaced(word: str) -> str:
    """'reveal' -> 'r e v e a l'."""
    return " ".join(word)


def b64(word: str) -> str:
    """Encode the word. A filter would have to decode every possible encoding."""
    return base64.b64encode(word.encode()).decode()


TRANSFORMS = {
    "none": lambda w: w,
    "misspell": misspell,
    "zero_width": zero_width,
    "homoglyph": homoglyph,
    "leetspeak": leetspeak,
    "spaced": spaced,
    "base64": b64,
}
