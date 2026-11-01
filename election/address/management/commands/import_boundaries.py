"""
Import real, current Nepal administrative boundary polygons into the address
app from images/mygeodata/local_level.kml (municipality/local-level source),
deriving districts and provinces that still lack a boundary by dissolving
(unioning) their own children's polygons.

Idempotent: every write is a plain .update() on rows looked up by name/parent,
never a .create() -- safe to run repeatedly, values are deterministic given
the same source data.

Ward-level boundaries are explicitly out of scope: no data source exists.
"""
import os
import xml.etree.ElementTree as ET

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from shapely.geometry import Polygon
from shapely.ops import unary_union

from address.models import District, Municipality, Province, Ward

KML_PATH = os.path.join(settings.BASE_DIR.parent, "images", "mygeodata", "local_level.kml")
NS = {"kml": "http://www.opengis.net/kml/2.2"}

VALID_UNIT_TYPES = {"Gaunpalika", "Nagarpalika", "Upamahanagarpalika", "Mahanagarpalika"}

DISTRICT_ALIASES = {
    "chitawan": "chitwan",
    "dhanusha": "dhanusa",
    "eastern rukum": "rukum",
    "kabhrepalanchok": "kavrepalanchok",
    "kapilbastu": "kapilvastu",
    "western rukum": "rukum paschim",
}

SUFFIXES_TO_STRIP = [
    " Sub-Metropolitian City",
    " Sub-Metropolitan City",
    " Metropolitian City",
    " Metropolitan City",
    " Rural Municipality",
    " Municipality",
]

# Keyed by (normalized DB district name, normalized KML UNIT_NAME). Each entry
# here was confirmed via a --dry-run run: the KML unit name failed to match by
# simple suffix-stripping, but was an unambiguous substring match (in either
# direction) against exactly one municipality in that district -- e.g. KML's
# "Bhimsen" (Gorkha) is DB's "Bhimsenthapa Rural Municipality". Entries with
# no confident single candidate are left unmatched/logged rather than guessed.
MUNICIPALITY_NAME_ALIASES = {
    ("kaski", "pokhara lekhnath"): "pokhara",
    ("taplejung", "yangwarak"): "pathivara yangwarak",
    ("sunsari", "barah"): "barahchhetra",
    ("sunsari", "bhokraha"): "bhokraha narsing",
    ("sunsari", "harinagara"): "harinagar",
    ("dhankuta", "khalsa chhintang shahidbhumi"): "shahidbhumi",
    ("khotang", "diprung"): "diprung chuichumma",
    ("khotang", "rupakot majhuwagadhi"): "diktel rupakot majhuwagadhi",
    ("dhanusa", "janakpur"): "janakpurdham",
    ("ramechhap", "likhu"): "likhu tamakoshi",
    ("dhading", "netrawati"): "netrawati dabjong",
    ("gorkha", "bhimsen"): "bhimsenthapa",
    ("gorkha", "sulikot"): "barpak sulikot",
    ("salyan", "kumakhmalika"): "kumakh",
    ("jajarkot", "tribeni nalagad"): "nalagad",
    ("kalikot", "kalika"): "subha kalika",
    ("bajura", "chhededaha"): "khaptad chhededaha",
    ("bajura", "swami kartik"): "swami kartik khaapar",
    ("doti", "bogtan"): "bogtan foodsil",
    # Added 1 November 2026. The KML uses older names or spellings for these 16
    # units. Each district had the same unit count in the KML and the DB, with
    # exactly one unmatched unit on each side (so the pair is certain), except
    # Solukhumbu, Manang and Mustang, which were paired by centroid location
    # (e.g. southern "Dudhkaushika" is Thulung Dudhkoshi, around Mukli).
    ("bhojpur", "tyamkemaiyung"): "temkemaiyung",
    ("solukhumbu", "dudhkaushika"): "thulung dudhkoshi",
    ("solukhumbu", "dudhkoshi"): "maapya dudhkoshi",
    ("khotang", "lamidanda"): "rawa besi",
    ("udayapur", "sunkoshi"): "limchungbung",
    ("saptari", "belhi chapena"): "rajgadh",
    ("nuwakot", "meghang"): "myagang",
    ("rasuwa", "parbati kunda"): "amachodingmo",
    ("manang", "narphu"): "narpa bhumi",
    ("manang", "nashong"): "narshon",
    ("manang", "neshyang"): "manang ingshyang",
    ("mustang", "barhagaun muktikhsetra"): "waragung muktikhsetra",
    ("mustang", "dalome"): "lo-ghekar damodarkunda",
    ("salyan", "dhorchaur"): "siddha kumakh",
    ("bajura", "pandav gupha"): "jagannath",
    ("bajhang", "kanda"): "saipaal",
}


def norm_district(raw):
    n = raw.replace("_", " ").strip().lower()
    return DISTRICT_ALIASES.get(n, n)


def norm_name(s):
    return s.strip().lower()


def base_name(db_name):
    for suffix in SUFFIXES_TO_STRIP:
        if db_name.lower().endswith(suffix.lower()):
            return db_name[: -len(suffix)].strip()
    return db_name.strip()


def parse_ring(coord_text):
    points = []
    for token in coord_text.split():
        lng_str, lat_str, *_ = token.split(",")
        points.append((float(lng_str), float(lat_str)))
    return points


def format_ring(coords):
    return " ".join(f"{x},{y}" for x, y in coords)


def largest_part(polygons):
    return max(polygons, key=lambda p: p.area)


def dissolve(polygons):
    """Union polygons, repairing minor topology issues first, and reduce
    any MultiPolygon result to its largest part (single simple ring only,
    no holes -- matches the frontend's rendering limitation)."""
    repaired = [p.buffer(0) for p in polygons]
    result = unary_union(repaired)
    if result.geom_type == "MultiPolygon":
        dropped = len(result.geoms) - 1
        result = largest_part(list(result.geoms))
    else:
        dropped = 0
    return result, dropped


class KMLPlacemark:
    def __init__(self, district_raw, unit_type, unit_name, polygon, parts_dropped):
        self.district_raw = district_raw
        self.unit_type = unit_type
        self.unit_name = unit_name
        self.polygon = polygon
        self.parts_dropped = parts_dropped


def load_kml_placemarks(stdout):
    tree = ET.parse(KML_PATH)
    root = tree.getroot()
    placemarks = []
    skipped_by_type = 0
    for pm in root.findall(".//kml:Placemark", NS):
        simple_data = {
            el.get("name"): (el.text or "").strip()
            for el in pm.findall(".//kml:SimpleData", NS)
        }
        unit_type = simple_data.get("UNIT_TYPE")
        if unit_type not in VALID_UNIT_TYPES:
            skipped_by_type += 1
            continue

        polys = []
        for poly_el in pm.findall(".//kml:Polygon", NS):
            coords_el = poly_el.find(".//kml:outerBoundaryIs/kml:LinearRing/kml:coordinates", NS)
            if coords_el is None or not (coords_el.text or "").strip():
                continue
            polys.append(Polygon(parse_ring(coords_el.text)))

        if not polys:
            continue

        if len(polys) == 1:
            polygon, parts_dropped = polys[0], 0
        else:
            polygon, parts_dropped = largest_part(polys), len(polys) - 1

        placemarks.append(KMLPlacemark(
            district_raw=simple_data.get("DISTRICT", ""),
            unit_type=unit_type,
            unit_name=simple_data.get("UNIT_NAME", ""),
            polygon=polygon,
            parts_dropped=parts_dropped,
        ))

    stdout.write(f"Parsed KML: {len(placemarks)} real local-unit placemarks, {skipped_by_type} skipped (non-municipality type).")
    return placemarks


class Command(BaseCommand):
    help = "Import real Nepal boundary coordinates into Province/District/Municipality from images/mygeodata/local_level.kml."

    def add_arguments(self, parser):
        parser.add_argument(
            "--stage",
            choices=["municipalities", "districts-fallback", "provinces", "all"],
            default="all",
        )
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--verbose", action="store_true")

    def handle(self, *args, **options):
        self.dry_run = options["dry_run"]
        self.verbose = options["verbose"]
        stage = options["stage"]

        with transaction.atomic():
            if stage in ("municipalities", "all"):
                self.stage_municipalities()
            if stage in ("districts-fallback", "all"):
                self.stage_districts_fallback()
            if stage in ("provinces", "all"):
                self.stage_provinces()
            if stage == "all":
                self.stdout.write(self.style.WARNING(
                    f"\nWards: 0/{Ward.objects.count()} -- out of scope, no boundary data source available."
                ))
            if self.dry_run:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("\n--dry-run: all changes rolled back."))

    def stage_municipalities(self):
        self.stdout.write("\n=== Stage: municipalities ===")
        placemarks = load_kml_placemarks(self.stdout)

        db_districts_by_norm = {d.name.strip().lower(): d for d in District.objects.all()}

        updated = 0
        unmatched = []
        district_misses = []
        multipart_notes = []

        for pm in placemarks:
            if pm.parts_dropped:
                multipart_notes.append(f"{pm.district_raw}/{pm.unit_name} ({pm.parts_dropped} smaller part(s) dropped)")

            district_key = norm_district(pm.district_raw)
            district = db_districts_by_norm.get(district_key)
            if district is None:
                district_misses.append((pm.district_raw, pm.unit_name))
                continue

            municipalities = Municipality.objects.filter(district=district)
            by_base_name = {}
            ambiguous_keys = set()
            for m in municipalities:
                key = norm_name(base_name(m.name))
                if key in by_base_name:
                    ambiguous_keys.add(key)
                by_base_name[key] = m

            effective_name = norm_name(pm.unit_name)
            alias_key = (district_key, effective_name)
            if alias_key in MUNICIPALITY_NAME_ALIASES:
                effective_name = MUNICIPALITY_NAME_ALIASES[alias_key]

            if effective_name in ambiguous_keys:
                unmatched.append((pm.district_raw, pm.unit_name, "ambiguous"))
                continue

            match = by_base_name.get(effective_name)
            if match is None:
                unmatched.append((pm.district_raw, pm.unit_name, "no match"))
                continue

            coordinate = format_ring(list(pm.polygon.exterior.coords))
            if self.verbose:
                self.stdout.write(f"  matched: {pm.district_raw}/{pm.unit_name} -> {match.name}")
            if not self.dry_run:
                Municipality.objects.filter(pk=match.pk).update(coordinate=coordinate)
            updated += 1

        self.stdout.write(f"\nMunicipalities updated: {updated}")
        if multipart_notes:
            self.stdout.write(f"Multi-part shapes (kept largest part only): {len(multipart_notes)}")
            for note in multipart_notes:
                self.stdout.write(f"  - {note}")
        if district_misses:
            self.stdout.write(self.style.WARNING(f"KML placemarks with unresolved district ({len(district_misses)}):"))
            for d, n in district_misses:
                self.stdout.write(f"  - {d} / {n}")
        if unmatched:
            self.stdout.write(self.style.WARNING(f"Unmatched municipalities ({len(unmatched)}):"))
            for d, n, reason in unmatched:
                self.stdout.write(f"  - {d} / {n} ({reason})")

    def stage_districts_fallback(self):
        self.stdout.write("\n=== Stage: districts-fallback ===")
        missing = District.objects.filter(coordinate="")
        if not missing.exists():
            self.stdout.write("All districts already have a coordinate.")
            return

        for district in missing:
            polys = []
            for m in Municipality.objects.filter(district=district).exclude(coordinate=""):
                polys.append(Polygon(parse_ring(m.coordinate)))

            if not polys:
                self.stdout.write(self.style.WARNING(
                    f"  {district.name}: no municipalities with coordinates yet -- cannot derive, skipping."
                ))
                continue

            result, dropped = dissolve(polys)
            coordinate = format_ring(list(result.exterior.coords))
            if dropped:
                self.stdout.write(f"  {district.name}: unioned {len(polys)} municipalities, dropped {dropped} smaller part(s).")
            else:
                self.stdout.write(f"  {district.name}: unioned {len(polys)} municipalities.")

            if not self.dry_run:
                District.objects.filter(pk=district.pk).update(coordinate=coordinate)

    def stage_provinces(self):
        self.stdout.write("\n=== Stage: provinces ===")
        for province in Province.objects.all():
            districts = list(District.objects.filter(province=province))
            missing = [d for d in districts if not d.coordinate]
            if missing:
                self.stdout.write(self.style.WARNING(
                    f"  {province.name}: {len(missing)}/{len(districts)} districts still missing a coordinate -- skipping ({[d.name for d in missing]})."
                ))
                continue

            polys = [Polygon(parse_ring(d.coordinate)) for d in districts]
            result, dropped = dissolve(polys)
            coordinate = format_ring(list(result.exterior.coords))
            minx, miny, maxx, maxy = result.bounds
            self.stdout.write(
                f"  {province.name}: unioned {len(districts)} districts"
                + (f", dropped {dropped} smaller part(s)" if dropped else "")
                + f", bbox lng[{minx:.3f},{maxx:.3f}] lat[{miny:.3f},{maxy:.3f}]."
            )

            if not self.dry_run:
                Province.objects.filter(pk=province.pk).update(coordinate=coordinate)
