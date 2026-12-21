# Rapport final : DevOps Project

**Auteur :** Fares · **Dépôt :** https://github.com/Fares734/devops-project ·
**Image :** `farestekaya/devops-api` (Docker Hub) · **Date :** décembre 2026

## 1. Objectif et architecture

Concevoir, livrer et exploiter une petite API REST en appliquant la chaîne DevOps complète :
gestion des tâches, intégration et déploiement continus, conteneurisation, Kubernetes,
observabilité et sécurité.

Le service est une API **FastAPI** (Python 3.14) de **137 lignes** exposant `GET /health`,
`GET /items`, `POST /items`, `GET /items/{id}` et `GET /metrics`, avec un stockage en mémoire.
Il tourne dans trois environnements : en local (Uvicorn), en **docker compose** avec sa stack
d'observabilité (Prometheus, Grafana, Jaeger) et dans un cluster **Kubernetes kind** (2 replicas
plus le même monitoring). La configuration Prometheus/Grafana est partagée entre compose et
Kubernetes.

```
client ─► API FastAPI ──/metrics──► Prometheus ─► Grafana
              │  └──OTLP/HTTP──► Jaeger
              └─ logs JSON ─► stdout (docker / kubectl logs)
GitHub Actions : lint ► tests ► SAST ► build ► Trivy ► kind éphémère ► smoke tests ► ZAP
                                                                     └► push Docker Hub (main)
```

## 2. Outils et workflow

| Domaine | Outils |
|---|---|
| Code & tests | FastAPI, Pydantic, pytest (16 tests, ~99 % de couverture), ruff |
| Gestion de projet | GitHub Issues (15), GitHub Project, une branche + une PR par tâche, Conventional Commits, squash merge |
| Conteneurs | Docker multi-stage `python:3.14-slim`, docker compose |
| CI/CD | GitHub Actions, Docker Hub |
| Kubernetes | kind, kubectl, Kustomize |
| Observabilité | prometheus-client, Prometheus, Grafana, OpenTelemetry, Jaeger |
| Sécurité | Bandit, Trivy, OWASP ZAP, GitHub Secrets |

La branche `main` est protégée : PR obligatoire, 6 checks CI verts et branche à jour exigés,
force-push interdit. Les dépendances Python et les images sont **épinglées** ; les actions
GitHub sont épinglées par **SHA de commit**.

## 3. Pipeline CI/CD

Sur chaque PR et chaque push sur `main` : **lint** (ruff, contrôle des 150 lignes) →
**tests** (couverture ≥ 90 %) et **SAST** (Bandit) en parallèle → **build** de l'image (cache
GitHub Actions) → **scan Trivy**. L'image est construite **une seule fois** puis transmise en
artefact : ce qui est scanné, déployé et publié est la même image. Elle est ensuite
**déployée dans un cluster kind éphémère** (même script qu'en local), vérifiée par des smoke
tests `curl`, puis attaquée par le **DAST ZAP**. Enfin, sur `main` uniquement et seulement si
tout ce qui précède a réussi, **push** vers Docker Hub (tags `latest` et SHA du commit,
identifiants via GitHub Secrets). Les rapports (tests, Bandit, Trivy, ZAP) sont
archivés en artefacts.

## 4. Conteneurisation et Kubernetes

L'image multi-stage (~227 Mo) ne contient que le venv et le code ; elle tourne avec un
utilisateur non-root (UID 10001), fonctionne avec un système de fichiers en lecture seule et
déclare un `HEALTHCHECK`. pip en a été retiré après le premier rapport Trivy.

Dans Kubernetes, le namespace applique le profil **Pod Security `restricted`**. Le Deployment
fait tourner **2 replicas** avec probes *readiness* et *liveness* sur `/health`,
requests/limits CPU-mémoire, `securityContext` durci (non-root, `drop: ALL`, seccomp, racine en
lecture seule, pas de token de service account) et une stratégie de rolling update sans
interruption. Un Service ClusterIP expose les pods, et une ConfigMap générée par Kustomize (nom
haché) déclenche un redéploiement à chaque changement de configuration. Des scripts
(`kind-up.sh`, `deploy.sh`, `port-forward.sh`) et un Makefile automatisent le cycle.
Prometheus, Grafana et Jaeger sont aussi déployés dans le cluster ; Prometheus découvre les pods
via l'API Kubernetes (RBAC en lecture seule).

## 5. Observabilité

- **Métriques** : compteur `http_requests_total{method,route,status}` et histogramme
  `http_request_duration_seconds`, étiquetés par *template* de route pour maîtriser la cardinalité.
  Le dashboard Grafana, provisionné en fichier JSON, affiche les requêtes/s, la latence
  p50/p95/p99 et les taux d'erreurs 4xx/5xx.
- **Logs** : une ligne JSON par requête (méthode, chemin, statut, durée, `trace_id`), niveau
  selon le statut, stack trace pour les exceptions (réponse 500 générique au client).
- **Traces** : instrumentation OpenTelemetry de FastAPI, export OTLP/HTTP vers Jaeger. Le
  `trace_id` est présent dans le log, dans l'en-tête `X-Trace-Id` et dans Jaeger, ce qui permet de
  passer d'un log d'erreur à la trace complète.

## 6. Sécurité

| Contrôle | Résultat |
|---|---|
| SAST : Bandit (bloquant ≥ MEDIUM) + règles de sécurité ruff | 0 problème |
| Scan d'image : Trivy | 0 CRITICAL ; CVE Python 3 → 0 après suppression de pip ; CVE Debian restantes en majorité sans correctif (rapport non bloquant, blocage sur CRITICAL corrigeables) |
| DAST : ZAP baseline (passif) + ZAP API scan (actif, via OpenAPI) | 1er scan : 2 alertes Low (en-têtes manquants) → corrigées ; actuel : **0 High / 0 Medium / 0 Low**, 2 informatives attendues |
| Secrets | uniquement GitHub Secrets, token Docker Hub révocable, jamais exposés aux PR |
| Durcissement | non-root, PSA `restricted`, RBAC minimal, `permissions: contents: read` en CI, épinglage par SHA |

## 7. Leçons apprises

1. **Automatiser tôt paie** : la pipeline a révélé des problèmes invisibles en local (CVE dans le
   `setuptools` embarqué par pip, en-têtes de sécurité manquants détectés par ZAP), chacun corrigé
   par une issue et une PR dédiées.
2. **L'observabilité se conçoit dans le code** : le choix des labels (route vs URL) ou
   l'exclusion des probes du tracing ont un impact direct sur l'exploitabilité.
3. **La sécurité est faite de petits choix cumulés** : utilisateur non-root, versions épinglées,
   moindre privilège partout, secrets hors du code.
4. **Les limites de l'environnement comptent** : 8 Go de RAM ont orienté vers des manifests simples
   plutôt que kube-prometheus-stack ; un port local occupé (8080) ou le comportement de
   `kubectl port-forward` (un seul pod) ont demandé des ajustements.
5. **Reproductibilité** : même version de Python partout, dépendances épinglées et tags d'image
   immuables (SHA, ID de contenu) : un redéploiement avec un tag réutilisé (`:dev`) ne mettait pas
   à jour les pods.
6. **Les replicas révèlent l'état** : avec un stockage en mémoire, un test « créer puis relire »
   devient aléatoire derrière un Service à 2 pods ; un vrai service doit être *stateless*.

**Pistes d'amélioration** : base de données pour un service *stateless*, déploiement cloud avec
Ingress/Gateway et TLS, GitOps (Argo CD), alerting, autoscaling (HPA), signature d'image et SBOM,
mises à jour automatiques des dépendances.
