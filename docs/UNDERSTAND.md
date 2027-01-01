# Comprendre le projet (guide pour l'oral)

Ce document explique **chaque composant et chaque choix** simplement, pour pouvoir le défendre.
Chaque section suit le même plan : *c'est quoi* → *ce qu'on a fait* → *pourquoi* → *la question piège*.

---

## 1. L'API (FastAPI) : `app/main.py`

**C'est quoi ?** Un service web qui répond en JSON. FastAPI est un framework Python qui
s'appuie sur **Pydantic** pour valider les données et génère automatiquement la documentation
OpenAPI (`/docs`, `/openapi.json`).

**Ce qu'on a fait.**
- Deux modèles Pydantic : `ItemIn` (ce que le client envoie) et `Item` (= `ItemIn` + `id`).
- `Field(min_length=1)`, `Field(ge=0)` : si le nom est vide ou le prix négatif, FastAPI renvoie
  **422** tout seul, sans une ligne de code de validation.
- `items: dict[int, Item]` = stockage en mémoire ; `itertools.count(1)` génère les ids.
- `HTTPException(404)` si l'id n'existe pas.

**Pourquoi FastAPI ?** Très concis (contrainte < 150 lignes), validation automatique, OpenAPI
gratuit (utilisé par ZAP pour scanner l'API), et c'est le framework Python moderne le plus utilisé
pour les APIs.

**Question piège : « Le stockage en mémoire avec 2 replicas, ça pose problème ? »**
Oui, et c'est assumé : chaque pod a **sa propre** mémoire. Un item créé sur le pod A n'existe pas
sur le pod B, et tout est perdu au redémarrage. En production on mettrait une base de données
(PostgreSQL) ou un cache partagé (Redis) : l'API deviendrait *stateless*. Le sujet demandait un
stockage simple ; l'important ici est la chaîne DevOps.

**Code applicatif : 141 lignes** (`bash scripts/count-lines.sh`, vérifié aussi en CI).

---

## 2. Les tests : `tests/`

**Ce qu'on a fait.** 22 tests pytest avec le `TestClient` de FastAPI (il appelle l'application
en mémoire, sans lancer de serveur) :
- cas nominaux : health, liste vide, création, lecture, liste après création ;
- erreurs : 404 (id inconnu), 422 (corps vide, nom vide, prix négatif, mauvais type, id non entier) ;
- observabilité : présence des métriques, label `unmatched`, log JSON avec `trace_id`,
  niveau WARNING pour les 4xx, 500 propre + log ERROR pour une exception, en-têtes de sécurité.

Une *fixture* vide le stockage avant chaque test → les tests sont indépendants.
Couverture : **~99 %**, seuil minimal de 90 % imposé en CI (`--cov-fail-under=90`).

---

## 3. Observabilité : `app/observability.py`

L'observabilité, c'est pouvoir répondre à « que se passe-t-il dans mon service ? » sans s'y
connecter. Trois piliers complémentaires :

| Pilier | Répond à | Outil |
|---|---|---|
| **Métriques** | *Combien ? À quelle vitesse ?* (agrégé, chiffres) | Prometheus + Grafana |
| **Logs** | *Que s'est-il passé exactement pour cette requête ?* (événements) | stdout JSON → `docker logs` / `kubectl logs` |
| **Traces** | *Où le temps est-il passé dans cette requête ?* (parcours) | OpenTelemetry → Jaeger |

### 3.1 Métriques (Prometheus)

- **Counter** `http_requests_total{method, route, status}` : ne fait qu'augmenter. On en tire un
  débit avec `rate()` → **requêtes/seconde**, et un **taux d'erreurs** (5xx / total).
- **Histogram** `http_request_duration_seconds{method, route}` : range chaque durée dans des
  *buckets* (≤ 5 ms, ≤ 10 ms, …). `histogram_quantile(0.95, …)` en déduit le **p95**.
- **Modèle *pull*** : c'est Prometheus qui vient lire `/metrics` toutes les 5 s (*scrape*),
  l'application n'envoie rien.

**Pourquoi le label `route` et pas l'URL ?** `/items/1`, `/items/2`, … créeraient une série
temporelle par id → **explosion de cardinalité** (mémoire de Prometheus). On utilise le *template*
`/items/{item_id}` ; un chemin inconnu est étiqueté `unmatched`.

**Pourquoi p95 et pas la moyenne ?** La moyenne cache les lenteurs : si 5 % des utilisateurs
attendent 2 s, la moyenne reste basse. Le p95 dit « 95 % des requêtes sont plus rapides que X ».

### 3.2 Logs JSON

Un `logging.Formatter` maison (≈ 10 lignes, pas de dépendance) écrit **un objet JSON par ligne** :
`time, level, message, method, path, status, duration_ms, trace_id` (+ `error` avec la stack trace).

**Pourquoi JSON ?** Un outil (Loki, ELK, CloudWatch…) peut filtrer `status >= 500` ou chercher un
`trace_id` sans regex fragiles. **Pourquoi stdout ?** C'est la convention conteneurs (*12-factor*) :
Docker/Kubernetes collectent stdout, l'application ne gère pas de fichiers.

Niveaux : INFO (2xx/3xx), WARNING (4xx, erreur du client), ERROR (5xx, notre faute).
Le log d'accès d'Uvicorn est désactivé (`--no-access-log`) pour ne pas avoir les requêtes en double.

### 3.3 Traces (OpenTelemetry + Jaeger)

- **OpenTelemetry** = standard ouvert (CNCF) pour produire des traces, indépendant du fournisseur.
- `FastAPIInstrumentor` crée automatiquement un **span** par requête (et des sous-spans
  *http receive / send*). Un ensemble de spans liés = une **trace**, identifiée par un `trace_id`.
- Export en **OTLP/HTTP** vers Jaeger (port 4318), via un `BatchSpanProcessor` (envoi par lots,
  en arrière-plan, sans ralentir les requêtes).
- Activé seulement si `OTEL_EXPORTER_OTLP_ENDPOINT` est défini (les tests n'exportent rien).
- `/health` et `/metrics` sont **exclus** du tracing : sinon les probes Kubernetes et le scraping
  Prometheus noieraient Jaeger. C'est pour ça que leur `trace_id` vaut `000…0` dans les logs.

**Pourquoi OTLP/HTTP et pas gRPC ?** L'exporteur gRPC dépend de `grpcio` (gros paquet compilé,
souvent en retard sur les nouvelles versions de Python). HTTP est plus léger, et suffisant ici.

**Corrélation** : le même `trace_id` est dans le log JSON, dans l'en-tête de réponse
`X-Trace-Id` et dans Jaeger → depuis un log d'erreur, on retrouve la trace complète.

### 3.4 Le middleware

`instrument(app)` ajoute un middleware HTTP qui, pour **chaque requête** : mesure la durée,
appelle la route, attrape une éventuelle exception (→ log ERROR + réponse 500 propre, jamais de
stack trace envoyée au client), incrémente le compteur, observe l'histogramme, écrit le log JSON
et ajoute `X-Trace-Id` ainsi que les **en-têtes de sécurité** (`X-Content-Type-Options: nosniff`,
`Cross-Origin-Resource-Policy: same-origin`, `Cache-Control: no-store`), ajoutés suite au rapport ZAP.

---

## 4. Docker : `Dockerfile`, `.dockerignore`

**Multi-stage** : l'étape `builder` installe les dépendances dans un venv `/opt/venv` ; l'étape
`runtime` part d'une image propre et ne copie **que** le venv et `app/`. Résultat : pas de
cache pip ni de fichiers de build dans l'image finale.

| Choix | Pourquoi |
|---|---|
| `python:3.14-slim` | Debian minimale (≈ 4× plus petite que l'image complète) ; même version de Python qu'en local et en CI |
| Pas Alpine | Alpine utilise musl : beaucoup de wheels Python n'existent pas → compilation, images parfois plus grosses, bugs subtils |
| Utilisateur `app` UID **10001** | Ne jamais tourner en root : si l'application est compromise, l'attaquant n'est pas root dans le conteneur. UID fixe réutilisé par le `securityContext` Kubernetes |
| pip supprimé de l'image | Inutile à l'exécution ; Trivy signalait 3 CVE (dont une HIGH) dans le `setuptools` embarqué par pip → 0 CVE Python |
| `HEALTHCHECK` en Python | Docker sait si le conteneur est *healthy* ; pas de curl dans l'image (moins d'outils pour un attaquant) |
| `PYTHONDONTWRITEBYTECODE=1` | Pas de `.pyc` écrits → compatible avec un système de fichiers en **lecture seule** |
| `PYTHONUNBUFFERED=1` | Les logs sortent immédiatement sur stdout |
| `.dockerignore` | Le *build context* ne contient que `requirements.txt` et `app/` : build rapide, pas de `.git` ni de `.venv` dans l'image |

L'ordre des `COPY` exploite le **cache** : `requirements.txt` est copié avant le code, donc
modifier le code ne réinstalle pas les dépendances.

---

## 5. docker compose : `docker-compose.yml`, `monitoring/`

Lance 4 conteneurs sur un réseau commun où chacun se joint **par son nom** (`api`, `jaeger`,
`prometheus`) grâce au DNS interne de Docker.

- `prometheus.yml` : scrape `api:8000/metrics` toutes les 5 s.
- **Grafana provisionné en fichiers** : datasources (Prometheus, Jaeger) et dashboard JSON sont
  montés en lecture seule → aucun clic manuel, tout est versionné dans Git (*configuration as code*).
- Versions d'images **épinglées** (`v3.17.0`, `13.4.0`, `2.23.0`) : `latest` peut changer sans
  prévenir et casser la stack.
- L'API tourne en `read_only` avec `no-new-privileges`.

---

## 6. Kubernetes : `k8s/`

**kind** (*Kubernetes IN Docker*) : chaque nœud du cluster est un conteneur Docker. Idéal en
local et en CI (cluster créé en ~1 min, jetable).

| Objet | Rôle |
|---|---|
| **Namespace** `devops-api` | isole les ressources ; label PSA `restricted` → Kubernetes **refuse** tout pod non sécurisé |
| **Deployment** | maintient 2 pods identiques ; recrée un pod qui meurt ; mises à jour progressives |
| **Service** (ClusterIP) | IP/DNS stable (`devops-api.devops-api.svc`) qui répartit le trafic entre les pods |
| **ConfigMap** | configuration injectée en variables d'environnement (`envFrom`) |

**Probes** :
- `readinessProbe` : tant qu'elle échoue, le pod ne reçoit **pas** de trafic (démarrage, surcharge).
- `livenessProbe` : si elle échoue 3 fois, Kubernetes **redémarre** le conteneur (blocage).

**Requests / limits** : `requests` (50m CPU, 96Mi) = ce que le scheduler réserve pour placer le
pod ; `limits` (500m, 256Mi) = plafond. Au-delà de la limite mémoire, le conteneur est tué
(*OOMKilled*) ; au-delà de la limite CPU, il est ralenti (*throttled*).

**securityContext** : `runAsNonRoot`, `runAsUser: 10001`, `readOnlyRootFilesystem`,
`allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`, `seccompProfile: RuntimeDefault`,
`automountServiceAccountToken: false` (l'API n'a pas besoin de parler à Kubernetes).

**Rolling update** `maxUnavailable: 0, maxSurge: 1` : un nouveau pod démarre et devient *ready*
avant qu'un ancien soit arrêté → **zéro interruption**.

**Kustomize** (`kubectl apply -k`) : assemble les manifests. Le `configMapGenerator` ajoute un
hash au nom de la ConfigMap (`devops-api-config-2h42mbdb5h`) : changer la config change le nom,
donc le Deployment, donc déclenche un rolling update automatique.

**`kind load docker-image`** copie l'image locale dans le nœud kind : pas besoin de registre.
**Tag immuable** : `deploy.sh` retague l'image avec son ID de contenu (`devops-api:img-4f9608e9c014`).
Sans ça, reconstruire `devops-api:dev` et redéployer ne changeait **pas** la spec du Deployment
(même nom d'image) → aucun rolling update, les pods gardaient l'ancienne image (bug trouvé et
corrigé, issue #27). En CI, le tag est le SHA du commit, immuable lui aussi.
D'où `imagePullPolicy: IfNotPresent` (sinon, avec le tag `latest`, Kubernetes essaierait de
télécharger l'image).

**Pas d'Ingress** : il faudrait un contrôleur (ingress-nginx est archivé, kind n'en fournit pas) ;
le port-forward suffit en local. En production : Gateway API + un contrôleur, ou un LoadBalancer cloud.

**Attention** : `kubectl port-forward svc/...` se connecte à **un seul pod** (pas de
répartition de charge). En CI, on passe par un Service **NodePort** pour atteindre le vrai Service.
Conséquence du stockage en mémoire : créer un item puis le relire via le Service peut tomber sur
l'autre pod (404). Les smoke tests de la CI vérifient donc des codes de statut, pas une relecture.

### Monitoring dans le cluster : `k8s/monitoring/`

- **Prometheus** utilise la **découverte de services Kubernetes** (`kubernetes_sd_configs`,
  `role: pod`) : il interroge l'API Kubernetes et scrape chaque pod annoté
  `prometheus.io/scrape: "true"`. Si on passe à 5 replicas, les 5 sont scrapés automatiquement.
  Il a besoin d'un **ServiceAccount + ClusterRole** en lecture seule sur les pods (RBAC, moindre privilège).
- **Grafana** et **Jaeger** : mêmes fichiers de config que compose, injectés en ConfigMaps par `deploy.sh`.
- **Pourquoi pas Helm / kube-prometheus-stack ?** Ce chart installe une dizaine de composants
  (Operator, Alertmanager, node-exporter, kube-state-metrics…) et consomme ~2 Go de RAM : trop pour
  une machine à 8 Go, et beaucoup plus difficile à expliquer. Les manifests simples font exactement
  ce dont on a besoin. En production on utiliserait le chart ou un service managé.

---

## 7. CI/CD : `.github/workflows/ci.yml`

**CI** (intégration continue) : à chaque PR, on vérifie automatiquement que le code est correct.
**CD** (déploiement continu) : à chaque merge sur `main`, on publie et on déploie automatiquement.

```
lint ─► test ─┐
   └─► sast ──┴─► build ─► trivy ─► deploy-dast ─► push (main uniquement)
                                   (kind + smoke tests + ZAP)
```

| Choix | Pourquoi |
|---|---|
| `needs:` entre jobs | on n'exécute pas les étapes coûteuses si le lint échoue (*fail fast*) ; `test` et `sast` en parallèle |
| L'image est construite **une seule fois** et passée en artefact | ce qui est scanné, déployé et publié est **exactement la même image** |
| `push` seulement sur `main`, **après** `deploy-dast` | une PR non relue ne publie jamais d'image ; on ne publie qu'une image scannée **et** déployée avec succès |
| Tags `latest` + SHA | `latest` pour la commodité ; le SHA pour la traçabilité (quelle image ↔ quel commit) et le rollback |
| kind **éphémère** | un vrai cluster Kubernetes gratuit, créé et détruit dans le job : on teste les manifests réels |
| `permissions: contents: read` | le token de la CI ne peut rien modifier (moindre privilège) |
| Actions épinglées par **SHA** | un tag (`v4`) peut être déplacé par un attaquant (attaques réelles sur `tj-actions`, `trivy-action`) ; un SHA est immuable |
| `concurrency` | un nouveau push annule l'exécution précédente de la même branche |
| Secrets Docker Hub en **GitHub Secrets** | chiffrés, masqués dans les logs, jamais dans le code ; on utilise un **token** révocable, pas le mot de passe |

**Protection de `main`** : PR obligatoire, les 6 checks doivent être verts, branche à jour avec
`main` (*strict*), conversations résolues, pas de force-push.

---

## 8. Sécurité : SAST, scan d'image, DAST

| | **SAST** | **Scan d'image (SCA)** | **DAST** |
|---|---|---|---|
| Analyse | le **code source**, sans l'exécuter | les **paquets** de l'image (OS + Python) | l'application **en fonctionnement**, de l'extérieur |
| Outil | Bandit (+ règles `S` de ruff) | Trivy | OWASP ZAP |
| Trouve | `eval`, mots de passe en dur, SQL construit à la main, `subprocess` avec `shell=True`… | CVE connues dans les dépendances | en-têtes de sécurité manquants, fuites d'informations, injections, erreurs serveur… |
| Quand | très tôt (*shift left*) | après le build | après le déploiement |

**Bandit** : 0 problème. Bloquant à partir de la sévérité MEDIUM.

**Trivy** : 0 CRITICAL ; les CVE Debian restantes (HIGH/MEDIUM) n'ont pour la plupart **pas de
correctif publié**. Bloquer dessus rendrait la pipeline rouge sans action possible → rapport complet
non bloquant + blocage sur les **CRITICAL corrigeables** (`ignore-unfixed`). Correction faite :
suppression de pip (3 CVE Python → 0).

**ZAP** : deux scans contre l'API déployée dans kind :
- *baseline* : scan **passif** (observe les réponses : en-têtes, cookies, fuites) ;
- *API scan* : lit `/openapi.json` et envoie des **attaques actives** sur chaque endpoint
  (injections, fuzzing des paramètres).
Les rapports HTML/JSON/Markdown sont des artefacts de la CI.

**Résultat et boucle de correction** : le premier scan a trouvé 2 alertes **Low**
(`X-Content-Type-Options` et `Cross-Origin-Resource-Policy` manquants) + 1 informative (contenu
mis en cache). Une issue (#24) a été ouverte et corrigée (PR #25) en ajoutant ces en-têtes dans
le middleware. Nouveau scan : **0 High, 0 Medium, 0 Low**. Restent 2 alertes *informatives* :
« Client Error response code » (nos 404/422 face aux entrées fuzzées : c'est le comportement
attendu) et « Non-Storable Content » (conséquence voulue de `no-store`).

**Pourquoi ZAP ne bloque pas la pipeline (`-I`) ?** Ses alertes WARN demandent une analyse
humaine (faux positifs possibles) ; on archive le rapport et on traite les constats par issue,
comme ici. Les **smoke tests**, eux, sont bloquants. Évolution possible : un fichier de règles
ZAP qui fait échouer la CI sur des alertes précises.

---

## 9. Workflow GitHub

- **Issues** : une par tâche, avec critères d'acceptation, rangées dans un **GitHub Project** (Kanban).
- **Une branche + une PR par issue**, `Closes #n` ferme l'issue au merge.
- **Conventional Commits** : `feat:`, `fix:`, `build:`, `ci:`, `docs:`, `chore:` → historique lisible.
- **Squash merge** : un commit propre par PR sur `main`.
- **Peer review** : un camarade relit une PR de code (ici la pagination de `GET /items`), commente les lignes, on répond et on résout chaque conversation avant le merge.

---

## 10. Choix de versions

- **Python 3.14** partout (local, Docker, CI) : toutes les dépendances publient des wheels 3.14,
  testé dès le départ. Avoir la même version partout évite le « ça marche chez moi ».
- **Versions épinglées** (`==`) dans `requirements*.txt` : builds reproductibles ; la mise à jour
  devient une décision explicite (idéalement automatisée par Dependabot/Renovate).
- `httpx2` au lieu de `httpx` pour le `TestClient` : Starlette a déprécié `httpx`.
