#!/usr/bin/env bash
# pm2 shu faylni ishga tushiradi. Token pm2 ro'yxatiga tushmasligi uchun shu yerda o'qiladi.
set -euo pipefail
BASE="$(cd "$(dirname "$0")" && pwd)"
set -a
. "$BASE/secrets/ihujjat.env"
set +a
export PYTHONPATH="$BASE/vendor" BOT_RUNTIME_DIR="$BASE/runtime"
cd "$BASE/app"
exec python3 -X utf8 -B -u "$1"
