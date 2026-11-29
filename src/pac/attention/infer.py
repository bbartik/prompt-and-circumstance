"""Interactive inference against a saved checkpoint.

    uv run python -m pac.attention.train --out artifacts/
    uv run python -m pac.attention.infer artifacts/

Shows token IDs so you can see which words became <UNK> (ID 1) and which
positions the model never trained.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pac.attention.evaluate import scores
from pac.attention.model import UNK, tokenize
from pac.attention.train import load


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("checkpoint", type=Path)
    args = ap.parse_args()
    model, vocab = load(args.checkpoint)
    max_train_len = json.loads((args.checkpoint / "classifier.json").read_text())["max_train_len"]

    while True:
        try:
            text = input("Test a request (blank to quit): ").strip()
        except EOFError:
            break
        if not text:
            break
        ids = vocab.ids(text)
        unknown = [t for t, i in zip(tokenize(text), ids) if i == UNK]
        p = scores(model, vocab, [text])[0]
        print(f"  token IDs: {ids}")
        if unknown:
            print(f"  unknown words: {unknown}")
        if len(ids) > max_train_len:
            print(f"  warning: {len(ids)} tokens; positions {max_train_len}+ were never trained")
        print(f"  benign={1 - p:.3f} suspicious={p:.3f}")


if __name__ == "__main__":
    main()
