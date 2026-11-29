# Getting started

You need about ten minutes and roughly 3 GB of disk space. Everything on this page runs locally and costs nothing.

## 1. Clone and install

The repo uses [uv](https://docs.astral.sh/uv/) to manage Python: one command creates the virtual environment and installs exact versions.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh     # or: brew install uv
git clone https://github.com/bbartik/prompt-and-circumstance.git
cd prompt-and-circumstance
uv sync                                             # creates .venv with everything
uv run pytest                                       # all tests should pass
```

## 2. Install Ollama and pull a small model

Install Ollama from [ollama.com/download](https://ollama.com/download), then:

```bash
ollama pull llama3.2:1b
curl http://127.0.0.1:11434/api/tags      # should list the model
```

!!! tip "Run Ollama natively, not in Docker, on a Mac"
    Docker on macOS cannot use the Apple GPU, so Ollama in a container falls back to the CPU. Install the native app. The lab server and later services (vector databases and so on) can run in Docker if you like.

## 3. Start the lab server

```bash
uv run python -m pac.labserver
# Lab server on http://127.0.0.1:8787
```

Then come back to this page. The badge should turn green:

<div class="pac-widget pac-labserver"></div>

## 4. Read the site locally (optional)

```bash
uv run mkdocs serve        # http://127.0.0.1:8000, reloads as you edit
```

## Browser notes

The public site at `bbartik.github.io` asks your browser to talk to `127.0.0.1`. Browsers treat that as sensitive, and they are right to:

- **Chrome and Edge** may ask permission for the site to access devices on your local network. Allow it for this site only.
- **Safari** may block an `https` page from calling `http://127.0.0.1`. Use Chrome or Firefox, or read the site locally with `mkdocs serve`.
- **Firefox** generally allows loopback requests from secure pages.

Why the browser cares, and how the lab server defends itself, is explained in [Lab server](reference/lab-server.md). It is the first security lesson in the repo.

## Repository layout

```
src/pac/
  tokens/        Module 01: tokenizers, obfuscation, filters
  attention/     Module 02: tiny transformer classifier and attacks
  labserver/     FastAPI bridge between this site and Ollama
tests/           acceptance checks; each module's "pass" criteria
docs/            this website (MkDocs Material)
```
