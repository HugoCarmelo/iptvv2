# =============================================================================
# Backend IPTV Web Player — multi-arch (ARM64 RPi 4 + AMD64 dev)
# Base: python:3.11-slim-bookworm (compatible ARM64/AMD64)
# =============================================================================
FROM python:3.11-slim-bookworm

# --- Métadonnées ---
LABEL maintainer="bmad-iptv"
LABEL description="IPTV Web Player API (FastAPI) — RPi 4 ready"

# --- Variables d'environnement Python (perf + logs propres) ---
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# --- Dépendances système : FFmpeg (remux MKV/AVI) + curl (healthcheck) ---
# --no-install-recommends → image plus légère (contrainte RPi 2GB)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ffmpeg \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# --- Couche dépendances (cache Docker optimal) ---
# Copier requirements SEUL d'abord → rebuild rapide si seul le code change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# --- Code applicatif ---
COPY . .

# --- Volume data (SQLite persistant) ---
# Le répertoire est créé ; le contenu vit dans un volume monté (compose)
RUN mkdir -p /app/data

# --- Sécurité : utilisateur non-root ---
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# --- Healthcheck natif Docker (route publique STORY-17-03) ---
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# --- Lancement : 2 workers (contrainte RPi 4, cf. archi §10) ---
CMD ["uvicorn", "main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "2"]
