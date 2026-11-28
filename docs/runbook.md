# ecomscraper Linux Server Runbook

Day-to-day operations for `ecomscraper` running on the Linux Mint server (`192.168.4.20`) under `systemd` and Tailscale. For initial setup, see [deployment-linux.md](deployment-linux.md).

---

## Deploying updates

Your normal workflow: develop and test on Windows 10 → `git push` → deploy on Linux Mint:

```bash
ssh <your-linux-user>@192.168.4.20
sudo -u ecomscraper /opt/ecomscraper/deploy/deploy.sh
```

*(If `ecomscraper` does not have passwordless `sudo` for `systemctl restart`, run `git pull` + build as `ecomscraper` and then `sudo systemctl restart ecomscraper.service` from your admin user.)*

Always restart `ecomscraper.service` after frontend edits—Tornado caches static asset hashes in non-debug mode.

---

## Service management & logs

```bash
# Check status
sudo systemctl status ecomscraper.service

# Live logs (Ctrl+C to exit)
sudo journalctl -u ecomscraper.service -f

# Last 200 log lines
sudo journalctl -u ecomscraper.service -n 200 --no-pager

# Restart / stop
sudo systemctl restart ecomscraper.service
sudo systemctl stop ecomscraper.service

# PostgreSQL status and logs
sudo systemctl status postgresql
sudo tail -n 100 /var/log/postgresql/postgresql-*-main.log
```

---

## Running a one-off CLI scrape or tests on the server

> **Warning:** Avoid running `scrape.py` against a website that the `systemd` dispatcher is actively scraping at the same time.

```bash
sudo -u ecomscraper bash -lc '
  set -a; source /etc/ecomscraper/ecomscraper.env; set +a
  cd /opt/ecomscraper
  ./env/bin/python scrape.py --website-id=1
'
```

Run the test suite:

```bash
sudo -u ecomscraper bash -lc '
  set -a; source /etc/ecomscraper/ecomscraper.env; set +a
  cd /opt/ecomscraper
  ./env/bin/python -m unittest discover -s tests -v
'
```

---

## Backups and restore

Backups run daily into `/var/backups/ecomscraper/` via `deploy/backup-db.sh` (14-day retention).

Run a manual backup before risky changes:

```bash
sudo -u ecomscraper /opt/ecomscraper/deploy/backup-db.sh
ls -lh /var/backups/ecomscraper/
```

Restore from a backup (stop `ecomscraper.service` first so nothing writes during restore):

```bash
sudo systemctl stop ecomscraper.service
sudo -u ecomscraper bash -lc '
  set -a; source /etc/ecomscraper/ecomscraper.env; set +a
  pg_restore --dbname="$DATABASE_URL" --clean --if-exists --no-owner --no-privileges \
    /var/backups/ecomscraper/ecomscraper-YYYYMMDD-HHMMSS.dump
'
sudo systemctl start ecomscraper.service
```

---

## Tailscale Serve commands

```bash
# Check what is exposed on your tailnet
tailscale serve status

# Re-enable if needed
sudo tailscale serve --bg http://127.0.0.1:8080

# Stop exposing
sudo tailscale serve reset
```

---

## Troubleshooting

### Browser shows `404` when opening the `.ts.net` URL
Tornado's `HostMatches` check rejected the `Host` header.
1. Check `tailscale status` for your exact hostname (e.g. `mint-server.tail1234.ts.net`).
2. Verify `ALLOWED_HOSTS` in `/etc/ecomscraper/ecomscraper.env` matches it exactly (no `https://`, no trailing slash).
3. Restart the service: `sudo systemctl restart ecomscraper.service`.

### Scrapes are not starting automatically
1. Check `DISPATCHER_RUN_INTERVAL` in `/etc/ecomscraper/ecomscraper.env` (must be `>= 1`; `0` disables automatic checks).
2. Inspect `scraper.t_website.failure` and open runs in `scraper.t_scrape_run` (or in the **Runs** tab). A non-null `failure` or an unclosed run pauses that website until resolved.

### Dynamic (`Selenium`) scrapes fail on Linux
1. Confirm Google Chrome `.deb` is installed: `google-chrome --version`.
2. Check `journalctl -u ecomscraper.service -n 100` for Chrome/Selenium Manager errors (initial driver download requires outbound internet access).
3. Ensure `/dev/shm` and `/tmp` have free disk space (`df -h`).

### Working from Windows 10 against the server
- Keep your Windows 10 environment pointed at its own local DB for development/testing.
- If you ever point Windows 10's `DATABASE_URL` at the server, set `$env:DISPATCHER_RUN_INTERVAL = '0'` on Windows so two dispatchers never compete on the same queue.
