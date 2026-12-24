"""Phase 5H: the OSM opening_hours parser; unknown is never closed."""

from coffee.scenarios.hours import is_open, parse


def test_simple_hours_parse_and_snapshots():
    h = parse("Mo-Fr 05:30-20:00; Sa 06:00-19:00; Su 07:00-18:00")
    assert is_open(h, "Tu", "06:30") and not is_open(h, "Su", "06:30") and is_open(h, "Su", "08:30")
    assert is_open(parse("24/7"), "Sa", "03:00")
    assert parse("Mo-Fr 06:00-14:00; Sa,Su off")["Sa"] == []


def test_unreadable_or_missing_is_unknown():
    assert parse("sunrise-sunset") is None and parse(None) is None
    assert is_open(None, "Tu", "06:30") is None
