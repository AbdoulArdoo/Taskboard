# syntax=docker/dockerfile:1

# ---------- Stage 1: install the dependencies ----------
FROM python:3.12.15-slim-trixie AS builder
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---------- Stage 2: the image that runs ----------
FROM python:3.12.15-slim-trixie
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Unprivileged system user, UID 10001, no home directory
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin taskboard

COPY --from=builder /opt/venv /opt/venv
WORKDIR /app
COPY app/ ./app/

# Run as the unprivileged user, by UID
USER 10001
EXPOSE 8000

# The slim image has no curl: use Python's urllib
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

# Exec form: uvicorn is PID 1 and receives Docker's stop signal
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]