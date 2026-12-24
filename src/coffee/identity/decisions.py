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

from coffee import ROOT, SEED
from coffee.identity import parcels as d47mod
from coffee.identity.license_parse import franchisee_labels
from coffee.identity.normalize import norm_text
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


def rule_decision(p: dict, recs: dict) -> tuple[str, str]:
    """What the D46 rule says about a pair, labels aside."""
    if p["logan_pair"]:
        return logan_decision(recs[p["a_id"]], recs[p["b_id"]])
    if p["rule_match"] and p["house_number"] == "same" and p["street"] == "same":
        return "auto_accept", "within 75 m, same house number and street"
    if p["distance_m"] is not None and p["distance_m"] > 150 and p["house_number"] != "same":
        return "auto_reject", "more than 150 m apart, house numbers differ"
    return "review_6", "uncertain band"


def review6_labels(path: Path | None = None) -> dict[str, str]:
    """A review file's labels by pair id (review 6 by default; review 7 too). D46: labeled pairs
    keep their labels, so a labeled pair is never moved by a later rule change."""
    path = path or ROOT_FIELD / "review6_uncertain_band.csv"
    if not path.exists():
        return {}
    return {r["pair_id"]: r["label"].strip() for r in _read_csv(path)
            if (r.get("label") or "").strip()}  # fmt: skip


def decide(con, review6: Path | None = None) -> list[dict]:
    """idn_decision: a pair's decision (a human label wins, else the D46 rule) and, in ``rule``,
    what the rule alone says."""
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
    band = review6_labels(review6)
    logan = review6_labels(ROOT_FIELD / "review7_logan_pairs.csv")
    desk = review6_labels(ROOT_FIELD / "short_locator_checklist.csv")  # D45 short checklist
    out = []
    for p in _rows(con, "SELECT * FROM idn_pair ORDER BY pair_id"):
        rule, rule_why = rule_decision(p, recs)
        if p["pair_id"] in labeled:
            d, why = f"labeled_{labeled[p['pair_id']]}", "human label (reviews 4-5)"
        elif p["pair_id"] in desk:
            d, why = (
                f"labeled_{desk[p['pair_id']]}",
                ("the automated process desk check, not human-reviewed (short checklist, D45, D51)"),
            )
        elif p["pair_id"] in band:
            d, why = f"labeled_{band[p['pair_id']]}", "human label (review 6)"
        elif p["pair_id"] in logan:
            d, why = (
                f"labeled_{logan[p['pair_id']]}",
                "the automated process label, not human-reviewed (review 7, D51)",
            )
        else:
            d, why = rule, rule_why
        out.append({"pair_id": p["pair_id"], "decision": d, "basis": why, "rule": rule})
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


NEAR_M = 75  # D48: the test set found no false match within 75 m

DIRECTIONS = {"e": "east", "w": "west", "n": "north", "s": "south"}
STREET_TYPES = frozenset(
    [
        "st",
        "street",
        "ave",
        "av",
        "avenue",
        "blvd",
        "boulevard",
        "rd",
        "road",
        "sq",
        "square",
        "pl",
        "place",
        "plz",
        "plaza",
        "pkwy",
        "parkway",
        "hwy",
        "highway",
        "ter",
        "terrace",
        "dr",
        "drive",
        "way",
        "ct",
        "ln",
        "lane",
        "row",
        "cir",
        "circle",
    ]
)
BRAND_WORDS = re.compile(
    r"\b(dunkin|donuts?|donut|starbucks|coffee|company|co|cafe|franchisee|dba|llc|inc|corp|at|the)"
    r"\b|\d+"
)


def street_words(core: str | None) -> list[str]:
    """The street name for a loose comparison: directions spelled out (E = East) and the words
    after the first street type dropped, which are a store or host name
    ('court st steaming kettle' -> ['court'])."""
    out: list[str] = []
    for t in (core or "").split():
        if t in STREET_TYPES and out:
            break
        out.append(DIRECTIONS.get(t, t))
    return out


def loose_same_address(a: dict, b: dict) -> str | None:
    """[D48, D49] Whether two records give the same street address once spelling is evened out:
    the same house number and the same street words, or the same words with a direction given
    on one side only (749 Broadway = 749 E Broadway). Returns how they agree, or None."""
    if not a.get("house_number") or a.get("house_number") != b.get("house_number"):
        return None
    wa, wb = street_words(a.get("street_core")), street_words(b.get("street_core"))
    if wa and wa == wb:
        return "same street address once spelling is evened out"
    dirs = set(DIRECTIONS.values())
    ca, cb = [t for t in wa if t not in dirs], [t for t in wb if t not in dirs]
    if ca and ca == cb:
        return "same street address, a direction given on one side only"
    return None


def counter_name(name: str | None) -> str:
    """What a record's name says beyond the brand: a counter or place name ('city place'), or ''."""
    return " ".join(BRAND_WORDS.sub(" ", norm_text(name or "")).split())


class Band:
    """Parcel, license and neighbor lookups the D48 recheck needs, read once."""

    def __init__(self, con):
        self.con = con
        self.parcel = dict(
            con.execute("SELECT record_id, gis_id FROM geo_record_parcel").fetchall()
        )
        self.licenses: dict[tuple[str, str], set[str]] = {}
        for rid, gis, brand in con.execute(
            "SELECT record_id, gis_id, brand FROM geo_record_parcel "
            "WHERE source_id = 'S01' AND gis_id IS NOT NULL"
        ).fetchall():
            self.licenses.setdefault((gis, brand), set()).add(rid)

    def license_tie(self, r: dict) -> set[str]:
        """The same-brand license(s) a record stands for: itself if it is one, else those on
        its parcel."""
        if r["source_id"] == "S01":
            return {r["record_id"]}
        return self.licenses.get((self.parcel.get(r["record_id"]), r["brand"]), set())

    def others_nearby(self, a: dict, b: dict) -> int:
        """Same-brand records other than the pair within 75 m of either point."""
        return self.con.execute(
            f"""
            SELECT COUNT(DISTINCT y.record_id) FROM idn_record x, idn_record y
            WHERE x.record_id IN (?, ?) AND y.brand = ? AND y.record_id NOT IN (?, ?)
              AND x.lon IS NOT NULL AND y.lon IS NOT NULL
              AND ST_DWithin(ST_Transform(ST_Point(x.lon, x.lat), 'EPSG:4326', 'EPSG:26986'),
                             ST_Transform(ST_Point(y.lon, y.lat), 'EPSG:4326', 'EPSG:26986'),
                             {NEAR_M})""",
            [a["record_id"], b["record_id"], a["brand"], a["record_id"], b["record_id"]],
        ).fetchall()[0][0]


def two_store_evidence(band: Band, a: dict, b: dict) -> str | None:
    """[D48] Explicit evidence that two close records are two stores: differently named
    counters, or each record standing for its own same-brand license. A shared street address
    rules out the license reading (one address, one store)."""
    ca, cb = counter_name(a.get("name")), counter_name(b.get("name"))
    if ca and cb and ca not in cb and cb not in ca:
        return f"differently named counters ('{ca}' vs '{cb}')"
    if loose_same_address(a, b):
        return None
    ta, tb = band.license_tie(a), band.license_tie(b)
    if len(ta) == 1 and len(tb) == 1 and ta != tb:
        return "two same-brand licenses, one for each record"
    return None


def recheck(band: Band, pair: dict, a: dict, b: dict, lab: str, why: str) -> tuple[str, str]:
    """[D48, D49] Second pass over a D47 draft.

    - A draft match more than 75 m apart on a campus or venue parcel becomes unsure and goes to
      the short locator checklist.
    - A draft non_match within 75 m stays non_match only with explicit evidence of two stores;
      otherwise match when no other same-brand record is within 75 m, else unsure.
    - A draft non_match beyond 75 m whose records give the same street address once spelling is
      evened out becomes unsure (D49: different parcels make same-address pairs unsure).
    """
    d = pair["distance_m"]
    if d is None:
        return lab, why
    if lab == "match" and d > NEAR_M:
        ga, gb = band.parcel.get(a["record_id"]), band.parcel.get(b["record_id"])
        reason = d47mod.campus_reason(band.con, ga) if ga and ga == gb else None
        if reason:
            return "unsure", (
                f"D48: {round(d)} m apart on a campus or venue parcel ({reason}); "
                "to the short locator checklist"
            )
    if lab == "non_match" and d <= NEAR_M:
        ev = two_store_evidence(band, a, b)
        if ev:
            return "non_match", f"{why}; D48 recheck: {ev}"
        n = band.others_nearby(a, b)
        if n == 0:
            return "match", (
                f"D48 recheck: {round(d)} m apart, no evidence of two stores, no other "
                "same-brand record within 75 m"
            )
        return "unsure", (
            f"D48 recheck: {round(d)} m apart, no evidence of two stores, {n} other same-brand "
            "record(s) within 75 m"
        )
    if lab == "non_match":
        same = loose_same_address(a, b)
        if same and "different parcels" in why:
            return "unsure", f"{why.split('; ')[0]}; D49: {same}"
    return lab, why


def _band_records(con) -> dict[str, dict]:
    return {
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
    recs = _band_records(con)
    lookups = Band(con)
    labels = franchisee_labels(con)
    rows = []
    for i, p in enumerate(band, 1):
        lab, why = draft(con, p["a_id"], p["b_id"], p)
        lab, why = recheck(lookups, p, recs[p["a_id"]], recs[p["b_id"]], lab, why)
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
    rule = dict(Counter(d["rule"] for d in out))
    print(f"decisions: {counts}")
    print(f"decisions: the rule alone: {rule}")
    if counts.get("review_6"):
        print(f"decisions: {counts['review_6']} band pairs are not in the labeled review 6 file")
    return {"counts": counts, "rule_counts": rule}


ROOT_FIELD = ROOT / "field"


def _read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def confirm_review6(con, path: Path, confirmed_on: str) -> list[dict]:
    """Write the labels of review 6 once the user has confirmed the drafts with exceptions that
    are rules (D48, D49). Each line's label is its draft after ``recheck``; the draft columns keep
    what the user saw. A line the recheck changed says so in its notes: D48 changes are the
    user's own exceptions; a D49 spelling change was made after the confirmation and says it is
    not yet checked by the user. Lines that already carry a label are kept. Returns the changes."""
    rows = _read_csv(path)
    pairs = {p["pair_id"]: p for p in _rows(con, "SELECT * FROM idn_pair")}
    recs = _band_records(con)
    lookups = Band(con)
    base = f"drafted by the automated process, confirmed by the user {confirmed_on}"
    changes = []
    for r in rows:
        if (r.get("label") or "").strip():
            continue
        p = pairs[r["pair_id"]]
        lab, why = recheck(
            lookups, p, recs[p["a_id"]], recs[p["b_id"]], r["draft_label"], r["draft_reason"]
        )
        note = base
        if lab != r["draft_label"]:
            if "D49:" in why:
                note += (
                    f"; changed from the draft ({r['draft_label']}) by the automated process after the "
                    f"confirmation: {why.split('D49: ')[1]} (D49); not yet checked by the user"
                )
            else:
                note += f"; changed from the draft ({r['draft_label']}) by the D48 exception: {why}"
            changes.append(
                {"review_id": r["review_id"], "from": r["draft_label"], "to": lab, "why": why}
            )
        elif why != r["draft_reason"]:
            note += f"; {why.split('; ')[-1]}"  # the D48 recheck kept the draft, with its evidence
        r.update({"label": lab, "labeled_date": confirmed_on, "notes": note})
    _write_csv(path, rows)
    return changes


def parcel_address(con, gis_id: str | None, keep: int = 3) -> str:
    """A parcel's addresses for a report: the shortest few (unit rows of a condo parcel are
    longer), then how many more."""
    if gis_id is None:
        return ""
    addrs = [a for (a,) in con.execute(
        "SELECT DISTINCT trim(full_address) AS a FROM geo_parcel WHERE gis_id = ? "
        "AND full_address IS NOT NULL ORDER BY length(a), a", [gis_id]).fetchall()]  # fmt: skip
    more = f" (+{len(addrs) - keep} more)" if len(addrs) > keep else ""
    return " / ".join(sorted(addrs[:keep])) + more


def write_locator_queue(con, review6: Path, target: Path) -> int:
    """[D45, D48] Queue the review 6 lines D48 made unsure (pairs far apart on a campus or venue
    parcel) for the short post-matching locator checklist. One line per pair, with the parcel
    and why it qualifies. The checklist itself is built after matching."""
    lines = [r for r in _read_csv(review6) if (r.get("notes") or "").find("D48: ") >= 0
             and r["label"] == "unsure" and "campus or venue parcel" in r["notes"]]  # fmt: skip
    if not lines:
        return 0
    parcel = dict(con.execute("SELECT record_id, gis_id FROM geo_record_parcel").fetchall())
    out = []
    for i, r in enumerate(lines, 1):
        gis = parcel.get(r["a_record_id"])
        addr = parcel_address(con, gis)
        out.append(
            {
                "queue_id": f"SL-{i:03d}",
                "from_review": "review 6",
                "review_id": r["review_id"],
                "pair_id": r["pair_id"],
                "brand": r["brand"],
                "distance_m": r["distance_m"],
                "parcel_gis_id": gis,
                "parcel_address": addr,
                "parcel_qualifies_as": d47mod.campus_reason(con, gis),
                "a_name": r["a_name"],
                "a_address": r["a_address"],
                "a_point": r["a_point"],
                "b_name": r["b_name"],
                "b_address": r["b_address"],
                "b_point": r["b_point"],
                "question": "How many stores of this brand does the locator list on this "
                "parcel, and which record is which?",
                "status": "queued for the short locator checklist (built after matching)",
            }
        )
    _write_csv(target, out)
    return len(out)


def venue(pair: dict, parcel: dict, campus: set[str]) -> str:
    """The audit's venue stratum: Logan, a campus or venue parcel (D48), or street."""
    if pair["logan_pair"]:
        return "logan"
    if parcel.get(pair["a_id"]) in campus or parcel.get(pair["b_id"]) in campus:
        return "campus_venue"
    return "street"


def allocate(sizes: dict[str, int], n: int) -> dict[str, int]:
    """Split n draws across strata in proportion to size, at least one from each non-empty
    stratum, never more than a stratum holds (largest remainder)."""
    live = {k: v for k, v in sizes.items() if v > 0}
    n = min(n, sum(live.values()))
    order = sorted(live, key=lambda k: (-live[k], k))
    if n < len(live):  # fewer draws than strata: the largest strata get one each
        return dict.fromkeys(order[:n], 1)
    take = dict.fromkeys(live, 1)
    left = n - len(live)
    while left > 0:
        room = [k for k in order if live[k] > take[k]]
        weight = sum(live[k] for k in room)
        quota = {k: left * live[k] / weight for k in room}
        whole = {k: min(int(quota[k]), live[k] - take[k]) for k in room}
        if sum(whole.values()) == 0:  # one more draw to the largest remainder
            k = max(room, key=lambda k: (quota[k], live[k], k))
            whole = {k: 1}
        for k, v in whole.items():
            take[k] += v
            left -= v
    return take


def split_evenly(sizes: dict[str, int], n: int) -> dict[str, int]:
    """n draws split evenly across groups (brands), a group short of its share giving the rest
    to the larger groups."""
    take = dict.fromkeys(sizes, 0)
    left = min(n, sum(sizes.values()))
    while left > 0:
        for k in sorted(sizes, key=lambda k: (take[k], -sizes[k], k)):
            if take[k] < sizes[k]:
                take[k] += 1
                left -= 1
                break
    return take


def build_blind_audit(con, path: Path, key_path: Path, per_decision: int = 20) -> dict:
    """[D45, D46] Review 11: a blind audit of the rule's links. ``per_decision`` auto-accepted and
    as many auto-rejected pairs, drawn with the project seed, split evenly by brand and then by
    venue (Logan, campus or venue parcel, street) in proportion to size, at least one per
    non-empty venue. Pairs in the frozen test set are left out (already labeled). The field file
    shows the evidence only, in shuffled order: no decision, draft, pair id or distance (the
    distance encodes the rule's own 75 m and 150 m cuts; the points stay for the map). The
    answer key goes to ``key_path`` (gitignored); its SHA-256 is returned so the report can pin
    it."""
    import hashlib
    import random

    labeled = path.exists() and any((r.get("label") or "").strip() for r in _read_csv(path))
    rng = random.Random(SEED)
    parcel = dict(con.execute("SELECT record_id, gis_id FROM geo_record_parcel").fetchall())
    campus = {g for (g,) in con.execute("SELECT gis_id FROM geo_campus_parcel").fetchall()}
    pairs = _rows(
        con,
        """SELECT p.*, d.decision FROM idn_pair p JOIN idn_decision d USING (pair_id)
           WHERE d.decision IN ('auto_accept', 'auto_reject') AND NOT p.in_test_set
           ORDER BY p.pair_id""",
    )
    picked, strata = [], {}
    for decision in ("auto_accept", "auto_reject"):
        pool = [p for p in pairs if p["decision"] == decision]
        brands = sorted({p["brand"] for p in pool})
        even = split_evenly({b: sum(p["brand"] == b for p in pool) for b in brands}, per_decision)
        for b in brands:
            sub = [p for p in pool if p["brand"] == b]
            groups: dict[str, list[dict]] = {}
            for p in sub:
                groups.setdefault(venue(p, parcel, campus), []).append(p)
            take = allocate({v: len(g) for v, g in groups.items()}, even[b])
            for v in sorted(take):
                draw = rng.sample(groups[v], take[v])
                picked += [(decision, v, p) for p in draw]
                strata[f"{decision}/{b}/{v}"] = {"drawn": take[v], "pool": len(groups[v])}
    rng.shuffle(picked)
    recs = _band_records(con)
    labels = franchisee_labels(con)
    rows, key = [], []
    for i, (decision, v, p) in enumerate(picked, 1):
        a, b = _side(recs[p["a_id"]], labels), _side(recs[p["b_id"]], labels)
        side = {f"a_{k}": a[k] for k in ("source", "name", "address", "detail", "point")}
        side |= {f"b_{k}": b[k] for k in ("source", "name", "address", "detail", "point")}
        rows.append({"audit_id": f"BA-{i:02d}", "brand": p["brand"], **side}
                    | {c: "" for c in LABEL_COLS})  # fmt: skip
        key.append({"audit_id": f"BA-{i:02d}", "pair_id": p["pair_id"], "decision": decision,
                    "venue": v, "brand": p["brand"]})  # fmt: skip
    if labeled:  # never overwritten; say whether today's draw is still the labeled one
        kept = _read_csv(key_path) if key_path.exists() else []
        same = [{k: str(v) for k, v in x.items()} for x in key] == kept
        warn = "" if same else " (WARNING: the auto pools changed since it was drawn)"
        print(f"decisions: {path} has labels; it is kept as is{warn}")
        digest = hashlib.sha256(key_path.read_bytes()).hexdigest() if key_path.exists() else None
        return {"lines": len(kept), "strata": strata, "key_sha256": digest, "kept": True,
                "draw_unchanged": same}  # fmt: skip
    _write_csv(path, rows)
    _write_csv(key_path, key)
    digest = hashlib.sha256(key_path.read_bytes()).hexdigest()
    return {"lines": len(rows), "strata": strata, "key_sha256": digest}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | tuple[None, None]:
    """95% Wilson interval for k of n."""
    if n == 0:
        return None, None
    ph = k / n
    centre = (ph + z * z / (2 * n)) / (1 + z * z / n)
    half = z * ((ph * (1 - ph) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def score_blind_audit(field: Path, key_path: Path) -> dict:
    """[D45, D51] Agreement between the blind audit's labels and the rule's decisions: an
    auto-accept agrees with a match label, an auto-reject with a non_match; unsure labels are
    counted and left out. The labels are the automated process's (D51), so this is agreement with the automated process's
    labels, not accuracy against human ground truth."""
    labels = {r["audit_id"]: r for r in _read_csv(field)}
    lines = []
    for k in _read_csv(key_path):
        r = labels[k["audit_id"]]
        lab = (r.get("label") or "").strip()
        want = "match" if k["decision"] == "auto_accept" else "non_match"
        agrees = None if lab in ("", "unsure") else lab == want
        lines.append({**k, "label": lab, "agrees": agrees, "notes": r.get("notes", "")})
    sure = [x for x in lines if x["agrees"] is not None]

    def share(xs):
        k = sum(x["agrees"] for x in xs)
        lo, hi = wilson(k, len(xs))
        return {"agree": k, "n": len(xs), "rate": k / len(xs) if xs else None, "lo": lo, "hi": hi}

    groups = {"all": sure}
    for field_name in ("decision", "brand", "venue"):
        for v in sorted({x[field_name] for x in sure}):
            groups[f"{field_name}={v}"] = [x for x in sure if x[field_name] == v]
    return {
        "lines": lines,
        "unsure": len(lines) - len(sure),
        "groups": {g: share(xs) for g, xs in groups.items()},
    }


def _label_note(notes: str) -> str:
    """The free note a label carries after its provenance text."""
    return notes.split("2026-12-24; ", 1)[1] if "2026-12-24; " in notes else ""


def write_audit_report(con, scored: dict, key_sha256: str | None, target: Path) -> None:
    """reports/02_blind_audit.md: agreement of the blind audit with the rule, every disagreement
    with its evidence, and the provenance of the labels."""
    recs = _band_records(con)
    pairs = {p["pair_id"]: p for p in _rows(con, "SELECT * FROM idn_pair")}
    g = scored["groups"]

    def pct(x):
        return (
            "n/a"
            if x["rate"] is None
            else (
                f"{x['agree']}/{x['n']} = {x['rate']:.0%} "
                f"(95% interval {x['lo']:.0%}-{x['hi']:.0%})"
            )
        )

    names = {"all": "All sure labels", "decision=auto_accept": "Auto-accepted links",
             "decision=auto_reject": "Auto-rejected links"}  # fmt: skip
    rows = [[names.get(k, k.replace("=", ": ")), pct(v)] for k, v in g.items()]
    off = [x for x in scored["lines"] if x["agrees"] is False]
    body = []
    for x in off:
        p = pairs.get(x["pair_id"])
        a, b = (recs[p["a_id"]], recs[p["b_id"]]) if p else ({}, {})
        body.append([x["audit_id"], x["decision"], x["venue"], x["brand"], x["label"],
                     round(p["distance_m"]) if p and p["distance_m"] is not None else "",
                     a.get("address") or "", b.get("address") or "",
                     _label_note(x["notes"])])  # fmt: skip
    lines = [
        "# Review 11: blind audit of the rule's links",
        "",
        "**Provenance [D51]: the 40 labels were decided by the automated process in a separate chat, without the "
        "answer key, and are not human-reviewed.** The figures below are agreement between the "
        "D46 rule and automated labels, not accuracy against human ground truth.",
        "",
        "The file `field/review11_blind_audit.csv` showed the evidence only (sources, names, "
        "addresses, details and points; no decision, draft, pair id or distance). The answer key "
        f"`data/interim/review/review11_blind_audit_key.csv` (SHA-256 `{key_sha256}`) was opened "
        "after the labels were written. An auto-accept agrees with a match label, an auto-reject "
        f"with a non_match label; unsure labels are left out ({scored['unsure']}).",
        "",
        *_md_table(["Group", "Agreement with the rule"], rows),
        "",
        f"## Disagreements ({len(off)})",
        "",
        *(
            _md_table(
                [
                    "Line",
                    "Rule",
                    "Venue",
                    "Brand",
                    "Label",
                    "Metres",
                    "Record A",
                    "Record B",
                    "Label note",
                ],
                body,
            )  # fmt: skip
            if body
            else ["None: every sure label agrees with the rule's decision."]
        ),
        "",
        "With 20 links per side, an interval this wide is the honest reading: the audit can rule "
        "out a poor rule, not certify a near-perfect one. The labeler and the rule's author are "
        "the same system (the automated process), and the map points carry the distance the rule uses, so "
        "agreement here measures consistency, not independent validity.",
        "",
    ]
    target.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def _md_table(head: list[str], rows: list[list]) -> list[str]:
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    out += ["| " + " | ".join(str(x).replace("|", "/") for x in r) + " |" for r in rows]
    return out


def write_review6_report(con, review6: Path, queue: Path, audit: dict, target: Path) -> None:
    """reports/02_review6.md: review 6 as written (counts, every change from the drafts, the
    D48 parcels), the short-checklist queue and the blind audit's strata and key hash."""
    from collections import Counter

    rows = _read_csv(review6)
    labels = Counter(r["label"] for r in rows)
    drafts = Counter(r["draft_label"] for r in rows)
    changed = [r for r in rows if r["label"] != r["draft_label"]]
    campus = [r for r in changed if "campus or venue parcel" in r["notes"]]
    near = [r for r in rows if r["draft_label"] == "non_match" and "D48 recheck" in r["notes"]]
    d49 = [r for r in changed if "(D49)" in r["notes"]]
    qualifying = _rows(
        con,
        """SELECT c.gis_id, c.reasons,
                  COUNT(*) FILTER (WHERE g.brand = 'Dunkin') AS dunkin,
                  COUNT(*) FILTER (WHERE g.brand = 'Starbucks') AS starbucks
           FROM geo_campus_parcel c JOIN geo_record_parcel g USING (gis_id)
           GROUP BY ALL ORDER BY dunkin + starbucks DESC, c.gis_id""",
    )
    n_campus = con.execute("SELECT COUNT(*) FROM geo_campus_parcel").fetchall()[0][0]
    far_match = [r for r in rows if r["draft_label"] == "match" and r["distance_m"]
                 and int(r["distance_m"]) > NEAR_M and r["label"] == "match"]  # fmt: skip
    lines = [
        "# Review 6: the uncertain band, as written",
        "",
        f"`field/review6_uncertain_band.csv`, {len(rows)} lines. Labels drafted by the automated process, "
        "confirmed by the user on 24 Dec 2026 with the D48 exceptions; the draft columns keep "
        "what the user saw. D46: these labels decide the links in the band; the kept model only "
        "ordered the lines.",
        "",
        *_md_table(
            ["Label", "Drafts", "Written"],
            [[k, drafts.get(k, 0), labels.get(k, 0)] for k in ("match", "non_match", "unsure")]
            + [["total", sum(drafts.values()), sum(labels.values())]],
        ),
        "",
        f"## D48: far apart on a campus or venue parcel ({len(campus)} lines, match to unsure)",
        "",
        "A parcel qualifies when an S32 college or S34 hospital point lies on it or it is "
        f"larger than {d47mod.CAMPUS_HA:g} ha: {n_campus} Boston parcels do. The lines below go "
        "to the short locator checklist (`field/short_locator_queue.csv`).",
        "",
        *_md_table(
            ["Line", "Brand", "Metres", "Record A", "Record B", "Why it is unsure"],
            [
                [
                    r["review_id"],
                    r["brand"],
                    r["distance_m"],
                    r["a_address"],
                    r["b_address"],
                    r["notes"].split("D48: ")[1].split("; to the")[0],
                ]
                for r in campus
            ],
        ),  # fmt: skip
        "",
        f"Draft matches more than 75 m apart whose parcel does not qualify stay match "
        f"({len(far_match)}):",
        "",
        *_md_table(
            ["Line", "Metres", "Record A", "Record B", "Draft reason"],
            [
                [r["review_id"], r["distance_m"], r["a_address"], r["b_address"], r["draft_reason"]]
                for r in far_match
            ],
        ),  # fmt: skip
        "",
        f"## D48: non_match drafts within 75 m ({len(near)} lines rechecked)",
        "",
        "A non_match this close stays only with explicit evidence of two stores (differently "
        "named counters, or each record standing for its own same-brand license; a shared street "
        "address rules out the license reading). Without it: match if no other same-brand record "
        "is within 75 m, otherwise unsure. Distances are measured unrounded: a line shown as 75 m "
        "may be just over.",
        "",
        *_md_table(
            ["Line", "Metres", "Record A", "Record B", "Written", "Evidence"],
            [
                [
                    r["review_id"],
                    r["distance_m"],
                    r["a_address"],
                    r["b_address"],
                    r["label"],
                    r["notes"].split("D48 recheck: ")[1],
                ]
                for r in near
            ],
        ),  # fmt: skip
        "",
        f"## D49: same street address once spelling is evened out ({len(d49)} lines)",
        "",
        "The drafts compared addresses by their parsed house number and street, which read "
        "'749 E Broadway' and '749 East Broadway', or '750 Washington' and '750 Washington St NE "
        "Medical Ctr', as different. Evened out (directions spelled out, a store or host name "
        "after the street type dropped, a direction on one side only ignored), these pairs share "
        "an address on two parcels, which D49 makes unsure. Lines within 75 m were already "
        "settled by the D48 recheck; the lines below are beyond it. Changed by the automated process after the "
        "confirmation; "
        + (
            "**accepted by the user on 24 Dec 2026** (consistent with B2-11 and B2-39)."
            if d49 and all("accepted by the user" in r["notes"] for r in d49)
            else "**not yet checked by the user.**"
        ),
        "",
        *_md_table(
            ["Line", "Metres", "Record A", "Record B", "Draft", "Written"],
            [
                [
                    r["review_id"],
                    r["distance_m"],
                    r["a_address"],
                    r["b_address"],
                    r["draft_label"],
                    r["label"],
                ]
                for r in d49
            ],
        ),  # fmt: skip
        "",
        f"## Parcels that qualify under D48 and carry brand records ({len(qualifying)})",
        "",
        *_md_table(
            ["Parcel", "Address", "Qualifies as", "Dunkin' records", "Starbucks records"],
            [
                [
                    q["gis_id"],
                    parcel_address(con, q["gis_id"]),
                    q["reasons"],
                    q["dunkin"],
                    q["starbucks"],
                ]
                for q in qualifying
            ],
        ),  # fmt: skip
        "",
        "## Review 11: blind audit, built",
        "",
        f"`field/review11_blind_audit.csv`, {audit['lines']} lines: 20 auto-accepted and 20 "
        "auto-rejected links (D46), 10 per brand on each side, split by venue in proportion to "
        "size with at least one per venue, drawn with seed 20261223 and shuffled. Frozen test "
        "pairs are left out. The file shows the evidence only: no decision, draft, pair id or "
        "distance. The distance was removed at the user's request (24 Dec 2026) because it "
        "encodes the rule's own 75 m and 150 m thresholds; the points stay, for the map. The "
        "answer key is "
        "`data/interim/review/review11_blind_audit_key.csv` (gitignored), "
        f"SHA-256 `{audit['key_sha256']}`.",
        "",
        *_md_table(
            ["Decision / brand / venue", "Drawn", "Pool"],
            [[k, v["drawn"], v["pool"]] for k, v in sorted(audit["strata"].items())],
        ),
        "",
    ]
    target.write_text("\n".join(lines), encoding="utf-8", newline="\n")
