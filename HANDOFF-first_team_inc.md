# Handoff: First Team Sports (firstteaminc.com), Claude Code to Codex

Written 2026-10-26. Read `AGENTS.md` first (core code off limits, product codes never invented except the owner rule below). `HANDOFF.md` has the general ecomscraper state.

## State
- Committed as `e99a43f7` (not pushed): `configs/firstteaminc.json`, `scraper/custom_modules/firstteaminc_product.py`, `tests/test_firstteaminc_product.py`, the module registration in `start_extract`, and three skills in `.claude/skills/` (`map-new-website`, `register-custom-module`, `create-scrape-instance`).
- Only the First Team hunk of `scraper/products_extractor.py` was committed. The Cue and Case branch there, the selector picker and the other earlier work are still uncommitted on purpose (owner has not said to commit them).
- Database: supplier 36 and website 38, both named "First Team Sports", with the config saved (`config_products.custom_module` = `FirstTeamIncProductExtractor`). Inserted directly with SQL, mirroring the UI's calls.
- The owner started UI scrapes on 2026-10-26 (runs 42 and 48 were seen running). Results have not been reviewed in this handoff; check the list below against the run's data.
- Tests: `tests.test_firstteaminc_product` (7) and Cue and Case (5) pass. The full suite was not run.

## How the site works
- SvelteKit, server-rendered, plain HTTP is enough (`dynamic_content` false). `robots.txt` allows all.
- Tree: 27 top-level categories (the header menu), 21 sub-lists below them, no deeper. No pagination. No list mixes categories and products. Filter pills (`/backboards/72-inch`) are not followed.
- Category cards are `a.category-card`; product cards are `a` containing `div.product-card-compact`. Product URLs are 3 or 4 segments.
- 309 product URLs but 274 distinct products: 35 are the same product under a second category (canonical link differs). The module skips those and saves the canonical page only.

## Module rules (owner decisions)
- Product code = the start of the title (`FT236 Competition Glass ...`), matched by `TITLE_CODE`. 164 products have one, 110 do not.
- **Owner rule, explicit:** a product or package option with no code gets `tmppcode<N>`, N counting up in scrape order, so the database accepts it. This is the only case where a code is made up. The counter restarts at 1 per process, so codes are not stable between scrapes. Each one is logged with its URL.
- Package options (section `#package-options`, one card per option) become variants. Card title is the code if it looks like one (`FAN2-1FP-9`), else `tmppcodeN`. A coded product that also has packages keeps its own variant; a codeless family has none of its own.
- A code appearing twice on one page: neither saved, warning logged (owner decides).
- category1 and category2 use the header menu labels ("Basketball", "Backboards"); category3 is the third breadcrumb when present (168 products).
- description = the Features list. Images: main plus gallery, normalised to `?key=product-photo` (the thumbnail params are dropped; raw originals are about 1.6 MB).
- `additional` JSON: `stock`, every document keyed by its caption in snake case (`written_specifications`, `submittal`, `assembly_instructions`, `general_submittal_bp`, ...), `video1`, `video2` (YouTube watch URLs). Package variants also get `variant_name`, `variant_description` (HTML) and their own documents.
- `variant_settings` in the config is only a placeholder; the UI's config save refuses a config without it. The module ignores it.

## A dry run over saved pages (no live scrape) gave
274 products, 717 variants, 510 of them `tmppcode`, no duplicate codes, no product without images, no extraction errors. 40 sampled image URLs all returned 200. One product (`st0300screw`) has no description on the site.

## To check after the owner's first UI scrape
1. About 274 products and about 717 variants; failed links in `t_links_work` for the run.
2. The `tmppcode` count (about 510) and a few log lines mapping codes to URLs.
3. Blank categories, `additional` content on a coded product, a package family (Champ), and the one out-of-stock product (Chairiot).
4. Whether the owner wants the supplier name changed from "First Team Sports", or the Overview text added to the description (only the Features list is used now).

## Open points
- Misspelt captions on the site (`Written Sepcifications (FT456-WB)`) become their own keys.
- Aliased products appear only under their canonical category (FreeKick under Residential Goals, not Portable Goals).
- Scratch crawl files were in the Claude scratchpad, not the repo; recreate with the `map-new-website` steps if needed.

## User preferences
- No attribution trailer in commit messages; commit or push only when asked; ask before deleting database rows; keep replies short and plain.

## Update 2026-10-26 (later)
- The First Team work and the selector picker / Cue and Case work are now committed together with the UI redesign (see `HANDOFF.md`). Full Python suite: 63 tests pass.
- The Runs tab was redesigned; a First Team run can be followed live there. Restart the server after a UI build, and not during a scrape.
