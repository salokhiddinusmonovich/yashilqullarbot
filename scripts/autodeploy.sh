#!/usr/bin/env bash
# 🚀 Автодеплой без ключей и секретов: сервер сам раз в минуту смотрит GitHub.
# Появился новый коммит в main → scripts/deploy.sh (бэкап, обновление, проверка, откат при ошибке)
# → сообщение в Telegram (ALERT_CHAT_ID или BACKUP_CHAT_ID из .env): ✅ обновлено или ❌ не вышло, откатились.
# Коммит, который не поднялся, второй раз не пробуем — ждём следующий.
#
# Установка (один раз):  ./scripts/autodeploy.sh --install   — ставит cron и сразу обновляет.
# Выключить:             crontab -l | grep -v autodeploy.sh | crontab -
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups

if [ "${1:-}" = "--install" ]; then
  line="* * * * * cd $(pwd) && ./scripts/autodeploy.sh >> backups/autodeploy.log 2>&1"
  ( crontab -l 2>/dev/null | grep -v 'scripts/autodeploy.sh'; echo "$line" ) | crontab -
  echo "✅ автодеплой включён: сервер проверяет GitHub каждую минуту"
  FORCE=1
fi

env_get() { grep -E "^$1=" .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '\r' | sed -e 's/^["'\'']//' -e 's/["'\'']$//'; }
TOKEN="$(env_get BOT_TOKEN)"
CHAT="$(env_get ALERT_CHAT_ID)"; [ -z "$CHAT" ] && CHAT="$(env_get BACKUP_CHAT_ID)"
tg() { [ -n "$TOKEN" ] && [ -n "$CHAT" ] && curl -sS --max-time 20 "https://api.telegram.org/bot${TOKEN}/sendMessage" \
         --data-urlencode "chat_id=${CHAT}" --data-urlencode "text=$1" >/dev/null 2>&1 || true; }

git fetch --quiet origin main || exit 0
new="$(git rev-parse origin/main)"
[ "$new" = "$(git rev-parse HEAD)" ] && [ -z "${FORCE:-}" ] && exit 0
[ "$new" = "$(cat backups/.deploy_failed 2>/dev/null)" ] && exit 0   # этот коммит уже не поднялся

msg="$(git log -1 --format=%s "$new")"
if [ -n "${FORCE:-}" ] && [ "$new" = "$(git rev-parse HEAD)" ]; then
  docker compose restart web bot && tg "✅ Сервер перезапущен: ${new:0:7} ${msg}"
  exit 0
fi
if ./scripts/deploy.sh; then
  rm -f backups/.deploy_failed
  tg "✅ Сервер обновлён: ${new:0:7} ${msg}"
else
  echo "$new" > backups/.deploy_failed
  tg "❌ Обновление ${new:0:7} не поднялось, сервер вернул прошлую версию. Лог: backups/deploy.log"
fi
