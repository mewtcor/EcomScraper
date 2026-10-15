# Configure and preview a site (Configuration tab)

## Sub-features
- Pick supplier / website (`#configuration-combo-suppliers`, `#configuration-combo-sites`)
- Edit initial URL, Links and Products JSON (`#configuration-links-textarea`, `#configuration-products-textarea`)
- Preview one page (`#configuration-current-url-field` + `#configuration-button-process`) -> Preview results tabs Links / Products / Variants
- Save config (`#configuration-save-config-button`, POST `/api/v1/config/<site>`; mutating)
- Add supplier / website (`/api/v1/suppliers/`, `/api/v1/websites/` POST; mutating)

## How to get to it (user POV)
Click **Configuration**, choose Books to Scrape / Books to Scrape demo.

## Driving it with browser + API
1. GET `/api/v1/config/1` with the cookie: JSON has `initial_url` `https://books.toscrape.com/` and `config_products`.
2. Browser: select the demo site; the textareas fill from the config. Enter a book URL in Current URL, click the process button; expect `section[aria-label="Preview results"]` with a Products tab showing name, price, category.
3. Preview is POST `/api/v1/process/`: it fetches the live page but should not write the snapshot; confirm by comparing `check.py data` counts before and after.

## Gotchas
- Preview needs outbound internet to books.toscrape.com.
- Saving validates `config_links` / `config_products` JSON; invalid JSON returns an error text in `#configuration-error-text`.
- Do not Save on websites 2-4.
- Layout seen live: Suppliers/Websites combos with New buttons, **Run Scrape**, a collapsed "Scrape settings" section (the Links/Products textareas and initial URL are inside it, expand first), "Try Config" with Current URL + **Process**, a collapsed "Website preview", and result tabs Products / Variants / Links.
- From source: `/api/v1/process/` only fetches and parses (body `current_url`, `config_links`, `config_products`, `dynamic_content`); it never writes the DB. Not exercised live (needs internet and would hit the site).
