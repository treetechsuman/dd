"""
Load or refresh parties from a CSV made from the Election Commission of Nepal
(ECN) list of registered political parties.

Source: https://election.gov.np/np/page/registered-political-parties-updated-list
(published as a PDF; the CSV in party/data/ is transcribed from it, and its
file name records the list's date).

CSV columns (UTF-8, header row required):
  ecn_registration_number  required, the number on the ECN list
  name_ne                  required, Nepali name as on the ECN list
  name                     optional, English name (falls back to name_ne)
  abbreviation             optional
  symbol_name              optional, for example "Tree"

Safe to rerun: parties are matched on ecn_registration_number, updated in
place, and never deleted. Fields not in the CSV (colour, website,
description) are left alone, so edits made in the admin survive a refresh.
With --deactivate-missing, registered parties no longer on the list (merged
or dissolved) are set to Inactive.

This command only touches parties. To put them in an election, run the
elections app's add_parties_to_election command.
"""
import csv

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from party.models import ACTIVE, INACTIVE, Party

REQUIRED_COLUMNS = {'ecn_registration_number', 'name_ne'}
OPTIONAL_COLUMNS = ('name', 'abbreviation', 'symbol_name')


class Command(BaseCommand):
    help = "Load or refresh parties from a CSV of the Election Commission of Nepal's registered party list."

    def add_arguments(self, parser):
        parser.add_argument('csv_path', help='Path to the CSV file, for example party/data/ecn_parties_2083-01-30.csv')
        parser.add_argument('--deactivate-missing', action='store_true',
                            help='Set registered parties that are not in the CSV to Inactive.')
        parser.add_argument('--dry-run', action='store_true', help='Report changes without saving them.')

    def handle(self, *args, **options):
        # Party names are Nepali; a Windows console's default code page can't print them.
        if hasattr(self.stdout._out, 'reconfigure'):
            self.stdout._out.reconfigure(encoding='utf-8', errors='replace')

        rows = self.read_rows(options['csv_path'])

        created = updated = unchanged = 0
        with transaction.atomic():
            for row in rows:
                number = row['ecn_registration_number']
                values = {
                    'name_ne': row['name_ne'],
                    'name': row.get('name') or row['name_ne'],
                    'status': ACTIVE,
                }
                for column in ('abbreviation', 'symbol_name'):
                    if row.get(column):
                        values[column] = row[column]

                party = Party.objects.filter(ecn_registration_number=number).first()
                if party is None:
                    Party.objects.create(ecn_registration_number=number, **values)
                    self.stdout.write(f'  added   {number}: {values["name"]}')
                    created += 1
                    continue

                changes = {field: value for field, value in values.items() if getattr(party, field) != value}
                if not changes:
                    unchanged += 1
                    continue
                for field, value in changes.items():
                    setattr(party, field, value)
                party.save()
                self.stdout.write(f'  updated {number}: {party.name} ({", ".join(changes)})')
                updated += 1

            deactivated = 0
            if options['deactivate_missing']:
                listed = {row['ecn_registration_number'] for row in rows}
                missing = (Party.objects.filter(status=ACTIVE, ecn_registration_number__isnull=False)
                           .exclude(ecn_registration_number__in=listed))
                for party in missing:
                    self.stdout.write(f'  inactive {party.ecn_registration_number}: {party.name} (not on the list)')
                deactivated = missing.update(status=INACTIVE)

            if options['dry_run']:
                transaction.set_rollback(True)

        self.stdout.write(self.style.SUCCESS(
            f'\n{len(rows)} parties in the CSV: {created} added, {updated} updated, {unchanged} unchanged'
            + (f', {deactivated} set inactive' if options['deactivate_missing'] else '') + '.'
        ))
        if options['dry_run']:
            self.stdout.write(self.style.WARNING('--dry-run: nothing was saved.'))

    def read_rows(self, csv_path):
        try:
            with open(csv_path, newline='', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
                if missing:
                    raise CommandError(f'CSV is missing column(s): {", ".join(sorted(missing))}')
                rows = [{key: (value or '').strip() for key, value in row.items() if key} for row in reader]
        except FileNotFoundError:
            raise CommandError(f'No such file: {csv_path}')

        rows = [row for row in rows if any(row.values())]  # skip blank lines
        seen = set()
        for line, row in enumerate(rows, start=2):
            for column in REQUIRED_COLUMNS:
                if not row.get(column):
                    raise CommandError(f'Line {line}: {column} is empty.')
            if row['ecn_registration_number'] in seen:
                raise CommandError(f'Line {line}: registration number {row["ecn_registration_number"]} appears twice.')
            seen.add(row['ecn_registration_number'])
        return rows
