#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
DATA_ROOT="${1:-${CAOS_DATA_ROOT:-}}"
MODELS_ROOT="${2:-${CAOS_MODELS_ROOT:-}}"
[ -n "$DATA_ROOT" ] && [ -n "$MODELS_ROOT" ] || { echo "Usage: scripts/precompute.sh DATA_ROOT MODELS_ROOT [run.py options]" >&2; exit 2; }
shift $(( $# >= 2 ? 2 : $# ))
export CAOS_DATA_ROOT="$DATA_ROOT" CAOS_MODELS_ROOT="$MODELS_ROOT"
VP=".venv-gpu/Scripts/python.exe"; [ -x "$VP" ] || VP=".venv-gpu/bin/python"; [ -x "$VP" ] || VP=".venv/Scripts/python.exe"; [ -x "$VP" ] || VP=".venv/bin/python"
[ -x "$VP" ] || { echo "No .venv-gpu or .venv environment: run scripts/setup.sh first (never a global interpreter)." >&2; exit 1; }
"$VP" data-pipeline/fetch.py --data-root "$DATA_ROOT" --models-root "$MODELS_ROOT" --check-paths
# D-02: the measured lanes first, so the bake's real-samples stage reads the fresh GeoMet record and its validation
# stage checks all three lane records
"$VP" data-pipeline/run_particles.py --data-root "$DATA_ROOT" --models-root "$MODELS_ROOT"
"$VP" data-pipeline/run_geomet.py --data-root "$DATA_ROOT" --models-root "$MODELS_ROOT" --fit-checkpoint
"$VP" data-pipeline/run_iron_plant.py --data-root "$DATA_ROOT"
"$VP" data-pipeline/run.py --data-root "$DATA_ROOT" --models-root "$MODELS_ROOT" "$@"
