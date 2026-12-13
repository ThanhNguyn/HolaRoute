import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_roads_inventory import FIELDS, build_inventory, load_study_polygon


class RoadsInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.boundary = self.root / "boundary.geojson"
        self.source = self.root / "source.osm"
        self.output = self.root / "roads.csv"

    def tearDown(self):
        self.temp.cleanup()

    def write_boundary(self, ring):
        self.boundary.write_text(json.dumps({
            "type": "FeatureCollection",
            "features": [{
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [ring]},
                "properties": {},
            }],
        }), encoding="utf-8")

    def test_includes_line_crossing_polygon_without_inside_vertex(self):
        self.write_boundary([[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]])
        self.source.write_text('''<osm version="0.6">
          <node id="1" lon="-1" lat="5"/><node id="2" lon="11" lat="5"/>
          <node id="3" lon="-2" lat="-2"/><node id="4" lon="-1" lat="-1"/>
          <node id="5" lon="2" lat="2"/><node id="6" lon="3" lat="3"/>
          <way id="101" version="4" timestamp="2026-01-01T00:00:00Z" changeset="12">
            <nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/>
            <tag k="name" v="crossing road"/><tag k="motorcar" v="no"/>
          </way>
          <way id="102"><nd ref="3"/><nd ref="4"/><tag k="highway" v="service"/></way>
          <way id="103"><nd ref="5"/><nd ref="6"/><tag k="highway" v="footway"/></way>
        </osm>''', encoding="utf-8")

        rows = build_inventory(self.source, self.boundary, self.output)

        self.assertEqual([row["osm_way_id"] for row in rows], ["101", "103"])
        self.assertEqual(rows[0]["version"], "4")
        self.assertEqual(rows[0]["changeset"], "12")
        self.assertEqual(json.loads(rows[0]["raw_tags_json"])["motorcar"], "no")
        self.assertEqual(rows[0]["access_status"], "unknown")
        self.assertEqual(rows[0]["selection_rule"], "OSM LineString intersects validated study Polygon")
        with self.output.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            self.assertEqual(reader.fieldnames, FIELDS)
            self.assertEqual(len(list(reader)), 2)

    def test_rejects_self_intersecting_boundary(self):
        self.write_boundary([[0, 0], [4, 4], [0, 5], [3, 0], [0, 0]])
        with self.assertRaisesRegex(ValueError, "self-intersects"):
            load_study_polygon(self.boundary)

    def test_rejects_empty_or_wrong_geometry(self):
        self.boundary.write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactly one feature"):
            load_study_polygon(self.boundary)
        self.write_boundary([[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]])
        document = json.loads(self.boundary.read_text(encoding="utf-8"))
        document["features"][0]["geometry"]["type"] = "LineString"
        self.boundary.write_text(json.dumps(document), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "must be a non-empty GeoJSON Polygon"):
            load_study_polygon(self.boundary)

    def test_missing_node_geometry_fails_closed(self):
        self.write_boundary([[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]])
        self.source.write_text('''<osm version="0.6">
          <node id="1" lon="1" lat="1"/>
          <way id="201"><nd ref="1"/><nd ref="2"/><tag k="highway" v="service"/></way>
        </osm>''', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing/empty geometry"):
            build_inventory(self.source, self.boundary, self.output)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
