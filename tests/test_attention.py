"""Acceptance checks for Module 02: embeddings and attention."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import torch

from pac.attention import data
from pac.attention.evaluate import metrics
from pac.attention.model import UNK, Vocab
from pac.attention.train import load, save, train

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def trained():
    torch.set_num_threads(2)
    return train(epochs=30)


def test_vocab_is_fit_on_training_data_only(trained):
    held_out = {w for s, _ in data.VAL + data.TEST for w in s.split()}
    train_words = {w for s, _ in data.TRAIN for w in s.split()}
    unseen = held_out - train_words
    assert unseen and not unseen & trained.vocab.stoi.keys()


def test_unknown_words_map_to_unk():
    vocab = Vocab.build(["hello world"])
    assert vocab.ids("hello zebra") == [vocab.stoi["hello"], UNK]


def test_training_updates_weights_and_reduces_loss(trained):
    assert trained.embedding_change > 0
    assert trained.losses[-1] < trained.losses[0]


def test_untrained_rows_get_no_gradient():
    """The UNK embedding and positions past the longest sentence get zero gradient."""
    torch.manual_seed(0)
    r = train(epochs=0)
    x, y = r.vocab.batch(data.TRAIN)
    torch.nn.functional.cross_entropy(r.model(x), y).backward()
    assert r.model.embedding.weight.grad[UNK].abs().sum() == 0
    pos_grad = r.model.position.weight.grad
    assert pos_grad[: r.max_train_len].abs().sum() > 0
    assert pos_grad[r.max_train_len :].abs().sum() == 0


def test_metrics_are_consistent(trained):
    m = metrics(trained.model, trained.vocab, data.VAL)
    (tn, fp), (fn, tp) = m["confusion"]
    assert tn + fp + fn + tp == len(data.VAL)
    assert m["accuracy"] == (tp + tn) / len(data.VAL)


def test_checkpoint_round_trip_and_tamper_detection(trained, tmp_path):
    save(trained, tmp_path)
    model, vocab = load(tmp_path)
    x, _ = vocab.batch(data.VAL)
    trained.model.eval()
    assert torch.allclose(model(x), trained.model(x))
    with open(tmp_path / "classifier.pt", "ab") as f:
        f.write(b"tampered")
    with pytest.raises(ValueError, match="SHA-256"):
        load(tmp_path)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_browser_model_matches_pytorch():
    """The JavaScript forward pass must agree with PyTorch on the exported weights."""
    script = (
        "const tt=require('./docs/javascripts/tiny-transformer.js');"
        "const m=require('./docs/assets/attention/model.json');"
        "console.log(JSON.stringify(Object.keys(m.reference).map(t=>tt.run(m,t).p)))"
    )
    out = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True,
                         text=True, check=True).stdout
    model = json.loads((ROOT / "docs/assets/attention/model.json").read_text())
    for js, py in zip(json.loads(out), model["reference"].values()):
        assert abs(js - py) < 1e-4
