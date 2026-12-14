# IndustryGuard real ML inference service (FastAPI + trained 1D CNN).
# The model weights are NOT baked into the image: docker-compose bind-mounts
# outputs/service/cnn.pt (git-ignored artifact) and IG_MODEL points to it.
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONPATH=/app \
    IG_MODEL=/models/cnn.pt \
    PYTHONUNBUFFERED=1

# Minimal runtime deps for ig4.service + ig_core (no notebooks/plotting stack).
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir numpy pandas scikit-learn fastapi uvicorn

COPY ig_core.py ./ig_core.py
COPY ig4 ./ig4

EXPOSE 8123
CMD ["python", "-m", "uvicorn", "ig4.service:app", "--host", "0.0.0.0", "--port", "8123"]
