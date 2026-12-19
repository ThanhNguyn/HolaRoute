import unittest

import geopandas as gpd
from shapely.geometry import LineString, Point

from scripts.build_topology import (
    Edge,
    OSMNode,
    OSMWay,
    geometric_audit,
    split_edges,
)


class TopologyBuilderTests(unittest.TestCase):
    def make_edges(self):
        coords = {
            1: (500000, 2320000),
            2: (500050, 2320000),
            3: (500100, 2320000),
            4: (500050, 2320050),
            5: (500050, 2319950),
            6: (500050, 2320002),
            7: (500050, 2320020),
        }
        geographic = gpd.GeoSeries(
            [Point(coordinate) for coordinate in coords.values()], crs="EPSG:32648"
        ).to_crs("EPSG:4326")
        node_coordinates = {
            node_id: (geometry.x, geometry.y)
            for node_id, geometry in zip(coords, geographic)
        }
        definitions = [
            (100, (1, 2, 3), {}, [1, 2, 3]),
            (200, (4, 2), {}, [4, 2]),
            (300, (5, 2), {"bridge": "yes", "layer": "1"}, [5, 2]),
            (400, (6, 7), {}, [6, 7]),
        ]
        nodes = {
            node_id: OSMNode(node_id, lon, lat, {})
            for node_id, (lon, lat) in node_coordinates.items()
        }
        edges = []
        for way_id, refs, extra_tags, geom_refs in definitions:
            tags = {"highway": "residential", **extra_tags}
            way = OSMWay(way_id, refs, tags)
            line = LineString([coords[node_id] for node_id in geom_refs])
            edges.append(
                Edge(
                    {
                        "osm_id": f"way/{way_id}",
                        "part_id": 0,
                        "zone": "core",
                        "highway": "residential",
                        "tags_json": '{"highway":"residential"}',
                        "is_clipped": False,
                    },
                    line,
                    way,
                    ("yes" if extra_tags.get("bridge") else "", "", extra_tags.get("layer", "0")),
                )
            )
        return edges, nodes

    def test_splits_shared_same_level_node_but_keeps_bridge_and_near_miss(self):
        edges, nodes = self.make_edges()
        edge_output, node_output, metrics = split_edges(edges, nodes)
        audit = geometric_audit(edges, nodes)

        self.assertEqual(len(edge_output), 5)
        self.assertEqual(metrics["shared_osm_junction_nodes"], 1)
        self.assertEqual(metrics["t_junctions_with_shared_node"], 1)
        self.assertEqual(metrics["shared_osm_nodes_across_levels"], 1)
        self.assertEqual(metrics["new_edge_splits"], 1)
        self.assertEqual(audit["different_level"], 2)
        self.assertEqual(len(audit["shared_nodes_across_levels"]), 1)
        self.assertTrue(any(item["endpoint_way"] == 400 for item in audit["t_without_node"]))
        self.assertTrue(edge_output.crs.equals("EPSG:4326"))
        self.assertEqual(
            set(edge_output.columns),
            {"osm_id", "part_id", "zone", "highway", "tags_json", "is_clipped", "length_m", "geometry"},
        )
        self.assertTrue((edge_output["tags_json"] == '{"highway":"residential"}').all())
        self.assertTrue((edge_output["zone"] == "core").all())

        way_100 = edge_output.loc[edge_output["osm_id"] == "way/100"]
        self.assertEqual(sorted(way_100["part_id"].tolist()), [0, 1])
        way_200_geometry = edge_output.loc[edge_output["osm_id"] == "way/200", "geometry"].iloc[0]
        way_100_endpoints = {
            coordinate
            for geometry in way_100.geometry
            for coordinate in (geometry.coords[0], geometry.coords[-1])
        }
        way_200_endpoints = {
            way_200_geometry.coords[0], way_200_geometry.coords[-1]
        }
        self.assertEqual(len(way_100_endpoints & way_200_endpoints), 1)
        shared_nodes = node_output.loc[node_output["osm_node_ids"] == "2"]
        self.assertEqual(len(shared_nodes), 2)  # level 0 and bridge level remain separate
        self.assertEqual(set(shared_nodes["layer"]), {"0", "1"})


if __name__ == "__main__":
    unittest.main()
