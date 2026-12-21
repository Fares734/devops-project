#!/usr/bin/env bash
# Génère du trafic (succès + erreurs 404/422) pour alimenter métriques, logs et traces.
# Usage : bash scripts/load.sh [URL] [NB_ITERATIONS]
set -euo pipefail
URL="${1:-http://localhost:8000}"
N="${2:-200}"
for i in $(seq 1 "$N"); do
  curl -s -o /dev/null -X POST "$URL/items" -H 'Content-Type: application/json' \
       -d "{\"name\":\"item-$i\",\"price\":$((i % 50))}"
  curl -s -o /dev/null "$URL/items"
  curl -s -o /dev/null "$URL/items/$i"
  if (( i % 5 == 0 )); then curl -s -o /dev/null "$URL/items/999999"; fi                # 404
  if (( i % 10 == 0 )); then curl -s -o /dev/null -X POST "$URL/items" \
       -H 'Content-Type: application/json' -d '{"name":"","price":-1}'; fi              # 422
done
echo "Trafic envoyé : $N itérations vers $URL"
