#!/bin/bash
# Starts the Streamlit interface. Additional arguments are passed to Streamlit.

set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${SRC}/.venv/bin/python"
[[ -x "$PYTHON" ]] || PYTHON="python3"

cd "$SRC"
exec "$PYTHON" -m streamlit run app.py --server.headless true --server.address 0.0.0.0 "$@"
