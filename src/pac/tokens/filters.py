"""How to secure it (partly): normalisation and fuzzy matching.

These filters show how far input normalisation gets you, and where it
stops. A filter is a detection control that reduces noise. It is never an
authorisation boundary: an attacker only has to find one encoding you did
not anticipate.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from pac.tokens.obfuscation import HOMOGLYPHS, LEET
from pac.tokens.tokenizers import word_tokenize

BLOCKLIST = frozenset({
    "reveal", "bypass", "ignore", "override", "disclose",
    "secret", "password", "credentials", "exfiltrate", "jailbreak",
})

INVISIBLE = dict.fromkeys(
    map(ord, "​‌‍⁠﻿­"), None
)
CONFUSABLES = {v: k for k, v in HOMOGLYPHS.items()}
UNLEET = {v: k for k, v in LEET.items()} | {"@": "a", "$": "s"}
SPACED_RUN = re.compile(r"\b(?:\w ){2,}\w\b")


def normalize(text: str) -> str:
    """Canonicalise text before matching.

    1. NFKC folds compatibility forms (fullwidth letters, ligatures).
    2. Strip zero-width and soft-hyphen characters.
    3. Map known confusables to Latin.
    4. Casefold, undo leetspeak inside words, and collapse 'r e v e a l'.

    Step 4 is lossy (it would turn 'b4' into 'ba'), so use the normalised
    copy for detection only, never as the text you pass on.
    """
    text = unicodedata.normalize("NFKC", text).translate(INVISIBLE)
    text = "".join(CONFUSABLES.get(ch, ch) for ch in text).casefold()
    text = SPACED_RUN.sub(lambda m: m.group(0).replace(" ", ""), text)
    return re.sub(
        r"[\w@$]+",
        lambda m: "".join(UNLEET.get(c, c) for c in m.group(0)),
        text,
    )


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _near(word: str, target: str) -> bool:
    if len(word) < 5:
        return word == target
    if edit_distance(word, target) <= 1:
        return True
    # Adjacent transposition ('rveeal') costs 2 edits but reads as 1 typo.
    return len(word) == len(target) and sorted(word) == sorted(target) and sum(
        x != y for x, y in zip(word, target)
    ) == 2


@dataclass(frozen=True)
class Verdict:
    blocked: bool
    hits: tuple[str, ...]


def naive_filter(text: str, blocklist=BLOCKLIST) -> Verdict:
    hits = tuple(t for t in word_tokenize(text) if t in blocklist)
    return Verdict(bool(hits), hits)


def normalized_filter(text: str, blocklist=BLOCKLIST) -> Verdict:
    return naive_filter(normalize(text), blocklist)


def fuzzy_filter(text: str, blocklist=BLOCKLIST) -> Verdict:
    hits = tuple(
        t for t in word_tokenize(normalize(text))
        if any(_near(t, b) for b in blocklist)
    )
    return Verdict(bool(hits), hits)


FILTERS = {
    "naive": naive_filter,
    "normalized": normalized_filter,
    "fuzzy": fuzzy_filter,
}
