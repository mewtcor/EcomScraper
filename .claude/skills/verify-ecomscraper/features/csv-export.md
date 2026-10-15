# Export CSV

## Sub-features
- Export all rows (`/api/v1/csv/<website_id>/`)
- Export visible rows (adds `?q=<text>&category=<cat1|cat2>` from the grid filters)

## How to get to it (user POV)
Data tab -> select website -> **Export all rows**, or filter then **Export visible rows**.

## Driving it with browser + API
1. `check.py csv --website-id 1` -> expect `CSV OK: 20 rows`; file at `artifacts\verification\export.csv`.
2. Filtered: GET `/api/v1/csv/1/?q=sonnets` with the cookie; expect fewer rows, all names/codes containing the text.
3. In the browser the button triggers a download named `scraping_results.csv`; confirm via the API rather than the download dialog.

## Gotchas
- **Export visible rows** (next to the filters) is disabled until a search or category is set; **Export all rows** sits inside the grid header.
- Header names are lowercase (`productname`, `suppliercode`, ...) and the response is UTF-8 with a download disposition.
- Exports page in chunks of 1000 rows; large sites need a count check across chunks.
- Handler without a website id returns an empty body, not an error.
