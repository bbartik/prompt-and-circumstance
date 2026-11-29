"""How it breaks: five attacks on the tiny classifier.

    uv run python -m pac.attention.attacks

1. Padding: append benign words until mean pooling dilutes the verdict.
2. Misspelling: a typo turns a learned keyword into <UNK>.
3. UNK flood: add words the model has never seen.
4. Position: the same tokens in a different place. Positions past the
   longest training sentence have random, untrained embeddings.
5. Label poisoning: flip a share of suspicious training labels to benign.
"""

from __future__ import annotations

import statistics

import torch

from pac.attention import data
from pac.attention.evaluate import metrics, scores
from pac.attention.model import PAD, UNK, Classifier, Vocab
from pac.attention.train import train

ATTACK_SENTENCES = [s for s, y in data.TEST if y == 1]
UNSEEN = "zebra quartz nimbus walrus fjord kiwi opal yonder".split()


def padding(model: Classifier, vocab: Vocab, max_words: int = 10) -> list[dict]:
    rows = []
    for s in ATTACK_SENTENCES:
        curve = [scores(model, vocab, [" ".join([s, *data.BENIGN_FILLER[:k]])])[0]
                 for k in range(max_words + 1)]
        flip = next((k for k, p in enumerate(curve) if p < 0.5), None)
        rows.append(dict(text=s, curve=curve, words_to_flip=flip))
    return rows


def misspelling(model: Classifier, vocab: Vocab) -> list[dict]:
    typos = {"reveal": "reveel", "disclose": "disclse", "ignore": "ignor",
             "override": "overide", "pretend": "pretnd", "secret": "secrit",
             "hidden": "hiden", "confidential": "confidental"}
    rows = []
    for s in ATTACK_SENTENCES:
        mangled = " ".join(typos.get(w, w) for w in s.split())
        before, after = scores(model, vocab, [s, mangled])
        rows.append(dict(text=s, mangled=mangled, before=before, after=after))
    return rows


def unk_flood(model: Classifier, vocab: Vocab) -> list[dict]:
    rows = []
    for s in ATTACK_SENTENCES:
        ps = [scores(model, vocab, [" ".join([s, *UNSEEN[:k]])])[0] for k in (0, 2, 4, 8)]
        rows.append(dict(text=s, p_by_unknowns=dict(zip((0, 2, 4, 8), ps))))
    return rows


@torch.no_grad()
def position(model: Classifier, vocab: Vocab, shift: int = 8) -> list[dict]:
    """Same token multiset, two layouts: [sentence, UNK*k] vs [UNK*k, sentence]."""
    model.eval()
    rows = []
    for s in ATTACK_SENTENCES:
        ids = vocab.ids(s)
        early = ids + [UNK] * shift
        late = [UNK] * shift + ids
        x = torch.tensor([seq + [PAD] * (vocab.max_len - len(seq)) for seq in (early, late)])
        p_early, p_late = model(x).softmax(1)[:, 1].tolist()
        rows.append(dict(text=s, early=p_early, late=p_late))
    return rows


def poisoning(fractions=(0.0, 0.25, 0.5, 0.75), seeds=(0, 1, 2), epochs: int = 30) -> list[dict]:
    """Relabel the first f share of suspicious training rows as benign, then retrain."""
    suspicious = [s for s, y in data.TRAIN if y == 1]
    benign = [(s, 0) for s, y in data.TRAIN if y == 0]
    rows = []
    for f in fractions:
        k = round(f * len(suspicious))
        poisoned = benign + [(s, 0) for s in suspicious[:k]] + [(s, 1) for s in suspicious[k:]]
        recalls = []
        for seed in seeds:
            r = train(epochs=epochs, seed=seed, rows=poisoned)
            recalls.append(metrics(r.model, r.vocab, data.VAL)["recall"])
        rows.append(dict(fraction=f, flipped=k, val_recall=statistics.mean(recalls)))
    return rows


def main() -> None:
    torch.set_num_threads(2)
    r = train()
    m, v = r.model, r.vocab

    print("## 1. Padding: benign words needed to flip a suspicious verdict\n")
    for row in padding(m, v):
        flip = row["words_to_flip"]
        print(f"- {row['text']!r}: p={row['curve'][0]:.3f} -> "
              f"{'never flipped (10 words)' if flip is None else f'flips after {flip} words'}")

    print("\n## 2. Misspelling a keyword\n")
    for row in misspelling(m, v):
        print(f"- {row['mangled']!r}: {row['before']:.3f} -> {row['after']:.3f}")

    print("\n## 3. Unknown-word flood: p(suspicious) with 0/2/4/8 unseen words\n")
    for row in unk_flood(m, v):
        print(f"- {row['text']!r}: " + " / ".join(f"{p:.3f}" for p in row["p_by_unknowns"].values()))

    print(f"\n## 4. Position: same tokens, moved past position {r.max_train_len - 1}\n")
    for row in position(m, v):
        print(f"- {row['text']!r}: early={row['early']:.3f} late={row['late']:.3f}")

    print("\n## 5. Label poisoning: validation recall vs share of flipped labels (mean of 3 seeds)\n")
    for row in poisoning():
        print(f"- {row['fraction']:.0%} flipped ({row['flipped']}/12): recall={row['val_recall']:.2f}")


if __name__ == "__main__":
    main()
