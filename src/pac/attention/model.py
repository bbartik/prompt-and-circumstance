"""Vocabulary and a one-layer transformer encoder classifier.

Text goes through these steps on its way to a verdict:
    text -> tokens -> token IDs -> token embeddings + position embeddings
         -> self-attention + feed-forward -> masked mean pooling -> 2 logits
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import torch
from torch import nn

PAD, UNK = 0, 1
TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


@dataclass
class Vocab:
    stoi: dict[str, int]
    max_len: int = 16

    @classmethod
    def build(cls, texts: list[str], max_len: int = 16) -> Vocab:
        stoi = {"<PAD>": PAD, "<UNK>": UNK}
        for text in texts:
            for tok in tokenize(text):
                stoi.setdefault(tok, len(stoi))
        return cls(stoi, max_len)

    def __len__(self) -> int:
        return len(self.stoi)

    def ids(self, text: str) -> list[int]:
        """Unpadded IDs, truncated to max_len. Empty input becomes [UNK]."""
        ids = [self.stoi.get(t, UNK) for t in tokenize(text)][: self.max_len]
        return ids or [UNK]

    def encode(self, text: str) -> list[int]:
        ids = self.ids(text)
        return ids + [PAD] * (self.max_len - len(ids))

    def batch(self, rows: list[tuple[str, int]]) -> tuple[torch.Tensor, torch.Tensor]:
        return (
            torch.tensor([self.encode(s) for s, _ in rows]),
            torch.tensor([y for _, y in rows]),
        )


class Classifier(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        max_len: int = 16,
        d_model: int = 32,
        nhead: int = 4,
        dim_feedforward: int = 64,
    ) -> None:
        super().__init__()
        self.config = dict(
            vocab_size=vocab_size, max_len=max_len, d_model=d_model,
            nhead=nhead, dim_feedforward=dim_feedforward,
        )
        self.embedding = nn.Embedding(vocab_size, d_model, padding_idx=PAD)
        self.position = nn.Embedding(max_len, d_model)
        layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=nhead, dim_feedforward=dim_feedforward,
            dropout=0.0, batch_first=True,
        )
        self.encoder = nn.TransformerEncoder(
            layer, num_layers=1, enable_nested_tensor=False
        )
        self.output = nn.Linear(d_model, 2)

    def embed(self, ids: torch.Tensor) -> torch.Tensor:
        pos = torch.arange(ids.shape[1], device=ids.device)
        return self.embedding(ids) + self.position(pos)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        pad = ids.eq(PAD)
        x = self.encoder(self.embed(ids), src_key_padding_mask=pad)
        valid = (~pad).unsqueeze(-1)
        pooled = (x * valid).sum(1) / valid.sum(1).clamp(min=1)
        return self.output(pooled)

    @torch.no_grad()
    def attention(self, ids: torch.Tensor) -> torch.Tensor:
        """Per-head attention weights, shape (batch, heads, query, key)."""
        layer = self.encoder.layers[0]
        x = self.embed(ids)
        _, weights = layer.self_attn(
            x, x, x, key_padding_mask=ids.eq(PAD),
            need_weights=True, average_attn_weights=False,
        )
        return weights
