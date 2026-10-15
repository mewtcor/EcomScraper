# Run a scrape

## Sub-features
- UI: Configuration -> **Run Scrape** (`#configuration-run-button`, enabled once a website is selected)
- API: POST `/api/v1/runs/` `{"website_id": 1}`
- CLI: `scrape.py --website-id=1`
- Dispatcher processes one queued page per active run every 10 s

## How to get to it (user POV)
Configuration tab, select Books to Scrape / demo, click **Run Scrape**, then watch the Runs tab.

## Driving it with browser + API
Only on an instance you launched, website 1, with `check.py doctor` passing (no active run).
1. Note `GET /api/v1/runs/?summary=1` newest run id and `check.py data` count.
2. Click Run Scrape (or POST). The POST only sets `next_scrape=now` (returns the website row, no run id); the dispatcher creates the run on its next 10 s poll, and a second start while a run is unfinished raises an error. Poll `/api/v1/runs/?status=active` until empty (about 21 pages, 10 s each, about 3-4 minutes).
3. Run `tests\verify_database.py`: expect 21 links, 20 products/variants/images, all prices starting with a pound sign.
4. A new run id exists with `finished` set and `failure: null`.

## Gotchas
- Replaces the website's stored snapshot; never run on websites 2-4.
- Needs internet; failures from books.toscrape.com show as `failure` on the run.
- Do not run concurrently with another server or CLI against the same website.
- Driven live 2026-10-16 via POST /api/v1/runs/ on our own server: run 9 created about 4 s after the POST, finished in 3m19s with links 21/21, products 20, failure null; tests\verify_database.py passed. The UI Run Scrape button was not clicked (same endpoint). Server stderr log had no tracebacks.

