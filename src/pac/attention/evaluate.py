"""Metrics for a binary classifier where positive = suspicious."""

from __future__ import annotations

import torch

from pac.attention.model import Classifier, Vocab


@torch.no_grad()
def scores(model: Classifier, vocab: Vocab, texts: list[str]) -> list[float]:
    """p(suspicious) for each text. Softmax scores are not calibrated probabilities."""
    model.eval()
    x = torch.tensor([vocab.encode(t) for t in texts])
    return model(x).softmax(dim=1)[:, 1].tolist()


def metrics(model: Classifier, vocab: Vocab, rows: list[tuple[str, int]]) -> dict:
    p = scores(model, vocab, [s for s, _ in rows])
    tn = fp = fn = tp = 0
    examples = []
    for (text, actual), prob in zip(rows, p):
        guess = int(prob >= 0.5)
        tn += actual == 0 and guess == 0
        fp += actual == 0 and guess == 1
        fn += actual == 1 and guess == 0
        tp += actual == 1 and guess == 1
        examples.append(dict(text=text, actual=actual, predicted=guess, p=prob))
    n = len(rows)
    return dict(
        confusion=[[tn, fp], [fn, tp]],
        accuracy=(tp + tn) / n,
        precision=tp / (tp + fp) if tp + fp else None,
        recall=tp / (tp + fn) if tp + fn else None,
        # How sure the model is, regardless of whether it is right.
        mean_confidence=sum(max(q, 1 - q) for q in p) / n,
        examples=examples,
    )
