# Local development and map notes

Moved in from Claude's private memory on 25 November 2026 (company session), so any agent has them. Setup itself
(`env_new`, Python 3.13, Django 5.2) is in `CLAUDE.md`.

## Dev server

- If a template edit doesn't show in the browser, **restart `runserver`**: this project's dev server didn't pick up
  template edits live (17 September 2026). Static files did update without a restart.
- The old committed `env/` points at another computer's Python (`pyvenv.cfg`): never use it.
- Heavy work (downloads, installs, PDF or image processing, big imports) crashed the PC on 1 November 2026: one step
  per command, small batches with results written after each, low priority (`BelowNormal`), dev server stopped
  meanwhile. General lesson: `D:\ai-projects\shared\lessons-learned.md`.

## Map tiles: three free providers failed

| When | Tiles | What went wrong |
|---|---|---|
| First | Google Maps | broken on the `/address/` page |
| Then | OpenStreetMap tiles | failed |
| Then | CartoDB Voyager (`{s}.basemaps.cartocdn.com/rastertiles/voyager/...`) | started showing an "API KEY REQUIRED" watermark |
| Current (17 September 2026) | Esri World Street Map (`server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}`, no key) | — |

If the map goes blank or watermarked again, check the tile provider first, and consider a paid or self-hosted
source rather than another free one.

## Map look (Suman's choices, 17 September 2026)

- Fill opacity by level so the province colour shows through: province 0.7, district 0.35, municipality 0.15.
- Municipality outline weight stays **0** (invisible): don't make it visible again without asking.
- Hover shows a breadcrumb "Province > District > Municipality".
- Some municipalities have no boundary and wards have no data source: expected, see the boundary import notes in
  `docs/project-record.md`; don't re-diagnose it as a tile problem.

## Before any public deploy (paused since 17 September 2026)

`DEBUG=True`, a hard-coded `SECRET_KEY` and empty `ALLOWED_HOSTS` in `election/election/settings.py` must be fixed;
SQLite needs a host with a persistent disk (or move to Postgres); the hosting platform isn't chosen.
