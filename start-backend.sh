#!/bin/sh
set -eu
cd "$(dirname "$0")"
PYTHON=/opt/homebrew/bin/python3.13
if [ ! -x "$PYTHON" ]; then PYTHON=python3; fi
if [ ! -x .venv/bin/python ]; then "$PYTHON" -m venv .venv; fi
if ! .venv/bin/python -c 'import flask, flask_cors' 2>/dev/null; then
  .venv/bin/python -m pip install -r api/requirements.txt
fi
exec .venv/bin/python api/server.py
