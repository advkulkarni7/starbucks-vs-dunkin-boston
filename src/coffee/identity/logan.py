"""Phase 2 review 7 [D51]: Logan pairs, decided by the automated process from terminal evidence.

At Logan, license points are shared terminal points, so distance proves nothing (review rule).
A record's terminal comes from, in order:

1. its own words: a named terminal (Terminal B, Trmnl A, Term E), a gate (C29 -> C), a
   baggage-claim letter (C Bag Claim), or "satellite" (the Terminal A satellite);
2. for an Overture or OSM point, the OSM terminal outline it falls in (aeroway=terminal,
   15 m tolerance). License points are never placed this way (they are shared points);
3. for a license with neither, its Terminal Road house number, where the license rows at that
   number that do name a terminal agree on it (at least 75% and at least two rows).

Review 7 labels: different terminals -> non_match; the same named gate -> match (the D46 rule
already accepts these); otherwise unsure, because one terminal holds several counters of a
brand. Every label is "decided by the automated process, not human-reviewed" (D51).
(c) OpenStreetMap contributors, ODbL.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pandas as pd

from coffee import ROOT
from coffee.identity.decisions import _band_records, _read_csv, _write_csv, logan_names
from coffee.identity.license_parse import franchisee_labels
from coffee.identity.pairs import _rows, _side

TERMINAL_OSM = {  # aeroway=terminal features at BOS: OSM id -> terminal letter
    ("relation", 18361837): "A",
    ("way", 341639825): "A",
    ("way", 200984267): "A",  # Terminal A Satellite
    ("relation", 63531): "B",
    ("way", 29518154): "C",
    ("relation", 63530): "E",
}
POINT_TOLERANCE_M = 15
BAG_CLAIM = re.compile(r"\b([a-e])\s+bag(?:gage)?\s+claim\b", re.I)
SATELLITE = re.compile(r"\bsatellite\b", re.I)
ROAD_NUMBER = re.compile(r"^\s*(\d{3})\s+(?:logan airport\s+)?(?:terminal|trmnl)\b", re.I)
DECIDED = "decided by the automated process, not human-reviewed (D51)"


def build_terminals(con, pbf: str) -> int:
    """geo_logan_terminal: one polygon per OSM terminal feature (outer rings only), EPSG:26986."""
    rel_ids = ", ".join(str(i) for (k, i) in TERMINAL_OSM if k == "relation")
    way_ids = ", ".join(str(i) for (k, i) in TERMINAL_OSM if k == "way")
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _t_osm AS
        SELECT kind, id, tags['name'] AS name, refs, ref_roles FROM ST_ReadOSM('{pbf}')
        WHERE (kind = 'relation' AND id IN ({rel_ids})) OR (kind = 'way' AND id IN ({way_ids}))""")
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _t_ways AS
        WITH members AS (
            SELECT kind AS owner_kind, id AS owner, name, unnest(refs) AS way_id,
                   unnest(ref_roles) AS role
            FROM _t_osm WHERE kind = 'relation'
            UNION ALL SELECT kind, id, name, id, 'outer' FROM _t_osm WHERE kind = 'way')
        SELECT m.owner_kind, m.owner, m.name, m.way_id, unnest(o.refs) AS ref,
               generate_subscripts(o.refs, 1) AS seq
        FROM members m JOIN ST_ReadOSM('{pbf}') o ON o.kind = 'way' AND o.id = m.way_id
        WHERE m.role = 'outer'""")
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE _t_nodes AS SELECT id, lat, lon FROM ST_ReadOSM('{pbf}')
        WHERE kind = 'node' AND id IN (SELECT ref FROM _t_ways)""")
    rows = con.execute("""
        WITH lines AS (
            SELECT owner_kind, owner, name, way_id,
                   ST_MakeLine(list(ST_Point(n.lon, n.lat) ORDER BY w.seq)) AS line
            FROM _t_ways w JOIN _t_nodes n ON n.id = w.ref GROUP BY ALL)
        SELECT owner_kind, owner, name,
               ST_AsWKB(ST_Transform(ST_BuildArea(ST_Collect(list(line))), 'EPSG:4326',
                                     'EPSG:26986')) AS wkb
        FROM lines GROUP BY ALL""").fetchall()
    df = pd.DataFrame(
        [
            {"osm_kind": k, "osm_id": i, "name": n, "terminal": TERMINAL_OSM[(k, i)], "wkb": w}
            for k, i, n, w in rows
        ]
    )
    con.register("_terms", df)
    con.execute("""
        CREATE OR REPLACE TABLE geo_logan_terminal AS  -- EPSG:26986
        SELECT osm_kind, osm_id, name, terminal, ST_GeomFromWKB(wkb) AS geom FROM _terms""")
    con.unregister("_terms")
    return len(df)


def named_terminal(rec: dict) -> str | None:
    """The terminal a record names in its own words (name, address, gate, terminal fields)."""
    text = " ".join(x for x in (rec.get("name"), rec.get("address")) if x)
    gate, term = logan_names(rec)
    if term:
        return term.upper()
    m = BAG_CLAIM.search(text)
    if m:
        return m.group(1).upper()
    if SATELLITE.search(text):
        return "A"
    return None


def road_number_map(recs: list[dict]) -> dict[str, str]:
    """Terminal Road house number -> terminal, where the license rows at that number that name a
    terminal agree (at least 75% of them, at least two rows)."""
    seen: dict[str, Counter] = {}
    for r in recs:
        m = ROAD_NUMBER.match(r.get("address") or "")
        t = named_terminal(r)
        if m and t:
            seen.setdefault(m.group(1), Counter())[t] += 1
    out = {}
    for number, c in seen.items():
        term, n = c.most_common(1)[0]
        if n >= 2 and n / sum(c.values()) >= 0.75:
            out[number] = term
    return out


def record_terminals(con) -> list[dict]:
    """geo_logan_record_terminal: one row per Logan record with its terminal and how it was
    found (named, osm_outline, road_number) or none."""
    in_pairs = {
        x for row in con.execute("SELECT a_id, b_id FROM idn_pair WHERE logan_pair").fetchall()
        for x in row
    }  # fmt: skip
    recs = [r for r in _band_records(con).values() if r["at_logan"] or r["record_id"] in in_pairs]
    point_term = dict(
        con.execute(f"""
        SELECT r.record_id, min(t.terminal)
        FROM idn_record r JOIN geo_logan_terminal t
          ON ST_DWithin(ST_Transform(ST_Point(r.lon, r.lat), 'EPSG:4326', 'EPSG:26986'), t.geom,
                        {POINT_TOLERANCE_M})
        WHERE r.at_logan AND r.source_id <> 'S01' AND r.lon IS NOT NULL
        GROUP BY 1 HAVING count(DISTINCT t.terminal) = 1""").fetchall()
    )
    numbers = road_number_map([r for r in recs if r["source_id"] == "S01"])
    out = []
    for r in recs:
        t, how = named_terminal(r), "named"
        if t is None and r["record_id"] in point_term:
            t, how = point_term[r["record_id"]], "osm_outline"
        if t is None and r["source_id"] == "S01":
            m = ROAD_NUMBER.match(r.get("address") or "")
            if m and m.group(1) in numbers:
                t, how = numbers[m.group(1)], "road_number"
        out.append({"record_id": r["record_id"], "source_id": r["source_id"], "terminal": t,
                    "how": how if t else "none"})  # fmt: skip
    con.register("_lt", pd.DataFrame(out))
    con.execute("CREATE OR REPLACE TABLE geo_logan_record_terminal AS SELECT * FROM _lt")
    con.unregister("_lt")
    return out


def review7_label(a: dict, b: dict, ta: dict, tb: dict) -> tuple[str, str]:
    """A review 7 label and its reason from the two records and their terminals."""
    ga, _ = logan_names(a)
    gb, _ = logan_names(b)
    if ga and gb and ga == gb:
        return "match", f"Logan: both records name gate {ga}"
    if ta["terminal"] and tb["terminal"] and ta["terminal"] != tb["terminal"]:
        return "non_match", (
            f"Logan: different terminals ({ta['terminal']} by {ta['how']} vs "
            f"{tb['terminal']} by {tb['how']})"
        )
    if ta["terminal"] and ta["terminal"] == tb["terminal"]:
        return "unsure", (
            f"Logan: same terminal ({ta['terminal']}), no gate or counter named on both; one "
            "terminal holds several counters of a brand"
        )
    return "unsure", "Logan: no terminal for at least one record; distance proves nothing here"


def write_review7(con, path: Path, today: str) -> dict:
    """field/review7_logan_pairs.csv: every review 7 pair with its label, decided by the automated process.
    Never overwrites a file that already carries labels."""
    if path.exists() and any((r.get("label") or "").strip() for r in _read_csv(path)):
        print(f"logan: {path} has labels; it is kept as is")
        return {"lines": 0}
    terms = {r["record_id"]: r for r in record_terminals(con)}
    recs = _band_records(con)
    labels = franchisee_labels(con)
    pairs = _rows(
        con,
        """SELECT p.* FROM idn_pair p JOIN idn_decision d USING (pair_id)
           WHERE d.decision = 'review_7' ORDER BY p.brand, p.pair_id""",
    )
    rows = []
    for i, p in enumerate(pairs, 1):
        a, b = recs[p["a_id"]], recs[p["b_id"]]
        lab, why = review7_label(a, b, terms[p["a_id"]], terms[p["b_id"]])
        sa, sb = _side(a, labels), _side(b, labels)
        rows.append(
            {"review_id": f"R7-{i:03d}", "pair_id": p["pair_id"], "brand": p["brand"],
             **{f"a_{k}": v for k, v in sa.items()},
             "a_terminal": terms[p["a_id"]]["terminal"] or "",
             **{f"b_{k}": v for k, v in sb.items()},
             "b_terminal": terms[p["b_id"]]["terminal"] or "",
             "label": lab, "labeled_date": today, "notes": f"{DECIDED}: {why}"}
        )  # fmt: skip
    if rows:
        _write_csv(path, rows)
    how = Counter(f"{t['source_id']}/{t['how']}" for t in terms.values())
    return {"lines": len(rows), "labels": dict(Counter(r["label"] for r in rows)),
            "terminals": dict(how)}  # fmt: skip


def run_logan(cfg, con, run_id: str, args=None) -> dict:
    from coffee.governance import latest_accepted
    from coffee.identity import decisions

    s11 = latest_accepted(con, "S11", "massachusetts")
    if s11 is None:
        raise RuntimeError("logan needs an accepted S11")
    n = build_terminals(con, (ROOT / s11["path"]).as_posix())
    today = f"{run_id[1:5]}-{run_id[5:7]}-{run_id[7:9]}"
    out = write_review7(con, ROOT / "field" / "review7_logan_pairs.csv", today)
    if not out["lines"]:  # a labeled file is kept; its terminals still refresh
        record_terminals(con)
    counts = dict(Counter(d["decision"] for d in decisions.decide(con)))  # fold the labels in
    print(f"logan: {n} terminal outlines; review 7: {out}; decisions now {counts}")
    return {"terminal_outlines": n, **out, "decisions": counts}
