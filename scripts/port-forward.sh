#!/usr/bin/env bash
# Expose les services du cluster sur localhost (Ctrl+C pour arrêter).
set -uo pipefail
pids=()
fwd() { kubectl -n "$1" port-forward "svc/$2" "$3" >/dev/null 2>&1 & pids+=($!); echo "  $4 -> http://localhost:${3%%:*}"; }
trap 'kill "${pids[@]}" 2>/dev/null' EXIT INT TERM
echo "Port-forward actifs :"
fwd devops-api devops-api 8081:80 "API       "
if kubectl get ns monitoring >/dev/null 2>&1; then
  fwd monitoring prometheus 9090:9090 "Prometheus"
  fwd monitoring grafana 3000:3000 "Grafana   "
  fwd monitoring jaeger 16686:16686 "Jaeger    "
fi
wait
