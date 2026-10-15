# Inspect runs, logs, links (Runs tab)

## Sub-features
- Runs grid with **Active only** toggle (`#run-button-active`)
- Selected-run progress (`section[aria-label="Selected run progress"]`)
- Page logs and discovered links per run (`/api/v1/logs/<run>`, `/api/v1/links/<run>`)
- Cancel a run (POST `/api/v1/runs/<id>` `{"cancel": true}`; mutating)

## How to get to it (user POV)
Open `/` (Runs is the default tab). Click the **Active only** toggle off to see finished runs; click a row (the checkbox ticks and a "<Supplier> - Run N" panel shows Elapsed / Products collected / Pages processed / Pages remaining, with a Finished badge). The Site column shows the website URL, not its name.

## Driving it with browser + API
1. `check.py doctor` prints the active run count.
2. GET `/api/v1/runs/?summary=1` with the cookie: each finished demo run shows `links_done: 21`, `products_done: 20`, `failure: null`.
3. Browser: untick Active only, click the newest Books to Scrape row; expect progress at 100% and a page-log list. Screenshot to `artifacts\verification\runs-tab.png`.

## Gotchas
- With nothing active the default view is empty; that is not a failure.
- Run ids are global across websites.
