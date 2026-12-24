"""Phase 2 task 11: quality checks and the inventory report (reports/02_inventory.md).

- One disposition per source record (all 884 records: licenses, Overture, OSM, in or out of
  scope), from the outlet tables; every record has exactly one.
- A waterfall from the 153 license hits to qualified street outlets, with the sums checked.
- The source overlap matrix, unresolved outlets by neighborhood, and a sensitivity check that
  adds the plausible unresolved outlets back. The blind audit is reports/02_blind_audit.md.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pandas as pd

from coffee import ROOT

PLAUSIBLE = ("corroborated", "other_license_at_address")


def dispositions(con) -> list[dict]:
    """idn_disposition: one row per record with its disposition."""
    q = lambda s: con.execute(s).fetchall()  # noqa: E731
    recs = q("SELECT record_id, source_id, brand, in_scope, membership FROM idn_record")
    bridge = {
        r[0]: r[1:]
        for r in q("""
        SELECT b.observation_id, b.decision, o.access_tier, o.operating_status, o.plausibility,
               o.license_id IS NOT NULL
        FROM bridge_outlet_evidence b LEFT JOIN dim_outlet o USING (outlet_id)""")
    }
    out = []
    for rid, src, brand, in_scope, _membership in recs:
        if not in_scope:
            d = "context: outside Boston (cross-border, D44)"
        elif rid not in bridge:
            d = "MISSING"
        else:
            decision, tier, status, plaus, licensed = bridge[rid]
            if decision == "venue_evidence":
                d = "Logan terminal-level evidence (no counter named)"
            elif decision == "same_address_unconfirmed":
                d = "unconfirmed duplicate of a licensed outlet (D52)"
            elif not licensed:
                d = ("evidence only: duplicate listing" if status == "duplicate_listing" else
                     f"evidence only: {status} ({plaus})")  # fmt: skip
            elif decision == "anchor":
                d = f"licensed outlet: {tier}" + (f", {status}" if status != "operating" else "")
            else:
                d = f"linked to a licensed outlet ({tier})"
        out.append({"record_id": rid, "source_id": src, "brand": brand, "disposition": d})
    con.register("_d", pd.DataFrame(out))
    con.execute("CREATE OR REPLACE TABLE idn_disposition AS SELECT * FROM _d")
    con.unregister("_d")
    return out


def waterfall(con) -> list[tuple[str, int, int]]:
    """(step, Dunkin', Starbucks) from license hits to qualified street outlets; each 'less' row
    is subtracted, and the last row must equal the eligible primary count."""
    q = lambda s: dict(con.execute(s).fetchall())  # noqa: E731

    def by_brand(where: str) -> tuple[int, int]:
        d = q(f"SELECT brand, COUNT(*) FROM dim_outlet WHERE license_id IS NOT NULL AND {where} "
              "GROUP BY 1")  # fmt: skip
        return d.get("Dunkin", 0), d.get("Starbucks", 0)

    hits = q("SELECT brand, COUNT(*) FROM obs_license GROUP BY 1")
    rows = [("License hits (substring set, S01)", hits.get("Dunkin", 0), hits.get("Starbucks", 0))]
    steps = [  # a partition of the licensed outlets; the remainder is the primary set
        ("less: Logan counters (travel view)", "travel_view"),
        ("less: controlled campus or host", "access_tier = 'controlled_campus'"),
        ("less: unresolved (hospital, mobile, no coordinates)", "access_tier = 'unresolved'"),
        ("less: not operating (temporarily closed or disputed)",
         "access_tier IN ('primary', 'secondary') AND operating_status <> 'operating'"),
        ("less: under boundary or shore review",
         "access_tier IN ('primary', 'secondary') AND operating_status = 'operating'"
         " AND membership <> 'boston'"),
        ("less: counters inside a public host (secondary set)",
         "access_tier = 'secondary' AND operating_status = 'operating'"
         " AND membership = 'boston'"),
    ]  # fmt: skip
    for label, where in steps:
        d, s = by_brand(where)
        rows.append((label, d, s))
    d, s = by_brand("eligible_primary")
    rows.append(("Qualified street outlets (primary set)", d, s))
    return rows


def write_report(con, run_id: str, target: Path) -> dict:
    q = lambda s: con.execute(s).fetchall()  # noqa: E731
    disp = dispositions(con)
    missing = [d for d in disp if d["disposition"] == "MISSING"]
    counts = Counter((d["disposition"], d["source_id"]) for d in disp)
    disp_rows = sorted({k[0] for k in counts})
    wf = waterfall(con)
    sums_ok = all(wf[0][i] - sum(r[i] for r in wf[1:-1]) == wf[-1][i] for i in (1, 2))
    portal = q("""SELECT brand, SUM(in_portal_set::INT), COUNT(*) FROM obs_license GROUP BY 1
                  ORDER BY 1""")
    overlap = q("""SELECT sources, brand, COUNT(*) FROM dim_outlet
                   WHERE operating_status <> 'duplicate_listing' GROUP BY ALL ORDER BY 1, 2""")
    nbhd = q("""
        SELECT coalesce(g.neighborhood, '(none)') AS n,
               COUNT(*) FILTER (WHERE o.license_id IS NOT NULL),
               COUNT(*) FILTER (WHERE o.license_id IS NULL)
        FROM dim_outlet o LEFT JOIN geo_observation g ON g.observation_id = o.point_from
        WHERE o.access_tier = 'unresolved' AND o.membership = 'boston'
          AND o.operating_status NOT IN ('duplicate_listing', 'listed_closed')
        GROUP BY 1 ORDER BY 2 + 3 DESC, 1""")
    sens = q(f"""
        SELECT brand,
               SUM(eligible_primary::INT),
               SUM(eligible_secondary::INT),
               SUM((license_id IS NULL AND plausibility IN {PLAUSIBLE} AND membership = 'boston'
                    AND operating_status NOT IN ('duplicate_listing', 'listed_closed'))::INT),
               SUM((license_id IS NOT NULL AND access_tier = 'unresolved'
                    AND membership = 'boston')::INT)
        FROM dim_outlet GROUP BY 1 ORDER BY 1""")
    lines = [
        "# Phase 2 task 11: inventory quality checks",
        "",
        f"Run `{run_id}`. Every call behind these counts after 24 Dec 2026 was **decided by "
        "the automated process, not human-reviewed (D51)**; labels from reviews 4-6 were drafted by the automated process and "
        "confirmed by the user. Counts are **observed** records and outlets.",
        "",
        "## Waterfall: license hits to qualified street outlets",
        "",
        "| Step | Dunkin' | Starbucks |",
        "| --- | ---: | ---: |",
        *[f"| {a} | {b} | {c} |" for a, b, c in wf],
        "",
        f"The steps sum: {'yes' if sums_ok else 'NO'}. The portal word search finds "
        + "; ".join(f"{b} {p} of {n}" for b, p, n in portal)
        + " (the substring rule adds the slash-joined venue names). The qualified street outlets "
        "still need Phase 3 snapping; secondary counters keep host hours.",
        "",
        "## Every source record has one disposition",
        "",
        f"{len(disp)} records, {len(missing)} without a disposition.",
        "",
        "| Disposition | S01 | S02 | S11 |",
        "| --- | ---: | ---: | ---: |",
        *[
            f"| {d} | {counts.get((d, 'S01'), 0)} | {counts.get((d, 'S02'), 0)} | "
            f"{counts.get((d, 'S11'), 0)} |"
            for d in disp_rows
        ],  # fmt: skip
        "",
        "## Source overlap (outlets by the sources that list them)",
        "",
        "| Sources | Brand | Outlets |",
        "| --- | --- | ---: |",
        *[f"| {a} | {b} | {c} |" for a, b, c in overlap],
        "",
        "Overture and OSM are treated as independent listings; a source that republishes another "
        "would not be (playbook 4.3).",
        "",
        "## Unresolved outlets in Boston by neighborhood",
        "",
        "| Neighborhood | Licensed | Evidence only |",
        "| --- | ---: | ---: |",
        *[f"| {a} | {b} | {c} |" for a, b, c in nbhd],
        "",
        "## Sensitivity: plausible unresolved outlets included",
        "",
        "| Brand | Primary set | Primary + secondary | Plausible evidence-only | "
        "Licensed but unresolved | Primary + secondary + both |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        *[f"| {b} | {p} | {ps} | {e} | {u} | {ps + e + u} |" for b, p, ps, e, u in sens],
        "",
        "Plausible evidence-only means corroborated by Overture and OSM, or an active food "
        "license under another name at the address; listed-closed and duplicate listings are "
        "left out. Phase 5 reports how recommendations move when these are added.",
        "",
        "Matching accuracy is in `models/matching/model_card.md` (frozen test set; rule baseline "
        "F1 0.952, logistic regression 0.955, statistically indistinguishable) and the blind "
        "audit in `reports/02_blind_audit.md` (40/40 agreement with automated labels). Sample "
        "accuracy cannot establish that the directory is complete (playbook 4.3).",
        "",
    ]
    target.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return {"records": len(disp), "missing": len(missing), "waterfall_sums": sums_ok,
            "qualified": {"Dunkin": wf[-1][1], "Starbucks": wf[-1][2]}}  # fmt: skip


def run_qa(cfg, con, run_id: str, args=None) -> dict:
    out = write_report(con, run_id, ROOT / "reports" / "02_inventory.md")
    if out["missing"] or not out["waterfall_sums"]:
        raise RuntimeError(f"qa failed: {out}")
    print(f"qa: {out}")
    return out
