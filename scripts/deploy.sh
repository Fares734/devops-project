#!/usr/bin/env bash
# Charge l'image dans kind puis déploie l'API (et le monitoring si présent).
# Usage : bash scripts/deploy.sh [IMAGE]   (défaut : devops-api:dev, construite si absente)
set -euo pipefail
CLUSTER="${CLUSTER:-devops}"
IMAGE="${1:-devops-api:dev}"
WITH_MONITORING="${WITH_MONITORING:-1}"
kubectl config use-context "kind-$CLUSTER" >/dev/null

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  echo ">> Build de l'image $IMAGE"; docker build -t "$IMAGE" .
fi
echo ">> Chargement de $IMAGE dans les nœuds kind (pas besoin de registre)"
kind load docker-image "$IMAGE" --name "$CLUSTER"

if [ "$WITH_MONITORING" = "1" ] && [ -d k8s/monitoring ]; then
  echo ">> Déploiement du monitoring (Prometheus, Grafana, Jaeger)"
  kubectl apply -k k8s/monitoring
  # ConfigMaps générées depuis les fichiers de monitoring/ (une seule source pour compose et k8s)
  cm() { kubectl -n monitoring create configmap "$1" "${@:2}" --dry-run=client -o yaml | kubectl apply -f -; }
  cm prometheus-config --from-file=prometheus.yml=monitoring/prometheus/prometheus-k8s.yml
  cm grafana-datasources --from-file=monitoring/grafana/provisioning/datasources/
  cm grafana-dashboard-providers --from-file=monitoring/grafana/provisioning/dashboards/
  cm grafana-dashboards --from-file=monitoring/grafana/dashboards/
  # Redémarre Prometheus/Grafana pour prendre en compte une config modifiée
  kubectl -n monitoring rollout restart deployment/prometheus deployment/grafana
fi

echo ">> Déploiement de l'API avec l'image $IMAGE"
kubectl kustomize k8s | sed "s#image: farestekaya/devops-api:latest#image: $IMAGE#" | kubectl apply -f -
kubectl -n devops-api rollout status deployment/devops-api --timeout=180s
if [ "$WITH_MONITORING" = "1" ] && [ -d k8s/monitoring ]; then
  for d in prometheus grafana jaeger; do kubectl -n monitoring rollout status "deployment/$d" --timeout=300s; done
fi
kubectl get pods -A -l 'app in (devops-api,prometheus,grafana,jaeger)' -o wide
