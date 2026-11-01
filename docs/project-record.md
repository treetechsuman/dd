# dd (Digital Democracy): project record

What the product is and the Version 1 plan: [spec.md](spec.md).

## Current state (checked against the code on 1 November 2026)

| Area | State |
|---|---|
| Address data | 7 provinces, 77 districts, 753 local units (the official count) |
| Boundaries | All provinces, districts and 753 of 753 local units |
| Wards | Placeholder data only: exactly 3 per municipality (2,250; Nepal has about 6,743), no boundaries. Not used in Version 1 |
| Map page `/address/` | Works (Bootstrap 5.1.3 styles and scripts). On a phone the side list squeezes and pushes the map down |
| REST API `/api/` | Provinces, districts, municipalities. Read-only; filters `?province=` and `?district=`; 5 tests |
| Party app | Self-contained model, admin, read-only `/api/parties/`. 135 registered parties loaded from the Election Commission list (to 30 Baisakh 2083) |
| Elections app | `Election` model, admin, read-only `/api/elections/`, 6 tests. "Local Level Election 2027" exists with all 135 parties (date blank, voting closed) |
| Settings | From environment / `election/.env` (see `.env.example`). Debug off unless set; SQLite by default, MySQL option. HTTPS settings still to do at deploy |
| `election/requirements.txt` | Matches `env_new`: Django 5.2.17, DRF 3.18.1, Faker, PyMySQL, shapely |
| Deploy | Paused: host and database not chosen |

## Open items

- Phase 3 next: task 11 (Voter and Vote models), in [spec.md](spec.md) section 5.
- Waiting on Suman: local election date, minimum votes before a unit's result shows, host and
  database, Election Commission rules on publishing poll results, legal advice before wide launch.

## Log

- **1 November 2026:** Added the Digital Democracy brief as `docs/spec.md` and started this record. Suman decided
  wards are out of Version 1. Checked the brief against the code: found the placeholder wards and the writable API.
- **1 November 2026:** Fixed the map drawing no shapes: `mymap.js` fetched `http://127.0.0.1:8000/api/provinces/`,
  which the browser blocks when the page is opened as `localhost`. It now uses `/api/provinces/`. Added
  `.claude/launch.json` to start the dev server. Added `?v=2` to the script links in `base.html` so browsers stop
  using an old saved copy (bump it when the JS changes).
- **1 November 2026:** Task 2: `election/requirements.txt` now pins Django 5.2.17, DRF 3.18.1, Faker 13.3.1,
  PyMySQL 1.0.2 and shapely 2.1.2. Checked with a clean install and `manage.py check`.
- **1 November 2026:** Task 3: `base.html` now loads the Bootstrap 5.1.3 script bundle (was 4.6.1), matching the
  styles. Checked: the phone menu button opens and closes, the map draws all 818 shapes, the side list expands.
- **1 November 2026:** Task 4: `settings.py` reads `DJANGO_DEBUG`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` and
  `DB_*` from the environment or `election/.env` (python-dotenv 1.2.4). Debug defaults to off; without a key and
  with debug off, Django refuses to start. Added `.env.example`; a local `.env` turns debug on. The old key is
  no longer used, but it is still in git history, so any server must use a new one.
- **1 November 2026:** Task 5: the API is read-only (writes get 405), with `?province=` on districts and
  `?district=` on municipalities. Added 5 API tests (`py manage.py test`). Checked on real data: Koshi 14
  districts, Jhapa 15 local units; the map still draws 818 shapes.
- **1 November 2026:** Task 6: added 16 name pairs to `import_boundaries` (the boundary file uses older names, e.g.
  Parbati Kunda = Amachodingmo, Kanda = SaiPaal); all 750 municipalities now have a boundary and the map draws 834
  shapes. Solukhumbu, Manang and Mustang were paired by location; the rest by elimination within the district.
  The same comparison found the 3 missing local units: Kakani and Tadi (Nuwakot), Rambha (Palpa).
- **1 November 2026:** Task 7, finishing Phase 1: new command `add_missing_local_units` adds Kakani, Tadi and
  Rambha to `address.json` and the database (safe to rerun). With `import_boundaries`, all 753 local units now have
  a boundary; Nuwakot has 12 and Palpa 10; the map draws 837 shapes. On another computer with an existing
  database, run `add_missing_local_units` then `import_boundaries`; a fresh setup gets them from `seedaddress`.
- **1 November 2026:** Task 8: switched on the Party app as a self-contained module (Suman asked for it to be as
  modular as possible): Party links to nothing, has its own admin, serializer, read-only `/api/parties/` (active
  parties only, always alphabetical) and 7 tests. Fields: English and Nepali name, abbreviation, ECN registration
  number, symbol name, map colour, website, status. The unused `display_order` was dropped, so no hand-set order
  can favour a party. Suman confirmed the party list comes from the Election Commission of Nepal website.
- **1 November 2026:** Task 9: new `elections` app (named so because `election` is the settings package).
  `Election` has a level (local only for now), date, and switches for active, voting open and results public;
  only one active election per level is allowed. It lists its parties; Party still links to nothing. A migration
  creates "Local Level Election 2027" (active, voting closed, date blank until Suman confirms). Read-only
  `/api/elections/` shows active elections with their active parties, alphabetically. 18 tests pass.
- **1 November 2026:** Task 10 (in progress): the Election Commission publishes its registered party list only as
  a PDF (https://election.gov.np/np/page/registered-political-parties-updated-list, list to 30 Baisakh 2083,
  updated 13 May 2026). Added `import_parties <csv>` in the party app (matches on ECN registration number, safe to
  rerun, keeps admin edits, `--deactivate-missing` for merged or dissolved parties, `--dry-run`) and
  `add_parties_to_election` in the elections app, so Party still depends on nothing. 24 tests pass.
- **1 November 2026:** Task 10 continued: Suman approved downloading the party list PDF (14 pages). Reading it
  stopped when the session ended, before any parties were imported. Committed the import code so nothing is lost.
- **2 November 2026:** Task 10: read the Election Commission PDF (a scan, 14 pages) one page at a time at low
  priority, after the computer crashed the first time. Wrote all 135 registered parties to
  `election/party/data/ecn_parties_2083-01-30.csv`: registration number, Nepali name and symbol only (no phones,
  emails or names of office-holders). A dry run would add all 135. `import_parties` now prints in UTF-8 so Nepali
  names don't crash the Windows console.
- **2 November 2026:** Task 10 done, finishing Phase 2: Suman checked the CSV and approved the import.
  `import_parties` added all 135 parties and `add_parties_to_election` put them in Local Level Election 2027; a
  second run changed nothing. `/api/parties/` and `/api/elections/` list all 135 in Nepali alphabetical order.
  On another computer, run both commands after `migrate`.
