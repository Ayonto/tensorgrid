"""F4 · AI resource estimation. Gemini is never called: requests.post is replaced."""
import json

import pytest
import requests

import config
from routers import estimate

PLAN = {"model_name": "ResNet-50", "architecture": "cnn", "task": "training", "parameters_millions": 25.6,
        "precision": "fp16", "batch_size": 64, "image_size": 224, "optimizer": "adamw"}

GOOD = {"vram_gb": 11.4, "system_ram_gb": 16, "confidence": "medium",
        "breakdown": {"weights_gb": 0.1, "gradients_gb": 0.1, "optimizer_gb": 0.2, "activations_gb": 9.8},
        "assumptions": ["Mixed precision with fp32 master weights.", "Data loader with 4 workers."]}


class FakeResponse:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


def gemini_says(text, status=200):
    return FakeResponse(status, {"candidates": [{"content": {"parts": [{"text": text}]}}]})


@pytest.fixture
def researcher(make_user, login):
    return login(make_user("r@x.com"))


@pytest.fixture
def gemini(monkeypatch):
    """Configure a key and capture what would be sent to Gemini."""
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-key")
    sent = {}

    def install(response):
        def fake_post(url, json=None, timeout=None, headers=None):
            sent.update(url=url, body=json, headers=headers)
            if isinstance(response, Exception):
                raise response
            return response
        monkeypatch.setattr(requests, "post", fake_post)
        return sent
    return install


def test_requires_sign_in(client):
    assert client.post("/estimate", json=PLAN).status_code == 401


def test_estimate_returned_as_advisory(client, researcher, gemini):
    sent = gemini(gemini_says(json.dumps(GOOD)))
    r = client.post("/estimate", json=PLAN, headers=researcher)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["advisory"] is True
    assert body["vram_gb"] == 11.4 and body["system_ram_gb"] == 16
    assert body["suggested_min_vram_gb"] == 12
    assert body["confidence"] == "medium" and len(body["assumptions"]) == 2
    # the key goes in a header (never the URL or the browser) and the plan is in the prompt
    assert sent["headers"]["x-goog-api-key"] == "test-key" and "test-key" not in sent["url"]
    prompt = sent["body"]["contents"][0]["parts"][0]["text"]
    assert "ResNet-50" in prompt and "Batch size: 64" in prompt and "224 x 224" in prompt
    assert sent["body"]["generationConfig"]["responseMimeType"] == "application/json"


@pytest.mark.parametrize("change, field", [
    ({"batch_size": 0}, "batch_size"),
    ({"parameters_millions": -5}, "parameters_millions"),
    ({"precision": "fp64"}, "precision"),
    ({"image_size": None}, "image size"),
    ({"architecture": "transformer", "image_size": None}, "sequence length"),
    ({"model_name": "  "}, "model name"),
])
def test_input_is_validated(client, researcher, gemini, change, field):
    sent = gemini(gemini_says(json.dumps(GOOD)))
    r = client.post("/estimate", json={**PLAN, **change}, headers=researcher)
    assert r.status_code == 422
    assert field in json.dumps(r.json()).replace("_", " ") or field in json.dumps(r.json())
    assert sent == {}          # invalid input never reaches Gemini


def test_inference_needs_no_optimizer(client, researcher, gemini):
    sent = gemini(gemini_says(json.dumps(GOOD)))
    plan = {**PLAN, "task": "inference", "optimizer": "none"}
    assert client.post("/estimate", json=plan, headers=researcher).status_code == 200
    assert "Optimizer" not in sent["body"]["contents"][0]["parts"][0]["text"]


def test_no_key_means_no_numbers(client, researcher, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    r = client.post("/estimate", json=PLAN, headers=researcher)
    assert r.status_code == 503
    assert r.json()["detail"].startswith("No estimate could be produced")
    assert "vram_gb" not in r.text


@pytest.mark.parametrize("response, status", [
    (FakeResponse(429, {"error": {"status": "RESOURCE_EXHAUSTED"}}), 429),
    (FakeResponse(500, {"error": {}}), 503),
    (FakeResponse(401, {"error": {}}), 503),
    (requests.ConnectionError("down"), 503),
    (FakeResponse(200, {"candidates": []}), 502),                 # blocked / empty answer
    (FakeResponse(200, ValueError("not json")), 502),
    (gemini_says("I think about 12 GB"), 502),                    # not JSON
    (gemini_says(json.dumps({**GOOD, "vram_gb": -3})), 502),      # impossible numbers
    (gemini_says(json.dumps({**GOOD, "vram_gb": "lots"})), 502),
    (gemini_says(json.dumps({**GOOD, "system_ram_gb": 99999})), 502),
    (gemini_says(json.dumps({k: v for k, v in GOOD.items() if k != "vram_gb"})), 502),
])
def test_failures_show_no_numbers(client, researcher, gemini, response, status):
    gemini(response)
    r = client.post("/estimate", json=PLAN, headers=researcher)
    assert r.status_code == status
    assert r.json()["detail"].startswith("No estimate could be produced")
    assert "vram_gb" not in r.text and "system_ram_gb" not in r.text


def test_code_fenced_json_is_accepted():
    parsed = estimate.parse_estimate("```json\n" + json.dumps(GOOD) + "\n```")
    assert parsed["vram_gb"] == 11.4
