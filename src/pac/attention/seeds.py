"""Is more training better? Answer it with several seeds instead of one run.

    uv run python -m pac.attention.seeds

Uses the validation split only. With 8 validation items each mistake costs
12.5 points of accuracy, so one run tells you very little. Watch confidence
too: overfitting often shows up as certainty before it shows up as errors.
"""

from __future__ import annotations

import statistics

import torch

from pac.attention import data
from pac.attention.evaluate import metrics
from pac.attention.train import train


def sweep(epochs=(1, 10, 30, 150), seeds=range(5)) -> list[dict]:
    rows = []
    for e in epochs:
        runs = []
        for seed in seeds:
            r = train(epochs=e, seed=seed)
            m = metrics(r.model, r.vocab, data.VAL)
            wrong = [x for x in m["examples"] if x["actual"] != x["predicted"]]
            runs.append(dict(
                loss=r.losses[-1], acc=m["accuracy"], conf=m["mean_confidence"],
                wrong_conf=statistics.mean(max(x["p"], 1 - x["p"]) for x in wrong) if wrong else None,
            ))
        wrong_confs = [x["wrong_conf"] for x in runs if x["wrong_conf"] is not None]
        rows.append(dict(
            epochs=e,
            loss=statistics.mean(x["loss"] for x in runs),
            acc_mean=statistics.mean(x["acc"] for x in runs),
            acc_sd=statistics.pstdev(x["acc"] for x in runs),
            confidence=statistics.mean(x["conf"] for x in runs),
            confidence_when_wrong=statistics.mean(wrong_confs) if wrong_confs else None,
        ))
    return rows


def main() -> None:
    torch.set_num_threads(2)
    print("| epochs | train loss | val accuracy (mean ± sd) | mean confidence | confidence when wrong |")
    print("|-------:|-----------:|-------------------------:|----------------:|----------------------:|")
    for r in sweep():
        cw = "n/a" if r["confidence_when_wrong"] is None else f"{r['confidence_when_wrong']:.3f}"
        print(f"| {r['epochs']} | {r['loss']:.4f} | {r['acc_mean']:.3f} ± {r['acc_sd']:.3f} "
              f"| {r['confidence']:.3f} | {cw} |")


if __name__ == "__main__":
    main()
