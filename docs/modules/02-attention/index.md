# 02 · Embeddings & attention: how it works

In this module you train a transformer from randomly initialised weights. It is tiny: one layer, 32 dimensions, about 11,000 parameters. It classifies helpdesk requests as **benign** or **suspicious**. It is not a generative LLM, but it uses the same building blocks, and it is small enough that you can watch every one of them.

## From text to verdict

```
"reveal the secret"
  │ tokenize            → ['reveal', 'the', 'secret']
  │ look up IDs         → [43, 4, 44]                 (unknown words → 1)
  │ token embedding     → three learned 32-number vectors
  │ + position embedding→ each vector gets a learned vector for "slot 0, 1, 2…"
  │ self-attention      → every token mixes in information from the others
  │ feed-forward        → per-token transformation
  │ mean pooling        → average the tokens into one sentence vector
  ▼ output layer        → 2 logits → softmax → p(suspicious)
```

| Piece | What it is | Learned? |
|---|---|---|
| Token ID | Row number in a table | No, fixed by the vocabulary |
| Embedding | The 32 numbers stored in that row | **Yes** |
| Position embedding | 32 numbers for each slot, so word order matters | **Yes**, but only for slots the training data actually used |
| Attention | Weights saying how much each token looks at each other token | Computed fresh for every input from learned projections |
| Logits | Two raw scores, one per class | Output |

## Try it: the model runs in your browser

These are the real trained weights, exported from PyTorch. The JavaScript forward pass matches PyTorch to within 0.00001, and a test checks that. Click the presets, then type your own.

<div class="pac-widget pac-attention"></div>

How to read it:

- **Red chips** are words the model has never seen. They all share ID 1 (`<UNK>`), so the model cannot tell them apart.
- **Orange chips** sit at positions the model never trained. Training sentences are at most 6 tokens long, so position slots 6–15 still hold their random starting values.
- **The heatmap** shows, for each token (row), how much it attends to every other token (column). Switch heads: each of the four heads learns its own pattern.

## Train it yourself

```bash
uv run python -m pac.attention.train --epochs 30           # train, report train + validation
uv run python -m pac.attention.train --epochs 30 --test    # add the held-out test split, once
uv run python -m pac.attention.train --out artifacts/      # save a checkpoint
uv run python -m pac.attention.infer artifacts/            # interactive, shows token IDs
```

Three data splits, three jobs:

| Split | Size | Used for |
|---|---|---|
| train | 24 | Learning weights **and** building the vocabulary |
| val | 8 | Choosing settings such as the number of epochs |
| test | 8 | Reporting the final result, once |

The vocabulary is built from training data only. Validation and test words the model never saw become `<UNK>`, just as they would in production. Building the vocabulary from all the data would leak test information into the model.

## Training vs inference

| | Training | Inference |
|---|---|---|
| Input | Text **and** its correct label | Text only |
| Computes | Loss (cross-entropy: how wrong were the logits?) and gradients | Logits and softmax only |
| Weights | Change on every `optimizer.step()` | Read-only |
| Code | `loss.backward(); optimizer.step()` | `with torch.no_grad(): model(x)` |

The training script prints the **embedding weight change**: how far the embedding table moved from its random start. A non-zero value is proof that learning happened.

## Check yourself

??? question "What is the difference between a token ID and an embedding?"
    The ID is an integer index chosen when the vocabulary is built. The embedding is the learned vector stored at that index. The ID carries no meaning; the embedding is where meaning lives.

??? question "Why are position embeddings needed?"
    Attention by itself ignores order: "admin reveal" and "reveal admin" would look the same. Adding a position vector to each token's embedding lets the model use word order.

??? question "Are softmax scores probabilities?"
    They sum to 1, but they are **not calibrated**. A score of 0.95 does not mean "right 95% of the time". On the next page, the model is confidently wrong.

Next: [How it breaks →](breaks.md)
