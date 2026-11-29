"""FastAPI lab server that sits between the website and Ollama.

A public website talking to a service on your laptop is a security problem
in its own right, so this server is also a lesson. It applies four controls:

1. Loopback only. It binds to 127.0.0.1 unless you explicitly opt out.
2. Host allowlist. It rejects requests whose Host header is not
   127.0.0.1 or localhost. This blocks DNS rebinding, where a malicious
   site points its own hostname at 127.0.0.1 to get around the browser's
   same-origin rules.
3. Origin allowlist. CORS only stops the browser from *reading* a response;
   the request still arrives and runs. So the server also refuses any
   request whose Origin is not on the list.
4. Narrow API. It exposes a few fixed operations with size caps. It is not
   a generic proxy to Ollama.

None of this is user authentication: any local process can still call it.
"""

from __future__ import annotations

import os

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from pac import __version__

OLLAMA_URL = os.environ.get("PAC_OLLAMA_URL", "http://127.0.0.1:11434")
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get(
        "PAC_ALLOWED_ORIGINS",
        "https://bbartik.github.io,http://127.0.0.1:8000,http://localhost:8000",
    ).split(",")
    if o.strip()
]
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "[::1]"}
MAX_TEXT = 4000

app = FastAPI(title="Prompt and Circumstance lab server", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    # Chrome's private/local network access checks: a public site asking to
    # reach 127.0.0.1 needs explicit consent from the local server.
    allow_private_network=True,
)


@app.middleware("http")
async def guard(request: Request, call_next):
    """Runs before CORS handling (it is the outermost middleware)."""
    host = request.headers.get("host", "").rsplit(":", 1)[0]
    if host not in ALLOWED_HOSTS:
        return JSONResponse({"detail": f"host {host!r} not allowed"}, status_code=400)
    origin = request.headers.get("origin")
    if origin is not None and origin not in ALLOWED_ORIGINS:
        return JSONResponse({"detail": f"origin {origin!r} not allowed"}, status_code=403)
    return await call_next(request)


async def ollama(method: str, path: str, **kwargs) -> dict:
    async with httpx.AsyncClient(base_url=OLLAMA_URL, timeout=120) as client:
        r = await client.request(method, path, **kwargs)
        r.raise_for_status()
        return r.json()


async def installed_models() -> list[str]:
    return [m["name"] for m in (await ollama("GET", "/api/tags")).get("models", [])]


@app.get("/health")
async def health() -> dict:
    try:
        models = await installed_models()
        status = dict(reachable=True, models=models)
    except (httpx.HTTPError, ValueError) as e:
        status = dict(reachable=False, error=type(e).__name__, models=[])
    return dict(status="ok", version=__version__, ollama=status)


class TokenCount(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT)
    model: str = "llama3.2:1b"


@app.post("/api/token-count")
async def token_count(body: TokenCount) -> dict:
    """Count tokens with the model's real tokenizer.

    Sends the text with raw=true (no chat template) and num_predict=1, then
    reads prompt_eval_count. The count can include a beginning-of-sequence
    token. If Ollama has the prompt cached it may report fewer tokens.
    """
    try:
        if body.model not in await installed_models():
            raise HTTPException(404, f"model {body.model!r} is not installed")
        r = await ollama("POST", "/api/generate", json=dict(
            model=body.model, prompt=body.text, raw=True, stream=False,
            options=dict(num_predict=1, temperature=0),
        ))
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Ollama request failed: {type(e).__name__}") from e
    return dict(model=body.model, tokens=r.get("prompt_eval_count"), characters=len(body.text))
