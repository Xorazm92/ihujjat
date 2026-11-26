#!/usr/bin/env bash
# iHujjat'ni yoqadi. Serverda bir marta ishga tushiring: bash ~/ihujjat/activate.sh
set -euo pipefail
BASE="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="$BASE/secrets/ihujjat.env"
BACKUP_DIR="/mnt/backup/asro/ihujjat/backups"
cd "$BASE"

if pm2 describe ihujjat-bot >/dev/null 2>&1; then
  echo "iHujjat allaqachon pm2 ichida. Holat: pm2 status"; exit 0
fi

read -rsp "Bot tokeni (ekranda ko'rinmaydi): " TOKEN; echo
TELEGRAM_BOT_TOKEN="$TOKEN" python3 -I check_token.py

read -rp "Mini App manzili, masalan https://ihujjat.uz (domen yo'q bo'lsa Enter: faqat bot ishlaydi): " URL
URL="${URL%/}"
if [ -n "$URL" ] && [[ "$URL" != https://* ]]; then echo "Manzil https:// bilan boshlansin."; exit 1; fi

echo "Faqat eski iHujjat nusxasi (Windows noutbukdagi) to'xtatilgan bo'lishi kerak. FinCo botga tegmang."
read -rp "Eski iHujjat to'xtatilgan bo'lsa STOPPED deb yozing: " ANSWER
[ "$ANSWER" = "STOPPED" ] || { echo "Bekor qilindi. Hech narsa yoqilmadi."; exit 1; }

umask 077
mkdir -p "$BASE/secrets" "$BASE/logs"
printf 'TELEGRAM_BOT_TOKEN=%s\nPUBLIC_URL=%s\n' "$TOKEN" "$URL" > "$ENV_FILE"
unset TOKEN
python3 -I configure.py "$BASE/runtime" "$URL"

stop_all() { pm2 delete ihujjat-mini ihujjat-bot ihujjat-monitor >/dev/null 2>&1 || true; }

pm2 start ecosystem.config.cjs --only ihujjat-mini >/dev/null
for _ in $(seq 1 30); do curl -fs -m 2 http://127.0.0.1:8765/health >/dev/null && break; sleep 1; done
curl -fs -m 2 http://127.0.0.1:8765/health >/dev/null || { stop_all; echo "Mini App ishga tushmadi: $BASE/logs/ihujjat-mini.err.log"; exit 1; }

if [ -n "$URL" ] && ! curl -fs -m 10 "$URL/health" >/dev/null; then
  stop_all
  echo "$URL/health ochilmadi."
  echo "Cloudflare'da Public Hostname qo'shing: shu manzil -> http://127.0.0.1:8765. Keyin qayta ishga tushiring."
  exit 1
fi

pm2 start ecosystem.config.cjs --only ihujjat-bot >/dev/null
READY=""
for _ in $(seq 1 30); do
  if python3 -I -c "import json,sys;sys.exit(json.load(open(sys.argv[1])).get('state')!='polling')" "$BASE/runtime/runtime.json" 2>/dev/null; then READY=1; break; fi
  sleep 1
done
[ -n "$READY" ] || { stop_all; echo "Bot ishga tushmadi: $BASE/logs/ihujjat-bot.out.log va runtime/runtime.json"; exit 1; }

pm2 start ecosystem.config.cjs --only ihujjat-monitor >/dev/null
pm2 save >/dev/null

mkdir -p "$BACKUP_DIR" "$HOME/logs"
LINE="15 * * * * rsync -a --delete --exclude='*.partial' --exclude='snapshot-*' $BASE/runtime/backups/ $BACKUP_DIR/ >> $HOME/logs/ihujjat-backup.log 2>&1"
if ! crontab -l 2>/dev/null | grep -qF "$BACKUP_DIR"; then
  { crontab -l 2>/dev/null; echo "$LINE"; } | crontab -
fi

echo "Tayyor. Telegramda /start bosing. Holat: pm2 status"
