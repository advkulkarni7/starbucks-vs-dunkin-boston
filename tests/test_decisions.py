"""D46 link decisions: Logan gate and terminal naming, and the review 6 draft logic."""

from coffee.identity import decisions


def rec(name="", address="", gate=None, terminal=None):
    return {"name": name, "address": address, "gate": gate, "terminal": terminal}


def test_logan_names_gates_and_terminals():
    assert decisions.logan_names(rec(gate="C29")) == ("C29", "C")
    assert decisions.logan_names(rec(gate="C")) == (None, "C")  # a concourse letter only
    assert decisions.logan_names(rec(name="Starbucks", address="Terminal B, near Gate B18")) == (
        "B18", "B")  # fmt: skip
    assert decisions.logan_names(rec(name="Dunkin'", address="1 Harborside Dr")) == (None, None)


def test_logan_decisions():
    assert decisions.logan_decision(rec(gate="B18"), rec(address="Terminal B, near Gate B18"))[
        0] == "auto_accept"  # fmt: skip
    assert decisions.logan_decision(rec(gate="B27"), rec(gate="B18"))[0] == "auto_reject"
    assert decisions.logan_decision(rec(terminal="E"), rec(gate="C25"))[0] == "auto_reject"
    assert decisions.logan_decision(rec(gate="C"), rec(name="Dunkin'"))[0] == "review_7"


def test_drafts_follow_parcel_evidence(monkeypatch):
    cases = {
        ("a", "b"): ("match", "D47: same parcel (1 Main), 1 same-brand license on it"),
        ("c", "d"): (
            "unsure",
            "D47: same parcel (9 Elm) but 2 same-brand licenses on it signal a second counter",
        ),  # fmt: skip
        ("e", "f"): ("unsure", "D47: different parcels (1 Oak vs 5 Oak)"),
        ("g", "h"): ("unsure", "D47: different parcels (2 Pine vs 2 Pine Rear)"),
    }
    monkeypatch.setattr(decisions.d47mod, "d47", lambda con, a, b: cases[(a, b)])
    diff = {"house_number": "different", "street": "same", "distance_m": 90.0}
    same = {"house_number": "same", "street": "same", "distance_m": 90.0}
    assert decisions.draft(None, "a", "b", diff)[0] == "match"
    assert decisions.draft(None, "c", "d", same)[0] == "unsure"
    assert decisions.draft(None, "e", "f", diff)[0] == "non_match"
    assert decisions.draft(None, "g", "h", same)[0] == "unsure"  # same address, two parcels


def addr(house, core):
    return {"house_number": house, "street_core": core}


def test_loose_same_address_evens_out_spelling():
    assert decisions.street_words("court st steaming kettle") == ["court"]
    assert decisions.street_words("e broadway") == ["east", "broadway"]
    assert decisions.loose_same_address(addr("749", "e broadway"), addr("749", "east broadway"))
    assert decisions.loose_same_address(addr("749", "broadway"), addr("749", "e broadway")) == (
        "same street address, a direction given on one side only")  # fmt: skip
    assert decisions.loose_same_address(addr("63", "court st steaming kettle"), addr("63", "court"))
    assert decisions.loose_same_address(addr("157", "seaport"), addr("155", "seaport")) is None
    assert decisions.loose_same_address(addr("1", "harbor"), addr("1", "harvard")) is None


def test_counter_name_keeps_what_is_not_the_brand():
    assert decisions.counter_name("DUNKIN DONUTS (CITY PLACE)") == "city place"
    assert decisions.counter_name("Dunkin'") == ""
    assert decisions.counter_name("Starbucks Coffee Company") == ""
    assert decisions.counter_name("[franchisee] dba Dunkin Donuts #345") == ""


class FakeBand:
    """Stand-in lookups: parcels, license ties and neighbor counts set by hand."""

    def __init__(self, parcel, ties=None, nearby=0):
        self.con, self.parcel, self.ties, self.nearby = None, parcel, ties or {}, nearby

    def license_tie(self, r):
        return self.ties.get(r["record_id"], set())

    def others_nearby(self, a, b):
        return self.nearby


def r(rid, house="1", core="main", name="Dunkin'", source="S02"):
    return {"record_id": rid, "house_number": house, "street_core": core, "name": name,
            "source_id": source, "brand": "Dunkin"}  # fmt: skip


def test_d48_campus_far_apart_match_becomes_unsure(monkeypatch):
    monkeypatch.setattr(decisions.d47mod, "campus_reason",
                        lambda con, g: "college: Example U" if g == "P1" else None)  # fmt: skip
    band = FakeBand({"a": "P1", "b": "P1", "c": "P2", "d": "P2"})
    far = {"distance_m": 120.0}
    lab, why = decisions.recheck(band, far, r("a"), r("b"), "match", "D47: same parcel")
    assert lab == "unsure" and "short locator checklist" in why
    assert decisions.recheck(band, far, r("c"), r("d"), "match", "D47: same parcel")[0] == "match"
    near = {"distance_m": 60.0}  # within 75 m the campus rule does not apply
    assert decisions.recheck(band, near, r("a"), r("b"), "match", "D47: same parcel")[0] == "match"


def test_d48_close_non_match_needs_two_store_evidence():
    close = {"distance_m": 40.0}
    why = "D47: different parcels (1 Main vs 9 Main); different addresses"
    a, b = r("a", "1"), r("b", "9")
    assert decisions.recheck(FakeBand({}), close, a, b, "non_match", why)[0] == "match"
    assert decisions.recheck(FakeBand({}, nearby=2), close, a, b, "non_match", why)[0] == "unsure"
    two = FakeBand({}, ties={"a": {"L1"}, "b": {"L2"}}, nearby=2)
    lab, reason = decisions.recheck(two, close, a, b, "non_match", why)
    assert lab == "non_match" and "two same-brand licenses" in reason
    named = (r("a", "1", name="Dunkin Donuts (Hayden Hall)"), r("b", "9", name="Dunkin (Snell)"))
    assert decisions.recheck(FakeBand({}, nearby=2), close, *named, "non_match", why)[0] == (
        "non_match")  # fmt: skip
    # one street address: two licenses on two parcels are not evidence of two stores
    same = (r("a", "749", "e broadway"), r("b", "749", "east broadway"))
    assert decisions.recheck(two, close, *same, "non_match", why)[0] == "unsure"


def test_d49_far_same_address_non_match_becomes_unsure():
    far = {"distance_m": 144.0}
    why = "D47: different parcels (1 A vs 2 B); different addresses"
    same = (r("a", "750", "washington"), r("b", "750", "washington st ne medical ctr"))
    lab, reason = decisions.recheck(FakeBand({}), far, *same, "non_match", why)
    assert lab == "unsure" and reason.startswith("D47: different parcels") and "D49" in reason
    other = (r("a", "750", "washington"), r("b", "16", "kneeland"))
    assert decisions.recheck(FakeBand({}), far, *other, "non_match", why)[0] == "non_match"


def test_audit_allocation():
    take = decisions.allocate({"street": 150, "campus_venue": 12, "logan": 1}, 10)
    assert sum(take.values()) == 10 and take["logan"] == 1 and take["campus_venue"] >= 1
    assert take["street"] > take["campus_venue"]
    assert decisions.allocate({"street": 5, "logan": 1}, 1) == {"street": 1}
    assert decisions.allocate({"street": 2, "logan": 1}, 10) == {"street": 2, "logan": 1}
    assert decisions.split_evenly({"Dunkin": 150, "Starbucks": 45}, 20) == {
        "Dunkin": 10, "Starbucks": 10}  # fmt: skip
    assert decisions.split_evenly({"Dunkin": 150, "Starbucks": 3}, 20) == {
        "Dunkin": 17, "Starbucks": 3}  # fmt: skip


def test_blind_audit_hides_the_decision(tmp_path, monkeypatch):
    import csv

    import duckdb

    con = duckdb.connect()
    con.execute("CREATE TABLE geo_record_parcel AS SELECT 'x' AS record_id, 'P' AS gis_id")
    con.execute("CREATE TABLE geo_campus_parcel AS SELECT 'Q' AS gis_id")
    pairs = []
    for i in range(60):
        d = "auto_accept" if i % 2 else "auto_reject"
        pairs.append((f"p{i:02d}", f"a{i}", f"b{i}", "Dunkin" if i % 3 else "Starbucks",
                      40.0 if d == "auto_accept" else 400.0, i == 7, i == 9, d))  # fmt: skip
    con.execute("""CREATE TABLE t (pair_id VARCHAR, a_id VARCHAR, b_id VARCHAR, brand VARCHAR,
                   distance_m DOUBLE, logan_pair BOOLEAN, in_test_set BOOLEAN, decision VARCHAR)""")
    con.executemany("INSERT INTO t VALUES (?, ?, ?, ?, ?, ?, ?, ?)", pairs)
    con.execute("CREATE TABLE idn_pair AS SELECT * EXCLUDE (decision) FROM t")
    con.execute("CREATE TABLE idn_decision AS SELECT pair_id, decision FROM t")

    def fake_rec(rid):
        return {"record_id": rid, "source_id": "S02", "name": "Dunkin'", "address": "1 Main St",
                "lat": 42.35, "lon": -71.06, "gate": None, "host": None, "operator": None,
                "membership": "boston"}  # fmt: skip

    ids = [x for p in pairs for x in p[1:3]]
    monkeypatch.setattr(decisions, "_band_records", lambda con: {i: fake_rec(i) for i in ids})
    monkeypatch.setattr(decisions, "franchisee_labels", lambda con: [])
    field, key = tmp_path / "audit.csv", tmp_path / "key" / "key.csv"
    out = decisions.build_blind_audit(con, field, key, per_decision=10)
    assert out["lines"] == 20 and len(out["key_sha256"]) == 64
    with field.open(encoding="utf-8") as f:
        header = next(csv.reader(f))
    assert not {"decision", "draft_label", "draft_reason", "pair_id", "venue", "distance_m"} & set(
        header
    )
    with key.open(encoding="utf-8") as f:
        keyed = list(csv.DictReader(f))
    assert sum(k["decision"] == "auto_accept" for k in keyed) == 10
    assert "p09" not in {k["pair_id"] for k in keyed}  # the frozen test pair stays out
    # labels are never overwritten
    rows = list(csv.DictReader(field.open(encoding="utf-8")))
    rows[0]["label"] = "match"
    decisions._write_csv(field, rows)
    again = decisions.build_blind_audit(con, field, key, per_decision=10)
    assert again["kept"] and again["draw_unchanged"] and again["lines"] == 20
    assert list(csv.DictReader(field.open(encoding="utf-8")))[0]["label"] == "match"


def test_score_blind_audit(tmp_path):
    field, key = tmp_path / "audit.csv", tmp_path / "key.csv"
    decisions._write_csv(field, [
        {"audit_id": "BA-01", "label": "match", "notes": "x 2026-12-24; one store"},
        {"audit_id": "BA-02", "label": "match", "notes": ""},
        {"audit_id": "BA-03", "label": "non_match", "notes": ""},
        {"audit_id": "BA-04", "label": "unsure", "notes": ""}])  # fmt: skip
    cols = ("audit_id", "pair_id", "decision", "venue", "brand")
    keyed = [("BA-01", "p1", "auto_accept", "street", "Dunkin"),
             ("BA-02", "p2", "auto_reject", "logan", "Dunkin"),
             ("BA-03", "p3", "auto_reject", "street", "Starbucks"),
             ("BA-04", "p4", "auto_accept", "street", "Starbucks")]  # fmt: skip
    decisions._write_csv(key, [dict(zip(cols, k, strict=True)) for k in keyed])
    s = decisions.score_blind_audit(field, key)
    assert s["unsure"] == 1
    assert s["groups"]["all"]["agree"] == 2 and s["groups"]["all"]["n"] == 3
    assert s["groups"]["decision=auto_reject"]["agree"] == 1
    lo, hi = decisions.wilson(20, 20)
    assert hi == 1.0 and 0.8 < lo < 0.85
    note = "decided by the automated process; entered 2026-12-24; one store"
    assert decisions._label_note(note) == "one store"
