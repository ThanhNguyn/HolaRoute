"""Validate Phase 2 GIS records against the shared JSON schema.

The repository does not depend on ``jsonschema``; this module implements the
small Draft 2020-12 subset used by ``docs/architecture/schemas/gis.schema.json``
and adds geometry checks that JSON Schema cannot express (closed rings,
self-intersection, duplicate consecutive vertices).
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "docs/architecture/schemas/gis.schema.json"


class SchemaError(ValueError):
    """Raised when a raw/normalized feature violates the Phase 2 schema."""


def validate_record(record: dict[str, Any], definition: str = "normalizedFeature") -> None:
    """Validate a raw or normalized feature, including its usable geometry."""
    schema = _schema()
    errors = _validate(record, {"$ref": f"#/$defs/{definition}"}, schema, "$")
    if errors:
        raise SchemaError("; ".join(errors[:8]))
    if isinstance(record.get("geometry"), dict):
        issues = geometry_issues(record["geometry"])
        if issues:
            raise SchemaError("; ".join(issues[:8]))


def geometry_issues(geometry: dict[str, Any]) -> list[str]:
    """Return semantic geometry problems that a JSON schema cannot detect."""
    issues: list[str] = []
    kind = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if kind == "Point":
        issues.extend(_position_issues(coordinates, "geometry.coordinates"))
    elif kind == "LineString":
        issues.extend(_line_issues(coordinates, "geometry.coordinates"))
    elif kind == "MultiLineString":
        for index, line in enumerate(coordinates or []):
            issues.extend(_line_issues(line, f"geometry.coordinates[{index}]"))
    elif kind == "Polygon":
        for index, ring in enumerate(coordinates or []):
            issues.extend(_ring_issues(ring, f"geometry.coordinates[{index}]"))
    elif kind == "MultiPolygon":
        for polygon_index, polygon in enumerate(coordinates or []):
            for ring_index, ring in enumerate(polygon):
                issues.extend(
                    _ring_issues(ring, f"geometry.coordinates[{polygon_index}][{ring_index}]")
                )
    return issues


def _schema() -> dict[str, Any]:
    with SCHEMA_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def _validate(
    instance: Any, schema: dict[str, Any], root: dict[str, Any], path: str
) -> list[str]:
    if "$ref" in schema:
        target: Any = root
        for part in schema["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        return _validate(instance, target, root, path)

    if "oneOf" in schema:
        matches = [candidate for candidate in schema["oneOf"] if not _validate(instance, candidate, root, path)]
        if len(matches) == 1:
            return []
        return [f"{path}: must match exactly one geometry type (matched {len(matches)})"]

    errors: list[str] = []
    expected = schema.get("type")
    if expected is not None:
        types = expected if isinstance(expected, list) else [expected]
        if not any(_is_type(instance, item) for item in types):
            return [f"{path}: expected {'/'.join(types)}, got {type(instance).__name__}"]

    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: expected {schema['const']!r}")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: value {instance!r} is not in the allowed enum")

    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing required field {key!r}")
        properties = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        for key, value in instance.items():
            if key in properties:
                errors.extend(_validate(value, properties[key], root, f"{path}.{key}"))
            elif additional is False:
                errors.append(f"{path}: unexpected field {key!r}")
            elif isinstance(additional, dict):
                errors.extend(_validate(value, additional, root, f"{path}.{key}"))

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: expected at least {schema['minItems']} items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: expected at most {schema['maxItems']} items")
        if "items" in schema:
            for index, item in enumerate(instance):
                errors.extend(_validate(item, schema["items"], root, f"{path}[{index}]"))

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: expected at least {schema['minLength']} characters")
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            errors.append(f"{path}: {instance!r} does not match {schema['pattern']}")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: {instance} is below {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path}: {instance} is above {schema['maximum']}")

    return errors


def _is_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    if expected == "null":
        return value is None
    return False


def _position_issues(position: Any, path: str) -> list[str]:
    if not isinstance(position, list) or len(position) < 2:
        return [f"{path}: position must have at least lon/lat"]
    lon, lat = position[0], position[1]
    if not all(isinstance(value, (int, float)) and math.isfinite(value) for value in position):
        return [f"{path}: coordinates must be finite numbers"]
    if not -180.0 <= lon <= 180.0 or not -90.0 <= lat <= 90.0:
        return [f"{path}: lon/lat outside WGS84 range"]
    return []


def _line_issues(line: Any, path: str) -> list[str]:
    if not isinstance(line, list) or len(line) < 2:
        return [f"{path}: LineString needs at least 2 positions"]
    issues: list[str] = []
    for index, position in enumerate(line):
        issues.extend(_position_issues(position, f"{path}[{index}]"))
    if issues:
        return issues
    points = [tuple(position[:2]) for position in line]
    if len(set(points)) < 2:
        issues.append(f"{path}: LineString has zero length")
    if any(a == b for a, b in zip(points, points[1:])):
        issues.append(f"{path}: LineString repeats consecutive positions")
    return issues


def _ring_issues(ring: Any, path: str) -> list[str]:
    if not isinstance(ring, list) or len(ring) < 4:
        return [f"{path}: LinearRing needs at least 4 positions"]
    issues: list[str] = []
    for index, position in enumerate(ring):
        issues.extend(_position_issues(position, f"{path}[{index}]"))
    if issues:
        return issues
    points = [tuple(position[:2]) for position in ring]
    if points[0] != points[-1]:
        issues.append(f"{path}: LinearRing is not closed")
    if len(set(points[:-1])) < 3:
        issues.append(f"{path}: LinearRing needs at least 3 distinct vertices")
    if _signed_area(points) == 0:
        issues.append(f"{path}: LinearRing has zero area")
    if _ring_self_intersects(points):
        issues.append(f"{path}: LinearRing self-intersects")
    return issues


def _signed_area(points: list[tuple[float, float]]) -> float:
    return sum(
        points[index][0] * points[index + 1][1] - points[index + 1][0] * points[index][1]
        for index in range(len(points) - 1)
    ) / 2.0


def _ring_self_intersects(points: list[tuple[float, float]]) -> bool:
    segments = list(zip(points, points[1:]))
    last = len(segments) - 1
    for i in range(len(segments)):
        for j in range(i + 1, len(segments)):
            if j == i + 1 or (i == 0 and j == last):
                continue
            if _segments_intersect(segments[i], segments[j]):
                return True
    return False


def _segments_intersect(
    first: tuple[tuple[float, float], tuple[float, float]],
    second: tuple[tuple[float, float], tuple[float, float]],
) -> bool:
    a, b = first
    c, d = second

    def cross(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    def on_segment(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> bool:
        return (
            min(p[0], r[0]) <= q[0] <= max(p[0], r[0])
            and min(p[1], r[1]) <= q[1] <= max(p[1], r[1])
        )

    d1, d2 = cross(c, d, a), cross(c, d, b)
    d3, d4 = cross(a, b, c), cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return True
    return (
        (d1 == 0 and on_segment(c, a, d))
        or (d2 == 0 and on_segment(c, b, d))
        or (d3 == 0 and on_segment(a, c, b))
        or (d4 == 0 and on_segment(a, d, b))
    )
