import copy
import csv
import json
import tempfile
import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path

from engine.graph.transit.model import (
    AccessLink,
    ServiceCalendar,
    ServiceException,
    Stop,
    StopWalkLink,
    TransferRule,
    TransitConnection,
    TransitNetwork,
    build_transfer_model,
    build_transit_network,
    load_normalized_gtfs,
)

FIXTURES = Path(__file__).parent / "fixtures" / "graph"
GTFS_DIR = FIXTURES / "gtfs"


def fixture_tables():
    return copy.deepcopy(load_normalized_gtfs(GTFS_DIR))


class NormalizedGtfsLoadingTests(unittest.TestCase):
    def test_loads_fixture_tables(self):
        tables = load_normalized_gtfs(GTFS_DIR)
        for table in ("stops", "routes", "trips", "stop_times", "calendar", "agency"):
            self.assertIn(table, tables)
            self.assertTrue(tables[table])
        self.assertEqual(len(tables["stop_times"]), 7)

    def test_missing_directory_and_required_tables_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "directory not found"):
            load_normalized_gtfs(GTFS_DIR / "does-not-exist")
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "stops.txt").write_text("stop_id\nS1\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing tables"):
                load_normalized_gtfs(tmp)


class TransitNetworkTests(unittest.TestCase):
    def test_fixture_network_connections_and_provenance(self):
        network = build_transit_network(fixture_tables())
        network.validate()
        self.assertEqual(network.feed_id, "gtfs")
        self.assertEqual(network.timezone, "Asia/Ho_Chi_Minh")
        self.assertEqual(
            network.stats(),
            {
                "stops": 3,
                "routes": 2,
                "trips": 3,
                "connections": 4,
                "calendars": 2,
                "service_exceptions": 2,
                "transfers": 1,
            },
        )
        self.assertEqual(network.warnings, ())
        self.assertEqual(
            [connection.connection_id for connection in network.connections],
            ["T1:1->2", "T1:2->3", "T2:1->2", "T3:1->2"],
        )
        first, second, third, fourth = network.connections
        self.assertEqual(
            (first.from_stop_id, first.to_stop_id, first.departure_sec, first.arrival_sec),
            ("S1", "S2", 25200, 25800),
        )
        self.assertEqual(
            (first.trip_id, first.route_id, first.service_id, first.from_sequence, first.to_sequence),
            ("T1", "R1", "WK", 1, 2),
        )
        self.assertEqual(
            first.source_refs, ("gtfs:stop_times/T1/1", "gtfs:stop_times/T1/2")
        )
        self.assertEqual((second.departure_sec, second.arrival_sec), (25830, 26400))
        self.assertEqual((third.departure_sec, third.arrival_sec), (28800, 29340))
        self.assertEqual((third.from_stop_id, third.to_stop_id), ("S1", "S2"))
        self.assertEqual((fourth.trip_id, fourth.route_id, fourth.service_id), ("T3", "R2", "WE"))
        payload = first.to_dict()
        self.assertEqual(payload["connection_id"], first.connection_id)
        self.assertEqual(payload["source_refs"], list(first.source_refs))
        self.assertEqual(network.stops["S1"].source_ref, "gtfs:stops/S1")
        self.assertEqual(network.stops["S1"].name, "Stop 1")
        self.assertEqual(network.routes["R1"]["route_type"], "3")

    def test_service_calendar_and_exceptions(self):
        network = build_transit_network(fixture_tables())
        self.assertTrue(network.service_active_on("WK", date(2026, 1, 5)))
        self.assertFalse(network.service_active_on("WE", date(2026, 1, 5)))
        self.assertTrue(network.service_active_on("WE", date(2026, 1, 3)))
        self.assertFalse(network.service_active_on("WK", date(2026, 1, 3)))
        self.assertTrue(network.service_active_on("WE", "20260104"))
        self.assertFalse(network.service_active_on("WK", "20260101"))
        self.assertTrue(network.service_active_on("WE", "20260101"))
        self.assertTrue(network.service_active_on("WK", "2026-01-05"))
        self.assertFalse(network.service_active_on("WK", "2027-01-05"))
        self.assertFalse(network.service_active_on("UNKNOWN", "20260105"))
        with self.assertRaises(ValueError):
            network.service_active_on("WK", "bad-date")

    def test_explicit_timezone_override_and_missing_timezone(self):
        tables = fixture_tables()
        tables.pop("agency")
        with self.assertRaisesRegex(ValueError, "timezone is required"):
            build_transit_network(tables)
        network = build_transit_network(tables, timezone="UTC", feed_id="custom")
        self.assertEqual(network.timezone, "UTC")
        self.assertEqual(network.feed_id, "custom")
        tables = fixture_tables()
        tables["agency"][0]["agency_timezone"] = " "
        with self.assertRaisesRegex(ValueError, "timezone is required"):
            build_transit_network(tables)

    def test_missing_tables_rejected(self):
        with self.assertRaisesRegex(ValueError, "GTFS tables missing"):
            build_transit_network({})
        tables = fixture_tables()
        for table in ("stops", "routes", "trips", "stop_times", "calendar"):
            broken = copy.deepcopy(tables)
            broken.pop(table)
            with self.subTest(table=table), self.assertRaisesRegex(ValueError, "GTFS tables missing"):
                build_transit_network(broken)

    def test_stop_and_route_trip_errors(self):
        cases = []
        duplicate_stop = fixture_tables()
        duplicate_stop["stops"].append(dict(duplicate_stop["stops"][0]))
        cases.append(("duplicate_stop", duplicate_stop, "duplicate stop_id"))
        bad_lon = fixture_tables()
        bad_lon["stops"][0]["stop_lon"] = "200"
        cases.append(("bad_lon", bad_lon, "outside WGS84"))
        non_numeric_lat = fixture_tables()
        non_numeric_lat["stops"][0]["stop_lat"] = "abc"
        cases.append(("bad_lat", non_numeric_lat, "must be a number"))
        infinite_lon = fixture_tables()
        infinite_lon["stops"][0]["stop_lon"] = "inf"
        cases.append(("inf_lon", infinite_lon, "must be finite"))
        missing_stop_id = fixture_tables()
        missing_stop_id["stops"][0]["stop_id"] = ""
        cases.append(("missing_stop_id", missing_stop_id, "missing required field"))
        duplicate_trip = fixture_tables()
        duplicate_trip["trips"].append(dict(duplicate_trip["trips"][0]))
        cases.append(("duplicate_trip", duplicate_trip, "duplicate trip_id"))
        unknown_route = fixture_tables()
        unknown_route["trips"][0]["route_id"] = "R999"
        cases.append(("unknown_route", unknown_route, "unknown route_id"))
        missing_trip_id = fixture_tables()
        missing_trip_id["trips"][0]["trip_id"] = ""
        cases.append(("missing_trip_id", missing_trip_id, "missing required field"))
        for name, tables, pattern in cases:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, pattern):
                build_transit_network(tables)

    def test_calendar_errors(self):
        cases = []
        duplicate_service = fixture_tables()
        duplicate_service["calendar"].append(dict(duplicate_service["calendar"][0]))
        cases.append(("duplicate_service", duplicate_service, "duplicate service_id"))
        bad_day = fixture_tables()
        bad_day["calendar"][0]["monday"] = "2"
        cases.append(("bad_day", bad_day, "must be 0 or 1"))
        bad_day_int = fixture_tables()
        bad_day_int["calendar"][0]["monday"] = "x"
        cases.append(("bad_day_int", bad_day_int, "must be an integer"))
        bad_date = fixture_tables()
        bad_date["calendar"][0]["start_date"] = "2026"
        cases.append(("bad_date", bad_date, "date must be YYYYMMDD"))
        impossible_date = fixture_tables()
        impossible_date["calendar"][0]["start_date"] = "20261301"
        cases.append(("impossible_date", impossible_date, "month must be"))
        reversed_range = fixture_tables()
        reversed_range["calendar"][0]["start_date"] = "20261231"
        reversed_range["calendar"][0]["end_date"] = "20260101"
        cases.append(("reversed_range", reversed_range, "start_date after end_date"))
        missing_service = fixture_tables()
        missing_service["calendar"][0]["service_id"] = ""
        cases.append(("missing_service", missing_service, "missing required field"))
        for name, tables, pattern in cases:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, pattern):
                build_transit_network(tables)

    def test_calendar_dates_and_transfer_errors(self):
        cases = []
        bad_exception = fixture_tables()
        bad_exception["calendar_dates"][0]["exception_type"] = "3"
        cases.append(("bad_exception", bad_exception, "invalid exception_type"))
        bad_exception_int = fixture_tables()
        bad_exception_int["calendar_dates"][0]["exception_type"] = "x"
        cases.append(("bad_exception_int", bad_exception_int, "must be an integer"))
        bad_exception_date = fixture_tables()
        bad_exception_date["calendar_dates"][0]["date"] = "bad"
        cases.append(("bad_exception_date", bad_exception_date, "date must be YYYYMMDD"))
        missing_exception_service = fixture_tables()
        missing_exception_service["calendar_dates"][0]["service_id"] = ""
        cases.append(("missing_exception_service", missing_exception_service, "missing required field"))
        unknown_transfer_stop = fixture_tables()
        unknown_transfer_stop["transfers"][0]["from_stop_id"] = "NOPE"
        cases.append(("unknown_transfer_stop", unknown_transfer_stop, "unknown stop id"))
        unknown_transfer_to = fixture_tables()
        unknown_transfer_to["transfers"][0]["to_stop_id"] = "NOPE"
        cases.append(("unknown_transfer_to", unknown_transfer_to, "unknown stop id"))
        negative_transfer = fixture_tables()
        negative_transfer["transfers"][0]["min_transfer_time"] = "-1"
        cases.append(("negative_transfer", negative_transfer, "negative min_transfer_time"))
        bad_transfer_type = fixture_tables()
        bad_transfer_type["transfers"][0]["transfer_type"] = "x"
        cases.append(("bad_transfer_type", bad_transfer_type, "must be an integer"))
        missing_transfer_stop = fixture_tables()
        missing_transfer_stop["transfers"][0]["from_stop_id"] = ""
        cases.append(("missing_transfer_stop", missing_transfer_stop, "missing required field"))
        for name, tables, pattern in cases:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, pattern):
                build_transit_network(tables)
        blank_transfer_time = fixture_tables()
        blank_transfer_time["transfers"][0]["min_transfer_time"] = ""
        blank_network = build_transit_network(blank_transfer_time)
        self.assertEqual(blank_network.transfers[0].min_transfer_time_s, 0)

    def test_stop_times_errors_and_warnings(self):
        cases = []
        unknown_trip = fixture_tables()
        unknown_trip["stop_times"][0]["trip_id"] = "NOPE"
        cases.append(("unknown_trip", unknown_trip, "unknown trip_id"))
        unknown_stop = fixture_tables()
        unknown_stop["stop_times"][0]["stop_id"] = "NOPE"
        cases.append(("unknown_stop", unknown_stop, "unknown stop_id"))
        bad_sequence = fixture_tables()
        bad_sequence["stop_times"][0]["stop_sequence"] = "x"
        cases.append(("bad_sequence", bad_sequence, "must be an integer"))
        missing_trip = fixture_tables()
        missing_trip["stop_times"][0]["trip_id"] = ""
        cases.append(("missing_trip", missing_trip, "missing required field"))
        unknown_service = fixture_tables()
        for trip in unknown_service["trips"]:
            if trip["trip_id"] == "T1":
                trip["service_id"] = "NOPE"
        cases.append(("unknown_service", unknown_service, "unknown service_id"))
        bad_arrival = fixture_tables()
        for row in bad_arrival["stop_times"]:
            if row["trip_id"] == "T1" and row["stop_sequence"] == "2":
                row["arrival_sec"] = "20000"
        cases.append(("bad_arrival", bad_arrival, "invalid times"))
        negative_departure = fixture_tables()
        for row in negative_departure["stop_times"]:
            if row["trip_id"] == "T1" and row["stop_sequence"] == "1":
                row["departure_sec"] = "-1"
        cases.append(("negative_departure", negative_departure, "invalid times"))
        for name, tables, pattern in cases:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, pattern):
                build_transit_network(tables)

        missing_time = fixture_tables()
        for row in missing_time["stop_times"]:
            if row["trip_id"] == "T1" and row["stop_sequence"] == "1":
                row["departure_sec"] = ""
        network = build_transit_network(missing_time)
        self.assertEqual(network.warnings, ("missing_time:T1:1->2",))
        self.assertEqual(len(network.connections), 3)
        self.assertNotIn("T1:1->2", [item.connection_id for item in network.connections])

    def test_validation_errors_for_manual_networks(self):
        def bad_network(mutator, pattern):
            network = build_transit_network(fixture_tables())
            mutator(network)
            with self.assertRaisesRegex(ValueError, pattern):
                network.validate()

        bad_network(lambda n: setattr(n, "feed_id", " "), "feed_id and timezone")
        bad_network(lambda n: setattr(n, "timezone", ""), "feed_id and timezone")
        bad_network(lambda n: n.stops.__setitem__("X", n.stops["S1"]), "!= stop_id")
        bad_network(lambda n: n.stops.__setitem__("S1", replace(n.stops["S1"], lon=200.0)), "outside WGS84")
        bad_network(lambda n: n.stops.__setitem__("S1", replace(n.stops["S1"], source_ref="")), "source_ref is required")
        base = build_transit_network(fixture_tables())
        first = base.connections[0]
        connection_cases = [
            (replace(first, from_stop_id="NOPE"), "unknown stop"),
            (replace(first, to_stop_id="NOPE"), "unknown stop"),
            (replace(first, trip_id="NOPE"), "unknown trip"),
            (replace(first, service_id="NOPE"), "unknown service"),
            (replace(first, departure_sec=-1), "arrival before departure or negative"),
            (replace(first, arrival_sec=first.departure_sec - 1), "arrival before departure or negative"),
            (replace(first, source_refs=()), "source refs required"),
        ]
        for connection, pattern in connection_cases:
            with self.subTest(pattern=pattern, connection=connection):
                bad_network(lambda n, c=connection: setattr(n, "connections", (c,)), pattern)
        transfer_cases = [
            (TransferRule("NOPE", "S1", 10, 0, "gtfs:transfers/x"), "unknown stop"),
            (TransferRule("S1", "NOPE", 10, 0, "gtfs:transfers/x"), "unknown stop"),
            (TransferRule("S1", "S2", -1, 0, "gtfs:transfers/x"), "negative min_transfer_time"),
        ]
        for rule, pattern in transfer_cases:
            with self.subTest(rule=rule):
                bad_network(lambda n, r=rule: setattr(n, "transfers", (r,)), pattern)
        bad_network(
            lambda n: setattr(n, "exceptions", (ServiceException("WK", "20260101", 3, "gtfs:x"),)),
            "invalid exception_type",
        )


class TransferModelTests(unittest.TestCase):
    def test_walk_and_access_links(self):
        network = build_transit_network(fixture_tables())
        model = build_transfer_model(
            network,
            road_nodes=[("road:1", 105.501, 21.001), ("road:2", 105.6, 21.1)],
            max_walk_m=300.0,
        )
        self.assertEqual(len(model.stop_walk_links), 2)
        forward, backward = model.stop_walk_links
        self.assertEqual((forward.from_stop_id, forward.to_stop_id), ("S1", "S2"))
        self.assertEqual((backward.from_stop_id, backward.to_stop_id), ("S2", "S1"))
        self.assertAlmostEqual(forward.distance_m, backward.distance_m)
        self.assertLessEqual(forward.distance_m, 300.0)
        self.assertAlmostEqual(forward.walk_time_s, round(forward.distance_m / 1.25, 3))
        self.assertEqual(forward.source_ref, "derived:walk/S1/S2")
        self.assertEqual(forward.basis, "straight_line_haversine")
        self.assertEqual(model.foot_speed_mps, 1.25)
        self.assertIn("straight-line", model.source)

        self.assertEqual(len(model.access_links), 3)
        nearby_road_1 = model.nearby_stops("road:1")
        self.assertEqual({link.stop_id for link in nearby_road_1}, {"S1", "S2"})
        nearby_road_2 = model.nearby_stops("road:2")
        self.assertEqual({link.stop_id for link in nearby_road_2}, {"S3"})
        self.assertEqual(model.nearby_stops("road:unknown"), ())
        s1_link = next(link for link in nearby_road_1 if link.stop_id == "S1")
        self.assertEqual(s1_link.distance_m, 0.0)
        self.assertEqual(s1_link.walk_time_s, 0.0)
        self.assertEqual(s1_link.source_ref, "derived:access/road:1/S1")
        self.assertEqual(s1_link.direction, "both")
        self.assertEqual(s1_link.basis, "straight_line_haversine")

    def test_transfer_durations_use_best_available_option(self):
        network = build_transit_network(fixture_tables())
        model = build_transfer_model(
            network,
            road_nodes=[("road:1", 105.501, 21.001)],
            max_walk_m=300.0,
        )
        link_s1_s2 = next(
            link
            for link in model.stop_walk_links
            if link.from_stop_id == "S1" and link.to_stop_id == "S2"
        )
        self.assertEqual(model.transfer_duration_s("S1", "S2"), 500.0)
        self.assertEqual(model.transfer_duration_s("S2", "S1"), link_s1_s2.walk_time_s)
        self.assertEqual(model.transfer_duration_s("S1", "S1"), 0.0)
        self.assertIsNone(model.transfer_duration_s("S1", "S3"))

    def test_zero_radius_and_custom_speed(self):
        network = build_transit_network(fixture_tables())
        model = build_transfer_model(
            network,
            road_nodes=[("road:1", 105.501, 21.001), ("road:2", 105.6, 21.1)],
            max_walk_m=0.0,
            foot_speed_mps=1.0,
        )
        self.assertEqual(model.stop_walk_links, ())
        self.assertEqual({link.stop_id for link in model.access_links}, {"S1", "S3"})
        custom = build_transfer_model(
            network,
            road_nodes=[("road:1", 105.501, 21.001)],
            max_walk_m=300.0,
            foot_speed_mps=1.0,
        )
        link = next(
            link
            for link in custom.stop_walk_links
            if link.from_stop_id == "S1" and link.to_stop_id == "S2"
        )
        self.assertAlmostEqual(link.walk_time_s, link.distance_m)

    def test_transfer_model_validation(self):
        network = build_transit_network(fixture_tables())
        with self.assertRaises(ValueError):
            build_transfer_model(network, max_walk_m=-1.0)
        with self.assertRaises(ValueError):
            build_transfer_model(network, max_walk_m=float("nan"))
        with self.assertRaises(ValueError):
            build_transfer_model(network, foot_speed_mps=0.0)
        with self.assertRaises(ValueError):
            build_transfer_model(network, foot_speed_mps=float("inf"))
        with self.assertRaises(ValueError):
            build_transfer_model(network, road_nodes=[("road:bad", 105.5, 200.0)])

    def test_transfer_model_and_network_value_objects(self):
        stop = Stop("S9", "Stop 9", 105.5, 21.0, "gtfs:stops/S9")
        link = StopWalkLink("S1", "S2", 10.0, 8.0, "derived:walk/x")
        access = AccessLink("road:1", "S1", 10.0, 8.0, "derived:access/x")
        calendar = ServiceCalendar("WK", (True, False, False, False, False, False, False), "20260101", "20261231", "gtfs:calendar/WK")
        self.assertEqual(stop.stop_id, "S9")
        self.assertEqual(link.basis, "straight_line_haversine")
        self.assertEqual(access.direction, "both")
        self.assertEqual(calendar.days[0], True)
        network = TransitNetwork(feed_id="f", timezone="UTC", stops={"S9": stop})
        network.validate()
        self.assertEqual(network.stats()["stops"], 1)
        connection = TransitConnection(
            "c1", "T", "R", "SVC", "S9", "S9", 0, 0, 0, 1, ("gtfs:x",)
        )
        self.assertEqual(connection.to_dict()["connection_id"], "c1")


if __name__ == "__main__":
    unittest.main()
