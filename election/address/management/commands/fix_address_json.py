"""
One-off (but safely re-runnable) fixup for address.json's known bad data.

Districts Nawalpur, Parasi and Rukum each list only 2 municipalities in
address.json, both named with corrupted placeholder strings ("TwoGauradha",
"TwoGaurigung") instead of real names -- and each district is missing most
of its real municipalities entirely. Rolpa lists 10 municipalities, 2 of
which are similarly corrupted ("TwoGangadev Rural MunicipalityGaurigung",
"TwoGauPariwartan Rural Municipalityrigung").

This command replaces the municipality list for all four districts with the
current, real list derived from images/mygeodata/local_level.kml (the same
source used by import_boundaries.py for coordinates), so both the names and
the district's municipality count become accurate. Cross-checking showed the
KML's Rolpa entries don't line up name-for-name with the fixture's existing
"correct" 8 entries (e.g. the fixture has "Sunil Smriti", the KML doesn't;
the KML has "Duikholi"/"Sukidaha"/"Suwarnabati", the fixture doesn't) -- a
real-world renaming/vintage difference, not a bug to fix by guessing which
old name maps to which new one. So all four districts get a full, uniform
replacement from the KML rather than a partial patch.

Coordinates are intentionally left blank here ("") -- they're filled in by
import_boundaries.py in a later step. Wards keep the fixture's existing
placeholder convention (["1", "2", "3"]) since no real per-municipality ward
data exists anywhere in this project.
"""
import json
import os
import xml.etree.ElementTree as ET

from django.conf import settings
from django.core.management.base import BaseCommand

KML_PATH = os.path.join(settings.BASE_DIR.parent, "images", "mygeodata", "local_level.kml")
ADDRESS_JSON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "commands", "address.json"
)
NS = {"kml": "http://www.opengis.net/kml/2.2"}

VALID_UNIT_TYPES = {"Gaunpalika", "Nagarpalika", "Upamahanagarpalika", "Mahanagarpalika"}
TYPE_SUFFIX = {
    "Gaunpalika": "Rural Municipality",
    "Nagarpalika": "Municipality",
    "Upamahanagarpalika": "Sub-Metropolitian City",
    "Mahanagarpalika": "Metropolitian City",
}

# KML DISTRICT values (normalized: underscores->spaces, lowercased) that
# don't match the address.json district name under simple normalization.
DISTRICT_ALIASES = {
    "chitawan": "chitwan",
    "dhanusha": "dhanusa",
    "eastern rukum": "rukum",
    "kabhrepalanchok": "kavrepalanchok",
    "kapilbastu": "kapilvastu",
    "western rukum": "rukum paschim",
}

TARGET_DISTRICTS = ["Nawalpur", "Parasi", "Rukum", "Rolpa"]


def norm_district(raw):
    n = raw.replace("_", " ").strip().lower()
    return DISTRICT_ALIASES.get(n, n)


def load_kml_groups():
    tree = ET.parse(KML_PATH)
    root = tree.getroot()
    groups = {}
    for placemark in root.findall(".//kml:Placemark", NS):
        simple_data = {
            el.get("name"): (el.text or "").strip()
            for el in placemark.findall(".//kml:SimpleData", NS)
        }
        unit_type = simple_data.get("UNIT_TYPE")
        if unit_type not in VALID_UNIT_TYPES:
            continue
        district_key = norm_district(simple_data.get("DISTRICT", ""))
        groups.setdefault(district_key, []).append((simple_data.get("UNIT_NAME"), unit_type))
    return groups


class Command(BaseCommand):
    help = "Replace the corrupted municipality lists for Nawalpur/Parasi/Rukum/Rolpa in address.json using local_level.kml as the source of truth."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Report changes without writing the file.")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]

        groups = load_kml_groups()

        with open(ADDRESS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        changed = False
        for province_obj in data:
            for district_obj in province_obj.get("districts", []):
                if district_obj.get("name") not in TARGET_DISTRICTS:
                    continue

                district_name = district_obj["name"]
                kml_key = norm_district(district_name)
                kml_units = groups.get(kml_key, [])
                if not kml_units:
                    self.stdout.write(self.style.WARNING(
                        f"No KML units found for district '{district_name}' (lookup key '{kml_key}') -- skipping."
                    ))
                    continue

                old_names = [m["name"] for m in district_obj.get("municipality", [])]
                new_municipalities = [
                    {
                        "name": f"{unit_name} {TYPE_SUFFIX[unit_type]}",
                        "coordinate": "",
                        "wards": ["1", "2", "3"],
                    }
                    for unit_name, unit_type in kml_units
                ]
                new_names = [m["name"] for m in new_municipalities]

                self.stdout.write(f"\n{district_name}:")
                self.stdout.write(f"  old ({len(old_names)}): {old_names}")
                self.stdout.write(f"  new ({len(new_names)}): {new_names}")

                if old_names != new_names:
                    changed = True
                    district_obj["municipality"] = new_municipalities

        if not changed:
            self.stdout.write(self.style.SUCCESS("\nNo changes needed -- address.json already matches the KML source."))
            return

        if dry_run:
            self.stdout.write(self.style.WARNING("\n--dry-run: no file was written."))
            return

        with open(ADDRESS_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)

        self.stdout.write(self.style.SUCCESS(f"\nWrote corrected data to {ADDRESS_JSON_PATH}"))
