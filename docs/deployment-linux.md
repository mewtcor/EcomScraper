# Deploying and Migrating ecomscraper to Linux Mint (Native + Tailscale)

This guide covers moving `ecomscraper` from a local Windows 10 setup (portable PostgreSQL in `.local/`) to a Linux Mint server (`192.168.4.20`) running natively under `systemd`, with private remote access via Tailscale.

For day-to-day operations (updates, logs, backups, troubleshooting), see [runbook.md](runbook.md).

## Architecture on the server

- **PostgreSQL 16** runs natively on `127.0.0.1:5432` (never exposed on LAN or Tailscale).
- **ecomscraper (`main.py`)** runs as a `systemd` service (`ecomscraper.service`) bound to `127.0.0.1:8080`, using Python 3.14, Node.js (for building `react/build/`), and Google Chrome (for `dynamic_content=true` Selenium 4 scrapes).
- **Tailscale Serve** exposes `http://127.0.0.1:8080` over HTTPS to your tailnet only (`https://<machine>.<tailnet>.ts.net`). Because Tornado restricts the HTTP `Host` header, `ALLOWED_HOSTS` in `/etc/ecomscraper/ecomscraper.env` lists your `.ts.net` hostname.

---

## Phase 1: Prepare and dump the database on Windows 10

Do **not** copy `.local/pgdata/` to Linux—Windows and Linux PostgreSQL data directories are binary-incompatible. Always migrate with `pg_dump`.

1. Commit and push any local code changes to Git.
2. Make sure no scrape is actively running (check the **Runs** tab or stop the Windows UI server with `Ctrl+C`).
3. Ensure the local portable PostgreSQL instance is running (if stopped, start it with `.\env\Scripts\python.exe setup_local.py`).
4. Dump the database from PowerShell in the repo root (saved inside gitignored `.local/`):

```powershell
$dbUrl = (Get-Content .local\database-url.txt -Raw).Trim()
.\.local\pgsql\bin\pg_dump.exe --format=custom --no-owner --no-privileges --file=.local\ecomscraper-migration.dump $dbUrl
```

5. Record baseline row counts so you can verify the restore later:

```powershell
.\.local\pgsql\bin\psql.exe -d $dbUrl -c "
  SELECT 't_supplier' AS tbl, count(*) FROM scraper.t_supplier
  UNION ALL SELECT 't_website', count(*) FROM scraper.t_website
  UNION ALL SELECT 't_config', count(*) FROM scraper.t_config
  UNION ALL SELECT 't_products', count(*) FROM scraper.t_products
  UNION ALL SELECT 't_product_variants', count(*) FROM scraper.t_product_variants;
"
```

6. Copy the dump file to the Linux Mint server:

```powershell
scp .local\ecomscraper-migration.dump <your-linux-user>@192.168.4.20:/tmp/
```

---

## Phase 2: Provision the Linux Mint server (`192.168.4.20`)

SSH into the server:

```bash
ssh <your-linux-user>@192.168.4.20
```

### 2.1 Install system packages, PostgreSQL, Node.js, and Chrome

```bash
sudo apt update
sudo apt install -y git curl ca-certificates gnupg postgresql postgresql-client nodejs npm
```

Check the installed PostgreSQL version (`psql --version`). PostgreSQL 16+ is recommended (matches the Windows portable setup). If Linux Mint ships an older version, install PostgreSQL 16 from the official PGDG apt repo before continuing.

Install **Google Chrome** (`.deb`, not Snap/Flatpak—sandboxed Chromium breaks Selenium Manager):

```bash
curl -fsSL https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -o /tmp/google-chrome.deb
sudo apt install -y /tmp/google-chrome.deb
rm -f /tmp/google-chrome.deb
google-chrome --version
```

Install **`uv`** (to manage Python 3.14 cleanly without touching Mint's system Python):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv --version
```

### 2.2 Create the service user and app directory

```bash
sudo useradd --system --create-home --shell /bin/bash ecomscraper
sudo mkdir -p /opt/ecomscraper /etc/ecomscraper /var/backups/ecomscraper
sudo chown -R ecomscraper:ecomscraper /opt/ecomscraper /var/backups/ecomscraper
```

### 2.3 Create the PostgreSQL role and database

Generate a strong password (save it for `/etc/ecomscraper/ecomscraper.env`):

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Create the role and database:

```bash
sudo -u postgres psql <<'SQL'
CREATE ROLE ecomscraper WITH LOGIN PASSWORD 'REPLACE_WITH_STRONG_PASSWORD';
CREATE DATABASE ecomscraper OWNER ecomscraper;
SQL
```

Verify PostgreSQL is bound to localhost only (`listen_addresses = 'localhost'` in `/etc/postgresql/*/main/postgresql.conf` is the default on Ubuntu/Mint).

---

## Phase 3: Restore the database on Linux Mint

Restore the dump you copied in Phase 1:

```bash
pg_restore \
  --dbname="postgresql://ecomscraper:REPLACE_WITH_STRONG_PASSWORD@127.0.0.1:5432/ecomscraper" \
  --no-owner \
  --no-privileges \
  --clean \
  --if-exists \
  /tmp/ecomscraper-migration.dump
```

*(If starting fresh instead of migrating, skip `pg_restore` and run `psql "$DATABASE_URL" -f /opt/ecomscraper/database/schema.sql` followed by `psql "$DATABASE_URL" -f /opt/ecomscraper/database/ui.sql`.)*

Verify row counts match your Windows baseline, then remove the temporary dump:

```bash
psql "postgresql://ecomscraper:REPLACE_WITH_STRONG_PASSWORD@127.0.0.1:5432/ecomscraper" -c "
  SELECT 't_supplier' AS tbl, count(*) FROM scraper.t_supplier
  UNION ALL SELECT 't_website', count(*) FROM scraper.t_website
  UNION ALL SELECT 't_config', count(*) FROM scraper.t_config
  UNION ALL SELECT 't_products', count(*) FROM scraper.t_products
  UNION ALL SELECT 't_product_variants', count(*) FROM scraper.t_product_variants;
"
rm -f /tmp/ecomscraper-migration.dump
```

---

## Phase 4: Clone the repo, install dependencies, and build the UI

Run as the `ecomscraper` user (or ensure files are owned by `ecomscraper:ecomscraper`):

```bash
sudo -u ecomscraper git clone <YOUR_GIT_REPO_URL> /opt/ecomscraper
cd /opt/ecomscraper

# Create Python 3.14 virtualenv using uv
sudo -u ecomscraper bash -lc '
  export PATH="$HOME/.local/bin:$PATH"
  command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
  cd /opt/ecomscraper
  uv venv --python 3.14 env
  ./env/bin/pip install -r requirements-ui.txt
  npm --prefix react ci
  npm --prefix react run build
'
```

Make the helper scripts executable:

```bash
sudo chmod +x /opt/ecomscraper/deploy/deploy.sh /opt/ecomscraper/deploy/backup-db.sh
```

---

## Phase 5: Configure environment and `systemd` service

1. Install Tailscale first (if not already installed) so you know your exact `.ts.net` hostname:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
tailscale status
```

Note your machine's MagicDNS name (e.g., `mint-server.tail1234.ts.net`). In the Tailscale admin console (**DNS** tab), make sure **MagicDNS** and **HTTPS Certificates** are enabled.

2. Create `/etc/ecomscraper/ecomscraper.env` from the template:

```bash
sudo cp /opt/ecomscraper/deploy/ecomscraper.env.example /etc/ecomscraper/ecomscraper.env
sudo nano /etc/ecomscraper/ecomscraper.env
```

Fill in:
- `DATABASE_URL` with your PostgreSQL password
- `ALLOWED_HOSTS` with your exact `<machine>.<tailnet>.ts.net` hostname

Lock down permissions:

```bash
sudo chown ecomscraper:ecomscraper /etc/ecomscraper/ecomscraper.env
sudo chmod 600 /etc/ecomscraper/ecomscraper.env
```

3. Install and start the `systemd` service:

```bash
sudo cp /opt/ecomscraper/deploy/ecomscraper.service /etc/systemd/system/ecomscraper.service
sudo systemctl daemon-reload
sudo systemctl enable --now ecomscraper.service
sudo systemctl status ecomscraper.service
```

4. Quick local smoke test on the server:

```bash
curl -fsS -o /dev/null -w "HTTP %{http_code}\n" http://127.0.0.1:8080/
```

Expected: `HTTP 200`.

---

## Phase 6: Expose privately over Tailscale

Run on the Linux Mint server:

```bash
sudo tailscale serve --bg http://127.0.0.1:8080
tailscale serve status
```

> **Security rule:** Always use `tailscale serve`, **never** `tailscale funnel`. `ecomscraper` has no user login—hitting `/` automatically sets an admin cookie. `serve` restricts access strictly to your tailnet; `funnel` would expose it to the public internet.

---

## Phase 7: Verify and cut over

1. Open `https://<machine>.<tailnet>.ts.net` from Windows 10 (LAN) and from a phone on cellular (outside LAN).
2. Confirm:
   - **Configuration** tab loads your suppliers and websites.
   - **Data** tab shows your migrated products and **Export CSV** downloads cleanly.
   - **Runs** tab shows run history and **Diagnostics** terminal logs load.
   - Running a test scrape (e.g. Books to Scrape demo) completes and updates `Data`.
3. On Windows 10, stop the old local portable PostgreSQL server:

```powershell
.\.local\pgsql\bin\pg_ctl.exe -D .local/pgdata -m fast stop
```

Keep `.local/` on Windows as a cold backup for a week or two before removing it.

4. Set up daily database backups on Linux Mint (`sudo crontab -u ecomscraper -e`):

```cron
0 3 * * * /opt/ecomscraper/deploy/backup-db.sh >> /var/backups/ecomscraper/backup.log 2>&1
```
