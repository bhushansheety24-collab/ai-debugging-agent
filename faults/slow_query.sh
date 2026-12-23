#!/bin/bash
if [ "$1" = "on" ]; then
  SQL="DROP INDEX IF EXISTS idx_payments_user_id"
elif [ "$1" = "off" ]; then
  SQL="CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_payments_user_id ON payments (user_id)"
else
  echo "usage: $0 on|off"; exit 1
fi
docker compose exec -T postgres psql -U postgres -d payments -c "$SQL"
