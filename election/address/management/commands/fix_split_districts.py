"""
Redraw districts that still carry their old, undivided outline from before Nepal split them
in 2015, then redraw their provinces, and report any overlap left between provinces.

Found 2 November 2026 (Suman spotted a stray line inside Lumbini): address.json gave
  - Nawalpur (Gandaki) the whole old Nawalparasi outline, overlapping Parasi (Lumbini) by about 718 km2;
  - Rukum (East, Lumbini) and Rukum Paschim (West, Karnali) the same whole old Rukum outline,
    overlapping by about 2,900 km2.
Each is redrawn as the union of its own local units, as Parasi already was, plus its share of
a park or reserve: that land belongs to no local unit, so without it the map had a gap (Suman
spotted the one near Rapti, 1 January 2027). address/data/reserve_land.json holds those shapes,
taken from images/local_unit.zip (the official file of 23 May 2020), so this command also runs
on the server, which doesn't have images/.

Run after import_boundaries and apply_2020_boundaries (import_boundaries redraws provinces
from districts, which would bring the overlap back). Safe to rerun.
"""
import json
from itertools import combinations
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction
from shapely.geometry import Polygon

from address.management.commands.import_boundaries import dissolve, format_ring, parse_ring
from address.models import District, Province

SPLIT_DISTRICTS = ['Nawalpur', 'Rukum', 'Rukum Paschim']
RESERVE_LAND = Path(__file__).resolve().parents[2] / 'data' / 'reserve_land.json'

KM2_PER_SQ_DEGREE = 111 * 111 * 0.88  # rough, at Nepal's latitude


def outline(area):
    return Polygon(parse_ring(area.coordinate)).buffer(0)


class Command(BaseCommand):
    help = 'Redraw districts left with their pre-2015 undivided outline, and their provinces.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        reserves = json.loads(RESERVE_LAND.read_text(encoding='utf-8'))
        with transaction.atomic():
            provinces = set()
            for name in SPLIT_DISTRICTS:
                district = District.objects.get(name=name)
                before = outline(district).area * KM2_PER_SQ_DEGREE
                self.redraw(district, district.municipalities.exclude(coordinate=''), reserves.get(name))
                after = outline(district).area * KM2_PER_SQ_DEGREE
                self.stdout.write(f'{name}: {before:,.0f} km2 -> {after:,.0f} km2')
                provinces.add(district.province)

            for province in sorted(provinces, key=lambda p: p.name):
                self.redraw(province, District.objects.filter(province=province))
                self.stdout.write(f'redrew {province.name}')

            self.report_overlaps()

            if options['dry_run']:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING('--dry-run: nothing was saved.'))
            else:
                self.stdout.write(self.style.SUCCESS('Done.'))

    def redraw(self, area, children, reserve=None):
        polygons = [Polygon(parse_ring(child.coordinate)) for child in children]
        if reserve:
            polygons.append(Polygon(parse_ring(reserve['coordinate'])))
        result, _ = dissolve(polygons)
        area.coordinate = format_ring(list(result.exterior.coords))
        area.save(update_fields=['coordinate', 'updated_at'])

    def report_overlaps(self):
        shapes = {p.name: outline(p) for p in Province.objects.all()}
        worst = []
        for (a, pa), (b, pb) in combinations(shapes.items(), 2):
            area = pa.intersection(pb).area * KM2_PER_SQ_DEGREE
            if area > 1:
                worst.append(f'{a} / {b}: {area:,.0f} km2')
        if worst:
            self.stdout.write(self.style.WARNING('Provinces still overlapping by more than 1 km2:'))
            for line in worst:
                self.stdout.write(f'  {line}')
        else:
            self.stdout.write('No provinces overlap by more than 1 km2.')
