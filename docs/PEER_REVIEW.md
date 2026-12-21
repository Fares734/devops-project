# Peer review : guide et modèles de commentaires

Le barème note **les retours que l'on donne** dans la relecture d'un camarade : ils doivent être
**constructifs, précis et respectueux**. Ce guide sert dans les deux sens : relire la PR d'un
camarade, et répondre aux commentaires reçus sur sa propre PR.

## 1. Déroulé d'une relecture (≈ 30 min)

1. **Comprendre avant de juger** : lire la description de la PR et l'issue liée. Que doit faire ce changement ?
2. **Vérifier que la CI est verte** et regarder les artefacts (rapports de tests, SAST, DAST).
3. **Lire le diff fichier par fichier** (onglet *Files changed*) en cochant *Viewed* au fur et à mesure.
4. **Tester si possible** : `gh pr checkout <n>` puis lancer les commandes de la section *Comment vérifier*.
5. **Commenter sur la ligne concernée** (clic sur le `+` à gauche de la ligne). Utiliser *Add suggestion* pour proposer un correctif applicable en un clic.
6. **Conclure** par *Review changes* avec un résumé et l'une des trois décisions :
   - **Comment** : remarques sans avis bloquant ;
   - **Approve** : prêt à merger (éventuellement avec des remarques mineures) ;
   - **Request changes** : au moins un point bloquant (bug, faille, exigence non remplie).

En ligne de commande :

```bash
gh pr list --repo <camarade>/<depot>
gh pr checkout <n> --repo <camarade>/<depot>
gh pr review <n> --repo <camarade>/<depot> --comment --body-file review.md
# ou --approve / --request-changes
```

## 2. Grille de relecture (DevOps)

| Domaine | Points à vérifier |
|---|---|
| **Fonctionnel** | Les endpoints répondent-ils comme décrit ? Codes HTTP corrects (201, 404, 422) ? Cas limites (id inexistant, corps vide, mauvais type) ? Backend < 150 lignes ? |
| **Tests** | Cas nominaux **et** cas d'erreur testés ? Tests indépendants les uns des autres ? Couverture mesurée ? |
| **Lisibilité** | Noms clairs ? Fonctions courtes ? Code mort, `print` de debug, commentaires obsolètes ? |
| **Docker** | Image slim/multi-stage ? Utilisateur **non-root** ? `.dockerignore` ? Versions épinglées ? HEALTHCHECK ? Ordre des couches favorable au cache ? |
| **CI/CD** | Déclenchée sur PR et main ? Étapes dans un ordre logique (fail fast) ? Push d'image limité à main ? Rapports conservés en artefacts ? |
| **Sécurité** | **Aucun secret** dans le code, le Dockerfile ou les logs ? Secrets via GitHub Secrets ? SAST et DAST présents, résultats analysés ? Permissions CI minimales ? |
| **Kubernetes** | Probes readiness/liveness ? requests/limits ? securityContext ? Plusieurs replicas ? Labels cohérents entre Deployment et Service ? |
| **Observabilité** | Métriques utiles (compteur, latence) avec des labels à cardinalité maîtrisée ? Logs structurés ? Traces exportées ? Dashboard versionné ? |
| **Documentation** | README permettant de lancer le projet sans aide ? Exemples `curl` ? PR décrite avec `Closes #n` ? |

## 3. Règles d'un bon commentaire

- **Parler du code, pas de la personne** : « cette fonction pourrait… » plutôt que « tu as oublié… ».
- **Expliquer le pourquoi** : un risque, une règle, une source (doc officielle, OWASP, 12-factor).
- **Proposer une solution** concrète (bloc *suggestion* ou extrait de code).
- **Indiquer l'importance** avec un préfixe (*Conventional Comments*) :

| Préfixe | Signification | Bloquant ? |
|---|---|---|
| `praise:` | ce qui est bien fait (au moins un par relecture) | non |
| `question:` | demande de clarification, sans présupposer d'erreur | non |
| `suggestion:` | amélioration proposée | non, sauf mention |
| `nitpick:` | détail de style | non |
| `issue (bloquant):` | bug, faille ou exigence non remplie | **oui** |
| `thought:` | piste de réflexion pour plus tard | non |

- **Être précis** : citer la ligne, le fichier, la commande qui échoue et le résultat obtenu.
- **Rester bref et poli** ; remercier pour le travail.

## 4. Modèles de commentaires à adapter

> Remplacer les `<…>` ; ne garder que ce qui s'applique **réellement** à la PR relue.

**Ouverture du résumé de relecture**
```
Merci pour cette PR <titre> ! J'ai lu le diff, lancé `<commande>` en local et regardé les
artefacts de la CI. Globalement <appréciation sincère>. Quelques remarques ci-dessous,
classées par importance : <n> bloquante(s), <n> suggestion(s), <n> détail(s).
```

**Points positifs (praise)**
```
praise: très bonne idée d'utiliser un build multi-stage : l'image finale ne contient que le
runtime, ce qui la rend plus petite et réduit la surface d'attaque.
```
```
praise: les tests couvrent aussi les cas d'erreur (404 et 422), c'est exactement ce qui évite
les régressions sur la validation.
```

**Sécurité**
```
issue (bloquant): le token Docker Hub apparaît en clair ligne <n> de `<fichier>`. Même supprimé
dans un commit suivant, il reste dans l'historique Git. Je propose de le révoquer sur Docker Hub,
d'en générer un nouveau et de le stocker dans un GitHub Secret (`DOCKERHUB_TOKEN`) utilisé via
`${{ secrets.DOCKERHUB_TOKEN }}`.
```
```
suggestion: le conteneur tourne en root (pas d'instruction `USER`). Si l'application est
compromise, l'attaquant serait root dans le conteneur. Proposition :
RUN useradd --uid 10001 --no-create-home app
USER 10001
(et `runAsNonRoot: true` côté Kubernetes).
```
```
question: le rapport ZAP liste <alerte> (<niveau>). As-tu pu l'analyser ? Si c'est un faux
positif, une ligne d'explication dans la PR ou le rapport aiderait le correcteur.
```

**Docker**
```
suggestion: `COPY . .` avant `pip install` invalide le cache Docker à chaque modification du
code, donc les dépendances sont réinstallées à chaque build. Copier d'abord `requirements.txt`,
installer, puis copier le code accélère nettement les builds.
```
```
nitpick: l'image de base utilise le tag `latest` ; épingler une version (`python:3.x-slim`)
rend le build reproductible.
```

**CI/CD**
```
question: le job de push vers Docker Hub s'exécute aussi sur les pull requests. Est-ce voulu ?
Ajouter `if: github.ref == 'refs/heads/main'` éviterait de publier une image non relue.
```
```
suggestion: l'image est reconstruite dans le job de push alors qu'elle a déjà été construite et
scannée plus tôt. La passer en artefact (`docker save` / `docker load`) garantit que l'image
publiée est exactement celle qui a été testée.
```

**Kubernetes**
```
suggestion: le Deployment n'a pas de `readinessProbe`. Pendant un rolling update, Kubernetes
peut envoyer du trafic à un pod pas encore prêt → erreurs 502/connexion refusée.
Exemple : readinessProbe: { httpGet: { path: /health, port: 8000 }, periodSeconds: 5 }.
```
```
issue (bloquant): le selector du Service (`app: api`) ne correspond pas aux labels du pod
(`app: my-api`) : le Service n'a aucun endpoint (`kubectl get endpoints` est vide). À aligner.
```

**Observabilité**
```
suggestion: le label `path` du compteur contient l'URL réelle (`/items/42`) : chaque id crée une
nouvelle série Prometheus (explosion de cardinalité). Utiliser le template de route
(`/items/{id}`) garde un nombre de séries constant.
```
```
question: les logs sont-ils en JSON en production ? Je vois un format texte dans `docker logs`.
Un champ `trace_id` permettrait aussi de relier un log à sa trace dans Jaeger.
```

**Tests et code**
```
suggestion: les tests partagent le même stockage en mémoire, donc leur résultat dépend de
l'ordre d'exécution. Une fixture qui vide le stockage avant chaque test les rendrait indépendants.
```
```
nitpick: `print()` ligne <n> semble être un reste de debug ; le logger structuré serait plus adapté.
```

**Documentation**
```
suggestion: le README indique `docker run …` mais pas le port exposé ; j'ai dû lire le
Dockerfile pour trouver `8000`. Un exemple complet (`docker run -p 8000:8000 …` puis
`curl localhost:8000/health`) aiderait.
```

**Conclusion**
```
Très bon travail dans l'ensemble, en particulier <point fort>. Le seul point bloquant pour moi
est <point> ; le reste est optionnel. Je repasse volontiers après ta mise à jour. 👍
```

## 5. Répondre aux commentaires reçus

- Remercier et répondre à **chaque** commentaire (même par « Corrigé dans <sha> »).
- Si on n'est pas d'accord : expliquer le choix avec un argument, sans se justifier à l'excès.
  > « Bonne remarque. J'ai gardé `-I` sur ZAP volontairement : les alertes WARN nécessitent une
  > analyse humaine ; elles sont traitées par issue (voir #24). Je l'ai précisé dans le README. »
- Pousser les corrections sur la **même branche** (la PR se met à jour), puis *Resolve conversation*.
- Redemander une relecture (*Re-request review*) si des changements importants ont été faits.

## 6. Ce qu'il ne faut pas faire

- Commentaires vagues (« pas terrible », « à revoir ») ou sans justification.
- Ton sarcastique ou personnel ; majuscules ; « évidemment », « il suffit de ».
- Réécrire toute la PR dans les commentaires : se concentrer sur les points importants.
- Approuver sans avoir lu (*LGTM* seul) : la note porte sur la qualité du retour.
- Inventer des problèmes pour « remplir » la relecture : un retour honnête et court vaut mieux.
