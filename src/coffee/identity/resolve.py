"""Phase 2 task 6: resolve records into outlets and venues [D43, D46, D51, D52].

Outlets come from the match links (auto-accepted or labeled match) between in-scope records:

- every active license (S01) is one outlet: a counter. Two licenses joined by links are split
  into one outlet each, and the case studies say whether they are two counters (D52);
- an Overture or OSM record joins the outlet of the license it links to (directly, else the
  nearest license in its link group);
- a link group with no license is an evidence-only candidate: never in an access set, kept for
  the sensitivity check (D52). At Logan such records are terminal-level evidence, not outlets;
- the venue is the Logan terminal for Logan outlets, else the S12 parcel of the outlet's point.

Format, access tier and operating status are separate fields (playbook 4.2). Per-outlet calls
from the case studies and desk checks live in config/overrides/outlet_calls.csv, each with its
reason and "decided by the automated process, not human-reviewed" (D51). Cross-border records stay out: they are
context (D44) and get their disposition in the waterfall (task 11).
"""

from __future__ import annotations

import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from coffee import ROOT
from coffee.identity.decisions import _band_records
from coffee.identity.pairs import _rows

MATCH = ("auto_accept", "labeled_match")
OUTLET_CALLS = ROOT / "config" / "overrides" / "outlet_calls.csv"
MOBILE = {"bike", "cart", "truck"}
CLOSED = {"permanently_closed", "closed", "temporarily_closed"}


def _hash(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]


class Groups:
    """Union-find over record ids."""

    def __init__(self):
        self.parent: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> None:
        self.parent[self.find(a)] = self.find(b)


def assign_to_licenses(members: list[str], recs: dict, links: dict, dist: dict) -> dict:
    """Record -> anchoring license for one link group. A license anchors itself; another record
    goes to the license it links to directly (the nearest if several), else, through the group,
    to the license with the fewest hops and then the shortest distance."""
    licenses = sorted(m for m in members if recs[m]["source_id"] == "S01")
    out = {lic: lic for lic in licenses}
    for m in members:
        if m in out:
            continue
        direct = [lic for lic in licenses if lic in links.get(m, ())]
        if direct:
            out[m] = min(direct, key=lambda lic: (dist.get(frozenset((m, lic))) or 1e9, lic))
            continue
        # breadth-first through the group's links
        seen, frontier, hops = {m}, [m], 0
        found: list[str] = []
        while frontier and not found:
            hops += 1
            nxt = []
            for x in frontier:
                for y in links.get(x, ()):
                    if y not in seen:
                        seen.add(y)
                        nxt.append(y)
            found = [y for y in nxt if y in licenses]
            frontier = nxt
        if found:
            out[m] = min(found, key=lambda lic: (_metres(recs[m], recs[lic]), lic))
    return out


def _metres(a: dict, b: dict) -> float:
    if a.get("lon") is None or b.get("lon") is None:
        return 1e9
    # small-distance equirectangular estimate, enough to order candidates
    from math import cos, radians

    dx = (a["lon"] - b["lon"]) * 111_320 * cos(radians((a["lat"] + b["lat"]) / 2))
    dy = (a["lat"] - b["lat"]) * 110_540
    return (dx * dx + dy * dy) ** 0.5


def fmt(lic: dict | None, logan: bool) -> str:
    """Outlet format from the license parse (playbook 4.2)."""
    if logan:
        return "airport_concession"
    if lic is None:
        return "unclassified"
    hint = lic.get("format_hint")
    if hint in MOBILE:
        return f"mobile_{hint}"
    if hint == "kiosk":
        return "licensed_kiosk"
    if lic.get("host") or lic.get("location_label"):
        return "counter_in_host"
    return "street_cafe"


def access_tier(fmt_: str, venue_type: str, logan: bool, lic: dict | None) -> tuple[str, str]:
    """(tier, reason) before any case-study or desk-check call [playbook 4.2, D52]."""
    if logan:
        side = (lic or {}).get("security_side")
        return "travel_view", f"Logan outlet ({side or 'security side not named'})"
    if lic is None:
        return "unresolved", "evidence only: no active license links to it"
    if fmt_.startswith("mobile_"):
        return "unresolved", "mobile format: no fixed public entrance"
    if venue_type == "campus":
        return "controlled_campus", "on a college parcel (S32): campus access not verified"
    if venue_type == "hospital":
        return "unresolved", "on a hospital parcel (S34): host access not verified"
    if fmt_ in ("counter_in_host", "licensed_kiosk"):
        return "secondary", "counter inside a public host (host hours apply)"
    return "primary", "licensed street café; public entrance placed in task 8"


def venue_type_of(campus_reason: str | None, lic: dict | None) -> str:
    r = campus_reason or ""
    if "college:" in r:
        return "campus"
    if "hospital:" in r:
        return "hospital"
    if lic and (lic.get("host") or lic.get("location_label")):
        return "host_building"
    if "larger than" in r:
        return "large_site"
    return "street_building"


def outlet_status(lic: dict | None, statuses: set) -> tuple[str, str]:
    """Operating status and its reason. A license that Overture lists closed is disputed: both
    dated observations stay (playbook 4.2)."""
    listed = ", ".join(sorted(x for x in statuses if x))
    if lic:
        if statuses & CLOSED:
            return "disputed", (
                f"active license {lic['observed_date']}; Overture lists {listed} "
                "(release 2026-12-16)"
            )
        return "operating", f"active license (S01 snapshot {lic['observed_date']})"
    if statuses and statuses <= CLOSED:
        return "listed_closed", f"evidence only: {listed}"
    if "open" in statuses:
        return "listed_open", f"evidence only: {listed}"
    return "unknown", "evidence only: no status in the sources"


def license_index(con) -> dict[tuple[str, str], list[tuple[int, bool]]]:
    """(house number, street) -> [(S01 row number, is a brand row)] over every active food
    license, with the D50 address rules. Other businesses' names are never copied out (D42)."""
    from coffee.identity.normalize import norm_address

    brand_rows = {r[0] for r in con.execute("SELECT row_number FROM stg_license_norm").fetchall()}
    idx: dict[tuple[str, str], list[tuple[int, bool]]] = defaultdict(list)
    for row, addr, zip_ in con.execute(
        "SELECT row_number, address_raw, zip_raw FROM stg_license"
    ).fetchall():
        a = norm_address(addr, zip_)
        if a["house_number"] and a["street_core"]:
            idx[(a["house_number"], a["street_core"])].append((row, row in brand_rows))
    return idx


def plausibility(members: list[dict], statuses: set, idx: dict) -> tuple[str, str]:
    """[D52] How plausible an evidence-only candidate is, with the evidence behind it."""
    if statuses and statuses <= CLOSED:
        return "listed_closed", "every Overture record lists it closed"
    hits = {h for m in members for h in idx.get((m.get("house_number"), m.get("street_core")), [])}
    brand = sorted(r for r, b in hits if b)
    other = sorted(r for r, b in hits if not b)
    if brand:
        return (
            "brand_license_at_address",
            f"a brand license at the same address is not linked (S01 rows {brand})",
        )
    if other:
        return (
            "other_license_at_address",
            f"an active food license under another name at the same address (S01 rows {other})",
        )
    if len({m["source_id"] for m in members}) >= 2:
        return "corroborated", "Overture and OSM both list it; no license at the address"
    return (
        "single_source",
        f"one source only ({members[0]['source_id']}); no license at the address",
    )


def load_calls(path: Path = OUTLET_CALLS) -> dict[str, dict]:
    """Per-outlet calls (case studies, desk checks): outlet_id -> the fields they set."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {r["outlet_id"]: r for r in csv.DictReader(f)}


def resolve(con, calls: dict[str, dict] | None = None) -> dict:
    recs = {k: v for k, v in _band_records(con).items() if v["in_scope"]}
    lic_parse = {
        r["observation_id"]: r
        for r in _rows(
            con,
            """SELECT l.observation_id, l.record_key, l.host, l.operator, l.venue_name,
                      l.location_label, l.store_number, l.gate, l.terminal, l.security_side,
                      l.format_hint, l.observed_date FROM obs_license l""",
        )
    }
    ov = {
        r["observation_id"]: r
        for r in _rows(con, "SELECT observation_id, operating_status, release FROM obs_overture")
    }
    parcel = dict(con.execute("SELECT record_id, gis_id FROM geo_record_parcel").fetchall())
    campus = dict(con.execute("SELECT gis_id, reasons FROM geo_campus_parcel").fetchall())
    terminal = {
        r[0]: (r[1], r[2])
        for r in con.execute(
            "SELECT record_id, terminal, how FROM geo_logan_record_terminal"
        ).fetchall()
    }
    pairs = _rows(
        con,
        """SELECT p.pair_id, p.a_id, p.b_id, p.distance_m, d.decision,
                  s.match_probability
           FROM idn_pair p JOIN idn_decision d USING (pair_id)
           LEFT JOIN idn_pair_score s ON s.pair_id = p.pair_id
                AND s.model = 'logistic_regression_v1'""",
    )
    links: dict[str, set[str]] = defaultdict(set)
    dist, prob, how = {}, {}, {}
    g = Groups()
    for r in recs:
        g.find(r)
    for p in pairs:
        if p["decision"] in MATCH and p["a_id"] in recs and p["b_id"] in recs:
            g.union(p["a_id"], p["b_id"])
            links[p["a_id"]].add(p["b_id"])
            links[p["b_id"]].add(p["a_id"])
            key = frozenset((p["a_id"], p["b_id"]))
            dist[key], prob[key], how[key] = p["distance_m"], p["match_probability"], p["decision"]
    groups: dict[str, list[str]] = defaultdict(list)
    for r in recs:
        groups[g.find(r)].append(r)

    calls = load_calls() if calls is None else calls
    idx = license_index(con)
    lic_by_row = {
        r[0]: (r[1], r[2])
        for r in con.execute("SELECT row_number, observation_id, brand FROM obs_license").fetchall()
    }

    def same_address_license(ms: list[str]) -> str | None:
        """[D52] A same-brand license at the same street address as an unlinked evidence group:
        the group is that outlet's duplicate listing unless evidence shows a second store."""
        brand = recs[ms[0]]["brand"]
        for m in ms:
            for row, is_brand in idx.get(
                (recs[m].get("house_number"), recs[m].get("street_core")), []
            ):
                if is_brand and row in lic_by_row and lic_by_row[row][1] == brand:
                    return lic_by_row[row][0]
        return None

    attached = []
    outlets, bridge, venues = [], [], {}
    for members in groups.values():
        members.sort()
        has_license = any(recs[m]["source_id"] == "S01" for m in members)
        logan = any(recs[m]["at_logan"] for m in members)
        if has_license:
            anchor_of = assign_to_licenses(members, recs, links, dist)
            by_lic: dict[str, list[str]] = defaultdict(list)
            for m in members:
                if m in anchor_of:
                    by_lic[anchor_of[m]].append(m)
            units = [(lic, sorted(ms)) for lic, ms in sorted(by_lic.items())]
            loose = [m for m in members if m not in anchor_of]
        else:
            units, loose = [], []
            if not logan:
                units = [(None, members)]
            else:
                loose = members  # Logan evidence without a counter: terminal-level only
        for lic_id, ms in units:
            if lic_id is None and (target := same_address_license(ms)):
                for m in ms:
                    attached.append({
                        "observation_id": m, "outlet_id": f"O-{lic_parse[target]['record_key']}",
                        "venue_id": None, "decision": "same_address_unconfirmed",
                        "method": "D52: same street address as a brand license, not linked",
                        "match_probability": None,
                        "observed": str((ov.get(m) or {}).get("release") or ""),
                        "conflict": True,
                    })  # fmt: skip
                continue
            lic = lic_parse.get(lic_id) if lic_id else None
            rep = recs[lic_id] if lic_id and recs[lic_id]["lon"] is not None and not logan else None
            if rep is None:
                located = [recs[m] for m in ms if recs[m]["lon"] is not None]
                rep = located[0] if located else recs[ms[0]]
            gis = parcel.get(rep["record_id"])
            if logan:
                t = terminal.get(lic_id or ms[0], (None, None))[0]
                addr = (recs[lic_id or ms[0]].get("address") or "").lower()
                landside = "transportation" in addr
                vid = f"V-LOGAN-{t}" if t else (
                    "V-LOGAN-LANDSIDE" if landside else "V-LOGAN-UNKNOWN")  # fmt: skip
                vtype = "airport_terminal" if t else "airport"
                vname = f"Logan Terminal {t}" if t else (
                    "Logan landside (Transportation Way)" if landside
                    else "Logan (terminal not named)")  # fmt: skip
            else:
                vid = f"V-P{gis}" if gis else f"V-R{_hash(rep['record_id'])}"
                vtype = venue_type_of(campus.get(gis), lic)
                vname = (lic or {}).get("host") or (lic or {}).get("venue_name") or (
                    lic or {}).get("location_label") or ""  # fmt: skip
            venues.setdefault(vid, {"venue_id": vid, "venue_type": vtype, "name": vname,
                                    "gis_id": gis if not logan else None,
                                    "campus_reason": campus.get(gis) if not logan else None,
                                    "outlets": 0})  # fmt: skip
            if vname and not venues[vid]["name"]:
                venues[vid]["name"] = vname
            venues[vid]["outlets"] += 1
            oid = f"O-{lic['record_key']}" if lic else f"E-{_hash(*ms)}"
            f_ = fmt(lic, logan)
            tier, tier_why = access_tier(f_, vtype, logan, lic)
            if rep["lon"] is None and not logan:  # playbook 4.2: off the primary graph
                tier, tier_why = "unresolved", "no coordinates after address-point matching"
            statuses = {ov[m]["operating_status"] for m in ms if m in ov}
            status, status_why = outlet_status(lic, statuses)
            sources = sorted({recs[m]["source_id"] for m in ms})
            plaus, plaus_why = ("licensed", "") if lic else plausibility(
                [recs[m] for m in ms], statuses, idx)  # fmt: skip
            row = {
                "outlet_id": oid, "venue_id": vid, "brand": recs[ms[0]]["brand"],
                "format": f_, "operator": (lic or {}).get("operator"),
                "host": (lic or {}).get("host"), "store_number": (lic or {}).get("store_number"),
                "gate": (lic or {}).get("gate"), "security_side": (lic or {}).get("security_side"),
                "access_tier": tier, "tier_reason": tier_why,
                "operating_status": status, "status_reason": status_why,
                "membership": rep["membership"], "lon": rep["lon"], "lat": rep["lat"],
                "point_from": rep["record_id"], "license_id": lic_id,
                "n_records": len(ms), "sources": "+".join(sources),
                "corroborated": len(sources) >= 2, "travel_view": logan,
                "plausibility": plaus, "plausibility_reason": plaus_why,
                "valid_from": str((lic or {}).get("observed_date") or ""), "valid_to": "",
                "decided_by": "rule (D52)", "call_reason": "",
            }  # fmt: skip
            call = calls.get(oid)
            if call:
                for k in ("access_tier", "operating_status", "format"):
                    if (call.get(k) or "").strip():
                        row[k] = call[k].strip()
                row["decided_by"] = "the automated process, not human-reviewed (D51)"
                row["call_reason"] = call.get("reason", "")
            row["eligible_primary"] = (
                row["access_tier"] == "primary" and row["operating_status"] == "operating"
                and row["membership"] == "boston")  # fmt: skip
            row["eligible_secondary"] = (
                row["access_tier"] in ("primary", "secondary")
                and row["operating_status"] == "operating"
                and row["membership"] == "boston")  # fmt: skip
            outlets.append(row)
            for m in ms:
                key = frozenset((m, lic_id)) if lic_id else None
                bridge.append({
                    "observation_id": m, "outlet_id": oid, "venue_id": vid,
                    "decision": "anchor" if m == lic_id else (
                        "linked" if lic_id else "evidence_only"),
                    "method": "license" if m == lic_id else (
                        how.get(key, "via link group") if lic_id else "link group"),
                    "match_probability": prob.get(key) if key else None,
                    "observed": str((lic_parse.get(m) or {}).get("observed_date")
                                    or (ov.get(m) or {}).get("release") or ""),
                    "conflict": len(units) > 1,
                })  # fmt: skip
        for m in loose:
            t = terminal.get(m, (None, None))[0]
            vid = f"V-LOGAN-{t}" if t else "V-LOGAN-UNKNOWN"
            venues.setdefault(vid, {"venue_id": vid, "venue_type": "airport_terminal" if t
                                    else "airport", "name": f"Logan Terminal {t}" if t
                                    else "Logan (terminal not named)", "gis_id": None,
                                    "campus_reason": None, "outlets": 0})  # fmt: skip
            bridge.append({"observation_id": m, "outlet_id": None, "venue_id": vid,
                           "decision": "venue_evidence", "method": "Logan: no counter named",
                           "match_probability": None,
                           "observed": str((ov.get(m) or {}).get("release") or ""),
                           "conflict": False})  # fmt: skip
    venue_of = {o["outlet_id"]: o["venue_id"] for o in outlets}
    for a in attached:
        a["venue_id"] = venue_of.get(a["outlet_id"])
        for o in outlets:
            if o["outlet_id"] == a["outlet_id"]:
                o["n_records"] += 1
    bridge += attached
    for name, rows in (("dim_outlet", outlets), ("bridge_outlet_evidence", bridge),
                       ("dim_venue", list(venues.values()))):  # fmt: skip
        con.register("_t", pd.DataFrame(rows))
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _t")
        con.unregister("_t")
    con.execute("""
        CREATE OR REPLACE TABLE dim_outlet AS
        SELECT *, ST_Transform(ST_Point(lon, lat), 'EPSG:4326', 'EPSG:26986') AS geom  -- 26986
        FROM dim_outlet""")
    return {
        "outlets": len(outlets),
        "by_tier": dict(Counter(o["access_tier"] for o in outlets)),
        "by_status": dict(Counter(o["operating_status"] for o in outlets)),
        "licensed": sum(o["license_id"] is not None for o in outlets),
        "evidence_only": sum(o["license_id"] is None for o in outlets),
        "venues": len(venues),
        "bridge_rows": len(bridge),
        "venue_evidence": sum(b["decision"] == "venue_evidence" for b in bridge),
        "same_address_unconfirmed": len(attached),
        "split_groups": sum(1 for o in bridge if o["conflict"]),
        "evidence_only_by_plausibility": dict(
            Counter(o["plausibility"] for o in outlets if o["license_id"] is None)
        ),
    }


def _table(head: list[str], rows: list[list]) -> list[str]:
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    return out + ["| " + " | ".join(str(x).replace("|", "/") for x in r) + " |" for r in rows]


LOCATOR_NOTE = (
    "Locator checks (D51): no store-locator page was fetched. The Starbucks terms of use (last "
    "revised September 2024, read 24 Dec 2026) prohibit automated systems that access the site; "
    "the Dunkin' terms page could not be read on 24 Dec 2026 (it served a promotion), so "
    "permission is unverified. Brand presence without a license therefore stays unverified and "
    "is carried as evidence-only candidates."
)


def write_report(con, out: dict, run_id: str, target: Path) -> None:
    q = lambda s: con.execute(s).fetchall()  # noqa: E731
    tiers = q("""SELECT access_tier, brand, COUNT(*) FROM dim_outlet GROUP BY ALL ORDER BY ALL""")
    by = defaultdict(dict)
    for t, b, n in tiers:
        by[t][b] = n
    tier_rows = [[t, by[t].get("Dunkin", 0), by[t].get("Starbucks", 0)] for t in sorted(by)]
    elig = q("""SELECT brand, SUM(eligible_primary::INT), SUM(eligible_secondary::INT)
                FROM dim_outlet GROUP BY 1 ORDER BY 1""")
    plaus = q("""SELECT plausibility, brand, COUNT(*) FROM dim_outlet WHERE license_id IS NULL
                 GROUP BY ALL ORDER BY ALL""")
    venues = q(
        """SELECT venue_type, COUNT(*), SUM(outlets) FROM dim_venue GROUP BY 1 ORDER BY 2 DESC"""
    )
    split = q("""
        SELECT v.name, o.venue_id, COUNT(*)
        FROM dim_outlet o JOIN dim_venue v USING (venue_id)
        WHERE o.outlet_id IN (SELECT outlet_id FROM bridge_outlet_evidence
                              WHERE conflict AND decision <> 'same_address_unconfirmed')
        GROUP BY ALL""")
    calls = q("""SELECT outlet_id, brand, access_tier, operating_status, call_reason FROM dim_outlet
                 WHERE decided_by LIKE 'the automated process%' ORDER BY outlet_id""")
    lines = [
        "# Phase 2 task 6: outlets, venues and evidence",
        "",
        f"Run `{run_id}`. Tables: `dim_outlet` ({out['outlets']} rows), `dim_venue` "
        f"({out['venues']}), `bridge_outlet_evidence` ({out['bridge_rows']}, one per in-scope "
        "record). Counts are **observed** records resolved by rule (D52) and by per-outlet calls "
        "decided by the automated process, not human-reviewed (D51).",
        "",
        f"- Licensed outlets: {out['licensed']} (every active brand license is one counter).",
        f"- Evidence-only candidates (Overture or OSM, no license): {out['evidence_only']}; never "
        "in an access set, carried to the sensitivity check (task 11).",
        f"- Logan points with no counter named: {out['venue_evidence']} kept as terminal-level "
        "evidence, not outlets.",
        f"- Listings at a brand license's street address but not linked to it: "
        f"{out['same_address_unconfirmed']} attached to that outlet as unconfirmed duplicates "
        "(D52).",
        "",
        "## Access tiers",
        "",
        *_table(["Tier", "Dunkin'", "Starbucks"], tier_rows),
        "",
        "Eligible now (operating, in Boston): "
        + "; ".join(f"{b}: {p} primary, {s} primary or secondary" for b, p, s in elig)
        + ". Primary still needs a plausible public entrance (task 8).",
        "",
        "## Evidence-only candidates by plausibility",
        "",
        *_table(["Plausibility", "Brand", "Candidates"], [list(r) for r in plaus]),
        "",
        "Other businesses' names at an address are never copied out (D42); the report gives the "
        "S01 row only.",
        "",
        "## Venues",
        "",
        *_table(["Venue type", "Venues", "Outlets"], [list(r) for r in venues]),
        "",
        "## Link groups split into one outlet per license",
        "",
        *(
            _table(["Venue", "Venue id", "Outlets"], [list(r) for r in split])
            if split
            else ["None."]
        ),  # fmt: skip
        "",
        "## Per-outlet calls (case studies and desk checks; decided by the automated process, not human-reviewed)",
        "",
        *(
            _table(["Outlet", "Brand", "Tier", "Status", "Reason"], [list(r) for r in calls])
            if calls
            else ["None yet."]
        ),  # fmt: skip
        "",
        LOCATOR_NOTE,
        "",
    ]
    target.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def run_resolve(cfg, con, run_id: str, args=None) -> dict:
    out = resolve(con)
    write_report(con, out, run_id, ROOT / "reports" / "02_outlets.md")
    print(f"resolve: {out}")
    return out


def check_calls(con, calls: dict[str, dict] | None = None) -> dict:
    """Task 7 check: every per-outlet call names an outlet that exists, so a call never stops
    applying unseen when an evidence-only outlet's id changes."""
    calls = load_calls() if calls is None else calls
    ids = {r[0] for r in con.execute("SELECT outlet_id FROM dim_outlet").fetchall()}
    stale = sorted(set(calls) - ids)
    if stale:
        raise RuntimeError(f"outlet calls name outlets that no longer exist: {stale}")
    cases = [ROOT / "reports" / f"02_case_{n}.md" for n in ("logan", "north_station", "longwood")]
    missing = [p.name for p in cases if not p.exists()]
    if missing:
        raise RuntimeError(f"case notes missing: {missing}")
    return {"calls": len(calls), "case_notes": [p.name for p in cases]}
