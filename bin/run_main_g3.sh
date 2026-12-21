#!/bin/bash
# Builds the G3 Uzbekistan team from the default roster.
#
# Usage:
#   bin/run_main_g3.sh [ROSTER] [NUM_ACTIVE_PLAYERS] [MAIN_OPTIONS...]
#
#   ROSTER              roster TOML (default: input_data/default_G3.toml)
#   NUM_ACTIVE_PLAYERS  7, 9 or 11 (default: 7)
#   MAIN_OPTIONS        any further arguments are passed to main.py, e.g.
#                       --change_penalty 3 --repeat_penalty 0 --periods_per_half 3
#
# Examples:
#   bin/run_main_g3.sh
#   bin/run_main_g3.sh input_data/default_G3.toml 7 --change_penalty 3

set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${SRC}/.venv/bin/python"
[[ -x "$PYTHON" ]] || PYTHON="python3"

ROSTER="${1:-${SRC}/input_data/default_G3.toml}"
NUM="${2:-7}"
shift $(( $# < 2 ? $# : 2 ))
DB="${SRC}/database/G3_uzbekistan.toml"

if [[ ! -f "$ROSTER" ]]; then
    echo "Error: roster file not found: $ROSTER" >&2
    exit 1
fi

"$PYTHON" "${SRC}/main.py" \
    --players_file "$ROSTER" \
    --players_db "$DB" \
    --num_active_players "$NUM" \
    --change_penalty 3 \
    --name "G3 Uzbekistan"
