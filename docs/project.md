# ecomscraper maintainer guide

## Architecture and source map

This is a database-driven Python scraper with a Tornado administration server and
React frontend. Pages are fetched through HTTP or optional Selenium support,
links and products are extracted, results are staged in PostgreSQL, and a completed
run is merged into the website's permanent snapshot. There is no separate task queue.

- [main.py](../main.py) starts Tornado and schedules the blocking dispatcher on a
  thread executor. [settings.py](../settings.py), [urls.py](../urls.py),
  [handlers.py](../handlers.py), and [rest_api/](../rest_api/) provide server settings,
  routes, screen rendering, database access, and JSON/CSV endpoints.
- [scraper/dispatcher.py](../scraper/dispatcher.py) manages runs, queued links,
  extraction, retries, merge, and the next scheduled scrape.
- [scraper/http_tools.py](../scraper/http_tools.py) handles HTTP fetching, robots,
  and optional browser fetching. [scraper/auth.py](../scraper/auth.py) supports
  target-site authentication, separate from the local UI.
- [scraper/links_extractor.py](../scraper/links_extractor.py) uses XPath and regular
  expressions for link discovery and applies robots filtering.
  [scraper/products_extractor.py](../scraper/products_extractor.py) builds products,
  variants, and image references. [scraper/custom_modules/](../scraper/custom_modules/)
  contains supplier-specific overrides.
- [scraper/merge.sql](../scraper/merge.sql) replaces permanent results for a website.
  [database/schema.sql](../database/schema.sql) defines core tables, and
  [database/ui.sql](../database/ui.sql) adds UI schema support and the demo supplier.
- [react/](../react/) contains frontend source and an esbuild build script.
  The generated page and assets are served from `react/build/`.
- [setup_local.py](../setup_local.py), [scrape.py](../scrape.py), and
  [start-server.ps1](../start-server.ps1) provide database setup, bounded CLI scraping,
  and local startup. `Start ecomscraper.cmd` invokes the PowerShell launcher.
- [configs/books-demo.json](../configs/books-demo.json) is the seed configuration;
  [tests/](../tests/) contains verification. `artifacts/` holds generated reports,
  `env/` the Python environment, and `.local/` the database and credentials.

## Setup and runtime settings

Follow the [README](../readme.md) for Windows setup. Use Python 3.14.
[requirements-scraper.txt](../requirements-scraper.txt) covers standalone scraping;
[requirements-ui.txt](../requirements-ui.txt) includes it and adds Tornado.
npm installs frontend dependencies
from `react/package-lock.json`; Tornado serves the esbuild output directly.
After frontend edits, rebuild with `npm.cmd --prefix react run build` and restart
the UI server. The nondebug server caches static asset hashes for its lifetime.
`npm.cmd --prefix react start` watches and rebuilds source, but the Python server
still needs restarting to refresh those hashes.

Local setup creates a PostgreSQL role and database named `ecomscraper`, generates a
password, and stores the URL in `.local/database-url.txt`. It starts the local
cluster when stopped, applies both SQL files, and seeds the demo once. Rerunning
setup does not refresh existing configuration from the JSON file. Edit the
configuration stored in PostgreSQL to change an already seeded target.

[scraper/config.py](../scraper/config.py) reads `DATABASE_URL` from the environment
first, otherwise using the local URL file. `USER_AGENT` can also be overridden in
the environment. Set `DISPATCHER_RUN_INTERVAL` to an integer number of seconds to
change how often the server checks for scheduled scrapes. It defaults to 10;
zero or less disables automatic checks. Set it before starting the server, for example
`$env:DISPATCHER_RUN_INTERVAL = '30'` in PowerShell. Restart the server after
changing it. Pause and work-table retention settings remain constants.

For an existing PostgreSQL database, apply `database/schema.sql`, then
`database/ui.sql`, using a role allowed to create and alter the schema. Supply the
connection URL to the Python process, for example in PowerShell:

```powershell
$env:DATABASE_URL = 'postgresql://USER:PASSWORD@HOST:5432/DATABASE'
.\env\Scripts\python.exe main.py --port=8080
```

`setup_local.py` manages its own local cluster, rather than provisioning a remote
server. The web server binds to `127.0.0.1`; its local UI has no account login.
By default Tornado only accepts `localhost` and `127.0.0.1` `Host` headers; set
`ALLOWED_HOSTS` to a comma-separated list of extra hostnames (such as a Tailscale
`.ts.net` hostname behind `tailscale serve`) when serving privately to other devices.
For a full Linux Mint `systemd` + Tailscale setup, see
[deployment-linux.md](deployment-linux.md) and [runbook.md](runbook.md).
Ctrl+C stops the UI; stop PostgreSQL separately using the README command. Avoid
running the CLI and UI dispatcher against the same website simultaneously.

## Configure a target

The dispatcher reads `scraper.t_website` and `scraper.t_config`, rather than loading
JSON files on each run. A supplier in `scraper.t_supplier` groups sites for the UI.
Associate the website through `supplier_id`, supply its `url` for the UI, and create
one configuration row keyed by `website_id`.

`t_config.initial_url` is the catalogue entry point. `config_links` controls link
extraction and `config_products` controls product extraction. Other columns select
custom modules, browser fetching, retry limits, cooldown, and dynamic parameters.
Website fields control scheduling; a zero `scrape_interval` means no automatic
reschedule after completion.

Start with [configs/books-demo.json](../configs/books-demo.json). Its `links` and
`products` objects become `config_links` and `config_products`:

- `links.categories` and `links.products` contain `xpaths` and `regexps`. The demo
  finds hrefs with `//article[contains(@class,'product_pod')]/h3/a/@href` and accepts
  catalogue product URLs using its regular expression. Empty category selectors
  intentionally prevent category crawling and pagination.
- `products.product_selectors` maps fields to XPath, cleanup `rules`, and `kwargs`,
  or a literal value such as `supplier_name`. The demo name uses `//h1/text()` with
  `noHtml noNewLines strip`; its image selector reads a gallery image `src`.
- `variant_settings.xpath` selects variant contexts. `//body` yields one demo
  variant; a relative UPC XPath supplies its `product_code`.
- `additional_selectors` extracts price and availability into variant JSON.
  Its selectors are relative to the variant context.

Review the extractors before adding selector forms or cleanup rules. The
Configuration screen edits database-backed settings and starts runs; there is no
generic JSON import command. To add a target directly, insert supplier, website,
and configuration rows using parameterized SQL and JSON adaptation, following the
pattern in `setup_local.py` without replacing the demo. Check selectors against
actual target HTML before starting a run.

### UI layout

The UI follows the MUI X look: white or charcoal surfaces, hairline borders and one
blue accent, in a left sidebar layout (Configuration, Runs, Data) with a breadcrumb
that follows the active tab. It has a light and a dark theme. Light is the default,
dark follows the system, and the **Theme** button in the top bar (`ThemeToggle.js`)
cycles system, light and dark and remembers the choice in browser storage. The
screenshots in `docs/screenshots/` show each tab in the light theme.

All colours are tokens in `react/src/index.css` (`--bg`, `--paper`, `--line`, `--fg`,
`--primary`, `--editor-bg` and so on), defined for light and again for dark. Change a
colour there, not in the components. The Links and Products editors use
`--editor-bg` and `--editor-fg` so the JSON stays readable. Fonts are the system
stack; nothing is downloaded.

The Runs tab shows, for the selected run: a status chip, a "Selected run" strip, a
progress card (progress bar, products, queued, elapsed), a Live activity panel
(latest 6 log entries from `GET /api/v1/runs/<id>?summary=1`), Links and Logs grids,
a Diagnostics panel (raw terminal logs and page errors) and the **All runs** grid,
which picks the run. The first run in the grid is selected automatically when it
loads. FancyGrid's default surfaces are overridden in `react/src/theme/Scrapper.css`;
the layout styles are in `react/src/App.css`. After editing any of these, run
`npm.cmd --prefix react run build` and restart the Python server.

### Dynamic products and option clicks

For Whiteline Modern Living, use `configs/whitelinemod.json`: set the initial URL
to `https://whitelinemod.com/shop`, copy its `links` and `products` objects into
Configuration, and leave **Dynamic** off. The storefront (rebuilt on Odoo in
October 2026) renders everything server-side. The config follows the
`/shop/page/N` pagination links, collects `/shop/<slug>-<id>` product links, and
selects `WhitelineModProductExtractor`.

The extractor saves one variant per non-empty SKU from the page's `data-wl-skus`
list, named by SKU because the page does not map variant ids to colour or
material labels. Each variant carries its spec rows and sale badge; the selected
variant also gets the full image gallery, the others their main image. Categories
come from the menu tree on the page (top category, subcategory, then the product's
own category). Prices need a dealer login and are not saved. A page with no SKUs
fails extraction rather than saving an incomplete parent product.
Run `.\env\Scripts\python.exe -m unittest discover -s tests -p test_whitelinemod.py -v`
for the focused checks. A complete live scrape of the new site has not been run.

The **Dynamic** switch loads pages in headless Chrome through Selenium 4.
Selenium Manager supplies a matching driver; installed Chrome and network access
for the initial driver download are required. The retired `phantomjs` setting
now uses Chrome. Browser failures have bounded retries, and preview sessions quit
after processing. **Process** uses the Dynamic switch and runs off the UI thread.

For Web Scraper's car test pages, use `configs/webscraper-pagination.json`:
copy its `links` and `products` objects into the UI and enable Dynamic. The
Products object's `custom_module: "WebscraperProductExtractor"` selects the
registered extractor in `scraper/custom_modules/webscraper_product.py`; existing
database `custom_products` settings take precedence. Other configurations keep
their existing extractor. Merely listing options with XPath does not click them.

This extractor selects each available transmission and color, reads the updated
visible price (the original `data-price` does not change), captures current
images, and adds color/transmission to the variant JSON and unique product code.
Pagination still follows ordinary links. This is specific to Web Scraper's
synchronous test-product controls; other interactive sites need their own
extractor and appropriate waits. The supplier modules that used Selenium 3's
`find_element_by_*` methods were removed in the Selenium 4 cleanup; recover one
from git history and migrate it to `find_element(By.X, ...)` before reuse.
`scraper/auth.py` uses Selenium 4 locators for browser-based supplier login.

Run `.\env\Scripts\python.exe tests/verify_dynamic_product.py` to verify the
Mercedes product's 12 combinations without creating a scrape run or writing to
PostgreSQL. Evidence is saved in `artifacts/dynamic-product-verification.json`.
The test asserts that example's current prices and must be updated if they change.

## Database and run lifecycle

Application tables live in schema `scraper`.

1. The dispatcher selects eligible websites with no recorded website failure and
   no active run, retrieves configuration and robots information, creates
   `t_scrape_run`, and queues the initial catalogue URL in `t_links_work`. A run's
   lifecycle is stored in `t_scrape_run.status`: `running`, then `failed` (too many
   broken links, still open) and finally closed as `finished`, `failed` or `canceled`
   (`finished` is set when closed). The API exposes it as `state`.
2. Each cycle processes one queued URL per eligible active run. Catalogue pages
   enqueue links; product pages populate `t_products_work` and
   `t_product_variants_work`. Product images and product additional data are stored
   on the product row; variant-specific data stays in variant `additional` JSON.
   `t_links_work` tracks
   retrieval, failure count, and last error; `t_run_log` records page responses
   and extraction results. Retry limits and broken-link thresholds come from
   `t_config`; persistent failures can mark the website failed.
3. When no retryable links remain, `merge.sql` replaces the website's snapshot in
   `t_products` and `t_product_variants`. Only a successful
   merge permits the dispatcher to mark the run finished and update `next_scrape`.
   Default retention leaves staged rows available as run evidence.

`setup_local.py` copies existing variant image references into product image arrays
without removing the legacy image rows. CSV export reads product images and combines
product and variant additional data.

A unique partial index permits only one unfinished run per website. Permanent
results are the current snapshot, rather than complete product history. Do not
assume run IDs or permanent product IDs stay fixed. The UI schema also provides
URL type labels, link update timestamps, and supplier associations.

The CLI uses the same dispatcher, waits at most `--max-cycles` (default 100), and
pauses one second between cycles. It rejects missing configuration, website failure,
unfinished runs at the limit, failed/unprocessed links, and empty permanent results.
It writes joined permanent records to `artifacts/scrape-evidence.json`. A cycle-limit
failure may leave a resumable active run; inspect its links and logs before restarting.
A finished dispatcher run alone does not prove every page or configured field
succeeded; CLI and independent database verification perform additional checks.

## Verification and troubleshooting

After a completed demo scrape, with UI dependencies installed and PostgreSQL running:

```powershell
.\env\Scripts\python.exe -m unittest discover -s tests -v
.\env\Scripts\python.exe tests/verify_database.py
```

[tests/test_scraper_runtime.py](../tests/test_scraper_runtime.py) checks runtime
behavior. [tests/test_ui_api.py](../tests/test_ui_api.py) exercises supplier and
configuration loading, products, runs, logs, links, scrape status, and CSV downloads.
[tests/verify_database.py](../tests/verify_database.py) independently checks the
demo's 21 links, no failed links, 20 products/variants/image references, and decoded
GBP prices, descriptions, and categories. It writes
`artifacts/database-verification.json`. These checks are specific to the demo,
rather than generic acceptance tests for other websites.

For startup failures, inspect `.local/postgresql.log`, the visible server error,
and the configured connection URL. The launcher reports missing Python environments
or frontend builds. Its port check detects any listener on 8080, without proving
that the listener belongs to this application.

For stalled scrapes, inspect `t_website.failure`, the active run,
`t_links_work.last_error` and `failures`, and `t_run_log` through the UI or SQL.
Check selectors, page access, and retry thresholds before clearing a failure or
retrying. Setup does not clear failures or reset active runs. Keep the local URL
file with its cluster; missing credentials need restoration.

## Current limits

The verified demo covers static HTTP fetching and the local UI and collects only
the first 20 books. Product `images` entries are resolved URL references; images are
not downloaded. Price text lives in variant `additional` JSON; the separate numeric
`price` column is not populated by the demo. CSV exports reflect stored fields.

Browser-driven targets, target authentication, and supplier custom modules require
separate validation. Snapshot replacement can remove products absent from a new
scrape, so verify discovery scope and errors before relying on a replacement run.
Scheduling runs only while the Python server runs. The portable PostgreSQL setup
and double-click launcher are Windows workflows.
