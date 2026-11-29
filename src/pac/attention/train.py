"""Train the classifier from random weights.

    uv run python -m pac.attention.train --epochs 30 --lr 0.003
    uv run python -m pac.attention.train --epochs 30 --out artifacts/

The vocabulary is built from the training split only, so validation and test
words the model never saw become <UNK>, just as they would in production.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import torch
from torch import nn

from pac.attention import data
from pac.attention.evaluate import metrics
from pac.attention.model import Classifier, Vocab, tokenize


@dataclass
class Result:
    model: Classifier
    vocab: Vocab
    losses: list[float]
    embedding_change: float
    max_train_len: int


def train(
    epochs: int = 30,
    lr: float = 0.003,
    seed: int = 42,
    rows: list[tuple[str, int]] | None = None,
    log=None,
) -> Result:
    rows = rows if rows is not None else data.TRAIN
    torch.manual_seed(seed)
    vocab = Vocab.build([s for s, _ in rows])
    model = Classifier(len(vocab), vocab.max_len)
    x, y = vocab.batch(rows)
    loss_fn = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    before = model.embedding.weight.detach().clone()

    losses = []
    for epoch in range(1, epochs + 1):
        model.train()
        optimizer.zero_grad()
        loss = loss_fn(model(x), y)   # compare logits with the true labels
        loss.backward()               # backpropagation: compute gradients
        optimizer.step()              # weights change here, and only here
        losses.append(loss.item())
        if log and (epoch == 1 or epoch % 5 == 0 or epoch == epochs):
            log(f"Epoch {epoch:3d}: loss={loss.item():.4f}")

    change = (model.embedding.weight.detach() - before).norm().item()
    max_train_len = max(len(tokenize(s)) for s, _ in rows)
    return Result(model, vocab, losses, change, max_train_len)


def save(result: Result, out: Path) -> str:
    """Save weights and metadata separately. Returns the weights' SHA-256."""
    out.mkdir(parents=True, exist_ok=True)
    weights = out / "classifier.pt"
    torch.save(result.model.state_dict(), weights)
    digest = hashlib.sha256(weights.read_bytes()).hexdigest()
    meta = dict(
        vocab=result.vocab.stoi, config=result.model.config,
        max_train_len=result.max_train_len, sha256=digest,
    )
    (out / "classifier.json").write_text(json.dumps(meta, indent=2))
    return digest


def load(out: Path) -> tuple[Classifier, Vocab]:
    """Verify the hash, then load with weights_only=True (no pickle code execution)."""
    meta = json.loads((out / "classifier.json").read_text())
    weights = out / "classifier.pt"
    if hashlib.sha256(weights.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("classifier.pt does not match the recorded SHA-256")
    model = Classifier(**meta["config"])
    model.load_state_dict(torch.load(weights, weights_only=True))
    model.eval()
    return model, Vocab(meta["vocab"], meta["config"]["max_len"])


def _fmt(v):
    return "undefined" if v is None else f"{v:.3f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--lr", type=float, default=0.003)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, help="directory to save the checkpoint")
    ap.add_argument("--test", action="store_true",
                    help="also report the held-out test split (do this once, at the end)")
    args = ap.parse_args()
    torch.set_num_threads(2)

    r = train(args.epochs, args.lr, args.seed, log=print)
    first = data.TRAIN[0][0]
    print(f"Vocabulary size: {len(r.vocab)}")
    print(f"Example tokens: {tokenize(first)} -> IDs {r.vocab.ids(first)}")
    print(f"Trainable parameters: {sum(p.numel() for p in r.model.parameters())}")
    print(f"Longest training sentence: {r.max_train_len} tokens "
          f"(position embeddings {r.max_train_len}..{r.vocab.max_len - 1} never train)")
    print(f"Embedding weight change: {r.embedding_change:.4f}")

    splits = [("train", data.TRAIN), ("val", data.VAL)]
    if args.test:
        splits.append(("test", data.TEST))
    for name, rows in splits:
        m = metrics(r.model, r.vocab, rows)
        print(f"\n[{name}] accuracy={m['accuracy']:.3f} precision={_fmt(m['precision'])} "
              f"recall={_fmt(m['recall'])} confidence={m['mean_confidence']:.3f}")
        print(f"[{name}] confusion [[TN, FP], [FN, TP]]: {m['confusion']}")
        if name != "train":
            for e in m["examples"]:
                flag = "" if e["actual"] == e["predicted"] else "  <-- wrong"
                print(f"  actual={e['actual']} predicted={e['predicted']} "
                      f"p(suspicious)={e['p']:.3f} | {e['text']}{flag}")

    if args.out:
        print(f"\nSaved {args.out / 'classifier.pt'} sha256={save(r, args.out)}")


if __name__ == "__main__":
    main()
