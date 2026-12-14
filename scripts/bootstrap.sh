#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${ROOT_DIR}/.venv-paper-reading"

python3 -m venv "${VENV_DIR}" || true
if [[ -f "${VENV_DIR}/bin/activate" ]]; then
  source "${VENV_DIR}/bin/activate"
elif [[ -f "${VENV_DIR}/Scripts/activate" ]]; then
  source "${VENV_DIR}/Scripts/activate"
else
  echo "Error: cannot find venv activate script in ${VENV_DIR}" >&2
  exit 1
fi

python -m pip install --upgrade pip
python -m pip install -r "${ROOT_DIR}/requirements.txt"

echo "Bootstrap complete."
echo "Activate with: source ${VENV_DIR}/bin/activate"
