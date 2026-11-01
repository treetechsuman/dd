"""
Put every active party in an election (by default the active local election).

For Version 1 the same national list is shown everywhere, so every active
registered party stands. Safe to rerun: adding a party that is already in the
election does nothing. Parties are never removed here; remove one in the admin.
"""
from django.core.management.base import BaseCommand, CommandError

from elections.models import LOCAL, Election
from party.models import Party


class Command(BaseCommand):
    help = 'Add all active parties to an election (default: the active local election).'

    def add_arguments(self, parser):
        parser.add_argument('--election', help='Election name (default: the active local election).')

    def handle(self, *args, **options):
        if options['election']:
            election = Election.objects.filter(name=options['election']).first()
        else:
            election = Election.objects.active().filter(level=LOCAL).first()
        if election is None:
            raise CommandError('Election not found.')

        before = election.parties.count()
        election.parties.add(*Party.objects.active())
        after = election.parties.count()
        self.stdout.write(self.style.SUCCESS(
            f'{election.name}: {after - before} parties added, {after} in total.'
        ))
