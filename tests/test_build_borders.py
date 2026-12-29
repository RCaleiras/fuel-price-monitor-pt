"""Tests for src/build_borders.py (district borders of the dashboard map)."""
import json

import pytest

from src import build_borders as bb


def district(name, *rings):
    return {"properties": {"distrito": name}, "geometry": {"type": "MultiPolygon", "coordinates": [[r] for r in rings]}}


# two squares side by side; the shared side has an extra point that is almost on the line
WEST = [[0, 0], [1, 0], [1.00001, 0.5], [1, 1], [0, 1], [0, 0]]
EAST = [[1, 0], [2, 0], [2, 1], [1, 1], [1.00001, 0.5], [1, 0]]


def borders(*features, **kwargs):
    return bb.build_borders(list(features), **{"tolerance": 0.001, "min_ring_deg2": 0.0, **kwargs})


def test_a_shared_border_is_stored_once_with_both_districts():
    names, arcs = borders(district("West", WEST), district("East", EAST))
    assert names == ["East", "West"]
    shared = [a for a in arcs if len(a[0]) == 2]
    assert [a[0] for a in shared] == [[0, 1]]
    assert sorted(len(a[0]) for a in arcs) == [1, 1, 2]


def test_points_closer_to_the_line_than_the_tolerance_are_dropped_and_real_corners_are_kept():
    _, arcs = borders(district("West", WEST), district("East", EAST))
    shared = next(a for a in arcs if len(a[0]) == 2)
    assert sorted([shared[1][:2], shared[1][2:]]) == [[10000, 0], [10000, 10000]]
    corners = {tuple(a[1][i:i + 2]) for a in arcs for i in range(0, len(a[1]), 2)}
    assert {(0, 0), (0, 10000), (20000, 0), (20000, 10000)} <= corners


def test_a_line_ends_where_the_districts_beside_it_change_even_with_only_two_segments_there():
    # West's triangle meets the shared line only at its ends, where one segment has one owner and the next has two
    a, b, c = (0.0, 0.0), (1.0, 0.0), (0.0, 1.0)
    owners = {frozenset((a, b)): {0, 1}, frozenset((b, c)): {0}, frozenset((c, a)): {0}}
    lines = dict(bb.trace_arcs(owners))
    assert {frozenset(lines[(0, 1)]), frozenset(lines[(0,)])} == {frozenset((a, b)), frozenset((a, b, c))}
    assert set((lines[(0,)][0], lines[(0,)][-1])) == {a, b}


def test_an_island_stays_a_closed_line_and_a_tiny_one_is_left_out():
    islet = [[5, 5], [5.001, 5], [5.001, 5.001], [5, 5.001], [5, 5]]
    _, arcs = borders(district("West", WEST, islet), min_ring_deg2=0.01)
    assert len(arcs) == 1
    assert arcs[0][1][:2] == arcs[0][1][-2:]


def test_a_district_without_a_shape_stops_the_build():
    with pytest.raises(ValueError, match="18 districts"):
        bb.check_features([district("West", WEST)])


def test_the_module_text_is_plain_data_the_site_can_import():
    text = bb.to_module(["A"], [[[0], [1, 2, 3, 4]]])
    assert "CC BY 4.0" in text
    assert json.loads(text.split("export const ARCS = ")[1].rstrip(";\n")) == [[[0], [1, 2, 3, 4]]]
