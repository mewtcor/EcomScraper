---
name: map-new-website
description: Map a new supplier website before building its scraper config or custom module. Use when the user names a new site to scrape ("new website to scrape", "add supplier X") and wants to know its category tree, product pages, product codes, variants and extra fields.
---

# Map a new website

Read-only research. Nothing is written to the repo or database until the mapping is agreed with the user.

## 1. Read the repo first
- `AGENTS.md`: core code in `scraper/` (outside `custom_modules/`) is off limits; **product codes are never invented** (only exception: a rule the owner states explicitly, e.g. `tmppcode<N>` for First Team).
- A recent config in `configs/*.json` and its module in `scraper/custom_modules/` show the shape (`links.categories`, `links.products`, `products.product_selectors`, optional `custom_module`).
- Link classification is by XPath + regex on each listing page: a link is a category (type 0) or product (type 1). Category pages and product pages must be told apart by markup (card classes), not only by URL shape.

## 2. Look at the site
1. Fetch the home page with `curl -sL -A "Mozilla/5.0"`. Check `robots.txt` and `sitemap.xml`.
2. Identify the platform: server-rendered HTML (use plain `requests` + lxml) or JS-rendered (`dynamic_content: true`). Test with curl before assuming JS.
3. Find the category tree (header/mobile menu). Note menu labels vs breadcrumb labels; they often differ.
4. Open a leaf listing page: what marks a product card vs a category card? Is there pagination, "load more" or filter pills (filter links duplicate content: do not follow)?
5. Crawl every listing page with a short script in the scratchpad (not the repo), recording depth, categories, products, pagination, and pages that mix categories and products.
6. Download all product pages to the scratchpad and analyze them together, not just one sample.

## 3. Check on all product pages
- Where is the product code (SKU, title prefix, URL slug)? How many products show none? Are codes unique?
- Same product under several categories? Compare `<link rel="canonical">` to the URL.
- Variants/options: where, what they show, whether they have their own codes.
- Name, description, images (thumbnail vs full-size URL and whether it resolves), stock text, documents, videos, other fields.
- Breadcrumb depth (possible category3, category4).

## 4. Report to the user
Short summary: tree depth and counts, how products are recognised, code situation (with counts), duplicates/aliases, variants, extra fields, and the open decisions (codes, supplier name). Ask the user about anything touching the product-code rule. If a custom module is needed, write it in `scraper/custom_modules/` with a test, then use `register-custom-module`, and `create-scrape-instance` to add the site to the UI.
