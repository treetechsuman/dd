# Runbook: Digital Democracy on Ponte Server

Address: https://digitaldemocracy.pontewise.com.au (Suman, 26 December 2026). The Ponte Server session builds the
exact commit and runs it; this project only prepares the image. Publish with `/publish`.

## What runs

- `Dockerfile` at the repository root. The build loads all the public data into a starter database
  (`election/deploy/load_data.sh`) and stops if the counts are wrong (7 provinces, 77 districts, 753 local units,
  135 parties of which voters are offered the six national ones and "Other", no votes, voting closed).
- `election/deploy/start.sh`: on the first start, copies the starter database into the volume; every start runs
  `migrate`, then gunicorn on port **8000**.
- The SQLite database is at `/data/db.sqlite3` on a **named volume mounted at `/data`**. It will hold the votes:
  back it up, and never delete the volume.
- Health check: `/healthz` answers `ok`.

## Settings (the server's `.env`, never in Git)

| Name | Value |
|---|---|
| `DJANGO_SECRET_KEY` | A new random key made on the server. Keep it: changing it makes every phone forget its vote |
| `DJANGO_ALLOWED_HOSTS` | `digitaldemocracy.pontewise.com.au,localhost,127.0.0.1` |
| `DJANGO_ADMIN_ENABLED` | Leave unset: `/admin/` is off, so there is no sign-in page on the internet |
| `SITE_NOINDEX` | Leave unset: search engines are asked not to list the site |

Leave `DJANGO_DEBUG` unset (off). Bind the port to `127.0.0.1` only. Cloudflare Tunnel route:
`digitaldemocracy.pontewise.com.au` → `http://localhost:<port>`, with Always Use HTTPS on.

## Checks after publishing

`/healthz`, `/` (the name, one line and the menu), `/about/` (753 local units, 6 national parties), `/vote/` (asks "Are you 18 or over?"; six parties with symbols, then Other), `/address/` ("Vote first" while voting is open), `/api/results/`,
`/api/provinces/` (7), and `/admin/` and `/api/api-auth/login/`
must be 404. `/api/municipalities/` (753, no boundaries) should answer in about a second.

## Updating data later

The starter database is only used on the first start. Changed party or boundary data needs its import command run
in the container after a backup. For the gap fix of 1 January 2027: back up
`/data/db.sqlite3`, then run `python manage.py fix_split_districts` (safe to rerun; needs no `images/`). The boundary source files aren't in the final image; copy them in if needed.

## Which parties voters can choose

`python manage.py use_national_parties` offers only the six national parties and "Other" (`elections/national.py`). It takes effect at once,
is safe to rerun, and changes nothing if someone has already voted for another party. To bring all 135 back:
`python manage.py add_parties_to_election`.

## Opening and closing voting

Needs Suman's yes. Run in the container; it takes effect at once, and closing keeps every vote:

```
python manage.py election_switches                     says how things stand
python manage.py election_switches --voting open       or closed
python manage.py election_switches --results hidden    or shown
```

The spam limit counts by visitor address, which it takes from Cloudflare's `CF-Connecting-IP` header. So the port must
stay on `127.0.0.1`, reached only through Cloudflare, and gunicorn must stay at one worker (`deploy/start.sh`).

**Voting is open since 2 January 2027.** Say so in every publish request. A change that alters the database needs a way back
that keeps the votes: never restore an older database over real votes. A copy is made daily at 3:16 AM on the same PC.

An off-site backup of the volume is still to come; Suman accepted that for the test (1 January 2027). The other open
questions are in [project-record.md](../project-record.md).

## Limits

Cap the container at about 1 CPU and 512 MB (it used about 60 MB when idle).
