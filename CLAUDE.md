# dd: Nepal election / address map (experimental)

An experimental Django project about Nepal elections. The working part so far is the **address** hierarchy
(Province → District → Municipality → Ward) with real boundary polygons drawn on a Leaflet map, plus a
REST API. The Django project is in `election/`, and the repository root also holds the raw GIS source data
(`images/`) and the virtual environments.

**Read these first:** [docs/spec.md](docs/spec.md) describes what Digital Democracy is and gives the Version 1 plan
(a local-election party poll; no wards in Version 1). [docs/project-record.md](docs/project-record.md) holds the
current state, open items and log. Work one task at a time and stop after each one so Suman can review and commit.

## Layout

| Path | What it is |
|---|---|
| `election/manage.py` | Run every Django command from `election/` |
| `election/election/` | Settings and the root `urls.py`: `/` home, `/about/`, `/address/` results map, `/api/` REST, `/admin/` |
| `election/address/` | Models `Province`, `District`, `Municipality`, `Ward` (with coordinates/boundaries); full-screen map page (extends `hello/site_base.html`) and its script `mymap.js` |
| `election/address/management/commands/` | `seedaddress` (loads `address.json`, create-only), `fix_address_json`, `add_missing_local_units` (re-runnable), `import_boundaries`, `apply_2020_boundaries` (2020 official border from `images/local_unit.zip`), `fix_split_districts` (run after the other two) |
| `election/myapi/` | Read-only DRF viewsets for provinces, districts (`?province=<id>`) and municipalities (`?district=<id>`); tests in `tests.py` |
| `election/party/` | Self-contained `Party` app (model, admin, read-only `/api/parties/`, tests). Links nothing; other apps link to it. Always alphabetical |
| `election/elections/` | `Election` model (level, date, active / voting open / results public switches, parties). Depends only on `party`. Read-only `/api/elections/`. Open or close voting with `manage.py election_switches` |
| `election/voting/` | Anonymous `Voter` (UUID, local unit, said 18 or over), `Vote` (one per voter per election), `VoteChange` history. Cast votes only through `voting.services.cast_vote()`. Admin is view-only. Vote page `/vote/` (form in `forms.py`); spam limit `limits.py`; live results `results.py` at `/api/results/`, shown only to people who have voted while voting is open (`visitor.py`) |
| `election/hello/` | Home page (`/`: name, one line, menu), About page and `site_base.html` (shared menu and footer; menu items in `context_processors.py`) |
| `election/information.txt` | Suman's own setup notes |
| `Dockerfile`, `election/deploy/` | The Ponte Server image ([runbook](docs/runbooks/deploy-ponte-server.md)) |
| `images/` | Raw Nepal boundary data (GADM, local_level KML/shapefiles), read by `import_boundaries` |

## Running it (Windows)

Use **`env_new`** (Python 3.13, Django 5.2, has shapely). The older `env` (Python 3.10, Django 4.0.3) lacks
shapely and can't run `import_boundaries`.

```
env_new\Scripts\activate
cd election
copy .env.example .env    (first time only; it sets DJANGO_DEBUG=True)
py manage.py migrate
py manage.py seedaddress
py manage.py import_boundaries
py manage.py apply_2020_boundaries   (official 2020 border: Byas, Darchula)
py manage.py fix_split_districts     (Nawalpur, Rukum East/West: drop pre-2015 outlines)
py manage.py import_parties party/data/ecn_parties_2083-01-30.csv
py manage.py use_national_parties    (voters choose from the six national parties or Other; add_parties_to_election offers all 135)
py manage.py link_party_symbols      (symbol pictures in party/static/party/symbols/)
py manage.py runserver
py manage.py test         (run the tests)
```

`import_boundaries` reads `images/mygeodata/local_level.kml` and only updates existing rows, so it is safe to
run again. Ward boundaries are out of scope because there is no data source for them.

## Things to know

- `election/requirements.txt` pins the direct dependencies at the versions `env_new` runs. Keep it in step when
  you install or upgrade a package.
- Settings come from environment variables or `election/.env` (git-ignored; names in `election/.env.example`):
  `DJANGO_DEBUG` (default False), `DJANGO_SECRET_KEY` (required when debug is off), `DJANGO_ALLOWED_HOSTS`, and
  `DB_ENGINE` = `sqlite` (default, `election/db.sqlite3`) or `mysql` with `DB_NAME`/`DB_USER`/`DB_PASSWORD`/`DB_HOST`/`DB_PORT`.
  Without a `.env`, Django refuses to start, which is intended. Never open, print or commit `.env`.
- **Repository hygiene:** virtual environments, `.pyc` files, `*.sqlite3` and `.env` are git-ignored. They
  were removed from tracking on 17 October 2026 but remain in older commits. Ask Suman before any history
  rewrite. A fresh clone has no database, so run `migrate`, `seedaddress` and `import_boundaries`.
- The front end uses CDN libraries (Bootstrap 5.1.3, Leaflet 1.9.4) loaded in
  `hello/templates/hello/site_base.html` and the map pages. Bump the `?v=` on the local script links when the JS changes.
- Model changes need `py manage.py makemigrations` followed by `migrate`. Commit the migration files.

## Folders outside this one

**Allowed outside this folder** (company session, 20 December 2026): read and add to `C:\ai-projects\shared\` (shared rules, lessons, playbooks, and this project's own status card `status\<folder>.md`), and read and edit `C:\ai-projects\ponte-core\` (reusable packages: check its `INDEX.md` before building a feature; add a package with `/create-package`). Both are allowed in `.claude/settings.local.json`.
