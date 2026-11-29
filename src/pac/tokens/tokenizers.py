"""Three ways to turn text into tokens: words, characters and byte-pair encoding.

Real LLMs use subword tokenizers (BPE, WordPiece, SentencePiece/Unigram). The
toy BPE here follows the original algorithm (Sennrich et al., 2016): start from
characters and repeatedly merge the most frequent adjacent pair. It works on
characters rather than bytes to keep the output readable; production
tokenizers such as GPT-2's run BPE over UTF-8 bytes so that no input is ever
"unknown".
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

WORD_RE = re.compile(r"[a-z0-9]+")
PRETOKEN_RE = re.compile(r"\w+|[^\w\s]")
END = "</w>"  # marks the end of a word so "is" in "this" differs from "is"


def word_tokenize(text: str) -> list[str]:
    """Lowercase word tokens. Anything outside [a-z0-9] is dropped."""
    return WORD_RE.findall(text.lower())


def char_tokenize(text: str) -> list[str]:
    """One token per Unicode code point, including spaces."""
    return list(text)


def _merge(symbols: list[str], pair: tuple[str, str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(symbols):
        if i < len(symbols) - 1 and (symbols[i], symbols[i + 1]) == pair:
            out.append(symbols[i] + symbols[i + 1])
            i += 2
        else:
            out.append(symbols[i])
            i += 1
    return out


@dataclass
class BPE:
    """A minimal, readable byte-pair-encoding tokenizer."""

    merges: list[tuple[str, str]] = field(default_factory=list)

    @property
    def ranks(self) -> dict[tuple[str, str], int]:
        return {pair: rank for rank, pair in enumerate(self.merges)}

    @classmethod
    def train(cls, corpus: list[str], num_merges: int) -> BPE:
        words = Counter(
            w for line in corpus for w in PRETOKEN_RE.findall(line.lower())
        )
        splits = {w: list(w) + [END] for w in words}
        merges: list[tuple[str, str]] = []
        for _ in range(num_merges):
            pairs: Counter[tuple[str, str]] = Counter()
            for w, freq in words.items():
                symbols = splits[w]
                for a, b in zip(symbols, symbols[1:]):
                    pairs[(a, b)] += freq
            if not pairs:
                break
            best, count = pairs.most_common(1)[0]
            if count < 2:  # merging a pair seen once only memorises the corpus
                break
            merges.append(best)
            splits = {w: _merge(s, best) for w, s in splits.items()}
        return cls(merges)

    def encode_word(self, word: str) -> list[str]:
        ranks = self.ranks
        symbols = list(word) + [END]
        while len(symbols) > 1:
            candidates = [
                (ranks[p], p) for p in zip(symbols, symbols[1:]) if p in ranks
            ]
            if not candidates:
                break
            _, best = min(candidates)
            symbols = _merge(symbols, best)
        return symbols

    def encode(self, text: str) -> list[str]:
        return [
            tok
            for w in PRETOKEN_RE.findall(text.lower())
            for tok in self.encode_word(w)
        ]

    @staticmethod
    def decode(tokens: list[str]) -> str:
        return "".join(tokens).replace(END, " ").strip()
