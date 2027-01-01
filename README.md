# devops-project

[![CI/CD](https://github.com/Fares734/devops-project/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Fares734/devops-project/actions/workflows/ci.yml)
[![Docker Hub](https://img.shields.io/docker/v/farestekaya/devops-api?label=Docker%20Hub&sort=date)](https://hub.docker.com/r/farestekaya/devops-api)

Petite API REST (FastAPI, **141 lignes**, limite < 150) livrée de bout en bout avec les pratiques DevOps :
tests et lint automatisés, image Docker durcie, pipeline CI/CD GitHub Actions, déploiement
Kubernetes (kind), observabilité complète (métriques Prometheus, logs JSON, traces
OpenTelemetry/Jaeger, dashboard Grafana) et sécurité (SAST Bandit, scan d'image Trivy,
DAST OWASP ZAP).

- Suivi des tâches : [GitHub Project](https://github.com/users/Fares734/projects/1) · [Issues](https://github.com/Fares734/devops-project/issues) · [Pull Requests](https://github.com/Fares734/devops-project/pulls?q=is%3Apr)
- Image : [`farestekaya/devops-api`](https://hub.docker.com/r/farestekaya/devops-api) (tags `latest` et SHA du commit)
- Documents : [rapport](docs/REPORT.md) · [présentation](docs/PRESENTATION.md) · [preuves](docs/EVIDENCE.md) · [comprendre le projet](docs/UNDERSTAND.md)

## Sommaire

1. [Architecture](#architecture)
2. [API](#api)
3. [Prérequis](#prérequis)
4. [Lancement local (Python)](#lancement-local-python)
5. [Docker et docker compose](#docker-et-docker-compose)
6. [Kubernetes (kind)](#kubernetes-kind)
7. [CI/CD](#cicd)
8. [Observabilité](#observabilité)
9. [Sécurité](#sécurité)
10. [Structure du dépôt](#structure-du-dépôt)

## Architecture

```
                 ┌──────────────── docker compose  /  cluster kind ────────────────┐
                 │                                                                  │
 client ──HTTP──►│  ┌──────────────┐  scrape /metrics (5 s)   ┌────────────┐        │
 (curl, ZAP)     │  │ API FastAPI  │◄─────────────────────────│ Prometheus │        │
                 │  │ (2 replicas  │                          └─────┬──────┘        │
                 │  │  en k8s)     │── traces OTLP/HTTP ──┐         │ PromQL        │
                 │  └──────┬───────┘      :4318           ▼         ▼               │
                 │         │ logs JSON (stdout)     ┌──────────┐ ┌─────────┐        │
                 │         ▼                        │  Jaeger  │ │ Grafana │        │
                 │  docker logs / kubectl logs      └──────────┘ └─────────┘        │
                 └──────────────────────────────────────────────────────────────────┘

 git push / PR ──► GitHub Actions : lint ─► tests ─► SAST ─► build ─► Trivy ─► kind éphémère + ZAP (DAST)
                                                                                        └─► push Docker Hub (main)
```

| Composant | Technologie | Rôle |
|---|---|---|
| API | Python 3.14, FastAPI, Pydantic, Uvicorn | CRUD d'items en mémoire |
| Métriques | prometheus-client → Prometheus v3.17 | compteur de requêtes + histogramme de latence |
| Logs | formatter JSON (bibliothèque standard `logging`) | une ligne JSON par requête, avec `trace_id` |
| Traces | OpenTelemetry SDK → Jaeger 2.23 (OTLP/HTTP) | une trace par requête |
| Dashboard | Grafana 13.4, provisionné en fichiers | req/s, latence p95, taux d'erreurs |
| Conteneur | Docker multi-stage, `python:3.14-slim`, non-root | image ~227 Mo |
| Orchestration | Kubernetes via kind, Kustomize | 2 replicas, probes, limits, securityContext |
| CI/CD | GitHub Actions | lint, tests, SAST, build, Trivy, push, déploiement, DAST |

## API

| Méthode | Route | Réponses |
|---|---|---|
| `GET` | `/health` | `200 {"status":"ok"}` |
| `GET` | `/items?limit=&offset=` | `200` liste paginée (`limit` 1–1000, défaut 100 · `offset` ≥ 0) · `422` paramètres invalides |
| `POST` | `/items` | `201` item créé · `422` corps invalide |
| `GET` | `/items/{id}` | `200` item · `404` inconnu · `422` id non entier |
| `GET` | `/metrics` | `200` métriques au format Prometheus |
| `GET` | `/docs` | documentation interactive (Swagger UI), `/openapi.json` |

Un item : `{"name": str (1-100), "price": float >= 0, "description": str | null}`.
Le stockage est **en mémoire** : chaque replica a ses propres données, perdues au redémarrage (choix assumé, voir [UNDERSTAND.md](docs/UNDERSTAND.md)).

Exemples `curl` (remplacer le port par `8081` pour Kubernetes) :

```bash
curl http://localhost:8000/health
# {"status":"ok"}

curl -X POST http://localhost:8000/items \
     -H 'Content-Type: application/json' \
     -d '{"name":"stylo","price":1.5,"description":"bleu"}'
# {"name":"stylo","price":1.5,"description":"bleu","id":1}

curl http://localhost:8000/items
curl 'http://localhost:8000/items?limit=10&offset=20'
# [{"name":"stylo","price":1.5,"description":"bleu","id":1}]

curl http://localhost:8000/items/1
# {"name":"stylo","price":1.5,"description":"bleu","id":1}

curl -i http://localhost:8000/items/999
# HTTP/1.1 404 Not Found ... {"detail":"Item not found"}

curl -i -X POST http://localhost:8000/items -H 'Content-Type: application/json' -d '{"price":-1}'
# HTTP/1.1 422 Unprocessable Content ... (détail des erreurs de validation)

curl http://localhost:8000/metrics | grep http_requests_total
# http_requests_total{method="POST",route="/items",status="201"} 1.0
```

Chaque réponse contient l'en-tête `X-Trace-Id`, à rechercher dans Jaeger.

## Prérequis

| Outil | Version testée | Utilisé pour |
|---|---|---|
| Git | 2.47 | versionnement |
| Python | 3.14 | lancement local, tests |
| Docker Desktop / Engine | 29.6 | images, compose, kind |
| kind | 0.33 | cluster Kubernetes local |
| kubectl | 1.36 | déploiement |
| Bash | Git Bash sous Windows | scripts `scripts/*.sh` |

`make` est optionnel (le `Makefile` ne fait qu'appeler les scripts).

## Lancement local (Python)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell : .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

uvicorn app.main:app --reload --port 8000     # http://localhost:8000/docs

# Qualité
ruff check . && ruff format --check .
pytest --cov                                  # 22 tests, ~99 % de couverture
bandit -r app -c pyproject.toml               # SAST
bash scripts/count-lines.sh                   # vérifie la limite de 150 lignes
```

Pour envoyer les traces vers un Jaeger local :
`OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318 uvicorn app.main:app`.

| Variable | Défaut | Rôle |
|---|---|---|
| `LOG_LEVEL` | `INFO` | niveau de log |
| `OTEL_SERVICE_NAME` | `devops-api` | nom du service dans Jaeger |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | *(vide : traces non exportées)* | URL OTLP/HTTP, ex. `http://jaeger:4318` |

## Docker et docker compose

**Image seule**

```bash
docker build -t devops-api:dev .
docker run -d --read-only -p 8000:8000 --name api devops-api:dev
docker inspect api --format '{{.State.Health.Status}}'   # healthy
docker logs -f api                                        # logs JSON

# ou l'image publiée
docker run -d -p 8000:8000 farestekaya/devops-api:latest
```

**Stack complète** (API + Prometheus + Grafana + Jaeger)

```bash
docker compose up -d --build
bash scripts/load.sh http://localhost:8000 100   # génère du trafic (dont 404 et 422)
docker compose down
```

| Service | URL |
|---|---|
| API | http://localhost:8000 (Swagger : `/docs`) |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 → *Dashboards › DevOps › DevOps API* (lecture anonyme, admin/admin) |
| Jaeger | http://localhost:16686 → service `devops-api` |

## Kubernetes (kind)

```bash
bash scripts/kind-up.sh                    # crée le cluster "devops"
bash scripts/deploy.sh devops-api:dev      # build si besoin, kind load, apply, rollout status
kubectl -n devops-api get pods             # 2 pods Running
bash scripts/port-forward.sh               # laisse tourner (Ctrl+C pour arrêter)
bash scripts/load.sh http://localhost:8081 100
bash scripts/kind-down.sh                  # supprime le cluster
```

Équivalent `make` : `make kind-up deploy port-forward`. `WITH_MONITORING=0 bash scripts/deploy.sh` déploie l'API seule.

| Service (port-forward) | URL |
|---|---|
| API | http://localhost:8081 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |
| Jaeger | http://localhost:16686 |

Contenu de `k8s/` :

- `namespace.yaml` : namespace `devops-api` avec Pod Security Admission **`restricted`**.
- `deployment.yaml` : **2 replicas**, `readinessProbe` et `livenessProbe` sur `/health`, requests/limits, `securityContext` (non-root, racine en lecture seule, `drop: ALL`, seccomp), rolling update sans interruption (`maxUnavailable: 0`).
- `service.yaml` : Service ClusterIP (80 → 8000).
- `api-config.env` + `kustomization.yaml` : ConfigMap générée avec un hash ; changer la config déclenche un rolling update.
- `monitoring/` : Prometheus (découverte automatique des pods, RBAC lecture seule), Grafana et Jaeger.

Pas d'Ingress : kind n'en fournit pas et ingress-nginx est archivé ; le port-forward suffit en local.

## CI/CD

Workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml), déclenché sur chaque PR vers `main` et chaque push sur `main` :

```
lint ──► test ──┐
     └─► sast ──┴─► build ──► trivy ──► deploy-dast ──► push Docker Hub
                                        (kind + smoke     (main uniquement)
                                         tests + ZAP)
```

| Job | Contenu | Bloquant |
|---|---|---|
| `lint` | `ruff check`, `ruff format --check`, backend < 150 lignes | oui |
| `test` | pytest, couverture ≥ 90 % (rapports en artefact) | oui |
| `sast` | Bandit, rapports JSON/HTML/TXT en artefact | sévérité ≥ MEDIUM |
| `build` | `docker buildx` avec cache, image passée aux jobs suivants en artefact | oui |
| `trivy` | scan de l'image, rapport en artefact | seulement CVE CRITICAL corrigeables |
| `deploy-dast` | cluster kind éphémère, `deploy.sh`, smoke tests curl, ZAP baseline + ZAP API scan, rapports en artefact | smoke tests oui, ZAP non (rapport) |
| `push` | `latest` + SHA du commit vers Docker Hub, **même image** que celle testée, scannée et déployée | oui (main) |

- Les secrets Docker Hub viennent uniquement de **GitHub Secrets** (`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`).
- `permissions: contents: read`, actions tierces épinglées par SHA, `concurrency` pour annuler les exécutions obsolètes.
- `main` est protégée : PR obligatoire, les 6 checks verts, branche à jour.

## Observabilité

- **Métriques** (`/metrics`) : `http_requests_total{method,route,status}` (compteur) et `http_request_duration_seconds{method,route}` (histogramme). Le label `route` est le template (`/items/{item_id}`), pas l'URL réelle, pour limiter la cardinalité.
- **Logs** : une ligne JSON par requête, niveau INFO (2xx), WARNING (4xx) ou ERROR (5xx, avec la stack trace) :
  ```json
  {"time": "2026-12-21T07:47:39+0100", "level": "WARNING", "message": "request", "method": "GET", "path": "/items/99", "trace_id": "7b13b28cce8ebbaa3b49becbf23d1c9d", "status": 404, "duration_ms": 6.15}
  ```
- **Traces** : instrumentation OpenTelemetry de FastAPI, export OTLP/HTTP vers Jaeger. `/health` et `/metrics` sont exclus (bruit des probes et du scraping). Le même `trace_id` apparaît dans le log, dans l'en-tête `X-Trace-Id` et dans Jaeger.
- **Dashboard Grafana** `DevOps API` ([JSON](monitoring/grafana/dashboards/devops-api.json)) : requêtes/s, latence p50/p95/p99, taux d'erreurs 4xx et 5xx. Requêtes PromQL principales :
  ```promql
  sum(rate(http_requests_total{route!~"/metrics|/health"}[1m]))
  histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{route!~"/metrics|/health"}[5m])))
  sum(rate(http_requests_total{status=~"5..",route!~"/metrics|/health"}[5m])) / sum(rate(http_requests_total{route!~"/metrics|/health"}[5m]))
  ```

## Sécurité

| Contrôle | Outil | Où |
|---|---|---|
| SAST (code) | Bandit + règles `S` de ruff | CI `sast`, `lint` |
| Scan d'image (CVE) | Trivy | CI `trivy` |
| DAST (application en marche) | OWASP ZAP baseline + API scan (OpenAPI) | CI `deploy-dast` |
| Secrets | GitHub Secrets, jamais dans le code | CI `push` |
| En-têtes HTTP | `X-Content-Type-Options`, `Cross-Origin-Resource-Policy`, `Cache-Control: no-store` (ajoutés suite au rapport ZAP) | `app/observability.py` |
| Durcissement conteneur | non-root, pip retiré, `--read-only` compatible | `Dockerfile` |
| Durcissement Kubernetes | PSA `restricted`, `securityContext`, pas de token SA, RBAC minimal | `k8s/` |
| Supply chain | versions épinglées, actions épinglées par SHA | `requirements*.txt`, `ci.yml` |

Résultats actuels : Bandit **0 problème** ; Trivy **0 CRITICAL**, 0 CVE Python ; ZAP **0 alerte High/Medium/Low** (2 alertes Low corrigées, voir PR #23 et #25).

Les rapports sont téléchargeables dans l'onglet *Actions* de chaque exécution (artefacts `sast-bandit-report`, `trivy-report`, `dast-zap-reports`).

## Structure du dépôt

```
.
├── app/                     # code applicatif (< 150 lignes)
│   ├── main.py              #   routes et modèles
│   └── observability.py     #   métriques, logs JSON, tracing
├── tests/                   # pytest (API + observabilité)
├── Dockerfile               # image multi-stage non-root
├── docker-compose.yml       # API + Prometheus + Grafana + Jaeger
├── monitoring/              # configs Prometheus et Grafana (partagées compose / k8s)
├── k8s/                     # manifests Kubernetes (+ monitoring/)
├── scripts/                 # kind-up, deploy, port-forward, load, count-lines, kind-down
├── Makefile                 # raccourcis vers les scripts
├── .github/                 # workflow CI/CD, templates d'issue et de PR
├── docs/                    # rapport, présentation, preuves, explications, peer review
├── requirements.txt         # dépendances runtime (épinglées)
├── requirements-dev.txt     # outils de dev (épinglés)
└── pyproject.toml           # config ruff, pytest, coverage, bandit
```
