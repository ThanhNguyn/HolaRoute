import json
import unittest
from pathlib import Path

from engine.graph.access.policy import (
    MODES,
    AccessDecision,
    evaluate_access,
    evaluate_barrier,
    evaluate_way,
    is_current_horizon_highway,
)

FIXTURES = Path(__file__).parent / "fixtures" / "graph"
CASES = json.loads((FIXTURES / "access-cases.json").read_text(encoding="utf-8"))


class AccessPolicyTests(unittest.TestCase):
    def test_way_cases_cover_every_mode_and_direction(self):
        for case in CASES["way_cases"]:
            tags = case["tags"]
            for mode in MODES:
                for direction in ("forward", "backward"):
                    expected_state, expected_reason = case["expect"][mode][direction]
                    with self.subTest(case=case["name"], mode=mode, direction=direction):
                        decision = evaluate_access(tags, mode, direction)
                        self.assertIsInstance(decision, AccessDecision)
                        self.assertEqual(decision.mode, mode)
                        self.assertEqual(decision.direction, direction)
                        self.assertEqual(decision.state, expected_state)
                        self.assertEqual(decision.reason_codes[0], expected_reason)
                        if expected_state == "conditional":
                            for required in case.get("requires_reason", []):
                                self.assertIn(required, decision.reason_codes)
                        self.assertTrue(decision.trace)
                        self.assertTrue(decision.evidence)
                        payload = decision.to_dict()
                        self.assertEqual(payload["mode"], mode)
                        self.assertEqual(payload["state"], expected_state)
                        self.assertEqual(payload["reason_codes"], list(decision.reason_codes))
                        self.assertEqual(
                            payload["evidence"], {key: value for key, value in decision.evidence}
                        )

    def test_conditional_decision_carries_warning_step(self):
        decision = evaluate_access(
            {"highway": "footway", "foot:conditional": "no @ (Flood)"}, "foot", "forward"
        )
        self.assertEqual(decision.state, "conditional")
        self.assertIn("CONDITIONAL_TAG_UNSUPPORTED", decision.reason_codes)
        self.assertEqual(decision.trace[-1].reason_code, "CONDITIONAL_TAG_UNSUPPORTED")
        self.assertEqual(decision.trace[-1].outcome, "unsupported_condition")

    def test_barrier_cases(self):
        for case in CASES["barrier_cases"]:
            for mode in MODES:
                expected_state, expected_reason = case["expect"][mode]
                with self.subTest(case=case["name"], mode=mode):
                    decision = evaluate_barrier(
                        case["barrier_tags"],
                        mode,
                        "forward",
                        has_valid_entrance=case["has_valid_entrance"],
                    )
                    self.assertEqual(decision.state, expected_state)
                    self.assertEqual(decision.reason_codes[0], expected_reason)
                    self.assertEqual(decision.mode, mode)
                    self.assertEqual(decision.direction, "forward")
                    self.assertTrue(decision.trace)

    def test_barrier_reason_and_tag_provenance(self):
        decision = evaluate_barrier({"barrier": "gate"}, "motorcar", "backward")
        self.assertEqual(decision.state, "unknown")
        self.assertEqual(decision.reason_codes, ("BARRIER_REQUIRES_ENTRANCE",))
        self.assertEqual(decision.evidence, (("barrier", "gate"),))
        self.assertEqual(decision.trace[-1].tag, "barrier")
        self.assertEqual(decision.trace[-1].value, "gate")

        explicit = evaluate_barrier({"barrier": "wall", "foot": "yes"}, "foot")
        self.assertEqual(explicit.state, "allowed")
        self.assertEqual(explicit.reason_codes, ("BARRIER_TAG_ALLOWED",))

    def test_evidence_gate_downgrades_only_allowed(self):
        residential = evaluate_way({"highway": "residential"}, verified_access=False)
        for mode in MODES:
            for direction in ("forward", "backward"):
                decision = residential[mode][direction]
                self.assertEqual(decision.state, "unknown")
                self.assertIn("EVIDENCE_UNVERIFIED", decision.reason_codes)
                self.assertEqual(decision.trace[-1].reason_code, "EVIDENCE_UNVERIFIED")

        footway = evaluate_way({"highway": "footway"}, verified_access=False)
        self.assertEqual(footway["foot"]["forward"].state, "unknown")
        self.assertIn("EVIDENCE_UNVERIFIED", footway["foot"]["forward"].reason_codes)
        self.assertEqual(footway["motorcar"]["forward"].state, "prohibited")
        self.assertNotIn("EVIDENCE_UNVERIFIED", footway["motorcar"]["forward"].reason_codes)

        conditional = evaluate_way(
            {"highway": "residential", "access": "destination"}, verified_access=False
        )
        self.assertEqual(conditional["foot"]["forward"].state, "conditional")

        unknown = evaluate_way({"highway": "residential", "access": "maybe"}, verified_access=False)
        self.assertEqual(unknown["foot"]["forward"].state, "unknown")
        self.assertNotIn("EVIDENCE_UNVERIFIED", unknown["foot"]["forward"].reason_codes)

        verified = evaluate_way({"highway": "residential"}, verified_access=True)
        self.assertEqual(verified["foot"]["forward"].state, "allowed")

    def test_way_barrier_combination_is_monotone(self):
        allowed = {"highway": "residential"}
        gated = evaluate_way(
            allowed, verified_access=True, barrier_tags={"barrier": "gate"}, has_valid_entrance=False
        )
        for mode in MODES:
            self.assertEqual(gated[mode]["forward"].state, "unknown")
            self.assertIn("BARRIER_REQUIRES_ENTRANCE", gated[mode]["forward"].reason_codes)

        entered = evaluate_way(
            allowed, verified_access=True, barrier_tags={"barrier": "gate"}, has_valid_entrance=True
        )
        self.assertEqual(entered["motorcar"]["forward"].state, "allowed")
        self.assertEqual(entered["motorcar"]["forward"].reason_codes[0], "HIGHWAY_DEFAULT_ALLOWED")

        walled = evaluate_way(
            allowed, verified_access=True, barrier_tags={"barrier": "wall"}
        )
        self.assertEqual(walled["foot"]["forward"].state, "prohibited")
        self.assertEqual(walled["foot"]["forward"].reason_codes[0], "BARRIER_BLOCKS")

        barrier_conditional = evaluate_way(
            allowed,
            verified_access=True,
            barrier_tags={"barrier": "gate", "access": "destination"},
            has_valid_entrance=True,
        )
        self.assertEqual(barrier_conditional["foot"]["forward"].state, "conditional")
        self.assertEqual(
            barrier_conditional["foot"]["forward"].reason_codes[0], "BARRIER_TAG_CONDITIONAL"
        )

        footway = evaluate_way(
            {"highway": "footway"}, verified_access=True, barrier_tags={"barrier": "gate"}
        )
        self.assertEqual(footway["foot"]["forward"].state, "unknown")
        self.assertEqual(footway["motorcar"]["forward"].state, "prohibited")
        self.assertEqual(footway["motorcar"]["forward"].reason_codes[0], "HIGHWAY_DEFAULT_PROHIBITED")

        footway_wall = evaluate_way(
            {"highway": "footway"}, verified_access=True, barrier_tags={"barrier": "wall"}
        )
        self.assertEqual(footway_wall["foot"]["forward"].state, "prohibited")
        self.assertEqual(footway_wall["foot"]["forward"].reason_codes[0], "BARRIER_BLOCKS")

        both_prohibited = evaluate_way(
            {"highway": "footway"}, verified_access=True, barrier_tags={"barrier": "wall"}
        )
        self.assertEqual(both_prohibited["motorcar"]["forward"].state, "prohibited")
        self.assertIn("BARRIER_BLOCKS", both_prohibited["motorcar"]["forward"].reason_codes)

        foot_gate_allow = evaluate_way(
            allowed,
            verified_access=True,
            barrier_tags={"barrier": "gate", "foot": "yes"},
            has_valid_entrance=False,
        )
        self.assertEqual(foot_gate_allow["foot"]["forward"].state, "allowed")
        self.assertEqual(foot_gate_allow["motorcar"]["forward"].state, "unknown")
        self.assertEqual(foot_gate_allow["motorcar"]["forward"].reason_codes[0], "BARRIER_REQUIRES_ENTRANCE")

    def test_conditional_access_and_prohibited_barrier_keep_prohibited(self):
        conditional = evaluate_way(
            {"highway": "residential", "access": "destination"},
            verified_access=True,
            barrier_tags={"barrier": "gate", "foot": "yes"},
        )
        self.assertEqual(conditional["foot"]["forward"].state, "conditional")
        self.assertEqual(conditional["foot"]["forward"].reason_codes[0], "ACCESS_CONDITIONAL")

        prohibited = evaluate_way(
            {"highway": "footway"},
            verified_access=True,
            barrier_tags={"barrier": "gate", "access": "destination"},
        )
        self.assertEqual(prohibited["motorcar"]["forward"].state, "prohibited")

    def test_horizon_highway_filter(self):
        self.assertTrue(is_current_horizon_highway({"highway": "residential"}))
        self.assertFalse(is_current_horizon_highway({}))
        self.assertFalse(is_current_horizon_highway({"highway": "construction"}))
        self.assertFalse(is_current_horizon_highway({"highway": "proposed"}))
        self.assertFalse(is_current_horizon_highway({"highway": "residential", "area": "yes"}))
        self.assertFalse(
            is_current_horizon_highway({"highway": "residential", "provenance_status": "planned_2019"})
        )

    def test_invalid_mode_and_direction_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_access({"highway": "residential"}, "bicycle", "forward")
        with self.assertRaises(ValueError):
            evaluate_access({"highway": "residential"}, "foot", "sideways")
        with self.assertRaises(ValueError):
            evaluate_barrier({"barrier": "gate"}, "bicycle", "forward")
        with self.assertRaises(ValueError):
            evaluate_barrier({"barrier": "gate"}, "foot", "sideways")

    def test_none_tag_values_and_raw_evidence_are_handled(self):
        decision = evaluate_access(
            {"highway": "residential", "access": None, "oneway": "yes"}, "motorcar", "backward"
        )
        self.assertEqual(decision.state, "prohibited")
        self.assertEqual(decision.reason_codes, ("ONEWAY_BLOCKS_DIRECTION", "HIGHWAY_DEFAULT_ALLOWED"))
        self.assertEqual(
            dict(decision.evidence),
            {"highway": "residential", "oneway": "yes"},
        )


if __name__ == "__main__":
    unittest.main()
