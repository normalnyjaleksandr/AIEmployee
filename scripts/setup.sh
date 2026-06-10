#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

if [[ -f "$SCRIPT_DIR/.env" ]]; then
  # shellcheck disable=SC1090
  source "$SCRIPT_DIR/.env"
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required but was not found." >&2
  exit 1
fi

python3 -m venv "$VENV_DIR"
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

python -m pip install --upgrade pip
python -m pip install -r "$SCRIPT_DIR/requirements.txt"

if [[ -n "${GH_TOKEN:-}" && -n "${GITHUB_OWNER:-}" && -n "${GITHUB_REPO:-}" ]]; then
  python "$SCRIPT_DIR/project_manager.py"
else
  cat <<'EOF'
Dependencies installed.
Set GH_TOKEN, GITHUB_OWNER and GITHUB_REPO, then run:
  python3 scripts/project_manager.py
EOF
fi