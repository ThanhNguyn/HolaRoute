"""Access policy evaluator for foot, motorcycle and motorcar.

The evaluator implements the reviewed OSM tag priority order and returns an
explicit, auditable decision for every ``(mode, direction)`` pair. Tag rules are
model interpretations, not legal proof: callers that build routing profiles must
gate unverified evidence (``verified_access=True`` only for verified rows) so an
unknown OSM way can never become ``allowed`` by default.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

MODES = ("foot", "motorcycle", "motorcar")
DIRECTIONS = ("forward", "backward")
ACCESS_STATES = ("allowed", "prohibited", "conditional", "unknown")

# Reason codes (stable strings used in reports and tests).
TAG_VALUE_UNRECOGNIZED = "TAG_VALUE_UNRECOGNIZED"
CONDITIONAL_TAG_UNSUPPORTED = "CONDITIONAL_TAG_UNSUPPORTED"
EVIDENCE_UNVERIFIED = "EVIDENCE_UNVERIFIED"
HIGHWAY_NOT_CURRENT = "HIGHWAY_NOT_CURRENT"
PLANNED_2019_EXCLUDED = "PLANNED_2019_EXCLUDED"
HIGHWAY_UNKNOWN = "HIGHWAY_UNKNOWN"
HIGHWAY_DEFAULT_ALLOWED = "HIGHWAY_DEFAULT_ALLOWED"
HIGHWAY_DEFAULT_PROHIBITED = "HIGHWAY_DEFAULT_PROHIBITED"
ONEWAY_BLOCKS_DIRECTION = "ONEWAY_BLOCKS_DIRECTION"
ONEWAY_UNRECOGNIZED = "ONEWAY_UNRECOGNIZED"
BARRIER_BLOCKS = "BARRIER_BLOCKS"
BARRIER_REQUIRES_ENTRANCE = "BARRIER_REQUIRES_ENTRANCE"
BARRIER_UNKNOWN = "BARRIER_UNKNOWN"
BARRIER_FOOT_PASSABLE = "BARRIER_FOOT_PASSABLE"
BARRIER_MODE_UNKNOWN = "BARRIER_MODE_UNKNOWN"
BARRIER_ENTRANCE_ALLOWED = "BARRIER_ENTRANCE_ALLOWED"
BARRIER_TAG_UNRECOGNIZED = "BARRIER_TAG_UNRECOGNIZED"

ALLOWED_VALUES = frozenset({"yes", "permissive", "designated"})
PROHIBITED_VALUES = frozenset({"no", "private", "agricultural", "forestry", "use_sidepath", "dismount"})
CONDITIONAL_VALUES = frozenset(
    {"destination", "delivery", "customers", "emergency", "permit", "restricted"}
)
ONEWAY_FORWARD = frozenset({"yes", "true", "1"})
ONEWAY_BACKWARD = frozenset({"-1", "reverse"})
ONEWAY_BOTH = frozenset({"", "no", "false", "0"})

NON_CURRENT_HIGHWAYS = frozenset(
    {
        "construction",
        "proposed",
        "planned",
        "abandoned",
        "razed",
        "demolished",
        "raceway",
        "bus_guideway",
        "escape",
    }
)

# Documented tag-level defaults by highway class (NOT legal access evidence).
DEFAULT_ACCESS: dict[str, dict[str, bool]] = {
    "motorway": {"foot": False, "motorcycle": True, "motorcar": True},
    "motorway_link": {"foot": False, "motorcycle": True, "motorcar": True},
    "trunk": {"foot": True, "motorcycle": True, "motorcar": True},
    "trunk_link": {"foot": True, "motorcycle": True, "motorcar": True},
    "primary": {"foot": True, "motorcycle": True, "motorcar": True},
    "primary_link": {"foot": True, "motorcycle": True, "motorcar": True},
    "secondary": {"foot": True, "motorcycle": True, "motorcar": True},
    "secondary_link": {"foot": True, "motorcycle": True, "motorcar": True},
    "tertiary": {"foot": True, "motorcycle": True, "motorcar": True},
    "tertiary_link": {"foot": True, "motorcycle": True, "motorcar": True},
    "residential": {"foot": True, "motorcycle": True, "motorcar": True},
    "living_street": {"foot": True, "motorcycle": True, "motorcar": True},
    "unclassified": {"foot": True, "motorcycle": True, "motorcar": True},
    "service": {"foot": True, "motorcycle": True, "motorcar": True},
    "track": {"foot": True, "motorcycle": True, "motorcar": True},
    "road": {"foot": True, "motorcycle": True, "motorcar": True},
    "pedestrian": {"foot": True, "motorcycle": False, "motorcar": False},
    "footway": {"foot": True, "motorcycle": False, "motorcar": False},
    "path": {"foot": True, "motorcycle": False, "motorcar": False},
    "steps": {"foot": True, "motorcycle": False, "motorcar": False},
    "cycleway": {"foot": False, "motorcycle": False, "motorcar": False},
    "bridleway": {"foot": True, "motorcycle": False, "motorcar": False},
    "corridor": {"foot": True, "motorcycle": False, "motorcar": False},
    "platform": {"foot": True, "motorcycle": False, "motorcar": False},
}

MODE_TAGS: dict[str, tuple[str, ...]] = {
    "foot": ("foot", "access"),
    "motorcycle": ("motorcycle", "motor_vehicle", "vehicle", "access"),
    "motorcar": ("motorcar", "motor_vehicle", "vehicle", "access"),
}

CONDITIONAL_TAGS: dict[str, tuple[str, ...]] = {
    "foot": ("foot:conditional", "access:conditional"),
    "motorcycle": (
        "motorcycle:conditional",
        "motor_vehicle:conditional",
        "vehicle:conditional",
        "access:conditional",
    ),
    "motorcar": (
        "motorcar:conditional",
        "motor_vehicle:conditional",
        "vehicle:conditional",
        "access:conditional",
    ),
}

BLOCKING_BARRIERS = frozenset({"wall", "fence", "hedge"})
GATED_BARRIERS = frozenset({"gate", "lift_gate", "swing_gate", "sliding_gate", "chain"})
PARTIAL_BARRIERS = frozenset({"bollard", "kerb", "block", "cycle_barrier"})


@dataclass(frozen=True, slots=True)
class DecisionStep:
    tag: str | None
    value: str | None
    outcome: str
    reason_code: str

    def to_dict(self) -> dict[str, str | None]:
        return {
            "tag": self.tag,
            "value": self.value,
            "outcome": self.outcome,
            "reason_code": self.reason_code,
        }


@dataclass(frozen=True, slots=True)
class AccessDecision:
    mode: str
    direction: str
    state: str
    reason_codes: tuple[str, ...]
    evidence: tuple[tuple[str, str], ...]
    trace: tuple[DecisionStep, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "direction": self.direction,
            "state": self.state,
            "reason_codes": list(self.reason_codes),
            "evidence": {key: value for key, value in self.evidence},
            "trace": [step.to_dict() for step in self.trace],
        }


def is_current_horizon_highway(tags: Mapping[str, str]) -> bool:
    """Return False for planned/construction/proposed/area ways outside current graph."""
    highway = (tags.get("highway") or "").strip().lower()
    if not highway or highway in NON_CURRENT_HIGHWAYS:
        return False
    if (tags.get("area") or "").strip().lower() == "yes":
        return False
    if (tags.get("provenance_status") or "").strip().lower() == "planned_2019":
        return False
    return True


def evaluate_access(
    tags: Mapping[str, str], mode: str, direction: str = "forward"
) -> AccessDecision:
    """Evaluate one mode and one direction with full decision trace."""
    _check_mode(mode)
    _check_direction(direction)
    normalized = _normalize_tags(tags)
    evidence = _collect_evidence(normalized, mode)
    trace: list[DecisionStep] = []
    reasons: list[str] = []

    highway = normalized.get("highway", "")
    provenance = normalized.get("provenance_status", "")
    if provenance == "planned_2019":
        return _decision(
            mode, direction, "prohibited", (PLANNED_2019_EXCLUDED,), evidence,
            (DecisionStep("provenance_status", provenance, "excluded", PLANNED_2019_EXCLUDED),),
        )
    if not highway or highway in NON_CURRENT_HIGHWAYS or normalized.get("area") == "yes":
        exclusion_reason = HIGHWAY_NOT_CURRENT if highway else HIGHWAY_UNKNOWN
        return _decision(
            mode, direction, "prohibited", (exclusion_reason,), evidence,
            (DecisionStep("highway", highway or None, "excluded", exclusion_reason),),
        )

    state: str
    reason: str
    for tag in MODE_TAGS[mode]:
        value = normalized.get(tag, "")
        if not value:
            continue
        kind = _classify_access_value(value)
        if kind == "allowed":
            state, reason = "allowed", f"{tag.upper().replace(':', '_')}_ALLOWED"
        elif kind == "prohibited":
            state, reason = "prohibited", f"{tag.upper().replace(':', '_')}_PROHIBITED"
        elif kind == "conditional":
            state, reason = "conditional", f"{tag.upper().replace(':', '_')}_CONDITIONAL"
        else:
            state, reason = "unknown", TAG_VALUE_UNRECOGNIZED
        trace.append(DecisionStep(tag, value, "selected", reason))
        break
    else:
        default = DEFAULT_ACCESS.get(highway)
        if default is None:
            state, reason = "unknown", HIGHWAY_UNKNOWN
            trace.append(DecisionStep("highway", highway, "unknown", HIGHWAY_UNKNOWN))
        elif default[mode]:
            state, reason = "allowed", HIGHWAY_DEFAULT_ALLOWED
            trace.append(DecisionStep("highway", highway, "default", HIGHWAY_DEFAULT_ALLOWED))
        else:
            state, reason = "prohibited", HIGHWAY_DEFAULT_PROHIBITED
            trace.append(DecisionStep("highway", highway, "default", HIGHWAY_DEFAULT_PROHIBITED))
    reasons.append(reason)

    if state == "allowed":
        conditional_tag = next(
            (tag for tag in CONDITIONAL_TAGS[mode] if normalized.get(tag, "")), None
        )
        if conditional_tag is not None:
            state = "conditional"
            reasons.insert(0, CONDITIONAL_TAG_UNSUPPORTED)
            trace.append(
                DecisionStep(
                    conditional_tag,
                    normalized[conditional_tag],
                    "unsupported_condition",
                    CONDITIONAL_TAG_UNSUPPORTED,
                )
            )

    state, oneway_reason = _apply_oneway(normalized, mode, direction, state, trace)
    if oneway_reason:
        reasons.insert(0, oneway_reason)

    return _decision(mode, direction, state, tuple(reasons), evidence, tuple(trace))


def evaluate_way(
    tags: Mapping[str, str],
    *,
    verified_access: bool = False,
    barrier_tags: Mapping[str, str] | None = None,
    has_valid_entrance: bool = False,
) -> dict[str, dict[str, AccessDecision]]:
    """Evaluate all 3 modes x 2 directions, then optionally gate/attach barrier."""
    result: dict[str, dict[str, AccessDecision]] = {}
    for mode in MODES:
        result[mode] = {}
        for direction in DIRECTIONS:
            decision = evaluate_access(tags, mode, direction)
            if not verified_access:
                decision = _gate_unverified(decision)
            if barrier_tags is not None:
                barrier = evaluate_barrier(
                    barrier_tags, mode, direction, has_valid_entrance=has_valid_entrance
                )
                decision = combine_barrier(decision, barrier)
            result[mode][direction] = decision
    return result


def evaluate_barrier(
    barrier_tags: Mapping[str, str],
    mode: str,
    direction: str = "forward",
    *,
    has_valid_entrance: bool = False,
) -> AccessDecision:
    """Evaluate a barrier node/way. Missing or unknown barrier evidence fails closed."""
    _check_mode(mode)
    _check_direction(direction)
    normalized = _normalize_tags(barrier_tags)
    evidence = tuple((key, normalized[key]) for key in sorted(normalized) if normalized[key])
    trace: list[DecisionStep] = []
    barrier = normalized.get("barrier", "")

    for tag in MODE_TAGS[mode]:
        value = normalized.get(tag, "")
        if not value:
            continue
        kind = _classify_access_value(value)
        if kind == "allowed":
            reason = "BARRIER_TAG_ALLOWED"
            state = "allowed"
        elif kind == "prohibited":
            reason = "BARRIER_TAG_PROHIBITED"
            state = "prohibited"
        elif kind == "conditional":
            reason = "BARRIER_TAG_CONDITIONAL"
            state = "conditional"
        else:
            reason = BARRIER_TAG_UNRECOGNIZED
            state = "unknown"
        trace.append(DecisionStep(tag, value, "selected", reason))
        return _decision(mode, direction, state, (reason,), evidence, tuple(trace))

    if not barrier:
        reason = BARRIER_UNKNOWN
        trace.append(DecisionStep("barrier", None, "missing", reason))
        return _decision(mode, direction, "unknown", (reason,), evidence, tuple(trace))

    if barrier in BLOCKING_BARRIERS:
        reason = BARRIER_BLOCKS
        state = "prohibited"
        outcome = "blocked"
    elif barrier in GATED_BARRIERS:
        if has_valid_entrance:
            reason = BARRIER_ENTRANCE_ALLOWED
            state = "allowed"
            outcome = "entrance"
        else:
            reason = BARRIER_REQUIRES_ENTRANCE
            state = "unknown"
            outcome = "requires_entrance"
    elif barrier in PARTIAL_BARRIERS:
        if mode == "foot":
            reason = BARRIER_FOOT_PASSABLE
            state = "allowed"
            outcome = "foot_passable"
        elif mode == "motorcar":
            reason = BARRIER_BLOCKS
            state = "prohibited"
            outcome = "blocked"
        else:
            reason = BARRIER_MODE_UNKNOWN
            state = "unknown"
            outcome = "mode_unknown"
    else:
        reason = BARRIER_UNKNOWN
        state = "unknown"
        outcome = "unknown"
    trace.append(DecisionStep("barrier", barrier, outcome, reason))
    return _decision(mode, direction, state, (reason,), evidence, tuple(trace))


def combine_barrier(access: AccessDecision, barrier: AccessDecision) -> AccessDecision:
    """Attach a barrier decision; barrier can only remove permission, never add it."""
    if barrier.state == "allowed":
        return access
    if access.state == "prohibited" or barrier.state == "prohibited":
        return AccessDecision(
            access.mode,
            access.direction,
            "prohibited",
            barrier.reason_codes + access.reason_codes
            if barrier.state == "prohibited"
            else access.reason_codes + barrier.reason_codes,
            access.evidence + barrier.evidence,
            access.trace + barrier.trace,
        )
    if barrier.state == "conditional":
        state = "conditional"
        reasons = barrier.reason_codes + access.reason_codes
    elif access.state == "conditional":
        state = "conditional"
        reasons = access.reason_codes + barrier.reason_codes
    else:  # barrier unknown: never turns an allowed edge into allowed
        if access.state == "allowed":
            state = "unknown"
            reasons = barrier.reason_codes + access.reason_codes
        else:
            state = access.state
            reasons = access.reason_codes + barrier.reason_codes
    return AccessDecision(
        access.mode,
        access.direction,
        state,
        reasons,
        access.evidence + barrier.evidence,
        access.trace + barrier.trace,
    )


def _apply_oneway(
    tags: Mapping[str, str],
    mode: str,
    direction: str,
    state: str,
    trace: list[DecisionStep],
) -> tuple[str, str | None]:
    if state not in ("allowed", "conditional"):
        return state, None
    tag = _oneway_tag(tags, mode)
    if tag is None:
        return state, None
    value = "yes" if tag == "junction=roundabout" else tags.get(tag, "")
    if value in ONEWAY_FORWARD:
        allowed_direction = "forward"
    elif value in ONEWAY_BACKWARD:
        allowed_direction = "backward"
    elif value in ONEWAY_BOTH:
        return state, None
    else:
        reason = ONEWAY_UNRECOGNIZED
        trace.append(DecisionStep(tag, value, "unrecognized", reason))
        return "unknown", reason
    if allowed_direction != direction:
        reason = ONEWAY_BLOCKS_DIRECTION
        trace.append(DecisionStep(tag, value, "blocked", reason))
        return "prohibited", reason
    trace.append(DecisionStep(tag, value, "permits_direction", f"{tag.upper()}_PERMITS"))
    return state, None


def _oneway_tag(tags: Mapping[str, str], mode: str) -> str | None:
    if mode == "foot":
        return "oneway:foot" if tags.get("oneway:foot", "") else None
    candidates = (
        f"oneway:{mode}",
        "oneway:motor_vehicle",
        "oneway",
    )
    for tag in candidates:
        if tags.get(tag, "") != "":
            return tag
    if tags.get("junction") == "roundabout":
        return "junction=roundabout"
    return None


def _gate_unverified(decision: AccessDecision) -> AccessDecision:
    if decision.state != "allowed":
        return decision
    return AccessDecision(
        decision.mode,
        decision.direction,
        "unknown",
        (EVIDENCE_UNVERIFIED,) + decision.reason_codes,
        decision.evidence,
        decision.trace + (DecisionStep(None, None, "evidence_unverified", EVIDENCE_UNVERIFIED),),
    )


def _classify_access_value(value: str) -> str:
    text = value.strip().lower()
    if text in ALLOWED_VALUES:
        return "allowed"
    if text in PROHIBITED_VALUES:
        return "prohibited"
    if text in CONDITIONAL_VALUES:
        return "conditional"
    return "unrecognized"


def _collect_evidence(tags: Mapping[str, str], mode: str) -> tuple[tuple[str, str], ...]:
    keys = {
        "highway",
        "provenance_status",
        "area",
        "oneway",
        "oneway:foot",
        "oneway:motor_vehicle",
        "oneway:motorcycle",
        "oneway:motorcar",
        "junction",
        *MODE_TAGS[mode],
        *CONDITIONAL_TAGS[mode],
    }
    return tuple((key, tags[key]) for key in sorted(keys) if tags.get(key, ""))


def _normalize_tags(tags: Mapping[str, str]) -> dict[str, str]:
    return {str(key): str(value).strip() for key, value in tags.items() if value is not None}


def _decision(
    mode: str,
    direction: str,
    state: str,
    reason_codes: tuple[str, ...],
    evidence: tuple[tuple[str, str], ...],
    trace: tuple[DecisionStep, ...],
) -> AccessDecision:
    if state not in ACCESS_STATES:
        raise ValueError(f"invalid access state {state!r}")
    return AccessDecision(mode, direction, state, reason_codes, evidence, trace)


def _check_mode(mode: str) -> None:
    if mode not in MODES:
        raise ValueError(f"unsupported mode {mode!r}; expected one of {MODES}")


def _check_direction(direction: str) -> None:
    if direction not in DIRECTIONS:
        raise ValueError(f"unsupported direction {direction!r}; expected one of {DIRECTIONS}")
