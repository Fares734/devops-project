# syntax=docker/dockerfile:1
# ---------- Étape 1 : build — installe les dépendances dans un venv isolé ----------
FROM python:3.14-slim AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
COPY requirements.txt .
RUN /opt/venv/bin/pip install -r requirements.txt

# ---------- Étape 2 : runtime — image minimale, sans pip cache ni outils de build ----------
FROM python:3.14-slim AS runtime
LABEL org.opencontainers.image.title="devops-api" \
      org.opencontainers.image.source="https://github.com/Fares734/devops-project"
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
# Utilisateur non-root avec un UID fixe (référencé par le securityContext Kubernetes)
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY app/ ./app/
USER 10001
EXPOSE 8000
# Pas de curl dans l'image slim : on utilise Python lui-même
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
# --no-access-log : l'application produit déjà ses propres logs JSON par requête
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
