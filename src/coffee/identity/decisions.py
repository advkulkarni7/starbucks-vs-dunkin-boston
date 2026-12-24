"""Phase 2 task 5/6: D46 link decisions and the review 6 file.

D46: outside Logan, auto-accept = same brand within 75 m with the same house number and street;
auto-reject = more than 150 m apart with different house numbers; the rest is the uncertain band
(review 6). At Logan: records naming different gates or terminals are auto-rejected, the same
named gate is auto-accepted, the rest go to review 7. Labeled pairs keep their labels. A kept model
only orders the band.

Review 6 drafts (D46: drafted by the automated process, confirmed by the user) come from the parcel evidence of
D47 and the address comparison, each with its reason. They sit in draft columns; the ``label``
column stays empty until the user confirms.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pandas as pd

from coffee import ROOT
from coffee.identity import parcels as d47mod
from coffee.identity.license_parse import franchisee_labels
from coffee.identity.pairs import LABEL_COLS, _rows, _side

GATE = re.compile(r"\bgate\s*([a-e])\s?(\d{1,2})\b|\b([a-e])(\d{1,2})\b", re.I)
TERMINAL = re.compile(r"\b(?:terminal|term|trmnl)\s+([a-e])\b", re.I)


def logan_names(rec: dict) -> tuple[str | None, str | None]:
    """(gate, terminal) a record names. A gate is a letter and a number (B18, C29, B1-B3); a
    letter alone (Gate C) or an explicit terminal gives the terminal only."""
    gate = rec.get("gate")
    if gate and not re.search(r"\d", gate):
        gate = None  # a concourse letter, not a named gate
    text = " ".join(x for x in (rec.get("name"), rec.get("address")) if x)
    if gate is None and "gate" in text.lower():
        m = GATE.search(text)
        if m:
            gate = (m.group(1) or m.group(3)).upper() + (m.group(2) or m.group(4))
    term = rec.get("terminal")
    if term is None:
        m = TERMINAL.search(text)
        term = m.group(1).upper() if m else None
    if term is None and gate:
        term = gate[0]
    if term is None and rec.get("gate"):
        term = rec["gate"][0]
    return gate, term


def logan_decision(a: dict, b: dict) -> tuple[str, str]:
    ga, ta = logan_names(a)
    gb, tb = logan_names(b)
    if ta and tb and ta != tb:
        return "auto_reject", f"Logan: different terminals ({ta} vs {tb})"
    if ga and gb:
        if ga == gb:
            return "auto_accept", f"Logan: same named gate ({ga})"
        return "auto_reject", f"Logan: different named gates ({ga} vs {gb})"
    return "review_7", "Logan: no shared gate or terminal named on both records"


def decide(con) -> list[dict]:
    recs = {
        r["record_id"]: r
        for r in _rows(
            con,
            """
        SELECT r.*, coalesce(n.name_raw, e.name) AS name
        FROM idn_record r
        LEFT JOIN obs_license l ON l.observation_id = r.record_id
        LEFT JOIN stg_license_norm n ON n.snapshot_id = l.snapshot_id
             AND n.row_number = l.row_number AND n.brand = l.brand
        LEFT JOIN ev_brand_place e ON e.observation_id = r.record_id""",
        )
    }
    labeled = {r["pair_id"]: r["label"] for r in _rows(con, "SELECT pair_id, label FROM lbl_pair")}
    out = []
    for p in _rows(con, "SELECT * FROM idn_pair ORDER BY pair_id"):
        if p["pair_id"] in labeled:
            d, why = f"labeled_{labeled[p['pair_id']]}", "human label (reviews 4-5)"
        elif p["logan_pair"]:
            d, why = logan_decision(recs[p["a_id"]], recs[p["b_id"]])
        elif p["rule_match"] and p["house_number"] == "same" and p["street"] == "same":
            d, why = "auto_accept", "within 75 m, same house number and street"
        elif p["distance_m"] is not None and p["distance_m"] > 150 and p["house_number"] != "same":
            d, why = "auto_reject", "more than 150 m apart, house numbers differ"
        else:
            d, why = "review_6", "uncertain band"
        out.append({"pair_id": p["pair_id"], "decision": d, "basis": why})
    con.register("_d", pd.DataFrame(out))
    con.execute("CREATE OR REPLACE TABLE idn_decision AS SELECT * FROM _d")
    con.unregister("_d")
    return out


def draft(con, a_id: str, b_id: str, pair: dict) -> tuple[str, str]:
    """A draft label for a review 6 pair: D47 parcel evidence plus the address comparison."""
    lab, why = d47mod.d47(con, a_id, b_id)
    same_addr = pair["house_number"] == "same" and pair["street"] == "same"
    if lab == "match":
        return "match", why
    if "second counter" in why:
        return "unsure", why
    if "different parcels" in why:
        if same_addr:
            return "unsure", why + "; same street address"
        return "non_match", why + "; different addresses"
    # a point with no parcel within 30 m
    if same_addr:
        return "unsure", why + "; same street address"
    if pair["distance_m"] is not None and pair["distance_m"] > 75:
        return "non_match", why + f"; different addresses, {round(pair['distance_m'])} m apart"
    return "unsure", why + "; addresses differ or are missing"


def write_review6(con, path: Path, order: dict[str, float] | None = None) -> int:
    """Build field/review6_uncertain_band.csv with draft columns; never overwrite labels."""
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            if any((r.get("label") or "").strip() for r in csv.DictReader(f)):
                print(f"decisions: {path} has labels; it is kept as is")
                return 0
    band = _rows(
        con,
        """SELECT p.* FROM idn_pair p JOIN idn_decision d USING (pair_id)
                         WHERE d.decision = 'review_6'""",
    )
    order = order or {}
    band.sort(key=lambda p: (-(order.get(p["pair_id"]) or 0), p["distance_m"] or 0, p["pair_id"]))
    recs = {
        r["record_id"]: r
        for r in _rows(
            con,
            """
        SELECT r.*, coalesce(n.name_raw, e.name) AS name FROM idn_record r
        LEFT JOIN obs_license l ON l.observation_id = r.record_id
        LEFT JOIN stg_license_norm n ON n.snapshot_id = l.snapshot_id
             AND n.row_number = l.row_number AND n.brand = l.brand
        LEFT JOIN ev_brand_place e ON e.observation_id = r.record_id""",
        )
    }
    labels = franchisee_labels(con)
    rows = []
    for i, p in enumerate(band, 1):
        lab, why = draft(con, p["a_id"], p["b_id"], p)
        a, b = _side(recs[p["a_id"]], labels), _side(recs[p["b_id"]], labels)
        rows.append(
            {
                "review_id": f"R6-{i:03d}",
                "pair_id": p["pair_id"],
                "brand": p["brand"],
                "distance_m": "" if p["distance_m"] is None else round(p["distance_m"]),
                **{f"a_{k}": v for k, v in a.items()},
                **{f"b_{k}": v for k, v in b.items()},
                "draft_label": lab,
                "draft_reason": why,
                **{c: "" for c in LABEL_COLS},
            }
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def run_decisions(cfg, con, run_id: str, args=None) -> dict:
    from collections import Counter

    out = decide(con)
    counts = dict(Counter(d["decision"] for d in out))
    print(f"decisions: {counts}")
    return {"counts": counts}


ROOT_FIELD = ROOT / "field"
