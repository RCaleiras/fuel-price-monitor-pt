"""Build site/borders-data.js: the district borders drawn under the stations on the dashboard map.

Run by hand, only when the official borders change (CAOP has one edition a year):
    python -m src.build_borders
Source: CAOP 2025, Direcao-Geral do Territorio, CC BY 4.0. The original has 400,000 points (66 MB); the map needs a few
thousand. Each border between two districts is stored once and simplified once, so neighbours never overlap or drift apart.
"""
from __future__ import annotations

import json
import logging
import math
from collections import defaultdict
from pathlib import Path

import requests

SOURCE_URL = "https://ogcapi.dgterritorio.gov.pt/collections/distritos/items"
OUTPUT = Path("site/borders-data.js")
N_DISTRICTS = 18
TOLERANCE_DEG = 0.0015  # about 150 m: under one pixel for the country, one or two for a district
MIN_RING_DEG2 = 0.00005  # about 0.5 km2: drops the hundreds of rocks along the coast
SCALE = 10_000  # coordinates are stored as whole numbers of 1/10,000 degree (about 10 m)
TIMEOUT_S = 120
LON_SHRINK = math.cos(math.radians(39.6))  # a degree of longitude is shorter than one of latitude at this latitude

log = logging.getLogger(__name__)
Point = tuple[float, float]


def ring_area(ring: list[Point]) -> float:
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))) / 2


def simplify(line: list[Point], tolerance: float) -> list[Point]:
    """Douglas-Peucker: keep only the points further than `tolerance` from the line drawn without them."""
    keep, stack = {0, len(line) - 1}, [(0, len(line) - 1)]
    while stack:
        start, end = stack.pop()
        (ax, ay), (bx, by) = line[start], line[end]
        dx, dy = (bx - ax) * LON_SHRINK, by - ay
        length2 = dx * dx + dy * dy
        worst, worst_at = tolerance, None
        for i in range(start + 1, end):
            px, py = (line[i][0] - ax) * LON_SHRINK, line[i][1] - ay
            t = max(0.0, min(1.0, (px * dx + py * dy) / length2)) if length2 else 0.0
            distance = math.hypot(px - t * dx, py - t * dy)
            if distance > worst:
                worst, worst_at = distance, i
        if worst_at is not None:
            keep.add(worst_at)
            stack += [(start, worst_at), (worst_at, end)]
    return [line[i] for i in sorted(keep)]


def build_borders(features: list[dict], tolerance: float = TOLERANCE_DEG, min_ring_deg2: float = MIN_RING_DEG2):
    """GeoJSON districts -> (names, arcs); an arc is [positions of its one or two districts, [lon, lat, lon, lat, ...]]."""
    names = sorted(f["properties"]["distrito"] for f in features)
    owners: dict[frozenset, set[int]] = defaultdict(set)
    for feature in features:
        position = names.index(feature["properties"]["distrito"])
        for polygon in feature["geometry"]["coordinates"]:
            for raw in polygon:
                ring = [tuple(p[:2]) for p in raw]
                if ring_area(ring) < min_ring_deg2:
                    continue
                for a, b in zip(ring, ring[1:]):
                    if a != b:
                        owners[frozenset((a, b))].add(position)
    return names, [[list(who), flatten(simplify(line, tolerance))] for who, line in trace_arcs(owners)]


def trace_arcs(owners: dict[frozenset, set[int]]):
    """Join the segments into lines that run between the points where the districts on either side change."""
    neighbours: dict[tuple, dict[Point, list[Point]]] = defaultdict(lambda: defaultdict(list))
    degree: dict[Point, int] = defaultdict(int)
    for segment, who in owners.items():
        a, b = segment
        key = tuple(sorted(who))
        neighbours[key][a].append(b)
        neighbours[key][b].append(a)
        degree[a] += 1
        degree[b] += 1
    for key in sorted(neighbours):
        graph, used = neighbours[key], set()

        def passes_through(point: Point, graph=graph) -> bool:
            """The line goes on: two segments meet here and both have the same districts beside them."""
            return degree[point] == 2 and len(graph[point]) == 2

        # lines with two ends first; what is left are closed rings, which can start anywhere
        for start in sorted(graph, key=lambda p: (passes_through(p), p)):
            for following in graph[start]:
                if frozenset((start, following)) in used:
                    continue
                line, here = [start, following], following
                used.add(frozenset(line))
                while passes_through(here) and here != start:
                    here = next(p for p in graph[here] if p != line[-2])
                    used.add(frozenset((line[-1], here)))
                    line.append(here)
                yield key, line


def flatten(line: list[Point]) -> list[int]:
    return [round(value * SCALE) for point in line for value in point]


def check_features(features: list[dict]) -> None:
    if len({f["properties"]["distrito"] for f in features}) != N_DISTRICTS:
        raise ValueError(f"expected {N_DISTRICTS} districts, got {len(features)}")


def to_module(names: list[str], arcs: list) -> str:
    compact = {"ensure_ascii": False, "separators": (",", ":")}
    return ("// Generated by src/build_borders.py. Do not edit by hand.\n"
            "// District borders of mainland Portugal, simplified from CAOP 2025, Direção-Geral do Território (CC BY 4.0).\n"
            "// ARCS: [positions in DISTRICTS of the one (coast, Spain) or two districts, [lon, lat, ...] in 1/10,000 degree].\n"
            f"export const DISTRICTS = {json.dumps(names, **compact)};\n"
            f"export const ARCS = {json.dumps(arcs, **compact)};\n")


def main() -> None:  # pragma: no cover - network and file only
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    response = requests.get(SOURCE_URL, params={"f": "json", "limit": 50}, timeout=TIMEOUT_S)
    response.raise_for_status()
    features = response.json()["features"]
    check_features(features)
    names, arcs = build_borders(features)
    OUTPUT.write_text(to_module(names, arcs), encoding="utf-8", newline="\n")
    log.info("wrote %s: %d lines, %d points", OUTPUT, len(arcs), sum(len(a[1]) // 2 for a in arcs))


if __name__ == "__main__":  # pragma: no cover
    main()
