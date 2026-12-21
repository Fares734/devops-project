# Présentation : plan de 10 minutes (10 slides)

Répartition indicative : **~7 min de présentation + démo, ~3 min de questions** (adapter si le
jury fait poser les questions à part). Afficher la démo en direct si possible, sinon les captures
de `docs/EVIDENCE.md`.

| # | Slide | Durée | Contenu | À dire (idée clé) |
|---|---|---|---|---|
| 1 | **Titre & objectif** | 0:30 | Nom, projet « devops-api », lien du dépôt, badge CI vert | « Une petite API, mais toute la chaîne DevOps autour : du commit jusqu'au cluster, observée et sécurisée. » |
| 2 | **Architecture** | 1:00 | Schéma du README (API, Prometheus, Grafana, Jaeger, kind, CI) | Les 3 environnements : local (Python), compose, Kubernetes ; une seule config de monitoring partagée. |
| 3 | **Backend (< 150 lignes)** | 0:45 | 5 endpoints, Pydantic, 137 lignes, 16 tests, 99 % de couverture | 422 automatiques grâce à Pydantic ; stockage en mémoire = choix assumé (limite avec 2 replicas). |
| 4 | **Workflow GitHub** | 0:45 | Capture du Project + liste des PR (une par issue) + protection de `main` + peer review | Issue → branche → PR → CI verte → squash merge ; Conventional Commits. |
| 5 | **Pipeline CI/CD** | 1:15 | Capture de la pipeline verte (graphe des jobs) | Une image construite une fois, scannée, déployée et publiée telle quelle ; push uniquement sur `main` ; kind éphémère. |
| 6 | **Conteneurisation** | 0:45 | Dockerfile multi-stage, non-root, healthcheck, compose, image Docker Hub (latest + SHA) | slim plutôt qu'Alpine ; pip retiré après le rapport Trivy. |
| 7 | **Kubernetes** | 1:00 | `kubectl get pods -A` (2 replicas + monitoring), extrait du Deployment | Probes readiness/liveness, requests/limits, securityContext, PSA `restricted`, rolling update sans interruption. |
| 8 | **Observabilité** | 1:30 | **Démo** : `load.sh` → dashboard Grafana (req/s, p95, erreurs) → un log JSON → même `trace_id` dans Jaeger | Métriques = combien, logs = quoi, traces = où. Corrélation par `trace_id`. |
| 9 | **Sécurité** | 1:00 | Rapport Bandit (0 problème), résumé Trivy, rapport ZAP (avant/après) | SAST (code), SCA (image), DAST (application en marche) ; ZAP a trouvé 2 alertes Low → issue → PR → 0. |
| 10 | **Bilan & leçons** | 0:30 | 3 leçons + 3 améliorations | Voir ci-dessous. |

**Leçons à citer (slide 10)** : (1) automatiser tôt (la CI a détecté des choses que je n'aurais
pas vues : CVE dans pip, en-têtes manquants trouvés par ZAP, tag d'image réutilisé) ; (2) l'observabilité se conçoit dès le code (labels de route, trace_id) ;
(3) la sécurité est une suite de petits choix (non-root, épinglage, secrets, moindre privilège).

**Améliorations à citer** : base de données (PostgreSQL) pour un service stateless ; déploiement
cloud (EKS/GKE/AKS ou Cloud Run) avec Gateway/Ingress + TLS ; GitOps (Argo CD) ; alertes
Prometheus/Alertmanager ; signature d'image (cosign) et SBOM ; Dependabot.

### Démo de secours (si le live échoue)

```bash
docker compose up -d --build && bash scripts/load.sh http://localhost:8000 100
# Grafana http://localhost:3000  ·  Jaeger http://localhost:16686  ·  docker compose logs api | tail
```

---

## 15 questions probables et réponses courtes

**1. Pourquoi FastAPI ?**
Concis (indispensable sous 150 lignes), validation automatique par Pydantic (422 sans code),
documentation OpenAPI générée (réutilisée par ZAP), performant (ASGI).

**2. Que se passe-t-il avec 2 replicas et un stockage en mémoire ?**
Chaque pod a ses propres données : incohérences entre pods et perte au redémarrage. C'est une
limite assumée du sujet ; en production : base de données externe → API *stateless*.

**3. Différence entre readinessProbe et livenessProbe ?**
Readiness : « suis-je prêt à recevoir du trafic ? » (sinon retiré du Service). Liveness : « suis-je
vivant ? » (sinon redémarré). Une readiness qui échoue ne redémarre pas le pod.

**4. Différence entre requests et limits ?**
Requests = réservation utilisée par le scheduler pour placer le pod. Limits = plafond : CPU
ralenti au-delà, mémoire → OOMKilled.

**5. Pourquoi ne pas tourner en root ?**
Si l'application est compromise, l'attaquant hérite des droits du processus. Non-root + `drop ALL`
+ racine en lecture seule + pas d'escalade = surface d'attaque minimale. PSA `restricted` l'impose.

**6. Différence SAST / DAST ?**
SAST analyse le code sans l'exécuter (Bandit) : tôt, précis sur la ligne. DAST attaque
l'application déployée de l'extérieur (ZAP) : trouve ce qui n'apparaît qu'à l'exécution (en-têtes,
configuration, erreurs serveur). Complémentaires. Trivy ajoute l'analyse des dépendances (CVE).

**7. Pourquoi Trivy n'est pas bloquant ?**
La plupart des CVE de l'image Debian n'ont pas de correctif publié : bloquer = pipeline rouge sans
action possible. On publie le rapport complet et on bloque seulement les CRITICAL **corrigeables**.
Et on a agi sur ce qui était corrigeable (suppression de pip : 3 CVE Python → 0).

**8. Comment sont gérés les secrets ?**
GitHub Secrets (chiffrés, masqués dans les logs), utilisés uniquement par le job `push` sur `main`
(jamais exposés aux PR). Token Docker Hub révocable, pas le mot de passe. Rien dans le code.

**9. Pourquoi un histogramme et pas une moyenne pour la latence ?**
La moyenne cache les requêtes lentes ; l'histogramme permet de calculer des quantiles (p95, p99)
côté Prometheus, agrégeables entre plusieurs pods.

**10. Pourquoi le label `route` et pas l'URL ?**
Une URL par id = une série temporelle par id → explosion de cardinalité et de mémoire dans
Prometheus. Le template `/items/{item_id}` garde un nombre de séries fixe.

**11. Comment relier un log à une trace ?**
Le `trace_id` OpenTelemetry est écrit dans chaque log JSON et renvoyé dans l'en-tête `X-Trace-Id` ;
on le colle dans la recherche Jaeger pour voir la trace.

**12. Pourquoi kind et pas minikube ?**
kind lance Kubernetes dans des conteneurs Docker : rapide, léger, et c'est l'outil standard pour
créer des clusters éphémères en CI (action officielle `helm/kind-action`).

**13. Comment l'image arrive-t-elle dans kind sans registre ?**
`kind load docker-image` copie l'image locale dans le nœud ; `imagePullPolicy: IfNotPresent` évite
que Kubernetes tente de la télécharger. `deploy.sh` utilise un tag immuable (ID de l'image) : sinon
redéployer le même tag ne déclenche pas de rolling update.

**14. Comment faire un rollback ?**
Chaque image est taguée avec le SHA du commit : `kubectl set image deployment/devops-api
api=farestekaya/devops-api:<ancien-sha>` ou `kubectl rollout undo deployment/devops-api`
(Kubernetes garde l'historique des ReplicaSets, `revisionHistoryLimit: 3`).

**15. Que changeriez-vous pour la production / le cloud ?**
Cluster managé (EKS/GKE/AKS), Ingress/Gateway + TLS, base de données managée, autoscaling (HPA),
GitOps (Argo CD), alerting (Alertmanager), stockage durable pour Prometheus/Jaeger, signature
d'image (cosign), SBOM, Dependabot, NetworkPolicies.

### Questions bonus (si le temps le permet)

- *Pourquoi épingler les actions par SHA ?* Un tag peut être déplacé vers du code malveillant
  (attaques réelles sur `tj-actions/changed-files` et `trivy-action`) ; un SHA est immuable.
- *Pourquoi multi-stage ?* L'image finale ne contient que le nécessaire à l'exécution : plus
  petite, moins de CVE, moins d'outils pour un attaquant.
- *Pourquoi pas de Helm ?* Manifests simples suffisants, lisibles et légers (8 Go de RAM) ;
  kube-prometheus-stack = ~2 Go et beaucoup de composants inutiles ici.
