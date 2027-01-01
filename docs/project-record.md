# dd (Digital Democracy): project record

What the product is and the Version 1 plan: [spec.md](spec.md).

## Current state (checked against the code on 2 November 2026)

| Area | State |
|---|---|
| Address data | 7 provinces, 77 districts, 753 local units (the official count) |
| Boundaries | All provinces, districts and 753 of 753 local units. Byas (Darchula) follows the official map of 20 May 2020, with the Kalapani-Lipulekh-Limpiyadhura area |
| Wards | Placeholder data only: exactly 3 per municipality (2,250; Nepal has about 6,743), no boundaries. Not used in Version 1 |
| Home page `/` | Only the name, one line ("Virtual voting for Nepal. Not an official election.") and the menu: Vote, Results, About. Everything else is on `/about/`. Live since 2 January 2027 |
| Vote page `/vote/` | "Are you 18 or over?", then home area in Nepal, then party with symbol and search; the same phone can change its vote (task 13). Voting is open since 2 January 2027 |
| Map page `/address/` | Full-screen map with a floating information board (layout A). Live since 1 January 2027; the board shows live votes. Since 2 January 2027, while voting is open, only people who have voted see it, and voting leads straight to it |
| REST API `/api/` | Provinces, districts, municipalities. Read-only; filters `?province=` and `?district=`; 5 tests |
| Party app | Self-contained model, admin, read-only `/api/parties/`. 135 registered parties loaded from the Election Commission list (to 30 Baisakh 2083), 134 with symbol pictures |
| Voting app | Anonymous voters, one changeable vote per election, change history. Voting is open on the live site |
| Elections app | `Election` model, admin, read-only `/api/elections/`, 6 tests. "Local Level Election 2027" offers the six national parties and "Other" (`use_national_parties`; live since 2 January 2027) (date blank; voting open on the live site) |
| Settings | From environment / `election/.env` (see `.env.example`). Debug off unless set; SQLite by default, MySQL option. HTTPS settings still to do at deploy |
| `election/requirements.txt` | Matches `env_new`: Django 5.2.17, DRF 3.18.1, Faker, PyMySQL, shapely |
| Deploy | Publishes to: Ponte Server (Suman, 26 December 2026), at https://digitaldemocracy.pontewise.com.au. **Live since 26 December 2026** (now commit 3c7777b), **voting open since 2 January 2027**, hidden from search engines. SQLite on a volume, copied daily at 3:16 AM to the same PC (kept 14 days; nobody is alerted if it fails). Steps: [runbooks/deploy-ponte-server.md](runbooks/deploy-ponte-server.md) |

## Open items

- Real votes exist (1 on 2 January 2027): every publish request must say "voting is open", and a change that alters the database needs a way
  back that keeps the votes (Ponte Server won't restore an older database over them).
- Off-site backup of the server's volume: not set up. Suman, 1 January 2027: fine on the home server while this is a test.
- Later (Suman, 2 January 2027): a colour for each party, and the map coloured by each area's votes.
- Later: simplify boundary outlines for the map (districts are 1.85 MB, provinces 0.9 MB).
- Waiting on Suman: local election date, whether 5 is the right minimum before an area's result by party shows, Election Commission rules on publishing poll results, legal advice before wide launch.

## Log

- **2 January 2027:** Fixed the spelling of 17 city names ("Metropolitian" to "Metropolitan": 6 metropolitan, 11 sub-metropolitan), with
  Suman's OK. Migration `address/0006` runs by itself when the live site starts; `address.json` is fixed too. On a copy with a vote
  in it, only the 17 names changed. 74 tests pass. Not published yet.
- **2 January 2027:** Published commit 3c7777b to Ponte Server at 2:57 AM with Suman's OK: the Vote button and one question per
  screen. Backed up first; voting stayed open; 1 vote before and after. All five steps checked on the live site at phone
  size, up to Submit (not pressed).
- **2 January 2027:** Suman asked for one button in the middle of the home page and really easy voting. Home now has a big Vote
  button; a first vote is one question per screen (18 or over, province, district, local unit, party), each answer a big button
  that opens the next, with Back. 73 tests pass; checked at phone size on a copy of the database. No database change. Not published yet.
- **2 January 2027:** Published commit ecf8010 to Ponte Server at 2:17 AM with Suman's OK: the simple home page, the About page and
  results only after voting. Backed up first; voting stayed open. The first real vote had already been cast and counted
  on the live site; it is still there after the update (1 before, 1 after). Live pages checked at phone size; the results
  page after voting was checked only on copies, so no test vote went in.
- **2 January 2027:** Suman asked for a very simple home page: only the name, one line saying it is virtual voting, and the menu
  (Vote, Results, About; always in view on phones). The steps, parties and privacy notes moved to a new About page; the landing
  map is gone. People see the results only after they vote: votes cast in the app, the result and the map, straight after
  voting, with a thank-you note and a link to their own area (the separate thank-you page is gone). When voting is closed,
  everyone can see the results. 73 tests pass; voting, changing a vote and the results checked at phone and computer size on a
  copy of the database. No database change. Not published yet.
- **2 January 2027:** Published commit 09646e9 to Ponte Server with Suman's OK: voters choose from the six national parties or
  Other. Backed up first; voting stayed open; 0 votes before and after. Checked on the live site at phone size: the form
  works up to the Submit button (not pressed, so no test vote).
- **2 January 2027:** Suman asked for one more choice, "Other", for anyone whose party isn't one of the six. It is always last in the
  list and is counted and shown in the results like a party (`use_national_parties` sets it up). 72 tests pass; a vote for
  Other on a copy of the database showed on the map.
- **2 January 2027:** Suman decided: voters choose only from the national parties, not all 135 (he first asked for the top 10). These
  are the six that passed the 3% threshold in the House of Representatives election of 5 March 2026: Rastriya Swatantra,
  Nepali Congress, CPN (UML), Nepali Communist Party, Shram Sanskriti and Rastriya Prajatantra. Source: Wikipedia's results table
  and news reports, not yet checked against the Election Commission's own table. Built as `elections/national.py` and the
  command `use_national_parties`, which changes nothing if another party already has a vote. The other 129 stay in the
  database. The vote and home pages say which parties these are; the short list shows in full, with no search box. 71 tests
  pass and a vote on a copy of the database showed in the results.
- **2 January 2027:** Voting opened on the live site at 12:07 AM, with a daily backup at 3:16 AM on the same PC. Suman said yes to
  both in the Ponte Server session. Checked from the public address: voting open, the vote button is switched on, 0 votes.
- **1 January 2027:** Published commit 57fa5a1 to Ponte Server (Suman: "Yeah, do it. Everything"): spam limit, "Are you 18 or
  over?" and live votes. Tested first in the same Docker image: 60 votes at the same moment all counted. Voting still closed.
- **1 January 2027:** Published commit 15c70bb to Ponte Server (Suman: "Yeah, publish it"): the full-screen map and the gap fix.
  Checked on the live site: new page loads, the spot near Rapti is in Rukum, voting still closed, admin page off.
- **1 January 2027:** Before voting opens (Suman asked for all three): (1) spam limit, task 14: 20 first votes and 60 changes an
  hour from one internet address, kept only as a scrambled code in memory. (2) The vote page first asks "Are you 18 or over?",
  then the home area; the date of birth is gone from the page and the database. (3) Live results, task 15: `/api/results/` and
  the map's board show how many people voted and the result by party for Nepal and every province, district and local unit,
  refreshed every 15 seconds. The result by party shows from 5 votes (`RESULTS_MIN_VOTES`). Then, so the whole journey works:
  a vote shows in the results at once, the thank-you page opens the map on the voter's own area, a double tap sends one
  vote, votes sent at the same moment wait their turn, and `election_switches` opens or closes voting on the server.
- **1 January 2027:** Suman decided: one browser counts as one voter for now. A family sharing a phone's browser gets one vote
  between them; no phone number or name is asked for. This is how the vote page already works, so nothing changed.
- **1 January 2027:** Filled the gap near Rapti (Suman asked). `fix_split_districts` now adds each redrawn district's park or
  reserve land from `address/data/reserve_land.json` (official shapes): 522 km2 of Dhorpatan Hunting Reserve to Rukum East, and
  94 km2 of Chitwan National Park to Nawalpur, which had the same fault. No gaps are left inside Nepal. 56 tests pass. The live
  database needs `fix_split_districts` run once after this is published.
- **1 January 2027:** Suman asked for the address page to be a full-screen map with an information board, layout first. He chose
  layout A (floating board) from three mock-ups (`docs/mockups/`). Built: hover previews and click keeps an area on a computer;
  on a phone taps step in from province to district to local unit; "Find an area" searches all 837 names; official province
  colours. What goes on the board is still to be decided. Not published yet. 55 tests pass.
- **1 January 2027:** Suman found a spot near Rapti that can't be selected: 522 km2 of the Dhorpatan Hunting Reserve (the Rukum
  East part), missing because districts were redrawn from local units and a reserve is in none. `images/local_unit.zip` has its
  official shape, so it can be added to Rukum East and Lumbini. Other parks select their district. The live database needs the
  same data fix, after a backup.
- **1 January 2027:** Tunnel fault fixed: Suman restarted it at about 9:56 pm. Rechecked from the public address: 80 of 80
  requests answered, the vote page's place lists fill, and the address map draws all 837 areas in 8 seconds. Why it got stuck
  is unknown, so it could return (signs: pages hang, Cloudflare error 524). Still to fix: on a phone the address map page's
  side list pushes the map down and the information panel covers most of it.
- **1 January 2027:** Fixed the slow address map page (`/address/`) and published it with Suman's OK (commit 2499c24). The page made 833 database queries and
  loaded every boundary; it now makes 3 and builds in 0.16 seconds (was 2.9 on the same computer), with the same side list.
  The map asks for local units one district at a time: 79 requests instead of 838, all 837 shapes in about 3 seconds
  locally. On the live site only 442 shapes had drawn after 50 seconds. 55 tests pass.
- **1 January 2027:** Suman reported the site not working on his phone. About a quarter of requests through Ponte Server's
  Cloudflare Tunnel hang, on every site tried; this app answers normally when reached directly. Reported to the Ponte
  Server session, which found one of the tunnel's four connections stuck (since 27 December 2026 or earlier). A restart needs
  Suman's OK in that session.
- **26 December 2026:** Fixed the slow full list of local units (`/api/municipalities/`): it leaves out the boundaries, so it is
  about 9 KB and takes 0.4 seconds on the development copy (was 7 to 10 seconds on the test server copy). One district's
  list and single units still include them, so the maps are unchanged. The API's own sign-in page now follows the admin
  switch (it was open on the live site). 54 tests pass. Published the same day with Suman's OK (commit 7cd11f8) and checked on the live site.
- **26 December 2026:** First publish, approved by Suman: commit c602257 is live on Ponte Server at
  https://digitaldemocracy.pontewise.com.au, open to anyone with the link. Checked from the public address: home, vote
  (closed), map, data and symbols work; `/admin/` is 404.
- **26 December 2026:** Suman chose Ponte Server and the address digitaldemocracy.pontewise.com.au, with tasks 14 and 15
  left for later. Prepared the site for a server: `Dockerfile` that loads and checks all public data when built, `/healthz`,
  secure cookies, compressed pages, no public admin page, and hidden from search engines. Testing the image found and fixed
  the `/address/` page failing on Linux (backslashes in two template paths). 53 tests pass.
- **20 December 2026:** company session: added to `CLAUDE.md` that this session may use `C:\ai-projects\shared\` and `C:\ai-projects\ponte-core\` (Suman, 20 December 2026; the old "this folder only" line had made a session refuse to write its status card).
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
- **2 November 2026:** Built a landing page at `/` (Suman asked to see one before Phase 3), replacing the placeholder:
  a phone-friendly menu with sample links (Home, Vote, Results map, Parties, About), a hero line, live numbers
  (753 local units, 135 parties, the 2027 election), a province map that fills a phone screen with an information
  panel, "how voting will work", placeholder cards and an About section ("not official voting"). Checked on a phone
  size and desktop; 25 tests pass. Not added to the spec's task list; it sits outside the numbered tasks.
- **2 November 2026:** Added a `django-lan` start option in `.claude/launch.json`: listens on the home Wi-Fi
  (192.168.0.77:8000) so Suman can open the site on his phone on the same Wi-Fi. Development only; never use it
  on an untrusted network.
- **2 November 2026:** Landing page, from Suman's look on his phone: the small top line now reads "Digital Democracy"
  (the Nepali line was removed) and the heading is one sentence, "Elections happen every five years, opinions
  change every day.", in a smaller size, so it takes two lines on a phone instead of four.
- **2 November 2026:** The map now shows Nepal's official 2020 border (the north-west "tail": Kalapani, Lipulekh,
  Limpiyadhura), which Suman spotted was missing. Our boundaries came from the older `local_level.kml`; the
  project's `images/local_unit.zip` (a shapefile dated 23 May 2020) has the new border. New command
  `apply_2020_boundaries` takes Byas (Darchula) from it, record by record without unpacking, and redraws Darchula
  and Sudurpaschim from their parts: all three now reach 30.47°N (was 30.25°N). The unchanged Lekam unit has
  identical bounds in both files, so the new shape fits its neighbours. Checked on both maps; 25 tests pass.
  On another computer, run `apply_2020_boundaries` after `import_boundaries`.
- **2 November 2026:** Fixed a stray line inside Lumbini that Suman spotted. Cause: `address.json` gave Nawalpur
  the whole old Nawalparasi outline (overlapping Parasi by 718 km2) and gave both Rukum East and Rukum West the
  whole old Rukum outline (2,900 km2 overlap), from before the 2015 split. New command `fix_split_districts`
  redraws those three from their local units and redraws Gandaki, Lumbini and Karnali; no districts overlap now
  and provinces overlap by about 1 km2 at most (edge noise). Small known gap: land in no local unit (part of
  Dhorpatan Hunting Reserve) leaves a notch near Rukum East. Other districts larger than their units include
  national parks, which is correct. Order on a new computer: `import_boundaries`, `apply_2020_boundaries`,
  `fix_split_districts`. 25 tests pass.
- **2 November 2026:** Landing page step 1 now reads "Choose your home area in Nepal ... Living abroad? Choose where
  you're from in Nepal." so people abroad don't enter where they live now (Suman). The spec's user flow says the
  same, so the vote page will use this wording too.
- **2 November 2026:** Landing page map restyled after the Survey Department's official administrative map (Suman
  sent it): each province in its official pale colour (Koshi light blue, Madhesh pink, Bagmati peach, Gandaki
  yellow, Lumbini blue, Karnali purple, Sudurpaschim green) with dark borders, on Esri's plain light-grey base map,
  with province labels (desktop) and a colour legend. These are province colours only; the results map will colour
  by party once voting opens.
- **2 November 2026:** Landing map now also has thin dashed district borders under the solid province borders, like
  the official map, and a "District border" entry in the legend. District outlines (1.85 MB from `/api/districts/`)
  load after the provinces so the map shows first. Later: simplify the outlines to cut the download on mobile data.
- **2 November 2026:** Suman approved and the landing page, the 2020 border and the split-district fix were committed.
- **2 November 2026:** Task 11: new `voting` app. `Voter` is a random UUID, a home local unit in Nepal and a date
  of birth (no name or phone). `Vote` is one per voter per election (enforced in the database) and copies the local
  unit for fast counting. `VoteChange` keeps every first vote and change (old party, new party, time) for trends.
  `cast_vote()` is the only way to vote: it refuses when voting is closed, the voter is under 18 (18th birthday
  counts) or has a future birth date, or the party isn't standing or is inactive; picking the same party again
  saves nothing. Admin pages are view-only. Includes a missing address migration (0005, only records the
  existing related names; no database change). 35 tests pass.
- **2 November 2026:** Task 12: vote page at `/vote/`, mobile-first, in three steps: home area in Nepal (province,
  district, local unit dropdowns; "living abroad? choose where you're from"), date of birth (AD; 18 or over), and
  the party (all parties alphabetically, with a search by Nepali or English name or symbol). Saves through
  `cast_vote()` and shows a thank-you page. While voting is closed (as now) the form shows a notice and can't be
  sent. The landing page and vote page now share `site_base.html` (menu and footer); the landing's Vote buttons
  go to `/vote/`. A test caught that an empty submission showed no errors; fixed. 42 tests pass.
- **2 November 2026:** Party symbols on the vote page (Suman asked). Cut the 134 symbol pictures out of the Election
  Commission PDF one page at a time at low priority (party 13 has no symbol in the list), checked every page on a
  contact sheet, and saved them as `election/party/static/party/symbols/<registration number>.png` in greyscale
  (741 KB in all; the page loads each only when it scrolls into view). The scan is slightly tilted, so the cropping
  finds each table line twice (left column, then the symbol column). New `Party.symbol_image` field (migration
  0002) and `link_party_symbols` command (safe to rerun). One symbol (219, the wheel) fills its cell in the scan, so
  its edges touch the crop. 43 tests pass.
- **2 November 2026:** Committed task 12 (vote page) and the party symbols. Task 13: the first vote saves the
  anonymous voter id in a signed, http-only cookie (`dd_voter`, about five years). Coming back on the same phone
  shows "Your current vote" with its symbol and the saved home area, and only the party list; choosing another party
  changes the one vote ("Your vote is changed") and adds to the history; the same party again says it's unchanged.
  Home area and date of birth can't be changed this way. A forged or unknown cookie counts as a new voter. The party
  search now also works for returning voters. 49 tests pass.
- **28 November 2026:** Committed task 13 (left uncommitted since 2 November 2026) at the company session's request,
  during the system review; 49 tests still pass. Not pushed.
