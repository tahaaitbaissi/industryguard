# IndustryGuard real ML inference service (FastAPI + trained 1D CNN).
# The model weights are NOT baked into the image: docker-compose bind-mounts
# outputs/service/cnn.pt (git-ignored artifact) and IG_MODEL points to it.
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONPATH=/app \
    IG_MODEL=/models/cnn.pt \
    PYTHONUNBUFFERED=1

# Minimal runtime deps for ig4.service + ig_core (no notebooks/plotting stack).
RUN pip install --no-cache-dir --only-binary :all: torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir --only-binary :all: numpy==2.5.5 pandas==3.1.2 scikit-learn==1.10.0 fastapi==0.168.4 uvicorn==0.58.0 \
 && useradd --create-home --shell /usr/sbin/nologin appuser

COPY ig_core.py ./ig_core.py
COPY ig4 ./ig4
# Trained weights are a git-ignored artifact (ml/outputs/service/cnn.pt, shared through
# the GitHub Release zip). They are copied into the image at build time so Kubernetes can
# run the real model; Compose may still bind-mount the same file over /models/cnn.pt.
COPY outputs/service/cnn.pt /models/cnn.pt

USER appuser
EXPOSE 8123
CMD ["python", "-m", "uvicorn", "ig4.service:app", "--host", "0.0.0.0", "--port", "8123"]
