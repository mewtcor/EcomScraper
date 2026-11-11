# Repository Guidelines

## Project Structure & Module Organization

`main.py`, `handlers.py`, `urls.py`, and `settings.py` implement the Tornado server. `rest_api/` contains database access and JSON/CSV endpoints. Shared scraping logic lives in `scraper/`; supplier-specific extractors belong in `scraper/custom_modules/`.

`react/src/` contains React components and CSS; `react/build/` holds the generated page and assets. SQL schema files are in `database/`, demo configuration in `configs/`, and Python checks are in `tests/`. Consult `readme.md` for setup and `docs/project.md` for architecture.

## Core Code Is Off Limits

Supplier fixes go in the supplier's module in `scraper/custom_modules/` and its tests. Do not modify the core: the shared scraping code in `scraper/` outside `custom_modules/`. If a fix truly needs a core change, stop and tell the owner what and why. The owner decides before any core file is touched.

## Product Codes Are Never Invented

The product code or SKU is the most important field of a scrape. Save only codes the site shows. If a variant has no code, skip it. If codes clash, flag it in the log and let the owner decide; never make up or alter a code to resolve it.

## Build, Test, and Development Commands

Use Python 3.14 and run these commands from the repository root:

- `py -3.14 -m venv env` — create the Python environment.
- `.\env\Scripts\python.exe -m pip install -r requirements-ui.txt` — install scraper and UI dependencies.
- `.\env\Scripts\python.exe setup_local.py` — provision/start local PostgreSQL and seed the demo.
- `npm.cmd --prefix react ci` — install frontend dependencies from the lockfile.
- `npm.cmd --prefix react run build` — generate the esbuild bundle.
- `.\start-server.ps1` — start the UI at `http://127.0.0.1:8080`.
- `npm.cmd --prefix react start` — watch and rebuild frontend source; restart the Python server to refresh cached asset hashes.

## Coding Style & Naming Conventions

Use four-space indentation in Python, `snake_case` for functions/modules, and `PascalCase` for classes. Follow surrounding React code, generally using two-space indentation and PascalCase component filenames. Reuse shared extraction helpers before adding supplier-specific logic. No dedicated formatter or linter is configured in the frontend scripts.

## Testing Guidelines

Run `.\env\Scripts\python.exe -m unittest discover -s tests -v`. Tests use Python `unittest` and Tornado's HTTP test utilities; name files `test_*.py` and methods `test_*`. The full suite needs UI dependencies, a configured running database, and a completed demo scrape. Run `scrape.py --website-id=<demo-id>` with the environment's Python, then `tests/verify_database.py` to check the 20-book results. No numeric coverage threshold is documented. Add focused regression tests for behavior changes.

## Commit & Pull Request Guidelines

Git history uses short descriptive subjects without a consistent prefix convention. Keep commits focused. In PRs, describe the behavior change, affected suppliers, validation commands, and configuration/schema impacts. Link relevant issues and include screenshots for UI changes.

## Security & Configuration

Keep `.local/` credentials private. Use `DATABASE_URL` for an external database. The UI has no account login; retain localhost binding. Successful scrapes replace a website's stored snapshot, so use the demo for verification and avoid simultaneous CLI/UI runs against the same website.


Always build code cleanly, modularly, and with proper architecture and separation of concerns. Never simply bolt on a feature because I asked for it. If you can’t find an easy way to build it naturally, and you'd recommend a refactor to make the whole thing cleanly, stop your work ahead of time and say so