"""Deterministic stand-in for the Python model, used only by the local demo/smoke test.

It implements the same contract as ``ig4/service.py``: POST /predict with a window returns
a class index and scores. It is not the trained model and must never be used for results.
"""

from fastapi import FastAPI

app = FastAPI(title="IndustryGuard ML stub")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/predict")
def predict(payload: dict) -> dict:
    window = payload.get("window", [])
    if not window:
        return {"class": 0, "scores": [1.0, 0.0]}
    return {"class": 1, "scores": [0.15, 0.85]}
