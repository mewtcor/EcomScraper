---
name: create-scrape-instance
description: Create a supplier, website and saved config in the local ecomscraper database so a new site shows up in the UI ready to scrape. Use after a configs/<site>.json exists and the user wants to test it from the UI.
---

# Create a scrape instance (supplier + website + config)

Does what the UI's add-supplier / add-website / save-config calls do, directly in the local PostgreSQL. **Never starts a scrape**; the user runs it from the UI.

## Before
- `configs/<site>.json` exists with `supplier_name`, `initial_url`, `links`, `products`.
- The UI's config save requires `products.variant_settings.product_code` to be non-blank, plus at least one configured selector. Custom-module configs that ignore it still need a placeholder, e.g. `"variant_settings": {"xpath": "//body", "product_code": "//main//h1/text()", "rules": "noNewLines strip"}`.
- Module registered if the config names `custom_module` (see `register-custom-module`).

## Steps (repo root, PowerShell or Git Bash)
1. Check nothing with that name exists (read the list of suppliers/websites):
   `select s.supplier_id, s.name, w.website_id from scraper.t_supplier s left join scraper.t_website w using(supplier_id)`
2. Insert, mirroring `rest_api/methods.py` (`api_add_supplier`, `api_add_website`, `api_set_config`), with `psycopg2` and the URL in `.local/database-url.txt` (keep it private, never print it):
   - `t_supplier (name)` returning `supplier_id`
   - `t_website (name, supplier_id, url, scrape_interval)` with interval `0`, returning `website_id`
   - `t_config (initial_url, website_id, custom_products, config_links, config_products, dynamic_content)` with `custom_products` = `''`, `config_links` = `json.dumps(cfg['links'])`, `config_products` = `json.dumps(cfg['products'])`, `dynamic_content` from the config. The module is chosen by `products.custom_module`, not by `custom_products`.
   Stop if the supplier or website name already exists; ask before reusing it.
3. Verify the row: both config columns are `jsonb` objects, and `config_products->>'custom_module'` is right (compare with an existing site's row).
4. Tell the user the supplier id, website id, and that the UI server must be restarted if a module was just registered. Do not run `scrape.py` or the UI's Run Scrape unless the user asks.

Successful scrapes replace a website's stored snapshot, and CLI and UI must not scrape the same website at once.
