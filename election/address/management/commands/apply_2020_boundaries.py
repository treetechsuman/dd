"""
Update local units whose border changed in Nepal's official map of 20 May 2020, using
images/local_unit.zip (a local-unit shapefile dated 23 May 2020), then redraw their
district and province outlines so the change shows at every level.

Today that is one unit: Byas Rural Municipality (Darchula), which gained the Kalapani,
Lipulekh and Limpiyadhura area (the north-west "tail"). The older local_level.kml used by
import_boundaries has the pre-2020 border. Run this after import_boundaries.

The 2020 file uses the same coordinates as the rest of our data (checked 2 November 2026:
the unchanged Lekam unit has identical bounds in both). It is read record by record from
the zip, without unpacking. Safe to rerun.
"""
import os
import struct
import zipfile

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from shapely.geometry import Polygon

from address.management.commands.import_boundaries import dissolve, format_ring, parse_ring
from address.models import District, Municipality, Province

ZIP_PATH = os.path.join(settings.BASE_DIR.parent, 'images', 'local_unit.zip')
SHAPEFILE = 'Local Unit/local_unit'

# (DISTRICT and GaPa_NaPa in the 2020 file) -> (district, municipality in our database)
UNITS = {
    ('DARCHULA', 'Byas'): ('Darchula', 'Byas Rural Municipality'),
}


def read_dbf(data):
    n_records, header_len, record_len = struct.unpack('<IHH', data[4:12])
    fields, pos = [], 32
    while data[pos] != 0x0D:
        fields.append((data[pos:pos + 11].split(b'\0')[0].decode('ascii'), data[pos + 16]))
        pos += 32
    for i in range(n_records):
        record = data[header_len + i * record_len: header_len + (i + 1) * record_len]
        values, offset = {}, 1
        for name, length in fields:
            values[name] = record[offset:offset + length].decode('utf-8', 'replace').strip()
            offset += length
        yield i, values


def read_polygon(shp, shx, index):
    """Largest ring of one polygon record, as [(lng, lat), ...]."""
    offset = struct.unpack('>i', shx[100 + index * 8: 104 + index * 8])[0] * 2
    shp.seek(offset + 8)
    shape_type, = struct.unpack('<i', shp.read(4))
    if shape_type != 5:
        raise CommandError(f'Record {index} is not a polygon (type {shape_type}).')
    shp.read(32)  # bounding box
    num_parts, num_points = struct.unpack('<ii', shp.read(8))
    parts = list(struct.unpack(f'<{num_parts}i', shp.read(4 * num_parts))) + [num_points]
    points = struct.unpack(f'<{2 * num_points}d', shp.read(16 * num_points))
    rings = [
        [(points[2 * j], points[2 * j + 1]) for j in range(parts[k], parts[k + 1])]
        for k in range(num_parts)
    ]
    return max((Polygon(ring) for ring in rings if len(ring) >= 4), key=lambda p: p.area)


class Command(BaseCommand):
    help = "Apply the 2020 official border (Byas, Darchula) and redraw its district and province."

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **options):
        if not os.path.exists(ZIP_PATH):
            raise CommandError(f'Missing {ZIP_PATH}')

        with zipfile.ZipFile(ZIP_PATH) as z, transaction.atomic():
            shx = z.read(SHAPEFILE + '.shx')
            found = {}
            for index, values in read_dbf(z.read(SHAPEFILE + '.dbf')):
                key = (values.get('DISTRICT'), values.get('GaPa_NaPa'))
                if key in UNITS:
                    found[key] = index
            missing = set(UNITS) - set(found)
            if missing:
                raise CommandError(f'Not found in the 2020 file: {sorted(missing)}')

            districts = set()
            with z.open(SHAPEFILE + '.shp') as shp:
                for key, index in found.items():
                    district_name, unit_name = UNITS[key]
                    unit = Municipality.objects.get(district__name=district_name, name=unit_name)
                    polygon = read_polygon(shp, shx, index)
                    old = Polygon(parse_ring(unit.coordinate)).bounds if unit.coordinate else None
                    new = polygon.bounds
                    self.stdout.write(f'{district_name} / {unit_name}:')
                    if old:
                        self.stdout.write(f'  before: lat up to {old[3]:.3f}, lng from {old[0]:.3f}')
                    self.stdout.write(f'  after:  lat up to {new[3]:.3f}, lng from {new[0]:.3f}')
                    unit.coordinate = format_ring(list(polygon.exterior.coords))
                    unit.save(update_fields=['coordinate', 'updated_at'])
                    districts.add(unit.district)

            for district in districts:
                self.redraw(district, district.municipalities.exclude(coordinate=''))
                self.redraw(district.province, District.objects.filter(province=district.province))

            if options['dry_run']:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING('--dry-run: nothing was saved.'))
            else:
                self.stdout.write(self.style.SUCCESS('Done.'))

    def redraw(self, area, children):
        """Set an area's outline to the union of its children's outlines."""
        area.refresh_from_db()
        polygons = [Polygon(parse_ring(child.coordinate)) for child in children]
        result, dropped = dissolve(polygons)
        area.coordinate = format_ring(list(result.exterior.coords))
        area.save(update_fields=['coordinate', 'updated_at'])
        b = result.bounds
        self.stdout.write(f'  redrew {area.name} from {len(polygons)} parts: lat up to {b[3]:.3f}, '
                          f'lng from {b[0]:.3f}' + (f' ({dropped} small part(s) dropped)' if dropped else ''))
