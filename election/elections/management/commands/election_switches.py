"""
Open or close voting, and show or hide the public results, for the active election.
This is how it is done on the server, where the admin page is off.

    python manage.py election_switches                    (only says how things stand)
    python manage.py election_switches --voting open
    python manage.py election_switches --voting closed
    python manage.py election_switches --results hidden

Takes effect at once, with no restart. Closing voting keeps every vote.
"""
from django.core.management.base import BaseCommand, CommandError

from elections.models import LOCAL, Election


class Command(BaseCommand):
    help = 'Open or close voting, and show or hide results, for the active election.'

    def add_arguments(self, parser):
        parser.add_argument('--voting', choices=['open', 'closed'])
        parser.add_argument('--results', choices=['shown', 'hidden'])

    def handle(self, *args, **options):
        election = Election.objects.active().filter(level=LOCAL).first()
        if election is None:
            raise CommandError('There is no active local election.')
        changed = []
        if options['voting']:
            election.voting_open = options['voting'] == 'open'
            changed.append('voting_open')
        if options['results']:
            election.results_public = options['results'] == 'shown'
            changed.append('results_public')
        if changed:
            election.save(update_fields=[*changed, 'updated_at'])
        self.stdout.write(f'{election.name}: voting {"open" if election.voting_open else "closed"}, '
                          f'results {"shown" if election.results_public else "hidden"}.')
