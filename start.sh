#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PATH="/Library/Frameworks/Python.framework/Versions/3.11/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if [ ! -x .venv/bin/python ]; then
    python_bin=$(command -v python3.11 || command -v python3.12 || true)
    if [ -z "$python_bin" ]; then
        echo "Install Python 3.11, then start Klyra again." >&2
        exit 1
    fi
    "$python_bin" -m venv .venv
fi
exec .venv/bin/python -m backend.launch
