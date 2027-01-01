"""
Offer only the national parties (elections/national.py) in the active local election.

The other parties stay in the database; `add_parties_to_election` brings them all back.
Changes nothing if someone has already voted for a party that would go, or if a national
party is missing. Safe to rerun.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from elections.models import LOCAL, Election
from elections.national import NATIONAL_PARTIES
from party.models import Party
from voting.models import Vote


class Command(BaseCommand):
    help = 'Offer only the national parties in the active local election.'

    @transaction.atomic
    def handle(self, *args, **options):
        election = Election.objects.active().filter(level=LOCAL).first()
        if election is None:
            raise CommandError('There is no active local election.')
        parties = list(Party.objects.active().filter(ecn_registration_number__in=NATIONAL_PARTIES))
        missing = set(NATIONAL_PARTIES) - {party.ecn_registration_number for party in parties}
        if missing:
            names = ', '.join(NATIONAL_PARTIES[number] for number in sorted(missing))
            raise CommandError(f'Nothing changed. Not in the party list: {names}.')
        others = Vote.objects.filter(election=election).exclude(party__in=parties).count()
        if others:
            raise CommandError(f'Nothing changed. Votes already cast for other parties: {others}.')
        before = election.parties.count()
        election.parties.set(parties)
        self.stdout.write(self.style.SUCCESS(f'{election.name}: {len(parties)} parties (was {before}).'))
