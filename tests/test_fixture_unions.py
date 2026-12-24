"""Task 3: the eight-origin fixture. Python and SQL must both reproduce the Appendix exactly."""

import duckdb
import pytest

from coffee import ROOT
from coffee.config import load_config
from coffee.optimize.sets import reach_by_site, union_gain

SQL = (ROOT / "sql" / "lib" / "portfolio_union.sql").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def fixture():
    return load_config().fixture


@pytest.fixture(scope="module")
def site_reach(fixture):
    return reach_by_site(fixture.origins, {o.id: o.reached_by for o in fixture.origins})


def set_id(selection) -> str:
    return "+".join(sorted(selection))


def test_python_union_matches_every_appendix_row(fixture, site_reach):
    for row in fixture.expected:
        gain = union_gain(row.selection, fixture.origins, site_reach)
        assert (gain.new_residents, gain.new_jobs) == (row.new_residents, row.new_jobs), row


def test_known_wrong_answers_cannot_occur(fixture, site_reach):
    for wrong in fixture.known_wrong:
        gain = union_gain(wrong.selection, fixture.origins, site_reach)
        assert gain.new_residents != wrong.new_residents, wrong.meaning


def test_the_wrong_methods_do_produce_the_wrong_answers(fixture, site_reach):
    """Guards the guard: summing per-site gains gives 490 and counting served origins gives 280."""
    by_id = {o.id: o for o in fixture.origins}
    per_site_sum = sum(union_gain([s], fixture.origins, site_reach).new_residents for s in "XY")
    assert per_site_sum == 490
    with_served = sum(by_id[i].residents for i in site_reach["X"])
    assert with_served == 280


def test_best_pair_beats_naive_top_two(fixture, site_reach):
    def residents(sel):
        return union_gain(sel, fixture.origins, site_reach).new_residents

    singles = sorted("XYZ", key=lambda s: -residents([s]))
    naive = residents(singles[:2])
    best = max(
        union_gain(p, fixture.origins, site_reach).new_residents
        for p in (["X", "Y"], ["X", "Z"], ["Y", "Z"])
    )
    assert (naive, best) == (310, 400)


def build_fixture_db(fixture) -> duckdb.DuckDBPyConnection:
    """A fresh in-memory database holding only the fixture, never the Boston tables."""
    con = duckdb.connect(":memory:")
    con.execute("CREATE TABLE dim_origin (origin_id VARCHAR PRIMARY KEY, residents INT, jobs INT)")
    con.execute(
        "CREATE TABLE mart_candidate_gain (scenario_id VARCHAR, brand VARCHAR,"
        " candidate_id VARCHAR, origin_id VARCHAR, existing_flag INT, new_flag INT)"
    )
    con.execute(
        "CREATE TABLE set_member (scenario_id VARCHAR, brand VARCHAR, set_id VARCHAR,"
        " candidate_id VARCHAR)"
    )
    for o in fixture.origins:
        con.execute("INSERT INTO dim_origin VALUES (?, ?, ?)", [o.id, o.residents, o.jobs])
        for site in o.reached_by:
            con.execute(
                "INSERT INTO mart_candidate_gain VALUES ('fixture', 'B', ?, ?, ?, ?)",
                [site, o.id, int(o.already_served), int(not o.already_served)],
            )
    for row in fixture.expected:
        for site in row.selection:
            # Insert one member twice to prove membership is deduplicated.
            for _ in range(2):
                con.execute(
                    "INSERT INTO set_member VALUES ('fixture', 'B', ?, ?)",
                    [set_id(row.selection), site],
                )
    return con


def test_sql_union_matches_every_appendix_row(fixture):
    con = build_fixture_db(fixture)
    got = {r[2]: (r[3], r[4]) for r in con.execute(SQL).fetchall()}
    want = {set_id(r.selection): (r.new_residents, r.new_jobs) for r in fixture.expected}
    assert got == want


def test_sql_keeps_zero_gain_sets(fixture):
    con = build_fixture_db(fixture)
    con.execute("INSERT INTO set_member VALUES ('fixture', 'B', 'EMPTY', 'NOWHERE')")
    got = {r[2]: (r[3], r[4]) for r in con.execute(SQL).fetchall()}
    assert got["EMPTY"] == (0, 0)


def test_fixture_stays_isolated(fixture):
    """The fixture never touches the project database or any Boston table."""
    con = build_fixture_db(fixture)
    rows = con.execute("SELECT table_name FROM information_schema.tables").fetchall()
    tables = {r[0] for r in rows}
    assert tables == {"dim_origin", "mart_candidate_gain", "set_member"}
    assert con.execute("SELECT current_database()").fetchone()[0] == "memory"
