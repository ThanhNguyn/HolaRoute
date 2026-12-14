import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts import build_roads_inventory as roads
from scripts import compare_boundaries as compare
from scripts import kml_placemark_to_geojson as kml
from scripts import osm_way_to_geojson as osm


class RoadsInventoryTests(unittest.TestCase):
    def test_ring_validation_and_lines_inside_or_crossing_without_inner_vertex(self):
        ring = roads.validate_ring([[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]])
        self.assertTrue(roads.line_intersects_polygon([(2, 2), (3, 3)], ring))
        self.assertTrue(roads.line_intersects_polygon([(-1, 5), (11, 5)], ring))
        self.assertFalse(roads.line_intersects_polygon([(-2, -2), (-1, -1)], ring))

    def test_unclosed_and_self_intersecting_rings_rejected(self):
        with self.assertRaises(ValueError):
            roads.validate_ring([[0, 0], [1, 0], [1, 1], [0, 1]])
        with self.assertRaises(ValueError):
            roads.validate_ring([[0, 0], [2, 2], [0, 2], [2, 0], [0, 0]])

    def test_build_selects_crossing_way_and_keeps_unknown_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            boundary = base / "boundary.geojson"
            source = base / "map.osm"
            output = base / "roads.csv"
            boundary.write_text(json.dumps({"type": "FeatureCollection", "features": [{
                "type": "Feature", "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]]},
            }]}), encoding="utf-8")
            source.write_text('<osm><node id="1" lon="-1" lat="5"/><node id="2" lon="11" lat="5"/><way id="20" version="3" timestamp="t" changeset="4"><nd ref="1"/><nd ref="2"/><tag k="highway" v="service"/><tag k="access" v="private"/></way></osm>', encoding="utf-8")
            rows = roads.build_inventory(source, boundary, output)
            self.assertEqual([row["osm_way_id"] for row in rows], ["20"])
            self.assertEqual(rows[0]["access_status"], "unknown")
            self.assertEqual(rows[0]["provenance_status"], "osm_only")
            self.assertEqual(json.loads(rows[0]["raw_tags_json"])["access"], "private")

    def test_duplicate_ids_and_missing_references_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            boundary = base / "boundary.geojson"
            boundary.write_text(json.dumps({"type": "FeatureCollection", "features": [{
                "type": "Feature", "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]]},
            }]}), encoding="utf-8")
            cases = [
                '<osm><node id="1" lon="1" lat="1"/><node id="1" lon="2" lat="2"/></osm>',
                '<osm><node id="1" lon="1" lat="1"/><node id="2" lon="2" lat="2"/><way id="8"><nd ref="1"/><nd ref="2"/><tag k="highway" v="path"/></way><way id="8"/></osm>',
                '<osm><node id="1" lon="1" lat="1"/><way id="8"><nd ref="1"/><nd ref="9"/><tag k="highway" v="path"/></way></osm>',
            ]
            for index, xml in enumerate(cases):
                source, output = base / f"{index}.osm", base / f"{index}.csv"
                source.write_text(xml, encoding="utf-8")
                with self.subTest(case=index), self.assertRaises(ValueError):
                    roads.build_inventory(source, boundary, output)


class KmlConversionTests(unittest.TestCase):
    def setUp(self):
        self.ring = "0,0 2,0 2,2 0,2 0,0"

    def document(self, placemarks):
        return (f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document>{placemarks}</Document></kml>').encode()

    def test_exact_name_or_description_and_folder_produce_polygon(self):
        pm = f'<Folder><name>chosen</name><Placemark><name>boundary</name><description>RG</description><Polygon><outerBoundaryIs><LinearRing><coordinates>{self.ring}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark></Folder>'
        duplicate = f'<Folder><name>other</name><Placemark><name>boundary</name><description>RG</description><Polygon><outerBoundaryIs><LinearRing><coordinates>{self.ring}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark></Folder>'
        raw = self.document(pm + duplicate)
        data = kml.convert_kml(raw, "RG", "chosen")
        feature = data["features"][0]
        self.assertEqual(feature["geometry"]["type"], "Polygon")
        self.assertEqual(feature["properties"]["geometry_crs"], "EPSG:4326")
        self.assertEqual(feature["properties"]["source_sha256"], hashlib.sha256(raw).hexdigest())

    def test_missing_and_duplicate_matches_rejected(self):
        pm = f'<Placemark><name>same</name><Polygon><outerBoundaryIs><LinearRing><coordinates>{self.ring}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>'
        with self.assertRaisesRegex(ValueError, "found 0"):
            kml.convert_kml(self.document(pm), "missing")
        with self.assertRaisesRegex(ValueError, "found 2"):
            kml.convert_kml(self.document(pm + pm), "same")

    def test_linestring_and_invalid_polygons_rejected(self):
        line = '<Placemark><name>x</name><LineString><coordinates>0,0 1,1 0,0</coordinates></LineString></Placemark>'
        with self.assertRaisesRegex(ValueError, "LineString"):
            kml.convert_kml(self.document(line), "x")
        mixed = f'<Placemark><name>x</name><MultiGeometry><LineString><coordinates>{self.ring}</coordinates></LineString><Point><coordinates>1,1</coordinates></Point></MultiGeometry></Placemark>'
        with self.assertRaisesRegex(ValueError, "unsupported or mixed"):
            kml.convert_kml(self.document(mixed), "x")
        closed_line = f'<Placemark><name>x</name><LineString><coordinates>{self.ring}</coordinates></LineString></Placemark>'
        converted = kml.convert_kml(self.document(closed_line), "x", allow_closed_line=True)
        self.assertEqual(converted["features"][0]["geometry"]["type"], "Polygon")
        self.assertEqual(converted["features"][0]["properties"]["source_geometry_type"], "LineString")
        for ring in ("0,0 2,0 2,2 0,2", "0,0 2,2 0,2 2,0 0,0", "0,0 2,0 999,2 0,0"):
            pm = f'<Placemark><name>x</name><Polygon><outerBoundaryIs><LinearRing><coordinates>{ring}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>'
            with self.subTest(ring=ring), self.assertRaises(ValueError):
                kml.convert_kml(self.document(pm), "x")


class OsmWayConversionTests(unittest.TestCase):
    def xml(self, way_id=10, refs=(1, 2, 3, 4, 1), include_node=1, open_way=False):
        coords = {1: (105.0, 21.0), 2: (105.01, 21.0), 3: (105.01, 21.01), 4: (105.0, 21.01)}
        nodes = "".join(f'<node id="{i}" lon="{x}" lat="{y}"/>' for i, (x, y) in coords.items() if i != include_node or include_node == 1)
        if include_node == 0:
            nodes = nodes.replace('<node id="1" lon="105.0" lat="21.0"/>', '')
        refs_text = refs[:-1] if open_way else refs
        nds = "".join(f'<nd ref="{ref}"/>' for ref in refs_text)
        return f'<osm>{nodes}<way id="{way_id}" version="7" timestamp="2026-01-02T03:04:05Z" changeset="99">{nds}<tag k="name" v="test"/><tag k="raw" v="kept"/></way></osm>'

    def build(self, xml, way_id=10):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "snapshot.osm"
            path.write_text(xml, encoding="utf-8")
            return osm.build_geojson(path, way_id, Path("result.geojson"), None, "candidate", None)

    def test_selects_requested_way_and_preserves_node_order_and_metadata(self):
        original = self.xml()
        way = original[original.index('<way'):original.index('</osm>')]
        multi = original.replace('<way id="10"', '<way id="11"').replace('</osm>', way + '</osm>')
        data = self.build(multi, way_id=10)
        feature = data["features"][0]
        props = feature["properties"]
        coords = feature["geometry"]["coordinates"][0]
        self.assertEqual(feature["id"], "way/10")
        self.assertEqual(coords[0], coords[-1])
        self.assertEqual(props["osm_version"], 7)
        self.assertEqual(props["osm_timestamp"], "2026-01-02T03:04:05Z")
        self.assertEqual(props["osm_changeset"], 99)
        self.assertEqual(props["tags"]["raw"], "kept")
        self.assertEqual(props["node_coordinates_source"], "source_xml_snapshot")

    def test_missing_coordinates_open_ring_and_invalid_coordinates_rejected(self):
        missing = self.xml().replace('<node id="3" lon="105.01" lat="21.01"/>', '')
        with self.assertRaisesRegex(ValueError, "Missing node coordinates"):
            self.build(missing)
        with self.assertRaisesRegex(ValueError, "not a closed"):
            self.build(self.xml(open_way=True))
        invalid = self.xml().replace('lon="105.01" lat="21.01"', 'lon="200" lat="21.01"')
        with self.assertRaisesRegex(ValueError, "invalid WGS84"):
            self.build(invalid)

    def test_duplicate_node_or_way_ids_rejected(self):
        duplicate_node = self.xml().replace('</osm>', '<node id="1" lon="105" lat="21"/></osm>')
        with self.assertRaisesRegex(ValueError, "Duplicate OSM node"):
            self.build(duplicate_node)
        original = self.xml()
        way = original[original.index('<way'):original.index('</osm>')]
        duplicate_way = original.replace('</osm>', way + '</osm>')
        with self.assertRaisesRegex(ValueError, "Duplicate OSM way"):
            self.build(duplicate_way)


class BoundaryComparisonTests(unittest.TestCase):
    def feature(self, coords):
        return {"type": "FeatureCollection", "features": [{
            "type": "Feature", "properties": {"name": "fixture"},
            "geometry": {"type": "Polygon", "coordinates": [coords]},
        }]}

    def test_overlay_geodesic_distance_and_output_features(self):
        a = [[105.0, 21.0], [105.02, 21.0], [105.02, 21.02], [105.0, 21.02], [105.0, 21.0]]
        b = [[105.01, 21.0], [105.03, 21.0], [105.03, 21.02], [105.01, 21.02], [105.01, 21.0]]
        with tempfile.TemporaryDirectory() as tmp:
            primary, secondary = Path(tmp) / "a.json", Path(tmp) / "b.json"
            primary.write_text(json.dumps(self.feature(a)), encoding="utf-8")
            secondary.write_text(json.dumps(self.feature(b)), encoding="utf-8")
            output, metrics = compare.compare(primary, secondary)
        self.assertEqual(metrics["utm_crs"], "EPSG:32648")
        self.assertGreater(metrics["primary"]["area_ha_geodesic"], 0)
        self.assertGreater(metrics["overlay_ha"]["intersection"], 0)
        self.assertGreater(metrics["overlay_ha"]["primary_only"], 0)
        self.assertGreater(metrics["overlay_ha"]["secondary_only"], 0)
        self.assertGreater(metrics["vertex_distance"]["primary_vertices_to_secondary"]["max_m"], 0)
        self.assertEqual([f["properties"]["boundary_role"] for f in output["features"]][-1], "intersection")

    def test_unclosed_self_intersecting_and_non_wgs84_inputs_rejected(self):
        valid = [[105, 21], [105.01, 21], [105.01, 21.01], [105, 21.01], [105, 21]]
        invalid_rings = [
            [[105, 21], [105.01, 21], [105.01, 21.01], [105, 21.01]],
            [[105, 21], [105.01, 21.01], [105, 21.01], [105.01, 21], [105, 21]],
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for ring in invalid_rings:
                path.write_text(json.dumps(self.feature(ring)), encoding="utf-8")
                with self.subTest(ring=ring), self.assertRaises(ValueError):
                    compare.load_polygon(path)
            data = self.feature(valid)
            data["crs"] = {"type": "name", "properties": {"name": "EPSG:32648"}}
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "WGS84"):
                compare.load_polygon(path)


if __name__ == "__main__":
    unittest.main()
