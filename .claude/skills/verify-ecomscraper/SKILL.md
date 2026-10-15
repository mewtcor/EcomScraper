---
name: verify-ecomscraper
description: Launch and drive the ecomscraper Tornado + React UI (Runs / Configuration / Data tabs, /api/v1 REST, CSV export) on Windows to prove a change works end to end. Use after changing handlers.py, rest_api/, scraper/, or react/src/.
---

# Verify ecomscraper

Surface: local web UI at `http://127.0.0.1:8080` (Tornado, `main.py`) over a repo-local PostgreSQL on `127.0.0.1:55432`. Secondary surface: CLI `scrape.py`. All commands run from the repo root in PowerShell with `.\env\Scripts\python.exe` (Python 3.11).

## Isolation: read this first

- The database is shared and every UI server runs its own scrape dispatcher (hardcoded 10 s poll in `scraper/config.py`). Two servers or a server plus `scrape.py` against the same website corrupt each other's run.
- A successful scrape REPLACES that website's stored snapshot. Only scrape website 1 ("Books to Scrape demo", the demo), never websites 2-4 (user's real configs).
- If port 8080 is already listening, that is the user's instance. Drive it **read-only** (Data, Runs, CSV, config view). Do not click Run Scrape or Save on it unless the user said so.
- Kill only the PID you started. Never `taskkill /im python.exe`, never stop PostgreSQL unless you started it.

## Launch

```powershell
# 1. Is anything already up?
Get-NetTCPConnection -LocalPort 8080,55432 -State Listen -ErrorAction SilentlyContinue | Select LocalPort,OwningProcess
```

Nothing on 8080 -> start our own and record its PID:

```powershell
npm.cmd --prefix react run build          # only if react/build/static/app.js is missing or react/src changed
.\env\Scripts\python.exe setup_local.py   # starts PostgreSQL if down, applies schema, seeds demo; prints "demo website ID: N"
$p = Start-Process .\env\Scripts\python.exe -ArgumentList 'main.py','--port=8080' -PassThru -WindowStyle Hidden `
     -RedirectStandardOutput artifacts\verify-server.out.log -RedirectStandardError artifacts\verify-server.err.log
$p.Id
```

Ready = `artifacts\verify-server.out.log` contains `UI ready: http://127.0.0.1:8080` and `doctor` passes. Use another `--port` only for a read-only second UI (it still runs a dispatcher; with no active runs that is harmless).

Frontend changes need `npm.cmd --prefix react run build` AND a server restart (asset hashes are cached).

## Doctor

```powershell
.\env\Scripts\python.exe -I .claude\skills\verify-ecomscraper\check.py doctor [--base http://127.0.0.1:8080]
```

Prints suppliers/websites and active run count; fails if the demo supplier is missing or a run is active. Run it first whenever anything looks off.

## Drive

**API (curl-able, no browser):** `GET /` sets the `user` cookie that every `/api/v1/*` call requires (uncookied calls get 302). The helper does this:

```powershell
.\env\Scripts\python.exe -I .claude\skills\verify-ecomscraper\check.py data --website-id 1   # /api/v1/data/1 -> 20 variants
.\env\Scripts\python.exe -I .claude\skills\verify-ecomscraper\check.py csv  --website-id 1   # /api/v1/csv/1/ -> CSV, lowercase headers
```

Other routes (`urls.py`): `/api/v1/websites/`, `/suppliers/`, `/runs/[id]?status=active|finished&summary=1`, `/logs/<run>`, `/links/<run>`, `/config/<site>`, `/status/<site>`, `/variants/<id>`, POST `/runs/` `{"website_id":N}` starts a scrape, POST `/runs/<id>` `{"cancel":true}`.

**Browser (claude-in-chrome skill):** open `http://127.0.0.1:8080`. Nav is `nav[aria-label="Main navigation"]` with three links: **Runs**, **Configuration**, **Data**. Stable handles: `#configuration-combo-suppliers`, `#configuration-combo-sites`, `#configuration-run-button` ("Run Scrape"), `#configuration-links-textarea`, `#configuration-products-textarea`, `#configuration-save-config-button`, `#run-button-active` (Runs "Active only"), Data buttons "Export visible rows" / "Export all rows" (`#button-save-csv`), `section[aria-label="Selected run progress"]`, `section[aria-label="Preview results"]`. Grids are FancyGrid. The Data tab remembers the last-used site (often a 780-row Whiteline site), and `find`/`read_page` on that page overflows context: select the site first, then use screenshots or the API for row content. `get_page_text` is fine on Runs.

**Full scrape proof (only on our own isolated instance, website 1):**

```powershell
.\env\Scripts\python.exe scrape.py --website-id=1      # or UI: Configuration -> Books to Scrape / demo -> Run Scrape
.\env\Scripts\python.exe tests\verify_database.py       # asserts 21 links, 20 products/variants/images; writes artifacts\database-verification.json
```

Feature journeys live in [features/README.md](features/README.md). A proof that drives one entry point while the map lists others is incomplete.

## Evidence

Write to `artifacts\verification\` (gitignored, survives cleanup): `data.json`, `export.csv`, browser screenshots, `database-verification.json`. Standards:

- Exercise the real path (UI click or public API), never `DebugHandler` / `/debug` or direct SQL inserts as the action.
- Capture the action and the resulting state, not only the final screen: before/after row counts, run id, the response body.
- Verify side effects alongside the UI: DB rows (`tests\verify_database.py`), CSV file content, `artifacts\verify-server.err.log` free of tracebacks.
- Dry-run does not exist; `Run Scrape` really hits books.toscrape.com and rewrites the snapshot.

## Cleanup

```powershell
Stop-Process -Id <PID you recorded>        # only the server you launched
```

PostgreSQL left running is the repo's normal state; stop it only if you started it and nothing else uses it: `.\.local\pgsql\bin\pg_ctl.exe -D .local/pgdata -m fast stop`. Do not delete `artifacts\verification\` or `.local\`.
