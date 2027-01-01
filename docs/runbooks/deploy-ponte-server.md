# Runbook: Digital Democracy on Ponte Server

Address: https://digitaldemocracy.pontewise.com.au (Suman, 26 December 2026). The Ponte Server session builds the
exact commit and runs it; this project only prepares the image. Publish with `/publish`.

## What runs

- `Dockerfile` at the repository root. The build loads all the public data into a starter database
  (`election/deploy/load_data.sh`) and stops if the counts are wrong (7 provinces, 77 districts, 753 local units,
  135 parties, no votes, voting closed).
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

`/healthz`, `/` (753 local units, 135 parties), `/vote/` (voting closed notice, party symbols show),
`/api/provinces/` (7), and `/admin/` and `/api/api-auth/login/`
must be 404. `/api/municipalities/` (753, no boundaries) should answer in about a second.

## Updating data later

The starter database is only used on the first start. Changed party or boundary data needs its import command run
in the container after a backup. For the gap fix of 1 January 2027: back up
`/data/db.sqlite3`, then run `python manage.py fix_split_districts` (safe to rerun; needs no `images/`). The boundary source files aren't in the final image; copy them in if needed.

## Before opening voting

Task 14 (spam limit), a tested off-site backup of the volume, and the open questions in
[project-record.md](../project-record.md).

## Limits

Cap the container at about 1 CPU and 512 MB (it used about 60 MB when idle).
