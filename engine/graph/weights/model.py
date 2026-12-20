"""Weight model for the three road modes and F5 time-dependent profiles.

Conventions:

- ``length_weight`` is metres on EPSG:32648, rounded to millimetres upstream.
- ``time_weight`` is estimated travel time in seconds using a documented speed
  profile. Speeds here are **uncalibrated model assumptions**, not measured or
  real-time traffic; the report and manifest carry that label.
- Objective chooses exactly one cost: ``shortest`` -> length, ``fastest`` -> time.
- F5 time-dependent profiles are piecewise-linear multiplicative factors on the
  base travel time. FIFO is checked analytically on each linear segment, so no
  sampling grid can hide a violation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

MODES = ("foot", "motorcycle", "motorcar")
OBJECTIVES = ("shortest", "fastest")
SECONDS_PER_DAY = 86_400.0
ASSUMPTION_LABEL = (
    "HolaRoute phase-3 model assumption v1 — uncalibrated planning value; "
    "not measured speed and not real-time traffic"
)


def _positive_finite(value: float) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def _non_negative_finite(value: float) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


@dataclass(frozen=True, slots=True)
class SpeedProfile:
    mode: str
    profile_version: str
    base_speed_kmh: float
    source: str

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"unsupported mode {self.mode!r}")
        if not _positive_finite(self.base_speed_kmh):
            raise ValueError("base_speed_kmh must be finite and positive")
        if not self.profile_version.strip() or not self.source.strip():
            raise ValueError("profile_version and source are required")

    @property
    def base_speed_mps(self) -> float:
        return self.base_speed_kmh / 3.6


SPEED_PROFILES: dict[str, SpeedProfile] = {
    "foot": SpeedProfile("foot", "speed-v1", 4.5, ASSUMPTION_LABEL),
    "motorcycle": SpeedProfile("motorcycle", "speed-v1", 30.0, ASSUMPTION_LABEL),
    "motorcar": SpeedProfile("motorcar", "speed-v1", 25.0, ASSUMPTION_LABEL),
}


@dataclass(frozen=True, slots=True)
class EdgeWeights:
    edge_id: str
    length_weight: float
    time_weight: float
    speed_kmh_used: float
    speed_source: str
    maxspeed_cap_kmh: float | None = None

    def __post_init__(self) -> None:
        if not _non_negative_finite(self.length_weight):
            raise ValueError("length_weight must be finite and non-negative")
        if not _non_negative_finite(self.time_weight):
            raise ValueError("time_weight must be finite and non-negative")
        if not _positive_finite(self.speed_kmh_used):
            raise ValueError("speed_kmh_used must be finite and positive")

    def objective_weight(self, objective: str) -> float:
        return objective_weight(self, objective)


def objective_weight(weights: EdgeWeights, objective: str) -> float:
    if objective == "shortest":
        return weights.length_weight
    if objective == "fastest":
        return weights.time_weight
    raise ValueError(f"unsupported objective {objective!r}; expected {OBJECTIVES}")


def parse_maxspeed_kmh(value: str | None) -> float | None:
    """Parse a simple OSM maxspeed value (km/h). Unsupported formats return None."""
    if value is None:
        return None
    text = value.strip().lower()
    if not text:
        return None
    if text.endswith("km/h"):
        text = text[: -len("km/h")].strip()
    elif text.endswith("kmh"):
        text = text[: -len("kmh")].strip()
    elif text.endswith("mph") or " " in text:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def compute_edge_weights(
    edge_id: str,
    length_m: float,
    mode: str,
    *,
    maxspeed_tag: str | None = None,
    speed_profiles: dict[str, SpeedProfile] | None = None,
) -> EdgeWeights:
    """Compute length and estimated time weight separately for one edge and mode."""
    if not _non_negative_finite(length_m):
        raise ValueError("length_m must be finite and non-negative")
    if mode not in MODES:
        raise ValueError(f"unsupported mode {mode!r}")
    profiles = speed_profiles or SPEED_PROFILES
    profile = profiles[mode]
    speed_kmh = profile.base_speed_kmh
    cap = parse_maxspeed_kmh(maxspeed_tag)
    if cap is not None and cap < speed_kmh:
        speed_kmh = cap
    speed_mps = speed_kmh / 3.6
    time_s = round(length_m / speed_mps, 3)
    return EdgeWeights(
        edge_id=edge_id,
        length_weight=round(length_m, 3),
        time_weight=time_s,
        speed_kmh_used=speed_kmh,
        speed_source=profile.source,
        maxspeed_cap_kmh=cap,
    )


@dataclass(frozen=True, slots=True)
class TimeProfile:
    profile_id: str
    mode: str
    breakpoints: tuple[tuple[float, float], ...]
    source: str
    base_profile: SpeedProfile | None = None

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"unsupported mode {self.mode!r}")
        if not self.profile_id.strip() or not self.source.strip():
            raise ValueError("profile_id and source are required")
        if not self.breakpoints:
            raise ValueError("time profile needs at least one breakpoint")
        times = []
        for point in self.breakpoints:
            if len(point) != 2:
                raise ValueError("breakpoint must be (seconds, factor)")
            seconds, factor = point
            if not _non_negative_finite(seconds) or seconds >= SECONDS_PER_DAY:
                raise ValueError("breakpoint seconds must be in [0, 86400)")
            if not _positive_finite(factor):
                raise ValueError("breakpoint factor must be finite and positive")
            times.append(seconds)
        if any(left >= right for left, right in zip(times, times[1:])):
            raise ValueError("breakpoints must be strictly increasing by seconds")

    def factor_at(self, departure_sec: float) -> float:
        """Piecewise-linear periodic factor, continuous across day wrap."""
        if not math.isfinite(departure_sec):
            raise ValueError("departure_sec must be finite")
        points = self.breakpoints
        if len(points) == 1:
            return points[0][1]
        t = departure_sec % SECONDS_PER_DAY
        for index, (start, value) in enumerate(points):
            end, end_value = (
                points[index + 1] if index + 1 < len(points) else (points[0][0] + SECONDS_PER_DAY, points[0][1])
            )
            probe = t if t >= start else t + SECONDS_PER_DAY
            if start <= probe <= end:
                span = end - start
                return value + (end_value - value) * (probe - start) / span
        # Numerical fallback: t in [0, first start) -> covered by last interval probe.
        return points[-1][1]

    def base_time_s(self, length_m: float, mode: str | None = None) -> float:
        if not _non_negative_finite(length_m):
            raise ValueError("length_m must be finite and non-negative")
        profile = self.base_profile or SPEED_PROFILES[mode or self.mode]
        return length_m / profile.base_speed_mps

    def travel_time_s(self, length_m: float, departure_sec: float) -> float:
        return self.base_time_s(length_m) * self.factor_at(departure_sec)

    def arrival_time_s(self, length_m: float, departure_sec: float) -> float:
        return departure_sec + self.travel_time_s(length_m, departure_sec)


@dataclass(frozen=True, slots=True)
class FifoViolation:
    segment_start_s: float
    segment_end_s: float
    factor_start: float
    factor_end: float
    base_time_s: float
    arrival_drop_s: float

    def to_dict(self) -> dict[str, float]:
        return {
            "segment_start_s": self.segment_start_s,
            "segment_end_s": self.segment_end_s,
            "factor_start": self.factor_start,
            "factor_end": self.factor_end,
            "base_time_s": self.base_time_s,
            "arrival_drop_s": self.arrival_drop_s,
        }


@dataclass(frozen=True, slots=True)
class FifoReport:
    profile_id: str
    length_m: float
    base_time_s: float
    valid: bool
    violations: tuple[FifoViolation, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "profile_id": self.profile_id,
            "length_m": self.length_m,
            "base_time_s": self.base_time_s,
            "valid": self.valid,
            "violations": [violation.to_dict() for violation in self.violations],
        }


def check_fifo(profile: TimeProfile, length_m: float) -> FifoReport:
    """Analytically check A(t)=t+tau(t) is non-decreasing over the whole day."""
    base = profile.base_time_s(length_m)
    violations: list[FifoViolation] = []
    points = profile.breakpoints
    if len(points) > 1:
        for index, (start, value) in enumerate(points):
            if index + 1 < len(points):
                end, end_value = points[index + 1]
            else:
                end, end_value = points[0][0] + SECONDS_PER_DAY, points[0][1]
            span = end - start
            delta_travel = base * (end_value - value)
            # Slope of A(t) = 1 + delta_travel / span; non-negative <=> delta_travel >= -span.
            if delta_travel < -span:
                violations.append(
                    FifoViolation(
                        segment_start_s=start,
                        segment_end_s=end,
                        factor_start=value,
                        factor_end=end_value,
                        base_time_s=round(base, 3),
                        arrival_drop_s=round(-(span + delta_travel), 3),
                    )
                )
    return FifoReport(profile.profile_id, length_m, round(base, 3), not violations, tuple(violations))


def fifo_limit_report(
    profile: TimeProfile, lengths_m: Iterable[float]
) -> dict[str, object]:
    """Check FIFO for a list of edge lengths; include the worst valid base length."""
    reports = [check_fifo(profile, length) for length in lengths_m]
    violations = [report for report in reports if not report.valid]
    limit = _max_base_time_for_fifo(profile)
    return {
        "profile_id": profile.profile_id,
        "mode": profile.mode,
        "edges_checked": len(reports),
        "violations": len(violations),
        "valid": not violations,
        "max_base_time_s": None if limit is None else round(limit, 3),
        "first_violations": [report.to_dict() for report in violations[:3]],
    }


def _max_base_time_for_fifo(profile: TimeProfile) -> float | None:
    points = profile.breakpoints
    limit: float | None = None
    if len(points) <= 1:
        return None
    for index, (start, value) in enumerate(points):
        if index + 1 < len(points):
            end, end_value = points[index + 1]
        else:
            end, end_value = points[0][0] + SECONDS_PER_DAY, points[0][1]
        if end_value < value:
            candidate = (end - start) / (value - end_value)
            limit = candidate if limit is None else min(limit, candidate)
    return limit


_PEAK_MODEL = (
    (23_400.0, 1.0),   # 06:30 start
    (25_200.0, 1.35),  # 07:00 ramp to morning peak
    (32_400.0, 1.35),  # 09:00 morning peak end
    (34_200.0, 1.0),   # 09:30 ramp to off-peak
    (55_800.0, 1.0),   # 15:30 off-peak end
    (57_600.0, 1.35),  # 16:00 ramp to evening peak
    (66_600.0, 1.35),  # 18:30 evening peak end
    (68_400.0, 1.0),   # 19:00 ramp to night
)
_FLAT_MODEL = (
    (0.0, 1.0),
    (86_399.0, 1.0),
)
_TIME_SOURCE = (
    "HolaRoute phase-3 F5 profile hypothesis v1 (Q3 windows 06:30-09:00, "
    "15:30-18:30); factors are uncalibrated model assumptions, not measured congestion"
)

DEFAULT_TIME_PROFILES: dict[str, TimeProfile] = {
    "foot": TimeProfile("f5-foot-v1", "foot", _FLAT_MODEL, _TIME_SOURCE, SPEED_PROFILES["foot"]),
    "motorcycle": TimeProfile(
        "f5-motorcycle-v1", "motorcycle", _PEAK_MODEL, _TIME_SOURCE, SPEED_PROFILES["motorcycle"]
    ),
    "motorcar": TimeProfile(
        "f5-motorcar-v1", "motorcar", _PEAK_MODEL, _TIME_SOURCE, SPEED_PROFILES["motorcar"]
    ),
}


def default_time_profile(mode: str) -> TimeProfile:
    if mode not in DEFAULT_TIME_PROFILES:
        raise ValueError(f"unsupported mode {mode!r}")
    return DEFAULT_TIME_PROFILES[mode]
