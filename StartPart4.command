#!/bin/zsh
set -e
export PATH="$HOME/.docker/bin:$PATH"
cd -- "$(dirname -- "$0")"
if [[ -d insurance-final-project ]]; then
  cd -- insurance-final-project
fi
if [[ ! -f scripts/start_local.py || ! -f requirements.txt ]]; then
  echo 'Keep this launcher beside the insurance-final-project folder, or in the GitHub repository root.'
  exit 1
fi
export PYTHONDONTWRITEBYTECODE=1
if [[ -z "${RUNTIME_DIR:-}" && -d ../../work/live_runtime ]]; then
  export RUNTIME_DIR="$(cd ../../work/live_runtime && pwd)"
fi
if [[ -x .venv/bin/python ]]; then
  P4_PY=.venv/bin/python
elif [[ -x ../../work/venv/bin/python ]]; then
  P4_PY=../../work/venv/bin/python
else
  echo 'Install a Python 3.12 virtual environment and requirements.txt as described in README.md first.'
  read
  exit 1
fi
exec "$P4_PY" scripts/start_local.py
