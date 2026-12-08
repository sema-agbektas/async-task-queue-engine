#!/usr/bin/env bash
set -euo pipefail

REPO="sema-agbektas/async-task-queue-engine"
cd /home/ubuntu/async-task-queue-engine

# 1. Yeni commit var mı?
git fetch origin main --quiet
LOCAL=$(git rev-parse HEAD)
REMOTE=$(git rev-parse origin/main)
if [ "$LOCAL" = "$REMOTE" ]; then
  exit 0
fi

# 2. Yeni commit'in CI kontrolleri yeşil mi?
read OK ALL < <(curl -s "https://api.github.com/repos/$REPO/commits/$REMOTE/check-runs" \
   | jq -r '.total_count as $all | [.check_runs[] | select(.conclusion=="success")] | length | "\(.) \($all)"' 2>/dev/null || echo "0 0")
if [ "$ALL" -eq 0 ] || [ "$OK" -ne "$ALL" ]; then
  echo "$(date -Is) $REMOTE: CI henüz yeşil değil ($OK/$ALL), bekleniyor"
  exit 0
fi

# 3. Deploy
echo "$(date -Is) $REMOTE: deploy başlıyor"
git merge --ff-only origin/main
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose exec -T api alembic upgrade head
echo "$(date -Is) $REMOTE: deploy tamamlandı"