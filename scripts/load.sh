#!/usr/bin/env bash
# Génère du trafic (succès + erreurs 404/422) pour alimenter métriques, logs et traces.
# Usage : bash scripts/load.sh [URL] [NB_ITERATIONS]
set -uo pipefail   # pas de -e : une requête en échec ne doit pas arrêter le script
URL="${1:-http://localhost:8000}"
N="${2:-200}"
fail=0
req() { curl -s -o /dev/null --max-time 5 "$@" || fail=$((fail + 1)); }
for i in $(seq 1 "$N"); do
  req -X POST "$URL/items" -H 'Content-Type: application/json' -d "{\"name\":\"item-$i\",\"price\":$((i % 50))}"
  req "$URL/items"
  req "$URL/items/$i"
  if (( i % 5 == 0 )); then req "$URL/items/999999"; fi                                    # 404
  if (( i % 10 == 0 )); then req -X POST "$URL/items" -H 'Content-Type: application/json' \
       -d '{"name":"","price":-1}'; fi                                                    # 422
done
echo "Trafic envoyé : $N itérations vers $URL ($fail requêtes en échec réseau)"
