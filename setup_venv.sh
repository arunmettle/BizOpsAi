#!/usr/bin/env bash
set -e

# Pick python3 if available, else python
if command -v python3 >/dev/null 2>&1; then
  PY=python3
else
  PY=python
fi

"$PY" -m venv .venv

# Activate venv (POSIX or Windows layout)
if [ -f ".venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
elif [ -f ".venv/Scripts/activate" ]; then
  # shellcheck disable=SC1091
  source .venv/Scripts/activate
fi

python -m pip install -U pip
python -m pip install -e .[dev]

if [ ! -f .env ]; then
  cp .env.example .env || true
fi
echo "Venv ready. Activate with: source .venv/bin/activate (or .venv\\Scripts\\Activate.ps1 on Windows)"
