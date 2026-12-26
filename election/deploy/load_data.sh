#!/bin/sh
# Build a fresh database with all public data, in the order the commands need, then check it.
set -e
python manage.py migrate --noinput
python manage.py seedaddress > /dev/null
python manage.py import_boundaries
python manage.py apply_2020_boundaries
python manage.py fix_split_districts
python manage.py import_parties party/data/ecn_parties_2083-01-30.csv
python manage.py add_parties_to_election
python manage.py link_party_symbols
python manage.py shell -c "
from address.models import District, Municipality, Province
from elections.models import Election
from party.models import Party
from voting.models import Vote
found = (Province.objects.count(), District.objects.count(), Municipality.objects.count(), Party.objects.count(), Vote.objects.count())
assert found == (7, 77, 753, 135, 0), found
assert not Election.objects.filter(voting_open=True).exists(), 'voting must start closed'
print('Data checked:', found)
"
