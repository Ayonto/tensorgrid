"""F4 · AI Based Resource Estimation  (Member-1)

The researcher describes the run they are planning (model, size, precision,
batch size, …). Gemini estimates the GPU VRAM and system RAM it needs; the
answer is checked here before it reaches the browser and is always advisory.
When no usable estimate comes back (service down, quota reached, nonsense
numbers) the request fails with a clear message and no numbers at all.

The Gemini API key stays on the server (GEMINI_API_KEY in backend/.env).
"""
import json
import math

import requests
from fastapi import APIRouter, Depends, HTTPException

import config
from deps import get_current_user
from models import User
from schemas import EstimateOut, EstimateRequest

router = APIRouter(prefix="/estimate", tags=["F4 · Resource Estimation"])

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TIMEOUT_SECONDS = 40
MAX_VRAM_GB = 4096        # anything above this is not a believable single-run estimate
MAX_RAM_GB = 8192

NO_ESTIMATE = "No estimate could be produced"

LABELS = {
    "training": "training from scratch", "fine_tuning": "full fine-tuning",
    "lora": "LoRA / adapter fine-tuning", "inference": "inference only",
}

INSTRUCTIONS = """You estimate the memory a machine-learning run needs on ONE GPU.
Work it out from the numbers given: weights (parameters x bytes per parameter for the
precision), gradients and optimizer state when training (Adam/AdamW keep two extra values
per trainable parameter, usually in fp32), and activations (they grow with batch size and
sequence length / image size; gradient checkpointing reduces them). For LoRA only a small
fraction of parameters is trainable. Add the CUDA context and framework overhead.
System RAM is host memory for loading the model, the data pipeline and the framework.

Reply with JSON only, exactly this shape (numbers in gigabytes, one decimal):
{"vram_gb": number, "system_ram_gb": number,
 "breakdown": {"weights_gb": number, "gradients_gb": number, "optimizer_gb": number, "activations_gb": number},
 "confidence": "low" | "medium" | "high",
 "assumptions": [up to 4 short sentences, each under 140 characters]}
Use 0 for parts that do not apply. Never add text outside the JSON."""


class EstimateUnavailable(Exception):
    """No usable estimate: carries the HTTP status and the message for the researcher."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def _describe(req: EstimateRequest) -> str:
    lines = [
        f"Model: {req.model_name} ({req.architecture})",
        f"Parameters: {req.parameters_millions:g} million",
        f"Workload: {LABELS[req.task]}",
        f"Precision: {req.precision}",
        f"Batch size: {req.batch_size}",
    ]
    if req.sequence_length:
        lines.append(f"Sequence length: {req.sequence_length} tokens")
    if req.image_size:
        lines.append(f"Image size: {req.image_size} x {req.image_size} pixels")
    if req.task != "inference":
        lines.append(f"Optimizer: {req.optimizer}")
        lines.append(f"Gradient checkpointing: {'on' if req.gradient_checkpointing else 'off'}")
    if req.notes:
        lines.append(f"Notes from the researcher: {req.notes}")
    return "\n".join(lines)


def ask_gemini(prompt: str) -> str:
    """Send one request to Gemini and return the text of its answer."""
    if not config.GEMINI_API_KEY:
        raise EstimateUnavailable(503, f"{NO_ESTIMATE}: the estimation service is not available right now.")
    body = {
        "systemInstruction": {"parts": [{"text": INSTRUCTIONS}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    try:
        r = requests.post(GEMINI_URL.format(model=config.GEMINI_MODEL), json=body, timeout=TIMEOUT_SECONDS,
                          headers={"x-goog-api-key": config.GEMINI_API_KEY})
    except requests.RequestException:
        raise EstimateUnavailable(503, f"{NO_ESTIMATE}: the estimation service could not be reached. Try again.")
    if r.status_code == 429:
        raise EstimateUnavailable(429, f"{NO_ESTIMATE}: the estimation quota has been used up. Try again later.")
    if r.status_code != 200:
        raise EstimateUnavailable(503, f"{NO_ESTIMATE}: the estimation service is not available right now.")
    try:
        candidate = r.json()["candidates"][0]
        parts = candidate["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))
    except (ValueError, KeyError, IndexError, TypeError):
        # blocked prompt / empty candidate list / unexpected shape
        raise EstimateUnavailable(502, f"{NO_ESTIMATE}: the estimation service returned no answer.")


def _number(value, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("not a number")
    value = float(value)
    if not math.isfinite(value) or not (low <= value <= high):
        raise ValueError("out of range")
    return round(value, 1)


def parse_estimate(text: str) -> dict:
    """Validate Gemini's JSON. Anything unusable raises EstimateUnavailable (no numbers shown)."""
    bad = EstimateUnavailable(502, f"{NO_ESTIMATE}: the estimation service returned an unusable answer.")
    try:
        data = json.loads(text.strip().removeprefix("```json").removeprefix("```").removesuffix("```"))
        vram = _number(data["vram_gb"], 0.1, MAX_VRAM_GB)
        ram = _number(data["system_ram_gb"], 0.1, MAX_RAM_GB)
        parts = data.get("breakdown") or {}
        breakdown = {k: _number(parts.get(k, 0), 0, MAX_VRAM_GB)
                     for k in ("weights_gb", "gradients_gb", "optimizer_gb", "activations_gb")}
        confidence = data.get("confidence", "low")
        if confidence not in ("low", "medium", "high"):
            confidence = "low"
        assumptions = [str(a).strip()[:200] for a in (data.get("assumptions") or []) if str(a).strip()][:4]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise bad
    if sum(breakdown.values()) > vram * 1.5:      # parts that cannot add up to the total
        raise bad
    return {"vram_gb": vram, "system_ram_gb": ram, "breakdown": breakdown,
            "confidence": confidence, "assumptions": assumptions}


@router.post("", response_model=EstimateOut, summary="Estimate VRAM and system RAM for a planned run (advisory)")
def estimate(payload: EstimateRequest, _: User = Depends(get_current_user)):
    try:
        result = parse_estimate(ask_gemini(_describe(payload)))
    except EstimateUnavailable as e:
        raise HTTPException(status_code=e.status, detail=e.message)
    return {**result, "advisory": True, "model": config.GEMINI_MODEL,
            "suggested_min_vram_gb": max(1, math.ceil(result["vram_gb"]))}
