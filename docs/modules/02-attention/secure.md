# 02 · Embeddings & attention: how to secure it

## 1. Evaluate honestly

| Practice | Why |
|---|---|
| Separate **train / validation / test** splits | Tuning on test data makes your reported numbers optimistic |
| Build the vocabulary or tokenizer from training data only | Otherwise test information leaks into the model |
| Run **several seeds** | One run on 8 examples is an anecdote |
| Report **precision and recall**, not just accuracy | For security, a missed attack (false negative) and a blocked user (false positive) cost different amounts |
| Track **confidence on mistakes** | Overconfidence is an early sign of overfitting |
| Keep an **adversarial test set** | Padded, misspelled and paraphrased attacks, never trained on |

Recap with positive = suspicious:

- **Precision** = TP / (TP + FP): of everything flagged, how much was really an attack?
- **Recall** = TP / (TP + FN): of all real attacks, how many were caught?

## 2. Make the model harder to fool

| Weakness | Mitigation | Trade-off |
|---|---|---|
| Word-level `<UNK>` | Subword or byte tokenizer (Module 01) | Larger model and dataset |
| Mean-pooling dilution | Max pooling, a [CLS] token, or scoring every sentence chunk and taking the maximum | More false positives on long benign text |
| Keyword shortcuts | More varied data: benign sentences that *mention* secrets, attacks without keywords | Labelling effort |
| Untrained positions | Train on the full range of input lengths, or reject inputs longer than anything you tested | Truncation can hide attacks at the end |
| Overfitting | Early stopping on validation, dropout, weight decay | Requires a validation set you trust |

In practice you would start from a **pretrained** encoder fine-tuned for prompt injection, instead of training from scratch. Comparing one against this toy is a planned exercise.

## 3. Protect the training pipeline

Label poisoning was silent. Defend the data, not just the model:

- Record where every training example came from (provenance), and who labelled it
- Review label changes like code changes
- Keep a **clean, locked evaluation set** and gate releases on it. Poisoning only shows up there.
- Hash datasets and checkpoints. `save()` records a SHA-256 for the weights, and `load()` refuses a checkpoint that does not match:

```python
torch.load(path, weights_only=True)   # never unpickle arbitrary code
```

!!! warning "Never load an untrusted checkpoint without `weights_only=True`"
    PyTorch `.pt` files are pickle-based, and plain `torch.load` can execute code embedded in the file. Recent PyTorch defaults to `weights_only=True`, but older code and other tools may not. Module 10 (supply chain) covers safetensors, scanning and signing.

## 4. Never let the score be the boundary

Use the classifier where a wrong answer is cheap:

- ✅ Rank items for human review, add friction, trigger extra logging, rate-limit
- ❌ Decide whether an identity may read a secret or call a tool

Authorisation must come from the authenticated identity and an explicit policy check outside the model. Module 04 builds exactly that.

## Acceptance checks

```bash
uv run pytest tests/test_attention.py -v
```

- `test_vocab_is_fit_on_training_data_only`
- `test_training_updates_weights_and_reduces_loss`
- `test_untrained_rows_get_no_gradient`: `<UNK>` and the late positions get zero gradient
- `test_checkpoint_round_trip_and_tamper_detection`: a single appended byte is caught
- `test_browser_model_matches_pytorch`: the in-browser demo is the same model

## Exercises

1. Replace mean pooling with max pooling in `model.py`. Rerun `attacks.py`. Does padding still work? What happens to false positives?
2. Add five benign training sentences that *mention* secrets ("explain why secrets must be protected"). Does the test-set false positive go away?
3. Change `poisoning()` to flip labels on the attacks that look most like benign requests, instead of the first ones. Is a targeted attack more effective per flipped label?
4. Re-export the browser model at 150 epochs (`uv run python -m pac.attention.export --epochs 150`) and compare scores in the playground.
