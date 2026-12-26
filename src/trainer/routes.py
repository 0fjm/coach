"""Local GPX storage and workout matching."""

from __future__ import annotations

import hashlib
import math
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from xml.etree import ElementTree as ET

MAX_GPX_BYTES = 16 * 1024 * 1024
EARTH_RADIUS_KM = 6371.0088


class RouteError(ValueError):
    pass


class _GPXTree(ET.TreeBuilder):
    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise RouteError("GPX document type declarations are unsupported.")


@dataclass(frozen=True)
class Point:
    lat: float
    lon: float
    elevation_m: float | None = None

    def __post_init__(self) -> None:
        if not (-90 <= self.lat <= 90 and -180 <= self.lon <= 180):
            raise RouteError("Invalid GPX or start coordinates.")

    def coordinates(self) -> dict:
        return {"lat": self.lat, "lon": self.lon}


def distance_km(a: Point, b: Point) -> float:
    lat_a, lat_b = math.radians(a.lat), math.radians(b.lat)
    dlat = lat_b - lat_a
    dlon = math.radians(b.lon - a.lon)
    haversine = math.sin(dlat / 2) ** 2 + math.cos(lat_a) * math.cos(lat_b) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, haversine)))


@dataclass(frozen=True)
class Route:
    id: str
    name: str | None
    segments: tuple[tuple[Point, ...], ...]

    def summary(self) -> dict:
        distance = elevation_distance = ascent = 0.0
        for segment in self.segments:
            elevations = [point.elevation_m for point in segment]
            smoothed = elevations.copy()
            for index in range(1, len(elevations) - 1):
                window = elevations[index - 1:index + 2]
                if all(value is not None for value in window):
                    smoothed[index] = median(window)
            for index, (a, b) in enumerate(zip(segment, segment[1:])):
                length = distance_km(a, b)
                distance += length
                start_elevation, end_elevation = smoothed[index:index + 2]
                if start_elevation is not None and end_elevation is not None and length > 0:
                    elevation_distance += length
                    ascent += max(0.0, end_elevation - start_elevation)

        start, finish = self.segments[0][0], self.segments[-1][-1]
        gaps = [
            distance_km(before[-1], after[0])
            for before, after in zip(self.segments, self.segments[1:])
        ]
        return {
            "id": self.id,
            "name": self.name,
            "source": "gpx",
            "start": start.coordinates(),
            "finish": finish.coordinates(),
            "start_to_finish_km": distance_km(start, finish),
            "segment_count": len(self.segments),
            "segment_gap_km": gaps,
            "distance_km": distance,
            "ascent_m": ascent if elevation_distance else None,
            "elevation_coverage": elevation_distance / distance if distance else 0.0,
            "surface_coverage": 0.0,
        }


def _read_gpx(path: Path) -> bytes:
    with path.open("rb") as file:
        data = file.read(MAX_GPX_BYTES + 1)
    if len(data) > MAX_GPX_BYTES:
        raise RouteError("GPX exceeds the 16 MiB size limit.")
    return data


def _parse_gpx(data: bytes) -> Route:
    try:
        root = ET.fromstring(data, parser=ET.XMLParser(target=_GPXTree()))
    except (ET.ParseError, LookupError) as exc:
        raise RouteError("Malformed GPX XML.") from exc

    namespace, _, local_name = root.tag.rpartition("}")
    if local_name != "gpx" or namespace not in ("", "{http://www.topografix.com/GPX/1/0", "{http://www.topografix.com/GPX/1/1"):
        raise RouteError("Expected a GPX 1.0 or 1.1 document.")
    prefix = namespace + "}" if namespace else ""
    tracks = root.findall(f"{prefix}trk")
    routes = root.findall(f"{prefix}rte")
    if len(tracks) + len(routes) != 1:
        raise RouteError("Expected exactly one track or route in the GPX file.")

    if tracks:
        entry = tracks[0]
        groups = [segment.findall(f"{prefix}trkpt") for segment in entry.findall(f"{prefix}trkseg")]
    else:
        entry = routes[0]
        groups = [entry.findall(f"{prefix}rtept")]

    segments = []
    for group in groups:
        points = []
        for element in group:
            elevation = element.findtext(f"{prefix}ele")
            try:
                height = float(elevation) if elevation is not None else None
                if height is not None and not math.isfinite(height):
                    raise ValueError
                points.append(Point(float(element.attrib["lat"]), float(element.attrib["lon"]), height))
            except (KeyError, ValueError) as exc:
                raise RouteError("GPX contains an invalid point.") from exc
        if points:
            segments.append(tuple(points))
    if not any(a.coordinates() != b.coordinates() for segment in segments for a, b in zip(segment, segment[1:])):
        raise RouteError("GPX needs at least two distinct points in one segment.")
    name = entry.findtext(f"{prefix}name", "").strip()[:200]
    return Route(hashlib.sha256(data).hexdigest(), name or None, tuple(segments))


def _route_path(directory: Path, route_id: str) -> Path:
    if re.fullmatch(r"[a-f0-9]{64}", route_id) is None:
        raise RouteError("Expected a route ID from import or list_routes.")
    path = directory / f"{route_id}.gpx"
    if not path.is_file() or path.is_symlink():
        raise RouteError("Route not found.")
    return path


def import_route(directory: Path, source: Path) -> dict:
    data = _read_gpx(source)
    route = _parse_gpx(data)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    destination = directory / f"{route.id}.gpx"
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(data)
            file.close()
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
    return route.summary()


def export_route(directory: Path, route_id: str, destination: Path) -> None:
    data = _read_gpx(_route_path(directory, route_id))
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(data)
            file.close()
            os.link(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)


def get_route(directory: Path, route_id: str) -> dict:
    return _parse_gpx(_read_gpx(_route_path(directory, route_id))).summary()


def _route_ids(directory: Path) -> list[str]:
    return sorted(
        path.stem for path in directory.glob("*.gpx")
        if re.fullmatch(r"[a-f0-9]{64}", path.stem) and path.is_file() and not path.is_symlink()
    )


def list_routes(directory: Path, offset: int = 0, limit: int = 20) -> dict:
    if offset < 0 or not 1 <= limit <= 50:
        raise RouteError("Use a nonnegative offset and a limit between 1 and 50.")
    ids = _route_ids(directory)
    return {
        "routes": [get_route(directory, route_id) for route_id in ids[offset:offset + limit]],
        "next_offset": offset + limit if offset + limit < len(ids) else None,
    }


def suggest_training_routes(
    directory: Path,
    target_minutes: float,
    moving_speed_kmh: float,
    start: tuple[float, float] | None = None,
    max_start_distance_km: float = 2,
    duration_tolerance_minutes: float = 15,
    loop: bool | None = None,
    max_ascent_m: float | None = None,
    paved_only: bool = False,
) -> dict:
    if not 0 < target_minutes <= 10080 or not 1 <= moving_speed_kmh <= 100:
        raise RouteError("Use a positive target up to 10080 minutes and a moving speed between 1 and 100 km/h.")
    if not 0 <= duration_tolerance_minutes <= 10080 or not 0 <= max_start_distance_km <= 100:
        raise RouteError("Invalid duration tolerance or start distance.")
    if max_ascent_m is not None and (not math.isfinite(max_ascent_m) or max_ascent_m < 0):
        raise RouteError("Maximum ascent must be finite and nonnegative.")
    start_point = Point(*start) if start is not None else None
    candidates = []
    for route_id in _route_ids(directory):
        route = get_route(directory, route_id)
        minutes = route["distance_km"] * 60 / moving_speed_kmh
        start_distance = distance_km(start_point, Point(**route["start"])) if start_point else None
        reasons = []
        if any(gap > 0 for gap in route["segment_gap_km"]):
            reasons.append("The track has gaps. Its moving time covers only recorded segments.")
        if abs(minutes - target_minutes) > duration_tolerance_minutes:
            reasons.append("Estimated moving time is outside the requested duration range.")
        if start_distance is not None and start_distance > max_start_distance_km:
            reasons.append("The route start is outside the requested radius.")
        if loop is not None and (route["start_to_finish_km"] <= 0.25) != loop:
            reasons.append("The start and finish do not match the requested route form.")
        if max_ascent_m is not None:
            if route["elevation_coverage"] < 1:
                reasons.append("Elevation coverage is incomplete.")
            elif route["ascent_m"] > max_ascent_m:
                reasons.append("Estimated ascent exceeds the requested maximum.")
        if paved_only:
            reasons.append("Paved surface could not be verified from GPX.")
        candidates.append({
            **route,
            "matches": not reasons,
            "reasons": reasons,
            "start_distance_km": start_distance,
            "moving_minutes": minutes,
            "moving_minutes_range": [minutes / 1.15, minutes / 0.85],
        })

    candidates.sort(key=lambda route: (
        not route["matches"],
        abs(route["moving_minutes"] - target_minutes),
        route["start_distance_km"] or 0,
    ))
    return {
        "candidates": candidates[:10],
        "matching_count": sum(route["matches"] for route in candidates),
        "route_count": len(candidates),
        "assumptions": [
            "The supplied average moving speed applies across the route. The range varies it by ±15%.",
            "Time excludes stops and travel to the route start. Start proximity is straight-line distance.",
            "A loop has start and finish within 250 m of each other.",
        ],
    }
