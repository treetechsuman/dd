"""
Create the Version 1 election: the next local level election (last held 13 May
2022; five-year terms, so due around May 2027). The date is left blank until
Suman confirms it; set it in the admin. Voting stays closed until the vote page
exists. Parties are added by the import_parties command.
"""
from django.db import migrations

NAME = 'Local Level Election 2027'


def create_election(apps, schema_editor):
    Election = apps.get_model('elections', 'Election')
    Election.objects.get_or_create(
        name=NAME,
        defaults={
            'level': 'local',
            'election_date': None,
            'is_active': True,
            'voting_open': False,
            'results_public': True,
        },
    )


def remove_election(apps, schema_editor):
    apps.get_model('elections', 'Election').objects.filter(name=NAME).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('elections', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_election, remove_election),
    ]
