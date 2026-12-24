"""Phase 2 task 5, part 1: ``inventory --steps pairs``.

Builds one record per observation (license rows, Overture and OSM brand places), the candidate
pairs (same brand within 300 m, or on the same street when one side has no coordinates), their
features, the rule baseline (same brand within 75 m), and the frozen 60-pair test set that you
label first (review 4). Nothing is matched or merged: the model ranks, you decide [D05, D18].

Outputs: idn_record, idn_pair (DuckDB); models/matching/test_set.json (the frozen sample);
field/review4_test_pairs.csv (for your labels); reports/02_pairs.md.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz
from rapidfuzz.distance import JaroWinkler

from coffee import ROOT, SEED
from coffee.governance import add_metric, now_utc
from coffee.identity.license_parse import franchisee_labels, mask_all
from coffee.identity.normalize import norm_address

PAIR_M = 300  # candidate pairs: same brand within 300 m (plan, Phase 2 task 3)
RULE_M = 75  # baseline: same brand within 75 m (Appendix "Merge candidates")
IN_SCOPE = ("boston", "boundary_review", "shore_review", "unlocated")
BANDS = ((0, 25, "0-25 m"), (25, 75, "25-75 m"), (75, 150, "75-150 m"), (150, 300, "150-300 m"))
TEST_SIZE = 60
TEST_SET = ROOT / "models" / "matching" / "test_set.json"
LABEL_COLS = ["label", "labeled_date", "notes"]


def _rows(con, sql: str) -> list[dict]:
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def build_records(con) -> list[dict]:
    """One record per observation with the fields the pair features compare."""
    lic = _rows(
        con,
        """
        SELECT l.observation_id AS record_id, 'S01' AS source_id, l.brand, l.name_norm,
               n.name_raw AS name, l.address_raw AS address, l.zip5 AS zip, l.gate, l.terminal,
               l.store_number, l.host, l.operator, l.is_logan, g.membership, g.lon, g.lat,
               g.coord_method, g.at_logan
        FROM obs_license l JOIN geo_observation g USING (observation_id)
        JOIN stg_license_norm n ON n.snapshot_id = l.snapshot_id
             AND n.row_number = l.row_number AND n.brand = l.brand""",
    )
    ev = _rows(
        con,
        """
        SELECT p.observation_id AS record_id, p.source_id, p.brand,
               coalesce(o.name_norm, s.name_norm) AS name_norm, p.name,
               p.address, coalesce(o.postcode, s.addr_postcode) AS zip, NULL AS gate,
               NULL AS terminal, NULL AS store_number, NULL AS host, NULL AS operator,
               false AS is_logan, g.membership, g.lon, g.lat, g.coord_method, g.at_logan
        FROM ev_brand_place p JOIN geo_observation g USING (observation_id)
        LEFT JOIN obs_overture o ON o.observation_id = p.observation_id
        LEFT JOIN obs_osm s ON s.observation_id = p.observation_id""",
    )
    out = []
    for r in lic + ev:
        a = norm_address(r["address"], r["zip"])
        r.update(
            house_number=a["house_number"],
            street_core=a["street_core"],
            street_type=a["street_type"],
            zip5=a["zip5"],
            in_scope=r["membership"] in IN_SCOPE,
        )
        out.append(r)
    return out


def _cat(a, b) -> str:
    if a is None or b is None or a == "" or b == "":
        return "missing"
    return "same" if a == b else "different"


def features(a: dict, b: dict, dist: float | None) -> dict:
    tokens_a = {t for t in (a["house_number"], *(a["street_core"] or "").split()) if t}
    tokens_b = {t for t in (b["house_number"], *(b["street_core"] or "").split()) if t}
    overlap = len(tokens_a & tokens_b) / len(tokens_a | tokens_b) if tokens_a and tokens_b else None
    return {
        "distance_m": None if dist is None else round(dist, 1),
        "name_jw": round(JaroWinkler.similarity(a["name_norm"] or "", b["name_norm"] or ""), 4),
        "name_token_set": round(
            fuzz.token_set_ratio(a["name_norm"] or "", b["name_norm"] or "") / 100, 4
        ),
        "address_overlap": None if overlap is None else round(overlap, 4),
        "house_number": _cat(a["house_number"], b["house_number"]),
        "street": _cat(a["street_core"], b["street_core"]),
        "zip": _cat(a["zip5"], b["zip5"]),
        "gate": _cat(a["gate"], b["gate"]),
        "source_pair": "-".join(sorted((a["source_id"], b["source_id"]))),
    }


def band(dist: float | None) -> str:
    if dist is None:
        return "no distance"
    for lo, hi, name in BANDS:
        if lo <= dist <= hi:
            return name
    return "over 300 m"


def build_pairs(con, records: list[dict]) -> list[dict]:
    frame = pd.DataFrame(
        [
            {k: r[k] for k in ("record_id", "brand", "lon", "lat", "street_core", "in_scope")}
            for r in records
        ]
    )
    con.register("_rec", frame)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _recg AS
        SELECT *, CASE WHEN lon IS NOT NULL THEN ST_Transform(ST_Point(lon, lat), 'EPSG:4326',
               'EPSG:26986') END AS geom FROM _rec""")
    con.unregister("_rec")
    cand = _rows(
        con,
        f"""
        SELECT a.record_id AS a_id, b.record_id AS b_id,
               CASE WHEN a.geom IS NOT NULL AND b.geom IS NOT NULL
                    THEN ST_Distance(a.geom, b.geom) END AS dist
        FROM _recg a JOIN _recg b ON a.brand = b.brand AND a.record_id < b.record_id
        WHERE (a.in_scope OR b.in_scope) AND (
              (a.geom IS NOT NULL AND b.geom IS NOT NULL AND ST_DWithin(a.geom, b.geom, {PAIR_M}))
           OR ((a.geom IS NULL OR b.geom IS NULL) AND a.street_core IS NOT NULL
               AND a.street_core = b.street_core))""",
    )
    by_id = {r["record_id"]: r for r in records}
    pairs = []
    for c in cand:
        a, b = by_id[c["a_id"]], by_id[c["b_id"]]
        f = features(a, b, c["dist"])
        pairs.append(
            {
                "pair_id": hashlib.sha256(f"{c['a_id']}|{c['b_id']}".encode()).hexdigest()[:12],
                "a_id": c["a_id"],
                "b_id": c["b_id"],
                "brand": a["brand"],
                **f,
                "band": band(c["dist"]),
                "rule_match": c["dist"] is not None and c["dist"] <= RULE_M,
                # Logan rule: license points there are shared terminal points, so distance
                # proves nothing; the model sees no distance for a pair with such a point.
                "logan_pair": bool(a["at_logan"] or b["at_logan"]),
                "distance_model_m": None if (a["is_logan"] or b["is_logan"]) else f["distance_m"],
            }
        )
    return sorted(pairs, key=lambda p: p["pair_id"])


def draw_test_set(pairs: list[dict], size: int = TEST_SIZE, seed: int = SEED) -> list[dict]:
    """Stratified sample: equal shares per distance band, and within a band a systematic draw
    over pairs sorted by source pair, so source pairs appear in proportion. Each pick carries
    its sampling weight (band size / picks) so metrics can be weighted back to all pairs."""
    rng = random.Random(seed)
    names = [b[2] for b in BANDS] + ["no distance"]
    groups = {
        n: sorted(
            (p for p in pairs if p["band"] == n), key=lambda p: (p["source_pair"], p["pair_id"])
        )
        for n in names
    }
    live = [n for n in names if groups[n]]
    quota = {n: 0 for n in live}
    left = min(size, sum(len(groups[n]) for n in live))
    while left:  # equal shares; a band with too few pairs passes its share to the others
        open_ = [n for n in live if quota[n] < len(groups[n])]
        for n in open_[:left]:
            quota[n] += 1
            left -= 1
    picks = []
    for n in live:
        g, k = groups[n], min(quota[n], len(groups[n]))
        step = len(g) / k
        start = rng.random() * step
        for i in range(k):
            p = g[int(start + i * step)]
            picks.append(
                {
                    "pair_id": p["pair_id"],
                    "band": n,
                    "source_pair": p["source_pair"],
                    "weight": round(len(g) / k, 4),
                }
            )
    return picks


def freeze(picks: list[dict], pairs: list[dict], path: Path = TEST_SET) -> dict:
    """Write the frozen test set. An existing frozen set is never redrawn."""
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    ids = sorted(p["pair_id"] for p in picks)
    body = {
        "frozen_utc": now_utc(),
        "seed": SEED,
        "size": len(picks),
        "rule": "equal shares per distance band; systematic draw by source pair within a band",
        "candidate_pairs": len(pairs),
        "candidate_pairs_sha256": hashlib.sha256(
            "\n".join(p["pair_id"] for p in pairs).encode()
        ).hexdigest(),
        "pair_ids_sha256": hashlib.sha256("\n".join(ids).encode()).hexdigest(),
        "pairs": picks,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8", newline="\n")
    return body


def run_pairs(
    cfg,
    con,
    run_id: str,
    args=None,
    *,
    report_dir: Path | None = None,
    field_dir: Path | None = None,
    test_set_path: Path = TEST_SET,
) -> dict:
    records = build_records(con)
    pairs = build_pairs(con, records)
    frozen = freeze(draw_test_set(pairs), pairs, test_set_path)
    test_ids = {p["pair_id"] for p in frozen["pairs"]}
    missing = test_ids - {p["pair_id"] for p in pairs}
    for p in pairs:
        p["in_test_set"] = p["pair_id"] in test_ids
    rec_cols = [
        "record_id",
        "source_id",
        "brand",
        "name_norm",
        "address",
        "house_number",
        "street_core",
        "street_type",
        "zip5",
        "gate",
        "terminal",
        "store_number",
        "host",
        "operator",
        "is_logan",
        "at_logan",
        "membership",
        "coord_method",
        "lon",
        "lat",
        "in_scope",
    ]
    for name, rows, cols in (
        ("idn_record", records, rec_cols),
        ("idn_pair", pairs, list(pairs[0])),
    ):
        con.register("_t", pd.DataFrame([{c: r[c] for c in cols} for r in rows], columns=cols))
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _t")
        con.unregister("_t")
    labels = franchisee_labels(con)
    write_review_file(records, pairs, frozen, labels, field_dir or ROOT / "field")
    summary = summarize(records, pairs, frozen, missing)
    add_metric(
        con,
        "inv_candidate_pairs",
        len(pairs),
        run_id=run_id,
        unit="pairs",
        universe="same brand within 300 m or same street",
        query="coffee.identity.pairs",
    )
    add_metric(
        con,
        "inv_rule_matches",
        sum(p["rule_match"] for p in pairs),
        run_id=run_id,
        unit="pairs",
        universe="same brand within 75 m",
        query="coffee.identity.pairs",
    )
    write_report(summary, run_id, report_dir or ROOT / "reports")
    print(
        f"pairs: {len(records)} records, {len(pairs)} candidate pairs, "
        f"{summary['rule_matches']} rule matches; test set {frozen['size']} pairs "
        f"(frozen {frozen['frozen_utc']}) -> field/review4_test_pairs.csv"
    )
    return {"summary": summary}


def _side(r: dict, labels: list[str]) -> dict:
    loc = f"{r['lat']:.5f}, {r['lon']:.5f}" if r["lat"] is not None else "no coordinates"
    extra = "; ".join(
        x
        for x in (
            r["gate"] and f"gate {r['gate']}",
            r["host"] and f"host {r['host']}",
            r["operator"] and f"operator {r['operator']}",
        )
        if x
    )
    return {
        "source": r["source_id"],
        "name": mask_all(r["name"] or "", labels),
        "address": r["address"] or "",
        "detail": extra,
        "point": loc,
        "membership": r["membership"],
        "record_id": r["record_id"],
    }


def write_review_file(records, pairs, frozen, labels, field_dir: Path) -> None:
    by_id = {r["record_id"]: r for r in records}
    by_pair = {p["pair_id"]: p for p in pairs}
    rows = []
    for i, t in enumerate(sorted(frozen["pairs"], key=lambda t: (t["band"], t["pair_id"])), 1):
        p = by_pair.get(t["pair_id"])
        if p is None:
            continue
        a, b = _side(by_id[p["a_id"]], labels), _side(by_id[p["b_id"]], labels)
        rows.append(
            {
                "test_id": f"T{i:02d}",
                "pair_id": p["pair_id"],
                "brand": p["brand"],
                "distance_m": "" if p["distance_m"] is None else round(p["distance_m"]),
                **{f"a_{k}": v for k, v in a.items()},
                **{f"b_{k}": v for k, v in b.items()},
                **{c: "" for c in LABEL_COLS},
            }
        )
    target = field_dir / "review4_test_pairs.csv"
    if target.exists():
        with target.open(encoding="utf-8-sig", newline="") as f:
            if any((r.get("label") or "").strip() for r in csv.DictReader(f)):
                print(f"pairs: {target} has labels; it is kept as is")
                return
    field_dir.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def summarize(records, pairs, frozen, missing) -> dict:
    from collections import Counter

    return {
        "records": Counter(r["source_id"] for r in records),
        "records_in_scope": sum(r["in_scope"] for r in records),
        "pairs": len(pairs),
        "rule_matches": sum(p["rule_match"] for p in pairs),
        "by_band": Counter(p["band"] for p in pairs),
        "by_source_pair": Counter(p["source_pair"] for p in pairs),
        "test_by_band": Counter(t["band"] for t in frozen["pairs"]),
        "test_by_source_pair": Counter(t["source_pair"] for t in frozen["pairs"]),
        "test_rule_matches": sum(p["rule_match"] for p in pairs if p["in_test_set"]),
        "frozen_utc": frozen["frozen_utc"],
        "test_missing": sorted(missing),
    }


def write_report(s: dict, run_id: str, report_dir: Path) -> None:
    order = [b[2] for b in BANDS] + ["no distance"]
    lines = [
        "# Phase 2 task 5: candidate pairs and the frozen test set",
        "",
        f"Run `{run_id}`. Records: {dict(s['records'])} ({s['records_in_scope']} in scope: Boston, "
        "under review or unplaced; cross-border records only appear as the other side of a pair). "
        f"Candidate pairs: **{s['pairs']}**, same brand within {PAIR_M} m or on the same street "
        f"when one side has no coordinates. The rule baseline (same brand within {RULE_M} m) "
        f"calls {s['rule_matches']} of them matches.",
        "",
        "| Distance band | Pairs | In the test set |",
        "| --- | ---: | ---: |",
        *[f"| {b} | {s['by_band'].get(b, 0)} | {s['test_by_band'].get(b, 0)} |" for b in order],
        "",
        "| Source pair | Pairs | In the test set |",
        "| --- | ---: | ---: |",
        *[
            f"| {k} | {v} | {s['test_by_source_pair'].get(k, 0)} |"
            for k, v in sorted(s["by_source_pair"].items())
        ],
        "",
        f"Test set: {sum(s['test_by_band'].values())} pairs, frozen {s['frozen_utc']} in "
        "`models/matching/test_set.json` (seed 20261223, with each pair's sampling weight). It is "
        "drawn before any training label and is never redrawn; training labels never include "
        f"its pairs. The rule calls {s['test_rule_matches']} of the test pairs matches.",
        *(
            [f"Frozen test pairs no longer among the candidates: {s['test_missing']}."]
            if s["test_missing"]
            else []
        ),
    ]
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "02_pairs.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
