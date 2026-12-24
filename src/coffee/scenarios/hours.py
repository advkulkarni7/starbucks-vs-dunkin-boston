"""Phase 5H: opening hours and earlier opening, as a desk check [D13, D28, D51, D63].

Posted hours cannot be collected in person, and the brands' locators cannot be checked (D52), so
hours come from OpenStreetMap opening_hours tags on the records linked to each outlet, dated by
their check_date or the extract date (23 Dec 2026), labeled "desk check (OSM tags)". A tag the
parser cannot read, or no tag, is "unknown", never closed. Snapshots: Tuesday 06:30, 07:30, 12:30
and 17:30, Saturday 09:30, Sunday 08:30. Earlier opening (D28): for each outlet whose Tuesday
opening time is known, the hour before it in 15-minute steps; people who gain a door (residents
within 10 minutes with no other open door of the brand then) and person-minutes, against the
brand's best new site over the same hour. Longwood: 06:30 coverage with and without institutional
counters. Decided by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import re

import pandas as pd

DAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
SNAPSHOTS = [("Tu", "06:30"), ("Tu", "07:30"), ("Tu", "12:30"), ("Tu", "17:30"), ("Sa", "09:30"),
             ("Su", "08:30")]  # fmt: skip


def _mins(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def parse(tag: str | None) -> dict[str, list[tuple[int, int]]] | None:
    """Simple OSM opening_hours (day ranges and time ranges; 24/7) -> {day: [(open, close)]}.
    Anything else returns None (unknown)."""
    if not tag or not isinstance(tag, str):
        return None
    tag = tag.strip()
    if tag == "24/7":
        return {d: [(0, 1440)] for d in DAYS}
    out: dict[str, list[tuple[int, int]]] = {}
    for rule in [r.strip() for r in tag.split(";") if r.strip()]:
        m = re.fullmatch(
            r"((?:[A-Z][a-z](?:-[A-Z][a-z])?,?)+)\s+((?:\d{1,2}:\d{2}-\d{1,2}:\d{2},?)+|off|closed)",
            rule,
        )
        if not m:
            return None
        days = []
        for part in m.group(1).rstrip(",").split(","):
            if "-" in part:
                a, b = part.split("-")
                if a not in DAYS or b not in DAYS:
                    return None
                i, j = DAYS.index(a), DAYS.index(b)
                days += DAYS[i : j + 1] if i <= j else DAYS[i:] + DAYS[: j + 1]
            elif part in DAYS:
                days.append(part)
            else:
                return None
        if m.group(2) in ("off", "closed"):
            for d in days:
                out[d] = []
            continue
        spans = []
        for span in m.group(2).rstrip(",").split(","):
            a, b = span.split("-")
            o, c = _mins(a), _mins(b)
            spans.append((o, c if c > o else c + 1440))
        for d in days:
            out[d] = spans
    return out


def is_open(hours, day: str, hhmm: str) -> bool | None:
    if hours is None:
        return None
    if day not in hours:
        return None
    t = _mins(hhmm)
    return any(o <= t < c for o, c in hours[day])


def run(con, run_id: str) -> dict:
    tags = con.execute("""
        SELECT b.outlet_id, o.brand, o.access_tier, v.venue_type, osm.opening_hours_tag AS tag,
               coalesce(osm.check_date, '2026-12-23 (extract date)') AS seen
        FROM bridge_outlet_evidence b
        JOIN dim_outlet o USING (outlet_id) JOIN dim_venue v ON v.venue_id = o.venue_id
        JOIN obs_osm osm ON osm.observation_id = b.observation_id
        WHERE o.eligible_secondary OR o.access_tier = 'controlled_campus'""").df()
    outlets = con.execute("""SELECT o.outlet_id, o.brand, o.access_tier, o.eligible_primary,
                                    o.eligible_secondary, v.venue_type, a.point_id AS door_id
                             FROM dim_outlet o JOIN dim_venue v USING (venue_id)
                             LEFT JOIN access_door a ON a.ref_id = o.outlet_id AND a.kind = 'door'
                             WHERE o.eligible_secondary OR o.access_tier = 'controlled_campus'""").df()
    tag = (
        tags.dropna(subset=["tag"])
        .groupby("outlet_id")
        .agg(tag=("tag", "first"), seen=("seen", "first"))
    )
    outlets = outlets.merge(tag, left_on="outlet_id", right_index=True, how="left")
    outlets["hours"] = outlets["tag"].map(parse)
    for d, t in SNAPSHOTS:
        outlets[f"{d} {t}"] = [is_open(h, d, t) for h in outlets["hours"]]
    outlets["tue_open"] = [min((o for o, _ in h["Tu"]), default=None) if h and "Tu" in h and h["Tu"] else None
                           for h in outlets["hours"]]  # fmt: skip
    snap = {f"{d} {t}": {"open": int((outlets[f"{d} {t}"] == True).sum()),  # noqa: E712
                         "closed": int((outlets[f"{d} {t}"] == False).sum()),  # noqa: E712
                         "unknown": int(outlets[f"{d} {t}"].isna().sum())} for d, t in SNAPSHOTS}  # fmt: skip
    od = con.execute("SELECT origin_id, door_id, total_s FROM od_access WHERE total_s <= 600").df()
    mart = (
        con.execute("SELECT point_id, pop, neighborhood FROM mart_origin_access")
        .df()
        .set_index("point_id")
    )
    res = {"outlets": int(len(outlets)), "with_tag": int(outlets["tag"].notna().sum()),
           "parsed": int(outlets["hours"].notna().sum()), "snapshots": snap}  # fmt: skip
    # earlier opening (D28): the hour before each known Tuesday opening, 15-minute steps
    early = []
    prim = outlets[outlets["eligible_primary"]]
    for b in ("Dunkin", "Starbucks"):
        mine = prim[prim["brand"] == b]
        reach = od[od["door_id"].isin(mine["door_id"])]
        for row in mine[mine["tue_open"].notna()].itertuples():
            t0 = int(row.tue_open)
            mine_o = set(reach.loc[reach["door_id"] == row.door_id, "origin_id"])
            if not mine_o:
                continue
            gained, pm = set(), 0.0
            for step in (60, 45, 30, 15):
                t = t0 - step
                others = mine[(mine["door_id"] != row.door_id)]
                open_other = set(others.loc[[(h is not None and "Tu" in h and any(o <= t < c for o, c in h["Tu"]))
                                             for h in others["hours"]], "door_id"])  # fmt: skip
                unknown_other = set(others.loc[[h is None for h in others["hours"]], "door_id"])
                covered = set(
                    reach.loc[reach["door_id"].isin(open_other | unknown_other), "origin_id"]
                )
                g = mine_o - covered
                gained |= g
                pm += 15 * mart.loc[list(g), "pop"].sum() if g else 0.0
            early.append({"brand": b, "outlet_id": row.outlet_id, "tue_open": f"{t0 // 60:02d}:{t0 % 60:02d}",
                          "people": float(mart.loc[list(gained), "pop"].sum()) if gained else 0.0,
                          "person_minutes": pm})  # fmt: skip
    edf = pd.DataFrame(
        early, columns=["brand", "outlet_id", "tue_open", "people", "person_minutes"]
    )
    picks = con.execute("SELECT brand, pick, MAX(pick_score) AS s FROM opt_runs GROUP BY 1, 2").df() if con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'opt_runs'").fetchall()[0][0] else None  # fmt: skip
    verdict = {}
    for b in ("Dunkin", "Starbucks"):
        e = edf[edf["brand"] == b].sort_values("person_minutes", ascending=False).head(1)
        new_people = None
        if picks is not None and len(picks[picks["brand"] == b]):
            pick = picks.loc[picks["brand"] == b, "pick"].iloc[0]
            nr = con.execute(f"""SELECT SUM(m.pop) FROM cand_catchment k
                                 JOIN mart_origin_access m ON m.point_id = k.origin_id
                                 WHERE k.candidate_id = '{pick}' AND k.total_s <= 600
                                   AND coalesce(m.t_{b.lower()}_primary_set, 1e9) > 600""").fetchall()[
                0
            ][0]
            new_people = float(nr or 0)
        verdict[b] = {"best_earlier_opening": e.to_dict("records")[0] if len(e) else None,
                      "new_store_people_same_hour": new_people,
                      "new_store_person_minutes": None if new_people is None else 60 * new_people}  # fmt: skip
    res["earlier_opening"] = verdict
    res["earlier_opening_tested_outlets"] = int(len(edf))
    # Longwood at 06:30 Tuesday: with and without institutional counters
    lw = mart[mart["neighborhood"] == "Longwood"]
    lo = od[od["origin_id"].isin(lw.index)]

    def cov(keep):
        doors = set(outlets.loc[keep & (outlets["Tu 06:30"] != False), "door_id"])  # noqa: E712
        return float(lw.loc[list(set(lo.loc[lo["door_id"].isin(doors), "origin_id"])), "pop"].sum())

    inst = outlets["venue_type"].isin(["hospital", "campus"]) | (
        outlets["access_tier"] == "controlled_campus"
    )
    res["longwood_0630"] = {"residents": float(lw["pop"].sum()),
                            "with_institutional": cov(outlets["eligible_secondary"] | inst),
                            "without_institutional": cov(outlets["eligible_secondary"] & ~inst),
                            "note": "open or unknown at 06:30 counts as reachable (an upper bound)"}  # fmt: skip
    import json

    summary = pd.DataFrame([{"brand": b, "key": k, "value": json.dumps(v, default=str)}
                            for b, d in verdict.items() for k, v in d.items()])  # fmt: skip
    for name, df in (("desk_hours", outlets.drop(columns=["hours"])),
                     ("desk_earlier_opening", edf), ("desk_hours_summary", summary)):  # fmt: skip
        con.register("_h", df)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _h")
        con.unregister("_h")
    from coffee.scenarios.cards import hours_report

    hours_report(res, run_id)
    return res
