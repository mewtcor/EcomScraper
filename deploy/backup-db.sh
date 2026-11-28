#!/usr/bin/env bash
# Daily PostgreSQL backup with 14-day retention.
# Schedule via cron or a systemd timer under a user with access to /etc/ecomscraper/ecomscraper.env.
set -euo pipefail

ENV_FILE="${ENV_FILE:-/etc/ecomscraper/ecomscraper.env}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/ecomscraper}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

if [[ ! -r "$ENV_FILE" ]]; then
  echo "Cannot read $ENV_FILE" >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

mkdir -p "$BACKUP_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT_FILE="${BACKUP_DIR}/ecomscraper-${STAMP}.dump"

pg_dump --format=custom --no-owner --no-privileges --file="$OUT_FILE" "$DATABASE_URL"
chmod 600 "$OUT_FILE"

find "$BACKUP_DIR" -type f -name 'ecomscraper-*.dump' -mtime +"$RETENTION_DAYS" -delete
echo "Backup written: $OUT_FILE"
