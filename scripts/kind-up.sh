#!/usr/bin/env bash
# Crée le cluster kind "devops" s'il n'existe pas déjà.
set -euo pipefail
CLUSTER="${CLUSTER:-devops}"
if kind get clusters | grep -qx "$CLUSTER"; then
  echo "Cluster '$CLUSTER' déjà présent"
else
  kind create cluster --name "$CLUSTER" --config k8s/kind-config.yaml --wait 120s
fi
kubectl cluster-info --context "kind-$CLUSTER"
