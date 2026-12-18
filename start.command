#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PYTHONUTF8=1
exec /bin/bash ./start.sh
