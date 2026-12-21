#!/usr/bin/env bash
# Supprime le cluster kind.
set -euo pipefail
kind delete cluster --name "${CLUSTER:-devops}"
