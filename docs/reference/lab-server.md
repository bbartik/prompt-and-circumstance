# Lab server

The lab server is a small FastAPI app on your machine. It lets pages on this website reach models running locally. It is also the repo's first security lesson: **a public website talking to a service on your laptop is an attack surface.**

```bash
uv run python -m pac.labserver          # http://127.0.0.1:8787
```

<div class="pac-widget pac-labserver"></div>

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Server version, whether Ollama is reachable, installed models |
| `POST` | `/api/token-count` | `{"text": "...", "model": "llama3.2:1b"}` → real token count from Ollama |

Later modules add endpoints (injection targets, RAG, agents). Each is a fixed operation with size caps, never a general-purpose proxy.

## The threat

Ollama, like many local dev servers, listens on `127.0.0.1` with **no authentication**. "Only reachable from this machine" sounds safe until you remember that your browser runs on this machine and executes code from every site you visit.

| Attack | How it works | Defence in `app.py` |
|---|---|---|
| **Cross-site request** | Any page you visit runs `fetch("http://127.0.0.1:8787/…")` | **Origin allowlist.** CORS only stops the attacker *reading* the response; the request still arrives and runs. So the server rejects unknown origins with `403` before doing any work. |
| **DNS rebinding** | Attacker's domain first resolves to their server, then to `127.0.0.1`. The browser now thinks your local service is "same origin" as the attacker's page. | **Host allowlist.** Requests must say `Host: 127.0.0.1` or `localhost`. A rebinding request carries the attacker's hostname and gets `400`. |
| **LAN exposure** | Service binds to `0.0.0.0`; anyone on the network can call it | **Loopback only.** The launcher refuses non-loopback addresses unless you pass `--allow-remote`. |
| **Abuse of a generic proxy** | An open proxy to Ollama allows pulling models, deleting models, unlimited generation | **Narrow API.** Fixed operations, a model allowlist and input size caps |

Chrome and Edge additionally run **local network access** checks: a public site must get permission to reach `127.0.0.1`, and the local server must explicitly opt in. The server does this with `allow_private_network=True`, which answers the browser's preflight check.

!!! note "What this does *not* do"
    None of these controls is **user authentication**. Any process on your machine can still call the lab server, and so can Ollama itself on port 11434. Loopback binding limits *where* requests come from, not *who* sends them. Module 09 (serving) adds real authentication.

## Configuration

| Variable | Default |
|---|---|
| `PAC_OLLAMA_URL` | `http://127.0.0.1:11434` |
| `PAC_ALLOWED_ORIGINS` | `https://bbartik.github.io,http://127.0.0.1:8000,http://localhost:8000` |

If you fork the repo and host your own copy of the site, add your Pages origin to `PAC_ALLOWED_ORIGINS`.

## Tests

```bash
uv run pytest tests/test_labserver.py -v
```

Every defence above has a test: rebinding host rejected, unknown origin rejected (not just unreadable), allowed origin gets CORS headers, the local network preflight succeeds, and oversized input is refused.
