#!/bin/sh
# First start: copy the starter database into the volume. Later starts keep the existing one.
set -e
if [ ! -e "$DB_PATH" ]; then
    cp /app/seed.sqlite3 "$DB_PATH.new"
    mv "$DB_PATH.new" "$DB_PATH"
fi
python manage.py migrate --noinput
exec gunicorn election.wsgi:application --bind 0.0.0.0:8000 --workers 1 --threads 4 --timeout 60 --access-logfile -
