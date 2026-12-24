"""Task 10 [D34, D39]: store lives, left truncation, relocations and closure bounds."""

from datetime import date

from coffee.history import License, build_lives, category_of, classify

SNAP = date(2026, 12, 22)


def lic(no, issued, first, last, status="Inactive", addr="1 main st|02108", name="Dunkin",
        expires=None, lat=42.35, lon=-71.06):  # fmt: skip
    return License(no, "Dunkin", name, addr, status, issued, first, last, expires, lat, lon)


def test_reissue_within_12_months_joins_and_13_months_splits():
    a = lic("A", date(2010, 1, 1), date(2010, 2, 1), date(2014, 6, 1))
    b = lic("B", date(2015, 5, 1), date(2015, 5, 2), date(2018, 1, 1))  # 11 months later
    c = lic("C", date(2019, 2, 2), date(2019, 3, 1), date(2020, 1, 1))  # 13 months later
    lives = build_lives([a, b, c], "split")
    assert [len(x.licenses) for x in lives] == [2, 1]


def test_2012_relicensing_pair_is_one_life():
    old = lic("OLD", date(2008, 3, 1), date(2008, 3, 5), date(2012, 1, 20))
    new = lic("NEW", date(2012, 2, 15), date(2011, 11, 1), date(2020, 1, 1))  # inspected first
    assert len(build_lives([old, new], "split")) == 1


def test_opening_uses_first_inspection_when_earlier_or_no_issue_date():
    assert lic("X", None, date(2011, 4, 1), date(2012, 1, 1)).opening == date(2011, 4, 1)
    assert lic("Y", date(2012, 2, 1), date(2011, 11, 1), date(2013, 1, 1)).opening == (
        date(2011, 11, 1))  # fmt: skip


def test_left_truncation_and_bounds():
    early = lic("E", None, date(2007, 3, 1), date(2015, 1, 1), expires=date(2016, 1, 1))
    row = classify(build_lives([early], "split"), SNAP, set(), {})[0]
    assert not row["opening_observed"] and row["entry_date"] == date(2007, 1, 1)
    assert row["event"] == "closed"  # still in the calendar-year counts
    assert row["closed_after"] == date(2015, 1, 1) and row["closed_by"] == date(2016, 1, 1)
    assert row["closed_after"] <= row["closed_by"]


def test_relocation_is_never_a_closure():
    gone = lic("G", date(2010, 1, 1), date(2010, 1, 5), date(2016, 3, 1))
    moved = lic("M", date(2016, 9, 1), date(2016, 9, 2), date(2026, 12, 1), "Active",
                addr="9 main st|02108", lat=42.3510)  # ~110 m away  # fmt: skip
    rows = classify(build_lives([gone, moved], "split"), SNAP, set(), {})
    assert {r["event"] for r in rows} == {"relocated", "censored"}


def test_recent_end_is_censored_and_standing_contradicts():
    recent = lic("R", date(2015, 1, 1), date(2015, 1, 2), date(2026, 6, 1))
    assert classify(build_lives([recent], "split"), SNAP, set(), {})[0]["event"] == "censored"
    old = lic("O", date(2015, 1, 1), date(2015, 1, 2), date(2019, 6, 1))
    row = classify(build_lives([old], "split"), SNAP, {("Dunkin", "1 main st|02108")}, {})[0]
    assert row["event"] == "contradicted"


def test_next_business_bounds_the_closure():
    old = lic("O", date(2012, 1, 1), date(2012, 1, 2), date(2018, 6, 1), expires=date(2019, 12, 31))
    nxt = {"1 main st|02108": [date(2012, 1, 1), date(2019, 3, 1)]}
    row = classify(build_lives([old], "split"), SNAP, set(), nxt)[0]
    assert row["closed_by"] == date(2019, 3, 1)


def test_category_by_name():
    assert category_of("DUNKIN DONUTS") == "Dunkin"
    assert category_of("Pavement Coffeehouse") == "other_coffee_first"
    assert category_of("Corner Cafe") is None  # a bare cafe is a lead only (D53)


def test_joined_reading_relocates_only_the_same_name():
    a = License(
        "A",
        "other_coffee_first",
        "bean bar",
        "1 main st|02108",
        "Inactive",
        date(2010, 1, 1),
        date(2010, 1, 2),
        date(2016, 3, 1),
        None,
        42.35,
        -71.06,
    )
    b = License(
        "B",
        "other_coffee_first",
        "cup shop",
        "9 main st|02108",
        "Active",
        date(2016, 9, 1),
        date(2016, 9, 2),
        date(2026, 12, 1),
        None,
        42.351,
        -71.06,
    )
    rows = classify(build_lives([a, b], "joined"), SNAP, set(), {})
    assert {r["event"] for r in rows} == {"closed", "censored"}  # a different café, not a move


def test_out_of_business_finding_bounds_the_closure():
    gone = lic("O", date(2012, 1, 1), date(2012, 1, 2), date(2018, 6, 1), expires=date(2020, 1, 1))
    gone.out_of_business = date(2018, 11, 5)
    row = classify(build_lives([gone], "split"), SNAP, set(), {})[0]
    assert row["closed_after"] == date(2018, 6, 1) and row["closed_by"] == date(2018, 11, 5)
