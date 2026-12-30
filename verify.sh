#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
# The release gate: every check, in order. Prints ALL GREEN only when all of them pass.
set -euo pipefail
cd "$(dirname "$0")"
PY="${READPATH_PY:-.venv/bin/python}"

echo "== python lint (ruff, warnings are errors)"
"$PY" -m ruff check readpath neurons gateway tests scripts

echo "== python tests (unit, adversarial, property)"
"$PY" -m pytest -q -p no:warnings

echo "== web: typecheck, tests, build, CSP"
(cd web && npm run --silent check)

echo "== web: dependency audit"
(cd web && npm audit --audit-level=low)

echo "ALL GREEN"
