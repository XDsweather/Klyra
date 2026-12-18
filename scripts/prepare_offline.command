#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
export PATH="/Library/Frameworks/Python.framework/Versions/3.11/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if [ ! -x .venv/bin/python ]; then
    if ! command -v python3.11 >/dev/null 2>&1; then
        echo "Install Python 3.11, then start Klyra again." >&2
        exit 1
    fi
    python3.11 -m venv .venv
fi
exec .venv/bin/python -m backend.tools.stage prepare_offline "$@"
