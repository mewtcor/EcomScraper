#!/usr/bin/env bash
# Update ecomscraper on the Linux Mint server: pull code, update deps, rebuild React, restart service.
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/ecomscraper}"
SERVICE_NAME="${SERVICE_NAME:-ecomscraper.service}"

cd "$APP_DIR"

echo "==> Pulling latest commits..."
git pull --ff-only

echo "==> Syncing Python dependencies..."
./env/bin/pip install -r requirements-ui.txt

echo "==> Rebuilding React frontend..."
npm --prefix react ci
npm --prefix react run build

echo "==> Restarting ${SERVICE_NAME}..."
sudo systemctl restart "$SERVICE_NAME"
sudo systemctl --no-pager --full status "$SERVICE_NAME"
