"""Task 11: one disposition per record, and the waterfall sums to the primary set."""

from coffee import qa
from coffee.db import connect


def _db():
    con = connect(":memory:")
    con.execute("""CREATE TABLE obs_license AS SELECT * FROM (VALUES
        ('L1', 'Dunkin', TRUE), ('L2', 'Dunkin', TRUE), ('L3', 'Dunkin', FALSE),
        ('L4', 'Starbucks', TRUE)) t(observation_id, brand, in_portal_set)""")
    con.execute("""CREATE TABLE dim_outlet AS SELECT * FROM (VALUES
        ('O1', 'L1', 'Dunkin', 'primary', 'operating', 'boston', FALSE, TRUE, TRUE),
        ('O2', 'L2', 'Dunkin', 'secondary', 'operating', 'boston', FALSE, FALSE, TRUE),
        ('O3', 'L3', 'Dunkin', 'travel_view', 'operating', 'boston', TRUE, FALSE, FALSE),
        ('O4', 'L4', 'Starbucks', 'primary', 'operating', 'shore_review', FALSE, FALSE, FALSE),
        ('E1', NULL, 'Starbucks', 'unresolved', 'listed_open', 'boston', FALSE, FALSE, FALSE))
        t(outlet_id, license_id, brand, access_tier, operating_status, membership, travel_view,
          eligible_primary, eligible_secondary)""")
    return con


def test_waterfall_sums_to_the_primary_set():
    rows = qa.waterfall(_db())
    assert rows[0][1:] == (3, 1) and rows[-1][1:] == (1, 0)
    for i in (1, 2):
        assert rows[0][i] - sum(r[i] for r in rows[1:-1]) == rows[-1][i]


def test_every_record_gets_one_disposition():
    con = _db()
    con.execute("""CREATE TABLE idn_record AS SELECT * FROM (VALUES
        ('L1', 'S01', 'Dunkin', TRUE, 'boston'), ('X1', 'S02', 'Dunkin', TRUE, 'boston'),
        ('C1', 'S11', 'Dunkin', FALSE, 'cross_border'), ('E1r', 'S02', 'Starbucks', TRUE, 'boston'))
        t(record_id, source_id, brand, in_scope, membership)""")
    con.execute("""CREATE TABLE bridge_outlet_evidence AS SELECT * FROM (VALUES
        ('L1', 'O1', 'anchor'), ('X1', 'O1', 'linked'), ('E1r', 'E1', 'evidence_only'))
        t(observation_id, outlet_id, decision)""")
    con.execute("ALTER TABLE dim_outlet ADD COLUMN plausibility VARCHAR DEFAULT 'licensed'")
    out = qa.dispositions(con)
    assert len(out) == 4 and all(d["disposition"] != "MISSING" for d in out)
    assert {d["record_id"]: d["disposition"] for d in out}["C1"].startswith("context")
