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
P4_PY=''
if [[ -x .venv/bin/python ]]; then
  P4_PY=.venv/bin/python
elif [[ -n "${P4_PYTHON:-}" ]]; then
  "$P4_PYTHON" scripts/start_local.py --check-python
  "$P4_PYTHON" -m venv .venv
  P4_PY=.venv/bin/python
elif [[ -x ../../work/venv/bin/python ]]; then
  P4_PY=../../work/venv/bin/python
else
  for P4_CANDIDATE in python3.15 python3.14 python3.13 python3.12 python3.11 python3 python; do
    if command -v "$P4_CANDIDATE" >/dev/null 2>&1 && "$P4_CANDIDATE" scripts/start_local.py --check-python >/dev/null 2>&1; then
      "$P4_CANDIDATE" -m venv .venv
      P4_PY=.venv/bin/python
      break
    fi
  done
fi
if [[ -z "$P4_PY" ]]; then
  echo 'Install ordinary CPython 3.11, 3.12, 3.13, 3.14 or 3.15, then retry. See README.md.'
  exit 1
fi
if ! "$P4_PY" scripts/start_local.py --check-python; then
  echo 'The selected environment is unsupported. Keep it, rename it and create a supported .venv as described in README.md.'
  exit 1
fi
if ! "$P4_PY" scripts/start_local.py --check-environment; then
  "$P4_PY" -m pip install -r requirements.txt
fi
exec "$P4_PY" scripts/start_local.py
