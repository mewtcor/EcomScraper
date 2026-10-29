# Restyle the UI after MUI X (FancyGrid stays)

Approved direction: mockup at https://claude.ai/artifact/2GJhym99JukvDAtGUVhY31. CSS tokens + React markup edits. No MUI dependency, no scraper/core changes, no commits until the owner says.

- [x] Tokens: light + dark (follows system, toggle in the header) in `index.css`
- [x] `App.css`: shell, nav rail, headings, panels, run monitor, filters, preview tabs on tokens
- [x] `theme/Scrapper.css`: FancyGrid grid/form/combo/button on tokens (Roboto-style 14px grid)
- [x] `Header.js`: nav rail markup, theme toggle, breadcrumb text
- [x] `Data.js` / `Runs.js` / `Configuration.js`: plain headings (drop eyebrows), filter panel, orbit gauge becomes a progress bar
- [x] Build, run `test-*.cjs` UI checks, look at all three tabs in light and dark

## Notes
- `App.css`, `index.css`, `Header.js`, `Data.js` are CRLF; `Scrapper.css`, `Configuration.js` are LF. Keep each file's endings.
- Fonts: system stack (Segoe UI / Roboto). No webfont download, the UI runs offline.

## Review
- Built with `npm.cmd --prefix react run build`; all six `react/test-*.cjs` checks pass (run-monitor test now asserts `run-progress-bar` instead of the removed orbit gauge).
- Looked at Data (light + dark) and Configuration (light) in a clean browser. Runs only checked in dark, with no runs to show, so the new progress bar was not seen on screen.
- Data grid Description column now strips HTML for display only; stored data and CSV are unchanged.
- Not committed. Server restarted to pick up the new asset hash.
