# ecomscraper

ecomscraper collects catalogue and product pages using site-specific XPath rules,
stores results in PostgreSQL, and provides a local UI to configure scrapes, inspect
runs, browse product variants, and export CSV. The included Books to Scrape demo
collects the first 20 books.

## First-time setup on Windows

Install Python 3.14 and Node.js with npm, then run from the project folder:

```powershell
py -3.14 -m venv env
.\env\Scripts\python.exe -m pip install -r requirements-ui.txt
.\env\Scripts\python.exe setup_local.py
npm.cmd --prefix react ci
npm.cmd --prefix react run build
.\start-server.ps1
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). Python 3.14 is the supported
runtime. HTML minifying uses `htmlmin2`, the maintained fork of `htmlmin`.
Setup downloads portable PostgreSQL 16.4 if absent, creates its schema, and seeds
the demo once. It prints the demo website ID. Repeating setup preserves existing
data and configuration. PostgreSQL listens at `127.0.0.1:55432`.

For later starts, double-click **Start ecomscraper.cmd**, or run
`.\start-server.ps1`. Keep the server window open while using the UI; Ctrl+C stops
the UI server. The launcher reports an existing listener on port 8080 and keeps
errors visible.

## Use the UI

- **Data:** select supplier **Books to Scrape** and website **Books to Scrape demo**
  to view stored variants or export CSV.
- **Configuration:** select the same supplier and website, then click **Run Scrape**.
  The server processes one queued page per active run every ten seconds.
- **Runs:** turn off **Active only** to see finished runs. Click a row to inspect
  its page logs and links.

The theme follows your system light or dark setting. Use the **Theme** button in the
top bar to switch between system, light and dark; the browser remembers the choice.

![Runs tab with a finished run](docs/screenshots/runs.png)
![Configuration tab with the Links and Products editors](docs/screenshots/configuration.png)
![Data tab with filters and the product grid](docs/screenshots/data.png)

After frontend changes, run `npm.cmd --prefix react run build` and restart the UI
server. `npm.cmd --prefix react start` watches and rebuilds frontend source, but
the nondebug Python server still needs a restart to refresh cached asset hashes.
The UI binds only to localhost and has no account login.

## CLI and verification

For scraping without the UI, install `requirements-scraper.txt` instead of
`requirements-ui.txt`, then run setup. Use the website ID printed by setup:

```powershell
.\env\Scripts\python.exe scrape.py --website-id=1
.\env\Scripts\python.exe tests/verify_database.py
.\env\Scripts\python.exe -m unittest discover -s tests -v
```

The CLI writes `artifacts/scrape-evidence.json`; the independent database check
writes `artifacts/database-verification.json`. That check expects the demo's 21
processed links and 20 products, variants, and image references. The complete test
suite requires UI dependencies, a running configured database, and a completed demo scrape.

## Data and shutdown

Database files and generated credentials live in ignored `.local/`. Keep this
directory to retain your data, and keep its credentials private. Stopping the UI
leaves PostgreSQL running. After stopping the UI and any CLI scrape, stop it with:

```powershell
.\.local\pgsql\bin\pg_ctl.exe -D .local/pgdata -m fast stop
```

Run setup or the launcher to start it again. For an existing PostgreSQL server,
set `DATABASE_URL`; see the [maintainer guide](docs/project.md).

The demo has no pagination. Images are URL references, and price text is stored in
variant `additional` JSON. Each successful run replaces that website's permanent
snapshot. Browser-driven scraping and supplier-specific modules require separate
validation. See [docs/project.md](docs/project.md) for architecture, configuration,
database lifecycle, checks, and troubleshooting, and
[docs/deployment-linux.md](docs/deployment-linux.md) + [docs/runbook.md](docs/runbook.md)
for deploying on a Linux server with Tailscale.
