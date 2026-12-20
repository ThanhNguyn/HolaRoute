import json
import math
import unittest
from pathlib import Path

from engine.graph.weights.model import (
    ASSUMPTION_LABEL,
    DEFAULT_TIME_PROFILES,
    OBJECTIVES,
    SPEED_PROFILES,
    EdgeWeights,
    FifoReport,
    SpeedProfile,
    TimeProfile,
    check_fifo,
    compute_edge_weights,
    default_time_profile,
    fifo_limit_report,
    objective_weight,
    parse_maxspeed_kmh,
)

FIXTURES = Path(__file__).parent / "fixtures" / "graph"
CASES = json.loads((FIXTURES / "weights-cases.json").read_text(encoding="utf-8"))


class SpeedAndWeightTests(unittest.TestCase):
    def test_speed_profiles_are_documented_and_finite(self):
        self.assertEqual(set(SPEED_PROFILES), {"foot", "motorcycle", "motorcar"})
        self.assertEqual(set(OBJECTIVES), {"shortest", "fastest"})
        for mode, profile in SPEED_PROFILES.items():
            self.assertEqual(profile.mode, mode)
            self.assertGreater(profile.base_speed_kmh, 0)
            self.assertAlmostEqual(profile.base_speed_mps, profile.base_speed_kmh / 3.6)
            self.assertIn("uncalibrated", profile.source)
            self.assertIn("not", profile.source)
        self.assertTrue(ASSUMPTION_LABEL)

    def test_speed_profile_validation(self):
        with self.assertRaises(ValueError):
            SpeedProfile("bicycle", "v1", 15.0, "src")
        with self.assertRaises(ValueError):
            SpeedProfile("foot", "v1", 0.0, "src")
        with self.assertRaises(ValueError):
            SpeedProfile("foot", "v1", float("nan"), "src")
        with self.assertRaises(ValueError):
            SpeedProfile("foot", "v1", True, "src")
        with self.assertRaises(ValueError):
            SpeedProfile("foot", " ", 4.5, "src")
        with self.assertRaises(ValueError):
            SpeedProfile("foot", "v1", 4.5, " ")

    def test_maxspeed_parsing_cases(self):
        for case in CASES["maxspeed_cases"]:
            with self.subTest(tag=case["tag"]):
                self.assertEqual(parse_maxspeed_kmh(case["tag"]), case["expected"])

    def test_compute_edge_weights_cases(self):
        for case in CASES["edge_weight_cases"]:
            with self.subTest(case=case):
                weights = compute_edge_weights(
                    "edge-1",
                    case["length_m"],
                    case["mode"],
                    maxspeed_tag=case["maxspeed_tag"],
                )
                self.assertEqual(weights.edge_id, "edge-1")
                self.assertEqual(weights.length_weight, case["expected_length_weight"])
                self.assertEqual(weights.time_weight, case["expected_time_weight"])
                self.assertEqual(weights.speed_kmh_used, case["expected_speed_kmh"])
                self.assertEqual(weights.speed_source, SPEED_PROFILES[case["mode"]].source)
                self.assertEqual(
                    weights.objective_weight("shortest"), weights.length_weight
                )
                self.assertEqual(weights.objective_weight("fastest"), weights.time_weight)
                self.assertEqual(
                    objective_weight(weights, "shortest"), weights.length_weight
                )
                self.assertEqual(objective_weight(weights, "fastest"), weights.time_weight)

    def test_compute_edge_weights_caps_and_rounding(self):
        weights = compute_edge_weights("e", 100.0, "motorcar", maxspeed_tag="10")
        self.assertEqual(weights.speed_kmh_used, 10.0)
        self.assertEqual(weights.maxspeed_cap_kmh, 10.0)
        self.assertEqual(weights.time_weight, 36.0)
        uncapped = compute_edge_weights("e", 1.23456, "motorcycle", maxspeed_tag="60")
        self.assertEqual(uncapped.speed_kmh_used, 30.0)
        self.assertEqual(uncapped.maxspeed_cap_kmh, 60.0)
        self.assertEqual(uncapped.length_weight, 1.235)
        self.assertEqual(uncapped.time_weight, round(1.23456 / (30.0 / 3.6), 3))
        custom = {"foot": SpeedProfile("foot", "v2", 2.0, "custom src")}
        custom_weights = compute_edge_weights(
            "e", 10.0, "foot", speed_profiles=custom
        )
        self.assertEqual(custom_weights.speed_kmh_used, 2.0)
        self.assertEqual(custom_weights.speed_source, "custom src")
        self.assertEqual(custom_weights.time_weight, 18.0)

    def test_compute_edge_weights_validation(self):
        for length_m in (-1.0, float("nan"), float("inf"), True, "10"):
            with self.subTest(length_m=length_m):
                with self.assertRaises(ValueError):
                    compute_edge_weights("e", length_m, "foot")  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            compute_edge_weights("e", 10.0, "bicycle")

    def test_edge_weights_dataclass_validation(self):
        valid = EdgeWeights("e", 1.0, 2.0, 3.0, "src")
        self.assertEqual(valid.objective_weight("shortest"), 1.0)
        with self.assertRaises(ValueError):
            EdgeWeights("e", -1.0, 2.0, 3.0, "src")
        with self.assertRaises(ValueError):
            EdgeWeights("e", float("inf"), 2.0, 3.0, "src")
        with self.assertRaises(ValueError):
            EdgeWeights("e", 1.0, -1.0, 3.0, "src")
        with self.assertRaises(ValueError):
            EdgeWeights("e", 1.0, float("nan"), 3.0, "src")
        with self.assertRaises(ValueError):
            EdgeWeights("e", 1.0, 2.0, 0.0, "src")
        with self.assertRaises(ValueError):
            EdgeWeights("e", 1.0, 2.0, True, "src")
        with self.assertRaises(ValueError):
            objective_weight(valid, "cheapest")


class TimeProfileAndFifoTests(unittest.TestCase):
    def make_profile(self, breakpoints, *, profile_id="p", mode="foot", source="test source"):
        return TimeProfile(
            profile_id,
            mode,
            tuple((float(seconds), float(factor)) for seconds, factor in breakpoints),
            source,
        )

    def test_time_profile_validation(self):
        invalid_arguments = [
            ((), "p", "foot", "src"),
            (((0.0, 1.0),), "p", "bicycle", "src"),
            (((0.0, 1.0),), " ", "foot", "src"),
            (((0.0, 1.0),), "p", "foot", " "),
        ]
        for breakpoints, profile_id, mode, source in invalid_arguments:
            with self.subTest(profile_id=profile_id, mode=mode):
                with self.assertRaises(ValueError):
                    TimeProfile(profile_id, mode, breakpoints, source)
        invalid_breakpoints = [
            ((0.0,),),
            ((-1.0, 1.0),),
            ((86400.0, 1.0),),
            ((0.0, 0.0),),
            ((0.0, float("nan")),),
            ((0.0, 1.0), (0.0, 2.0)),
            ((3600.0, 1.0), (1800.0, 2.0)),
        ]
        for breakpoints in invalid_breakpoints:
            with self.subTest(breakpoints=breakpoints):
                with self.assertRaises(ValueError):
                    TimeProfile("p", "foot", breakpoints, "src")  # type: ignore[arg-type]

    def test_factor_at_interpolation_wrap_and_periodicity(self):
        profile = self.make_profile([(0, 1), (3600, 2), (7200, 2)])
        self.assertEqual(profile.factor_at(0), 1.0)
        self.assertEqual(profile.factor_at(1800), 1.5)
        self.assertEqual(profile.factor_at(3600), 2.0)
        self.assertEqual(profile.factor_at(7200), 2.0)
        self.assertAlmostEqual(profile.factor_at(86400), 1.0)
        self.assertEqual(profile.factor_at(90000), profile.factor_at(3600))
        self.assertAlmostEqual(profile.factor_at(-1), profile.factor_at(86399))
        self.assertGreater(profile.factor_at(79200), 1.0)
        self.assertLess(profile.factor_at(86399), 1.01)

        shifted = self.make_profile([(3600, 1.5), (7200, 2.0)])
        self.assertTrue(1.5 < shifted.factor_at(0) < 2.0)
        self.assertEqual(shifted.factor_at(3600), 1.5)
        self.assertEqual(shifted.factor_at(7200), 2.0)

        constant = self.make_profile([(0, 1.25)])
        self.assertEqual(constant.factor_at(0), 1.25)
        self.assertEqual(constant.factor_at(50000), 1.25)

        with self.assertRaises(ValueError):
            profile.factor_at(float("nan"))
        with self.assertRaises(ValueError):
            profile.factor_at(float("inf"))

    def test_base_travel_and_arrival_times(self):
        profile = self.make_profile([(0, 1.0), (3600, 2.0)], mode="foot")
        self.assertEqual(profile.base_time_s(125.0), 100.0)
        self.assertAlmostEqual(
            profile.base_time_s(125.0, mode="motorcycle"),
            125.0 / (30.0 / 3.6),
        )
        self.assertEqual(profile.travel_time_s(125.0, 3600), 200.0)
        self.assertEqual(profile.arrival_time_s(125.0, 3600), 3800.0)
        with self.assertRaises(ValueError):
            profile.base_time_s(-1.0)

        default = default_time_profile("motorcycle")
        self.assertIs(default, DEFAULT_TIME_PROFILES["motorcycle"])
        self.assertEqual(default.base_time_s(100.0), 12.0)

    def test_default_profiles_cover_modes_and_peak_windows(self):
        self.assertEqual(set(DEFAULT_TIME_PROFILES), {"foot", "motorcycle", "motorcar"})
        for mode in ("foot", "motorcycle", "motorcar"):
            profile = default_time_profile(mode)
            self.assertEqual(profile.mode, mode)
            self.assertTrue(profile.profile_id)
            self.assertTrue(profile.source)
            self.assertEqual(profile.travel_time_s(100.0, 25200) > 0, True)
            report = fifo_limit_report(profile, [0.0, 1.0, 1000.0])
            self.assertTrue(report["valid"])
            self.assertEqual(report["violations"], 0)
        self.assertEqual(default_time_profile("foot").factor_at(25200), 1.0)
        self.assertGreater(default_time_profile("motorcycle").factor_at(25200), 1.0)
        self.assertGreater(default_time_profile("motorcar").factor_at(61200), 1.0)
        self.assertEqual(default_time_profile("motorcycle").factor_at(120), 1.0)
        with self.assertRaises(ValueError):
            default_time_profile("bicycle")

    def test_fifo_fixture_cases(self):
        for case in CASES["fifo_profiles"]:
            profile = self.make_profile(
                case["breakpoints"],
                profile_id=case["profile_id"],
                mode=case["mode"],
            )
            lengths = case["lengths_m"]
            expected = case["expected_valid"]
            for length_m, expected_valid in zip(lengths, expected):
                with self.subTest(case=case["name"], length_m=length_m):
                    report = check_fifo(profile, length_m)
                    self.assertIsInstance(report, FifoReport)
                    self.assertEqual(report.profile_id, case["profile_id"])
                    self.assertEqual(report.length_m, length_m)
                    self.assertEqual(report.valid, expected_valid)
                    if expected_valid:
                        self.assertEqual(report.violations, ())
                        self.assertEqual(report.to_dict()["violations"], [])
                    else:
                        self.assertTrue(report.violations)
                        violation = report.violations[0]
                        self.assertEqual(violation.segment_start_s, 0.0)
                        self.assertEqual(violation.segment_end_s, 3600.0)
                        self.assertGreater(violation.arrival_drop_s, 0.0)
                        self.assertEqual(report.to_dict()["valid"], False)
            summary = fifo_limit_report(profile, lengths)
            self.assertEqual(summary["profile_id"], case["profile_id"])
            self.assertEqual(summary["mode"], case["mode"])
            self.assertEqual(summary["edges_checked"], len(lengths))
            self.assertEqual(summary["valid"], all(expected))
            self.assertEqual(summary["violations"], sum(1 for value in expected if not value))
            self.assertEqual(summary["max_base_time_s"], case["max_base_time_s"])
            if any(not value for value in expected):
                self.assertEqual(len(summary["first_violations"]), 1)
            else:
                self.assertEqual(summary["first_violations"], [])

    def test_fifo_report_limits_multiple_drops_and_truncates(self):
        profile = self.make_profile(
            [(0, 3.0), (100.0, 1.0), (200.0, 5.0), (300.0, 1.0)]
        )
        summary = fifo_limit_report(profile, [1000.0, 2000.0, 3000.0, 4000.0])
        self.assertEqual(summary["edges_checked"], 4)
        self.assertEqual(summary["violations"], 4)
        self.assertEqual(len(summary["first_violations"]), 3)
        self.assertEqual(summary["max_base_time_s"], 25.0)
        report = check_fifo(profile, 1000.0)
        self.assertEqual(len(report.violations), 2)
        self.assertFalse(report.valid)


if __name__ == "__main__":
    unittest.main()
