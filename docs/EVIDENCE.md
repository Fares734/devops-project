# Preuves (evidence)

Pour chaque exigence : la commande à lancer, le résultat attendu et la preuve. Les sorties
**réelles** générées pendant le projet sont dans [`docs/evidence/`](evidence/) ; les éléments
marqués **📸 capture à faire** doivent être capturés à la main (navigateur).

> Pré-requis pour rejouer : `bash scripts/kind-up.sh && bash scripts/deploy.sh devops-api:dev`,
> puis `bash scripts/port-forward.sh` dans un terminal à part et
> `bash scripts/load.sh http://localhost:8081 100` pour générer du trafic.
> Alternative sans Kubernetes : `docker compose up -d --build` (API sur le port 8000).

## Récapitulatif

| # | Preuve | Fichier généré | Capture à faire |
|---|---|---|---|
| 1 | Backend < 150 lignes, lint, 16 tests, couverture | [01-quality.txt](evidence/01-quality.txt) | non |
| 2 | SAST Bandit : 0 problème | [02-bandit.txt](evidence/02-bandit.txt) | non |
| 3 | API + en-têtes + endpoint `/metrics` | [03-api-and-metrics.txt](evidence/03-api-and-metrics.txt) | non |
| 4 | Logs JSON avec `trace_id` | [04-logs-json.txt](evidence/04-logs-json.txt) | non |
| 5 | Pods Kubernetes (2 replicas + monitoring) | [05-kubernetes.txt](evidence/05-kubernetes.txt) | 📸 terminal `kubectl get pods -A` |
| 6 | Prometheus (cibles, req/s, p95, erreurs) + Grafana | [06-prometheus-grafana.txt](evidence/06-prometheus-grafana.txt) | 📸 **dashboard Grafana** |
| 7 | Trace Jaeger corrélée à un log | [07-tracing.txt](evidence/07-tracing.txt) | 📸 **trace dans Jaeger** |
| 8 | Scan d'image Trivy | [08-trivy.txt](evidence/08-trivy.txt) | non |
| 9 | DAST ZAP baseline | [09-zap-baseline.md](evidence/09-zap-baseline.md) | non |
| 10 | DAST ZAP API scan | [10-zap-api-scan.md](evidence/10-zap-api-scan.md) | 📸 rapport HTML (optionnel) |
| 11 | Pipeline CI/CD verte | onglet Actions | 📸 **graphe de la pipeline** |
| 12 | Image publiée (latest + SHA) | Docker Hub | 📸 **page Tags Docker Hub** |
| 13 | Workflow GitHub (issues, project, PR, review) | GitHub | 📸 **Project**, liste des PR, une PR relue |

---

## 1. Backend, lint et tests

```bash
bash scripts/count-lines.sh
ruff check . && ruff format --check .
pytest --cov --cov-report=term-missing -v
```
**Attendu** : `Lignes de code applicatif (app/*.py) : 137 / limite < 150` ; `All checks passed!` ;
`16 passed`, couverture totale **99 %**. → [01-quality.txt](evidence/01-quality.txt)

## 2. SAST (Bandit)

```bash
bandit -r app -c pyproject.toml
```
**Attendu** : `No issues identified.` (Low/Medium/High : 0). → [02-bandit.txt](evidence/02-bandit.txt)
En CI : artefact **`sast-bandit-report`** (JSON, HTML, TXT) de chaque exécution.

## 3. API et endpoint /metrics

```bash
curl -i http://localhost:8081/health
curl -X POST http://localhost:8081/items -H 'Content-Type: application/json' -d '{"name":"stylo","price":1.5}'
curl -i http://localhost:8081/items/999999                       # 404
curl -X POST http://localhost:8081/items -H 'Content-Type: application/json' -d '{"name":"","price":-1}'   # 422
curl -s http://localhost:8081/metrics | grep ^http_request
```
**Attendu** : `200`, `201`, `404 {"detail":"Item not found"}`, `422` avec le détail des
erreurs ; en-têtes `x-content-type-options: nosniff`, `cross-origin-resource-policy`,
`cache-control: no-store`, `x-trace-id` ; lignes
`http_requests_total{method=...,route="/items/{item_id}",status="404"}` et
`http_request_duration_seconds_count/sum`. → [03-api-and-metrics.txt](evidence/03-api-and-metrics.txt)

## 4. Logs JSON

```bash
kubectl -n devops-api logs deployment/devops-api --tail=20      # ou : docker compose logs api
```
**Attendu** : une ligne JSON par requête avec `level`, `method`, `path`, `status`,
`duration_ms`, `trace_id` ; WARNING pour 404/422. → [04-logs-json.txt](evidence/04-logs-json.txt)

## 5. Kubernetes

```bash
kubectl get pods -A -o wide
kubectl -n devops-api get deploy,rs,svc,cm
kubectl -n devops-api describe deploy devops-api
```
**Attendu** : `devops-api-…` ×2 `1/1 Running` ; `prometheus`, `grafana`, `jaeger` `Running` ;
deployment `2/2` ; probes, limits et ConfigMap visibles dans le describe.
→ [05-kubernetes.txt](evidence/05-kubernetes.txt)

📸 **Capture à faire** : le terminal avec `kubectl get pods -A`.

## 6. Prometheus et dashboard Grafana

```bash
# Prometheus : http://localhost:9090/targets  → 2 cibles devops-api "UP" (une par pod)
# Grafana    : http://localhost:3000/d/devops-api/devops-api
```
**Attendu** : 2 cibles `up` ; req/s > 0 ; p95 de quelques millisecondes ; taux 4xx ≈ 13 %
(généré volontairement par `load.sh`) ; taux 5xx = 0. → [06-prometheus-grafana.txt](evidence/06-prometheus-grafana.txt)

📸 **Capture à faire (importante)** : lancer `bash scripts/load.sh http://localhost:8081 200`,
attendre ~30 s, puis capturer le dashboard **DevOps API** en entier (4 tuiles + 3 graphes).
Optionnel : la page *Status › Targets* de Prometheus.

## 7. Tracing (Jaeger)

```bash
# 1) récupérer un trace_id dans un log JSON (ou l'en-tête X-Trace-Id d'une réponse)
curl -si http://localhost:8081/items/999999 | grep -i x-trace-id
# 2) l'ouvrir dans Jaeger
#    http://localhost:16686/trace/<trace_id>   (ou Search → Service devops-api → Find Traces)
```
**Attendu** : service `devops-api` dans Jaeger ; la trace contient le span
`GET /items/{item_id}` (statut 404) et ses sous-spans `http send`.
→ [07-tracing.txt](evidence/07-tracing.txt) (même `trace_id` dans le log et dans Jaeger)

📸 **Capture à faire (importante)** : la vue détaillée d'une trace dans Jaeger (idéalement
à côté de la ligne de log portant le même `trace_id`).

## 8. Scan d'image (Trivy)

En CI, job **Scan de l'image (Trivy)**, artefact **`trivy-report`**.
En local : `docker run --rm -v //var/run/docker.sock:/var/run/docker.sock aquasec/trivy image devops-api:dev`.
**Attendu** : 0 CRITICAL ; aucune CVE Python ; CVE Debian sans correctif pour la plupart.
→ [08-trivy.txt](evidence/08-trivy.txt)

## 9-10. DAST (OWASP ZAP)

En CI, job **Déploiement kind + DAST (ZAP)**, artefact **`dast-zap-reports`** (HTML, JSON, MD).
**Attendu** : **0 High, 0 Medium, 0 Low**. Restent des alertes *Informational* (« Client Error
response code » = 404/422 attendus face au fuzzing ; « Non-Storable Content » = effet voulu de
`Cache-Control: no-store`). Historique : le premier scan avait trouvé 2 alertes Low (en-têtes
manquants), corrigées dans la PR #25.
→ [09-zap-baseline.md](evidence/09-zap-baseline.md), [10-zap-api-scan.md](evidence/10-zap-api-scan.md)

📸 Optionnel : ouvrir `api-scan.html` de l'artefact et capturer le résumé.

## 11. Pipeline CI/CD verte

https://github.com/Fares734/devops-project/actions → dernière exécution sur `main`.
**Attendu** : 7 jobs verts (lint, tests, SAST, build, Trivy, déploiement kind + DAST,
publication Docker Hub) et les artefacts listés en bas de page.

📸 **Capture à faire** : le graphe des jobs + la liste des artefacts. Et le badge vert du README.

## 12. Image Docker Hub

https://hub.docker.com/r/farestekaya/devops-api/tags
**Attendu** : tags `latest` et `<sha du commit>` (40 caractères), même digest.
```bash
docker pull farestekaya/devops-api:latest && docker run --rm -p 8000:8000 farestekaya/devops-api:latest
```
📸 **Capture à faire** : la page *Tags*.

## 13. Workflow GitHub

- Project : https://github.com/users/Fares734/projects/1 (📸 vue tableau, colonnes Todo / In Progress / Done)
- Issues : https://github.com/Fares734/devops-project/issues?q=is%3Aissue (toutes fermées par une PR)
- Pull Requests : https://github.com/Fares734/devops-project/pulls?q=is%3Apr (📸 liste)
- Protection de `main` : *Settings › Branches* (📸 règle avec les 6 checks requis)
- **Peer review** : 📸 la PR relue par ton camarade (ses commentaires + tes réponses) **et** la PR de ton camarade avec **tes** commentaires (c'est celle-ci qui est notée). Modèles : [PEER_REVIEW.md](PEER_REVIEW.md).

## Où ranger les captures

Les mettre dans `docs/screenshots/` (ex. `grafana-dashboard.png`, `jaeger-trace.png`,
`pipeline.png`, `dockerhub-tags.png`, `k8s-pods.png`, `github-project.png`, `peer-review.png`),
puis les insérer dans le rapport PDF et les slides.
