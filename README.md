# Prompt and Circumstance

**Learn how large language models work, why they break, and how to secure them, by building and attacking small ones yourself.**

📖 **Site:** https://bbartik.github.io/prompt-and-circumstance/

Every concept is covered in three parts: **how it works**, **how it breaks**, **how to secure it**. Each module has interactive pages, runnable code and tests that define what "done" means.

| # | Module | Status |
|---|---|---|
| 01 | Tokens: tokenizers, obfuscation, normalisation | ✅ |
| 02 | Embeddings & attention: a tiny transformer, trained and attacked | ✅ |
| 03–12 | Inference, system prompts, fine-tuning, RAG, agents, MCP, serving, supply chain, monitoring, threat modelling | Planned |

## Quick start

```bash
git clone https://github.com/bbartik/prompt-and-circumstance.git
cd prompt-and-circumstance
uv sync && uv run pytest

uv run python -m pac.tokens.experiment          # Module 01: filters vs obfuscation
uv run python -m pac.attention.train            # Module 02: train the classifier
uv run python -m pac.attention.attacks          # Module 02: attack it

ollama pull llama3.2:1b                         # optional: real models
uv run python -m pac.labserver                  # bridge for the website, 127.0.0.1:8787
uv run mkdocs serve                             # read the site locally
```

## Where things run

- **Browser:** tokenizer playground, filter-evasion demo, and the tiny transformer itself (exported weights, JavaScript forward pass tested against PyTorch)
- **Your machine:** Ollama plus the local lab server, for anything that needs a real model
- **Cloud GPU (optional):** fine-tuning modules

## Safety

This repository contains **intentionally vulnerable code** for learning. Run it locally with synthetic data only. See [SECURITY.md](SECURITY.md).

## License

MIT. Model weights are not included; models you pull with Ollama are covered by their own licenses.
