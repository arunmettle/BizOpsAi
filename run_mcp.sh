#!/usr/bin/env bash
set -e

# Activate venv if present (POSIX or Windows layout)
if [ -f ".venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
elif [ -f ".venv/Scripts/activate" ]; then
  # shellcheck disable=SC1091
  source .venv/Scripts/activate
fi

python -m app.mcp.server
