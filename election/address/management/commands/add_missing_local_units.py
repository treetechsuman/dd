"""
Add the 3 local units missing from address.json and the database, bringing
the count from 750 to the official 753.

Found on 1 November 2026 by comparing the database with
images/mygeodata/local_level.kml, which has all 753 units: Kakani and Tadi
(Nuwakot) and Rambha (Palpa) were in the KML but nowhere in address.json.

Safely re-runnable: a unit is only added to address.json, or created in the
database, if it isn't already there. Coordinates are left blank here; run
import_boundaries afterwards to fill them in. Wards follow the fixture's
existing placeholder convention (["1", "2", "3"]).
"""
import json
import os

from django.core.management.base import BaseCommand
from django.db import transaction

from address.models import District, Municipality, Ward

ADDRESS_JSON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "address.json")

PLACEHOLDER_WARDS = ["1", "2", "3"]

# (district name, municipality name), as named in address.json and the database.
MISSING_UNITS = [
    ("Nuwakot", "Kakani Rural Municipality"),
    ("Nuwakot", "Tadi Rural Municipality"),
    ("Palpa", "Rambha Rural Municipality"),
]


class Command(BaseCommand):
    help = "Add Kakani and Tadi (Nuwakot) and Rambha (Palpa) to address.json and the database."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Report changes without writing anything.")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        self.update_address_json(dry_run)
        self.update_database(dry_run)
        if dry_run:
            self.stdout.write(self.style.WARNING("\n--dry-run: nothing was written."))
        else:
            self.stdout.write("\nNext: run import_boundaries to give the new units their boundaries.")

    def update_address_json(self, dry_run):
        self.stdout.write("=== address.json ===")
        with open(ADDRESS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        districts = {
            district_obj["name"]: district_obj
            for province_obj in data
            for district_obj in province_obj.get("districts", [])
        }

        added = 0
        for district_name, unit_name in MISSING_UNITS:
            district_obj = districts[district_name]
            if any(m["name"] == unit_name for m in district_obj["municipality"]):
                self.stdout.write(f"  already there: {district_name} / {unit_name}")
                continue
            district_obj["municipality"].append({
                "name": unit_name,
                "coordinate": "",
                "wards": PLACEHOLDER_WARDS,
            })
            self.stdout.write(f"  added: {district_name} / {unit_name}")
            added += 1

        if added and not dry_run:
            with open(ADDRESS_JSON_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)

    @transaction.atomic
    def update_database(self, dry_run):
        self.stdout.write("\n=== database ===")
        for district_name, unit_name in MISSING_UNITS:
            district = District.objects.get(name=district_name)
            if Municipality.objects.filter(district=district, name=unit_name).exists():
                self.stdout.write(f"  already there: {district_name} / {unit_name}")
                continue
            self.stdout.write(f"  added: {district_name} / {unit_name}")
            if dry_run:
                continue

            # Match the display_order seedaddress gave the district's other municipalities.
            sibling = Municipality.objects.filter(district=district).first()
            display_order = sibling.display_order if sibling else 0
            municipality = Municipality.objects.create(
                name=unit_name,
                district=district,
                display_order=display_order,
            )
            for ward_number in PLACEHOLDER_WARDS:
                Ward.objects.create(
                    municipality=municipality,
                    ward_number=ward_number,
                    display_order=display_order,
                )

        self.stdout.write(f"  municipalities now: {Municipality.objects.count()}")
