# Browse stored products (Data tab)

## Sub-features
- Supplier / website selection
- Variant grid with search and category filter
- Variant edit / delete (`/api/v1/variants/<id>` POST/DELETE; mutating, avoid on user data)

## How to get to it (user POV)
Open `/`, click **Data** in the main navigation, pick supplier **Books to Scrape** and website **Books to Scrape demo**.

## Driving it with browser + API
1. `check.py data --website-id 1` -> expect `DATA OK: 20 variants`.
2. In the browser, click Data, select the supplier/website, `get_page_text`; expect the same 20 names (first: "Shakespeare's Sonnets"), prices starting with a pound sign.
3. Screenshot to `artifacts\verification\data-tab.png`.

## Gotchas
- The tab opens on the last-used supplier/website (workspace memory), not necessarily the demo; always select Books to Scrape / demo first. Controls: search "Product name or SKU", Category select, Clear filters, grid columns Product Code/Name/Description/Category1/Category2/Url/Additional/Images.
- Variant edit/add/delete exist only as API routes; no UI control was found in `Data.js`.
- Heavy sites make `find`/`read_page` exceed context; prefer screenshots.
- API requires the cookie set by `GET /`; raw curl without it returns 302.
- Prices live in `additional.price` text, not a numeric column.
- Other websites (2-4) are the user's configs; counts differ from 20.
