# Digital Democracy for Ponte Server (see docs/runbooks/deploy-ponte-server.md).

FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app/election
COPY election/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY election/ .

# Load the public address, boundary and party data once, into a starter database.
FROM base AS data
COPY images/mygeodata/local_level.kml /app/images/mygeodata/local_level.kml
COPY images/local_unit.zip /app/images/local_unit.zip
ENV DJANGO_DEBUG=True DB_PATH=/app/seed.sqlite3
RUN sh deploy/load_data.sh

FROM base
COPY --from=data /app/seed.sqlite3 /app/seed.sqlite3
RUN DJANGO_DEBUG=True python manage.py collectstatic --noinput \
    && useradd --uid 1000 --no-create-home app && mkdir /data && chown app /data
USER app
ENV DB_PATH=/data/db.sqlite3
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4)"
CMD ["sh", "deploy/start.sh"]
