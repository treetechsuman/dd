"""17 city names said "Metropolitian". Changes only the name; ids, shapes and votes stay as they are."""
from django.db import migrations
from django.db.models import F, Value
from django.db.models.functions import Replace


def fix_spelling(apps, schema_editor):
    apps.get_model('address', 'Municipality').objects.filter(name__contains='Metropolitian').update(
        name=Replace(F('name'), Value('Metropolitian'), Value('Metropolitan')))


class Migration(migrations.Migration):
    dependencies = [('address', '0005_alter_district_province_alter_municipality_district')]
    operations = [migrations.RunPython(fix_spelling, migrations.RunPython.noop)]
