import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOUNDARY = ROOT / "data/boundary/hoa-lac-study-area.geojson"
SNAPSHOT_MANIFEST = ROOT / "data/manifests/osm-hoa-lac-snapshot.json"
KML_MANIFEST = ROOT / "data/manifests/vnu-campus-map-kml.json"


class BoundaryChecksumTests(unittest.TestCase):
    def test_manifest_boundary_sha256_matches_current_file(self):
        digest = hashlib.sha256(BOUNDARY.read_bytes()).hexdigest()
        manifest = json.loads(SNAPSHOT_MANIFEST.read_text(encoding="utf-8"))
        recorded = manifest["bbox_or_boundary_id"]["boundary_sha256"]
        self.assertEqual(recorded.lower(), digest)

    def test_vnu_kml_manifest_output_sha256_matches_current_file(self):
        digest = hashlib.sha256(BOUNDARY.read_bytes()).hexdigest()
        manifest = json.loads(KML_MANIFEST.read_text(encoding="utf-8"))
        recorded = manifest["boundary_extract"]["output_sha256"]
        self.assertEqual(recorded.lower(), digest)


if __name__ == "__main__":
    unittest.main()
