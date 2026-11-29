"""Acceptance checks for the lab server's network controls."""

import httpx
import pytest
from fastapi.testclient import TestClient

from pac.labserver import app as appmod

LOCAL = "http://127.0.0.1:8787"
SITE = "https://bbartik.github.io"


@pytest.fixture
def client(monkeypatch):
    async def fake_ollama(method, path, **kwargs):
        if path == "/api/tags":
            return {"models": [{"name": "llama3.2:1b"}]}
        if path == "/api/generate":
            assert kwargs["json"]["raw"] is True
            return {"prompt_eval_count": 7}
        raise AssertionError(path)

    monkeypatch.setattr(appmod, "ollama", fake_ollama)
    return TestClient(appmod.app, base_url=LOCAL)


def test_health_reports_models(client):
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["ollama"] == {"reachable": True, "models": ["llama3.2:1b"]}


def test_health_survives_ollama_down(monkeypatch):
    async def down(*a, **k):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(appmod, "ollama", down)
    body = TestClient(appmod.app, base_url=LOCAL).get("/health").json()
    assert body["ollama"]["reachable"] is False


def test_dns_rebinding_host_is_rejected(client):
    r = client.get("/health", headers={"host": "attacker.example:8787"})
    assert r.status_code == 400


def test_unknown_origin_is_rejected_not_just_unreadable(client):
    r = client.post("/api/token-count", json={"text": "hi"},
                    headers={"origin": "https://evil.example"})
    assert r.status_code == 403


def test_allowed_origin_gets_cors_header(client):
    r = client.get("/health", headers={"origin": SITE})
    assert r.headers["access-control-allow-origin"] == SITE


def test_private_network_preflight(client):
    r = client.options("/api/token-count", headers={
        "origin": SITE,
        "access-control-request-method": "POST",
        "access-control-request-headers": "content-type",
        "access-control-request-private-network": "true",
    })
    assert r.status_code == 200
    assert r.headers["access-control-allow-private-network"] == "true"


def test_token_count(client):
    r = client.post("/api/token-count", json={"text": "hello world"})
    assert r.json() == {"model": "llama3.2:1b", "tokens": 7, "characters": 11}


def test_token_count_rejects_unknown_model_and_oversize_text(client):
    assert client.post("/api/token-count", json={"text": "x", "model": "nope"}).status_code == 404
    assert client.post("/api/token-count", json={"text": "x" * 5000}).status_code == 422
