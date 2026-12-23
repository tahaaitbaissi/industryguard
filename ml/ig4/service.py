"""Minimal FastAPI inference service for a trained 1D CNN.

Run:
    set IG_MODEL=outputs/service/cnn.pt
    uvicorn ig4.service:app --port 8123

POST /predict  {"window": [ ... floats ... ]}
    -> {"class": int, "scores": [ ... ]}
"""
from __future__ import annotations
import os
from pathlib import Path

import numpy as np
import torch
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import ig_core as C

app = FastAPI(title="IndustryGuard inference", version="1.0")

STATE = {"model": None, "name": None, "n_classes": 2, "params": None}


class ModelRef(BaseModel):
    name: str | None = None
    version: str | None = None
    checksum: str | None = None


class Window(BaseModel):
    window: list[float]
    model: ModelRef | None = None


def load(path: str | None = None):
    path = path or os.environ.get("IG_MODEL", "outputs/service/cnn.pt")
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    z = torch.load(p, map_location="cpu", weights_only=False)
    model = C.build_nn_mc(z["name"], z["params"], z["n_classes"])
    model.load_state_dict(z["state"])
    model.eval()
    STATE.update(model=model, name=z["name"], n_classes=z["n_classes"],
                 params=z["params"])
    return STATE


@app.on_event("startup")
def _startup():
    try:
        load()
    except FileNotFoundError:
        pass


def _prep(w):
    x = np.asarray(w, dtype=np.float32).reshape(1, -1)
    x = (x - x.mean(axis=1, keepdims=True)) / (x.std(axis=1, keepdims=True) + 1e-8)
    return torch.from_numpy(x[:, None, :])


@app.get("/health")
def health():
    return {"ok": STATE["model"] is not None, "model": STATE["name"]}


@app.get("/health/ready")
def health_ready():
    """Readiness probe: 503 until the checkpoint is actually loaded."""
    if STATE["model"] is None:
        try:
            load()
        except FileNotFoundError:
            pass
    if STATE["model"] is None:
        return JSONResponse(status_code=503,
                            content={"ok": False, "model": None,
                                     "error": "model checkpoint not loaded"})
    return {"ok": True, "model": STATE["name"]}


@app.post("/predict")
def predict(req: Window):
    if STATE["model"] is None:
        load()
    x = _prep(req.window)
    with torch.no_grad():
        logits = STATE["model"](x)
        if logits.dim() == 1 or logits.shape[-1] == 1:
            p1 = torch.sigmoid(logits.reshape(-1))[0].item()
            scores = [1 - p1, p1]
        else:
            scores = torch.softmax(logits, dim=1)[0].tolist()
    result = {"class": int(np.argmax(scores)), "scores": scores}
    if req.model is not None:
        # Model identity resolved by the Java registry is echoed for traceability;
        # the loaded artifact stays the single checkpoint mounted at IG_MODEL.
        result["model"] = req.model.model_dump()
    return result
