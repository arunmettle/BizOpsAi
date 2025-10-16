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

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
