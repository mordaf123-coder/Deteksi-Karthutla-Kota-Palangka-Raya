#!/usr/bin/env bash
set -e
PYTHON_BIN="${PYTHON_BIN:-python3}"
APP="${1:-intelkarhutla_app_v2.py}"
echo "==> Creating venv .venv (if not exists)"
if [ ! -d ".venv" ]; then
  ${PYTHON_BIN} -m venv .venv
fi
echo "==> Activating venv and installing deps"
source .venv/bin/activate
pip install --upgrade pip
# base deps for v1
pip install streamlit pandas
# extras for v2 (no error if already installed)
pip install requests folium streamlit-folium
echo "==> Launching Streamlit app: $APP"
streamlit run "$APP"
