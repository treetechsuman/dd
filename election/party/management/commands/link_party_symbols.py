"""
Link each party to its election-symbol picture in party/static/party/symbols/.

The pictures (<ECN registration number>.png) were cut out of the Election Commission of
Nepal's registered party list PDF (list to 30 Baisakh 2083) on 2 November 2026: 134 of
the 135 parties; party 13 has no symbol in the list.

Safe to rerun: sets symbol_image where a picture exists and clears it where none does.
Run after import_parties.
"""
from pathlib import Path

from django.core.management.base import BaseCommand

from party.models import Party

SYMBOL_DIR = Path(__file__).resolve().parents[2] / 'static' / 'party' / 'symbols'


class Command(BaseCommand):
    help = "Link parties to their symbol pictures in party/static/party/symbols/."

    def handle(self, *args, **options):
        linked = missing = changed = 0
        for party in Party.objects.exclude(ecn_registration_number__isnull=True):
            filename = f'{party.ecn_registration_number}.png'
            path = f'party/symbols/{filename}' if (SYMBOL_DIR / filename).exists() else ''
            if path:
                linked += 1
            else:
                missing += 1
            if party.symbol_image != path:
                party.symbol_image = path
                party.save(update_fields=['symbol_image', 'updated_at'])
                changed += 1
        self.stdout.write(self.style.SUCCESS(
            f'{linked} parties have a symbol picture, {missing} have none; {changed} updated.'
        ))
