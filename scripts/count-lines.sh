#!/usr/bin/env bash
# Vérifie que le code applicatif (app/*.py) fait STRICTEMENT moins de 150 lignes.
set -euo pipefail
LIMIT=150
total=$(cat app/*.py | wc -l)
echo "Lignes de code applicatif (app/*.py) : ${total} / limite < ${LIMIT}"
wc -l app/*.py
if [ "${total}" -ge "${LIMIT}" ]; then
  echo "ERREUR : limite de ${LIMIT} lignes atteinte" >&2
  exit 1
fi
