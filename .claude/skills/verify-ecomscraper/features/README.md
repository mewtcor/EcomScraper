# ecomscraper feature map

Harness: HTTP API via `../check.py`, UI via the claude-in-chrome skill. Seed state: demo website 1 ("Books to Scrape demo") scraped once (20 books).

| Feature | File | Mutates data? |
|---|---|---|
| Browse stored products (Data tab) | [data-browse.md](data-browse.md) | no |
| Export CSV | [csv-export.md](csv-export.md) | no |
| Inspect runs, logs, links (Runs tab) | [runs.md](runs.md) | no |
| Configure and preview a site (Configuration tab) | [configuration.md](configuration.md) | save: yes |
| Run a scrape | [run-scrape.md](run-scrape.md) | **yes, replaces snapshot** |
