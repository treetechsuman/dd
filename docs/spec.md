# Digital Democracy (DD): Project Brief and Version 1 Spec

Prepared 1 November 2026 from a planning conversation with Suman (PonteWise). Added to the repo as `docs/spec.md`
on 1 November 2026 (it started as `DIGITAL_DEMOCRACY_HANDOFF.md`).

---

## 0. How to work on this project

1. Work one task at a time. After each task: run it, check it works, and stop so Suman can review and commit.
2. Do not build anything from section 7 (Later versions) yet. Keep Version 1 simple.
3. If something in this file conflicts with the code, ask Suman before changing direction.
4. Current state, open items and the log live in `docs/project-record.md`, not here.

---

## 1. What Digital Democracy is

**Elections happen every five years; opinions change every day. This system closes that gap: a continuous, verified, neutral record of what Nepali people want, and why, at every level of government.**

- A mobile-friendly polling app for Nepali citizens, at home or abroad. It is **not** official voting.
- Each person is linked to their home area in Nepal (for example, someone living in Australia is linked to Jhapa).
- Each person holds one standing vote they can change at any time (a "living mandate"), so the map shows what people want right now.
- Results are live and public on the map.
- The aim is not to blame anyone. It is to give people a voice between elections and, in future, give policymakers a clear signal of what people like and dislike.
- Neutral: no bias towards any party. Run under Pontewise for now; may become a separate organisation later.

---

## 2. Version 1 goal

A simple party poll for the **next local level election** (all 753 local units). As far as we can tell, it is due around May 2027 (last held 13 May 2022; local terms are five years). Suman to confirm the date.

**Purpose of Version 1:** see how well the app predicts the local election by comparing app results with the official results. Login, phone checks and identity verification come **after** that comparison.

### User flow

1. User selects their home area in Nepal: Province → District → Local unit (municipality or rural municipality). People living abroad choose where they are from in Nepal, not where they live now; the page must say so (Suman, 2 November 2026). No ward in Version 1 (Suman, 1 November 2026).
2. User answers "Are you 18 or over?", asked before anything else. "No" cannot vote. (Suman, 1 January 2027; this replaced the date of birth.)
3. App shows the parties for the local election.
4. User picks the party they would vote for.
5. Results appear live on the existing map, by local unit.
6. User can come back and change their vote (same browser).

### In scope

- Local level only
- Party choice only (no candidates)
- Address (down to local unit) + a yes to "18 or over" only at sign-up (no name, no phone, no login)
- Live public results map
- Changeable vote

### Out of scope for Version 1

Wards, federal and provincial levels, constituencies, candidates, phone or selfie verification, citizenship numbers, home/abroad flag, reasons for changing a vote, party pages, donations, native mobile app.

---

## 3. Current state of the repo

Kept in `docs/project-record.md` (checked against the code on 1 November 2026).

---

## 4. Suggested Version 1 data model

A starting point. Adjust to fit the existing code.

- **Election**: name, level (`local` for now), election date, `is_active`, `voting_open`, `results_public` (switch to hide results if Election Commission rules require it during the election period).
- **Party** (`party` app, built 1 November 2026): name, Nepali name, abbreviation, ECN registration number, symbol name, map colour, website, description, status. The app is self-contained (Suman: "make Party as modular as possible"): Party links to nothing, and other apps link to it. Which parties stand in an election, or in which local unit, belongs to the elections app, not to Party. If per-unit data isn't available, show the same national list everywhere for Version 1.
- **Voter** (anonymous): random UUID, municipality (FK), said 18 or over, created/updated timestamps. No name, no phone.
- **Vote**: voter (one active vote per voter per election), election, party, municipality (copied from the voter for fast counting), created/updated timestamps. Keep a simple history of changes (old party, new party, time) so trends can be shown later.
- **OfficialResult** (Phase 4): election, municipality, winning party for mayor/chair, plus any vote counts available. Used for the comparison.

**How "same browser can change vote" works:** store the voter's UUID in a secure cookie (and/or localStorage). This is a convenience, not fraud protection. Version 1 accepts that one person could vote more than once; results are treated as a test, not a verified count.

**Light guardrail (recommended, invisible to users):** rate-limit vote submissions per IP address to slow down obvious spam. Ask Suman before adding anything stricter.

---

## 5. Version 1 work plan

Each task should be small enough to finish, test and commit on its own.

### Phase 1: Housekeeping
1. Add this spec to the repo, start `docs/project-record.md`, and point to both from `CLAUDE.md`.
2. Update `election/requirements.txt` to match the versions `env_new` actually has (Django 5.2 etc.).
3. Fix the Bootstrap mismatch (use Bootstrap 5 styles and scripts together; this also fixes the phone menu button).
4. Move `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` and database settings into environment variables (a `.env` file not committed to git, plus `.env.example`).
5. Make the REST API read-only (it is currently writable by anyone) and add a `?district=` filter on municipalities for the address picker.
6. Fix the 16 missing municipality boundaries (mostly spelling differences from the boundary file).
7. Add the 3 missing local units (750 in the data vs 753 official): Kakani and Tadi (Nuwakot) and Rambha (Palpa), found by comparing with the boundary file, which has all 753. Done 1 November 2026 (`add_missing_local_units`).

### Phase 2: Parties and election
8. Switch on the Party app: migrations, admin, API endpoint. Done 1 November 2026.
9. Add the Election model and create the upcoming local election. Done 1 November 2026: `elections` app; "Local Level Election 2027" is created by a migration, with the date blank until Suman confirms it.
10. Load the party list for the local election from the Election Commission of Nepal website (Suman, 1 November 2026), through an import command so it can be refreshed. Optionally map parties to local units. Done 2 November 2026: 135 parties from `party/data/ecn_parties_2083-01-30.csv` (`import_parties`, then `add_parties_to_election`). Since 2 January 2027 voters are offered only the six national parties and "Other" (Suman; `use_national_parties`).

### Phase 3: Voting
11. Add Voter and Vote models (plus vote history). Done 2 November 2026: `voting` app; `cast_vote()` applies the rules (voting open, 18 or over, party standing and active) and records every first vote and change.
12. Build the vote page (mobile-first): Province → District → Local unit dropdowns using the existing API, date of birth field with 18+ check, party picker. Done 2 November 2026 at `/vote/`: the place names (about 40 KB) are sent with the page instead of calling the API, which also returns boundary shapes and would be far heavier on a phone; the party list has a search box; date of birth is in AD for now.
13. Save the voter UUID in a cookie so the same browser sees and can change its current vote. Done 2 November 2026: signed, http-only cookie `dd_voter` (about five years); a returning voter sees their current vote and only changes the party, never their home area or age.
14. Add the IP rate limit on vote submission. Done 1 January 2027 (`voting/limits.py`): 20 first votes and 60 changes an hour from one address; the address is never saved.

### Phase 4: Results and comparison
15. Results API: per local unit, vote counts per party and the leading party.
16. Results map: colour each local unit by leading party on the existing Leaflet map, show vote counts on hover, and grey out units below a minimum number of votes (make the threshold a setting).
17. Respect the `results_public` switch (hide public results when off).
18. OfficialResult model and an import command for official results after the election.
19. Comparison page: app's leading party vs official winner per local unit, with an overall match rate.

### Phase 5: Go online
20. Choose a host and a production database (Suman to decide; PostgreSQL recommended over SQLite for many simultaneous voters).
21. Deploy, with `DEBUG` off, HTTPS, and backups.
22. Test with a small group before sharing widely.

---

## 6. Risks to keep in mind (even for Version 1)

| Risk | Why it matters | Version 1 handling |
| --- | --- | --- |
| Multiple votes by one person | No login, so results can be skewed | Accept for the test; cookie + IP rate limit; flag results as unverified |
| Who uses the app | Early users skew young, urban, smartphone users | Show vote counts with results; hide areas with too few votes |
| Pre-election rules | Election Commission may restrict publishing poll results around elections | `results_public` switch; Suman to check the rules |
| Party list accuracy | Parties split, merge, register before elections | One trusted source; admin-editable |
| Local elections are about people | Mayors/chairs are often chosen personally; independents can win | Note in comparison; consider candidates later |
| Neutrality | Any party will accuse the app of bias | Equal treatment of all parties; parties listed alphabetically or randomly, never by popularity |
| Running from Australia | Foreign involvement in Nepali politics and citizens' data | Suman to get legal advice before wide launch |

---

## 7. Later versions (do not build yet, keep for context)

**All three levels**
- Federal, provincial and local. Each user belongs to one area at each level.
- Needs constituency → ward mapping (around 165 federal and 330 provincial constituencies), likely from Election Commission delimitation reports. Constituencies can split municipalities, so the mapping is at ward level.

**Living mandate**
- One standing vote per level, changeable any time; history shows how support changes (for example after a budget).

**Optional reasons for changing a vote**
- No reason required, but users can pick one (corruption, economy, broken promise, local services, other) and add a short comment. AI can later summarise comments into themes for policymakers. Make sure comments can't identify the writer.

**Identity and sign-up**
- Suman's idea: photo at sign-up, AI checks age 18+, a new selfie matched to that photo each time the vote changes.
- Refined version discussed:
  1. Phone number from any country (real mobile only; block virtual numbers), code by SMS, WhatsApp or Viber.
  2. Selfie with liveness check, age estimate, and duplicate-face check against all users.
  3. Don't keep photos: store an encrypted face "fingerprint" only.
  4. Keep identity and votes in separate stores; votes under a random ID.
  5. Vote changes need a quick liveness selfie, matched one-to-one.
  6. Use an identity-verification provider rather than building face matching.
  7. Device ID with a small per-device limit (families often share phones).
  8. Later: citizenship number or Nepal National ID verification if it becomes available.
- Possible extra fields: home or abroad (useful for a home vs abroad split on the map).

**Party pages**
- Every party gets equal space to share ideas: same format and word limits, alphabetical or random order, no paid boosting, verified official accounts, published moderation rules applied equally.

**Organisation and funding**
- Small capped donations only, enough to cover costs; grants later. Refuse money from parties and candidates. Publish how votes are counted and how fakes are removed.

**Mobile app**
- Start with the mobile-friendly Django site; build a native app only if needed.

---

## 8. Open questions for Suman

- Confirm the local election date.
- ~~Source for the party list~~: the Election Commission of Nepal website (answered 1 November 2026). Still open: which parties stand in which local unit.
- Minimum number of votes before a local unit's result is shown.
- Hosting and database choice.
- Election Commission rules on publishing poll results.
