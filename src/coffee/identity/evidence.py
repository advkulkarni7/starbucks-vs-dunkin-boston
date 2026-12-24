"""Phase 2 task 3: ``inventory --steps evidence``.

Builds the observation tables (sql/02_identity_evidence.sql), then the review 3 locator
checklist: one line per license row, plus one line per cluster of Overture or OSM brand evidence
that no same-brand license row explains. Nothing is matched or merged: that is task 5.

Outputs: reports/02_evidence.md and field/review3_locator_checklist.csv (committed; franchisee
labels masked [D42]).
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

from coffee import ROOT
from coffee.governance import add_exception, add_metric, latest_accepted
from coffee.identity.aliases import load_aliases
from coffee.identity.license_parse import franchisee_labels, mask_all, register_udfs
from coffee.sqlrun import run_sql_file

SQL = ROOT / "sql" / "02_identity_evidence.sql"
COVER_M = 75  # same brand within 75 m of a license row: that row's evidence (Appendix setting)
CLUSTER_M = 60  # evidence-only places of one brand closer than this share a checklist line
SHORE_M = 100  # D41
PRIORITY = {"license row": 1, "open": 2, "closed or unknown": 3}
USER_COLS = ["locator_listed", "locator_store_number", "locator_address", "checked_date", "notes"]


def _rows(con, sql: str, params: list | None = None) -> list[dict]:
    cur = con.execute(sql, params or [])
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def inputs(con) -> dict:
    need = {
        "S02": ("S02", "places"),
        "S11": ("S11", "massachusetts"),
        "S05": ("S05", "MassGIS_AddressPoints"),
        "S08": ("S08", "water_included"),
        "S01": ("S01", "licenses"),
    }
    got = {k: latest_accepted(con, *v) for k, v in need.items()}
    missing = [k for k, v in got.items() if v is None]
    if missing:
        raise RuntimeError(f"evidence needs accepted inputs for {missing}; run audit first")
    return got


def run_evidence(
    cfg,
    con,
    run_id: str,
    args=None,
    *,
    report_dir: Path | None = None,
    field_dir: Path | None = None,
) -> dict:
    tables = {
        r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()
    }
    if "stg_license_norm" not in tables:
        raise RuntimeError("evidence needs stg_license_norm; run inventory --steps normalize")
    inp = inputs(con)
    aliases = load_aliases()
    brands = {b.key: b for b in aliases.brands}
    register_udfs(con)
    s05 = (ROOT / inp["S05"]["path"]).as_posix()
    params = {
        "boundary_path": (ROOT / inp["S08"]["path"]).as_posix(),
        "buffer_m": cfg.source("S02").access.model_extra["buffer_m"],
        "overture_path": (ROOT / inp["S02"]["path"]).as_posix(),
        "overture_release": inp["S02"]["release"]
        or cfg.source("S02").access.model_extra["release"],
        "pbf_path": (ROOT / inp["S11"]["path"]).as_posix(),
        "s05_src": f"/vsizip/{s05}/MassGIS_Statewide_Address_Points.gdb",
        "license_date": (inp["S01"]["fetched_utc"] or "")[:10],
        "dunkin_brand": brands["dunkin"].model_extra["overture_brand_names"][0],
        "starbucks_brand": brands["starbucks"].model_extra["overture_brand_names"][0],
        "dunkin_wikidata": brands["dunkin"].wikidata,
        "starbucks_wikidata": brands["starbucks"].wikidata,
        "name_regex": "|".join(p for b in aliases.brands for p in b.name_patterns),
    }
    checks = run_sql_file(con, SQL, params)
    for c in checks:
        if not c.passed:
            add_exception(con, "evidence", "error", f"check {c.name} failed", source="S02/S05/S11")
    build_places(con)
    labels = franchisee_labels(con)
    checklist = build_checklist(con, labels)
    summary = summarize(con, checklist)
    summary["franchisee_label_place_hits"] = franchisee_label_places(con)
    for mid, value, unit in (
        ("inv_obs_overture_brand", summary["overture"]["all"], "places"),
        ("inv_obs_osm_brand", summary["osm"]["brand"], "nodes and ways"),
        ("inv_obs_osm_cafe", summary["osm"]["cafe"], "nodes and ways"),
        ("inv_address_points_boston", summary["address_points"], "address points"),
        ("inv_checklist_lines", len(checklist), "checklist lines"),
        ("inv_checklist_evidence_only", summary["evidence_only_lines"], "checklist lines"),
    ):
        add_metric(
            con,
            mid,
            value,
            run_id=run_id,
            unit=unit,
            universe="Boston + 4 km buffer",
            query="sql/02_identity_evidence.sql",
        )
    write_outputs(
        checklist,
        summary,
        checks,
        run_id,
        report_dir or ROOT / "reports",
        field_dir or ROOT / "field",
    )
    failed = [c.name for c in checks if not c.passed]
    print(
        f"evidence: Overture {summary['overture']['all']} brand places, OSM "
        f"{summary['osm']['brand']} brand + {summary['osm']['cafe']} cafe; checklist "
        f"{len(checklist)} lines ({summary['evidence_only_lines']} evidence-only); checks failed: "
        f"{failed or 'none'} -> reports/02_evidence.md"
    )
    return {"summary": summary, "checks": [(c.name, c.passed) for c in checks]}


def build_places(con) -> None:
    """Brand places from Overture and OSM, with city membership flags and license coverage."""
    con.execute(f"""
        CREATE OR REPLACE TABLE ev_brand_place AS
        WITH p AS (
            SELECT observation_id, source_id, brand, match_basis, name, address_freeform AS address,
                   address_key_norm, street_key, lon, lat, geom FROM obs_overture
            UNION ALL
            SELECT observation_id, source_id, brand, match_basis, name,
                   nullif(trim(coalesce(addr_housenumber, '') || ' ' || coalesce(addr_street,
                     '')), ''),
                   address_key_norm, street_key, lon, lat, geom
            FROM obs_osm WHERE brand IS NOT NULL
        )
        SELECT p.*,
               ST_Intersects(p.geom, b.geom) AS in_boston,
               NOT ST_Intersects(p.geom, b.geom) AND ST_DWithin(p.geom, b.geom, {SHORE_M})
                 AS shore_review,
               (SELECT min(ST_Distance(p.geom, l.geom)) FROM obs_license l
                WHERE l.brand = p.brand AND l.geom IS NOT NULL) AS nearest_license_m,
               EXISTS (SELECT 1 FROM obs_license l
                       WHERE l.brand = p.brand AND l.street_key = p.street_key) AS street_key_match
        FROM p, ev_boundary b
    """)


def _cluster(places: list[dict]) -> list[list[dict]]:
    """Greedy clusters of one brand: within CLUSTER_M meters of a member, or the same street key.

    Coordinates are EPSG:26986 meters. This only groups checklist lines; it merges nothing.
    """
    clusters: list[list[dict]] = []
    for p in sorted(places, key=lambda r: (r["brand"], r["x"], r["y"], r["observation_id"])):
        for c in clusters:
            if c[0]["brand"] != p["brand"]:
                continue
            near = any(math.dist((m["x"], m["y"]), (p["x"], p["y"])) < CLUSTER_M for m in c)
            same = p["street_key"] is not None and any(
                m["street_key"] == p["street_key"] for m in c
            )
            if near or same:
                c.append(p)
                break
        else:
            clusters.append([p])
    return clusters


def build_checklist(con, labels: list[str]) -> list[dict]:
    lic = _rows(
        con,
        f"""
        SELECT l.*, (SELECT string_agg(p.observation_id, ' ' ORDER BY p.observation_id)
                     FROM ev_brand_place p
                     WHERE p.brand = l.brand AND (
                           (l.geom IS NOT NULL AND ST_DWithin(p.geom, l.geom, {COVER_M}))
                           OR (l.street_key IS NOT NULL AND p.street_key = l.street_key))) AS
                             evidence
        FROM obs_license l ORDER BY l.brand, l.row_number
    """,
    )
    lines = []
    for i, r in enumerate(lic, start=1):
        note = []
        if r["is_logan"]:
            note.append("Logan: check the airport listing")
        if r["venue_name"]:
            note.append(
                f"café name ({r['venue_name']}): an outlet only if the locator lists it [D43]"
            )
        if r["lon"] is None:
            note.append("no coordinates in the license")
        lines.append(
            {
                "priority": PRIORITY["license row"],
                "check_id": f"L{i:03d}",
                "source_id": "S03" if r["brand"] == "Dunkin" else "S04",
                "brand": r["brand"],
                "kind": "license row",
                "license_row": r["row_number"],
                "name": mask_all(_license_name(con, r), labels),
                "address": r["address_raw"],
                "zip": r["zip5"],
                "store_number": r["store_number"],
                "host_or_operator": r["host"] or r["operator"] or "",
                "evidence": r["evidence"] or "",
                "nearest_license_m": "",
                "hint": "; ".join(note),
                **{c: "" for c in USER_COLS},
            }
        )
    only = _rows(
        con,
        f"""
        SELECT p.*, ST_X(p.geom) AS x, ST_Y(p.geom) AS y, o.operating_status, o.basic_category
        FROM ev_brand_place p LEFT JOIN obs_overture o USING (observation_id)
        WHERE (in_boston OR shore_review) AND NOT street_key_match
          AND (nearest_license_m IS NULL OR nearest_license_m > {COVER_M})
    """,
    )
    for j, c in enumerate(_cluster(only), start=1):
        names = sorted({p["name"] for p in c if p["name"]})
        addrs = sorted({p["address"] for p in c if p["address"]})
        lon = sum(p["lon"] for p in c) / len(c)
        lat = sum(p["lat"] for p in c) / len(c)
        status = sorted({p["operating_status"] for p in c if p["operating_status"]})
        cats = sorted({p["basic_category"] for p in c if p["basic_category"]})
        hint = [f"at {lat:.5f}, {lon:.5f}"]
        if status:
            hint.append("Overture status: " + "/".join(status))
        if cats and cats != ["coffee_shop"]:
            hint.append("Overture category: " + "/".join(cats))
        if any(p["shore_review"] for p in c):
            hint.append("outside the S08 polygon but within 100 m: shore review [D41]")
        is_open = "open" in status and "permanently_closed" not in status
        lines.append(
            {
                "priority": PRIORITY["open" if is_open else "closed or unknown"],
                "check_id": f"E{j:03d}",
                "source_id": "S03" if c[0]["brand"] == "Dunkin" else "S04",
                "brand": c[0]["brand"],
                "kind": "evidence only (" + "+".join(sorted({p["source_id"] for p in c})) + ")",
                "license_row": "",
                "name": mask_all(" / ".join(names), labels),
                "address": " / ".join(addrs),
                "zip": "",
                "store_number": "",
                "host_or_operator": "",
                "evidence": " ".join(sorted(p["observation_id"] for p in c)),
                "nearest_license_m": round(min(p["nearest_license_m"] or 1e9 for p in c)),
                "hint": "; ".join(hint),
                **{k: "" for k in USER_COLS},
            }
        )
    return lines


def _license_name(con, r: dict) -> str:
    return con.execute(
        "SELECT name_raw FROM stg_license_norm WHERE snapshot_id = ? AND row_number = ? AND brand "
        "= ?",
        [r["snapshot_id"], r["row_number"], r["brand"]],
    ).fetchall()[0][0]


def franchisee_label_places(con) -> list[int]:
    """[review 2, row 1004] License rows whose franchisee label also names a nearby place.

    Returns row numbers only: the labels stay restricted [D42].
    """
    hits = _rows(
        con,
        """
        SELECT DISTINCT r.row_number
        FROM rst_license_franchisee r
        JOIN obs_license l USING (snapshot_id, row_number, brand)
        WHERE EXISTS (
            SELECT 1 FROM stg_address_point a
            WHERE a.street_key = l.street_key
              AND norm_text(a.building_name) LIKE '%' || r.franchisee_label || '%')
           OR EXISTS (
            SELECT 1 FROM (SELECT name_norm, geom, street_key FROM obs_overture
                           UNION ALL SELECT name_norm, geom, street_key FROM obs_osm) e
            WHERE e.name_norm LIKE '%' || r.franchisee_label || '%'
              AND (e.street_key = l.street_key
                   OR (l.geom IS NOT NULL AND ST_DWithin(e.geom, l.geom, 150))))
    """,
    )
    return sorted(h["row_number"] for h in hits)


def summarize(con, checklist: list[dict]) -> dict:
    one = lambda sql: con.execute(sql).fetchall()[0][0]  # noqa: E731
    ov = {
        r["match_basis"]: r["n"]
        for r in _rows(con, "SELECT match_basis, COUNT(*) AS n FROM obs_overture GROUP BY 1")
    }
    return {
        "licenses": one("SELECT COUNT(*) FROM obs_license"),
        "overture": {
            "all": one("SELECT COUNT(*) FROM obs_overture"),
            **ov,
            "by_brand": {
                r["brand"]: r["n"]
                for r in _rows(con, "SELECT brand, COUNT(*) AS n FROM obs_overture GROUP BY 1")
            },
            "categories": _rows(
                con,
                "SELECT brand, coalesce(basic_category, '(none)') AS category, COUNT(*) AS n FROM "
                "obs_overture GROUP BY ALL ORDER BY n DESC LIMIT 8",
            ),
        },
        "osm": {
            "brand": one("SELECT COUNT(*) FROM obs_osm WHERE brand IS NOT NULL"),
            "cafe": one("SELECT COUNT(*) FROM obs_osm WHERE brand IS NULL"),
            "by_basis": _rows(
                con,
                "SELECT coalesce(brand, '(cafe)') AS brand, match_basis, COUNT(*) AS n FROM "
                "obs_osm GROUP BY ALL ORDER BY ALL",
            ),
            "starbucks_wikidata": one(
                "SELECT COUNT(*) FROM obs_osm WHERE brand_wikidata = 'Q37158'"
            ),
            "dunkin_wikidata": one("SELECT COUNT(*) FROM obs_osm WHERE brand_wikidata = 'Q847743'"),
        },
        "places": _rows(
            con,
            "SELECT brand, source_id, COUNT(*) FILTER (WHERE in_boston) AS in_boston, COUNT(*) "
            "FILTER (WHERE shore_review) AS shore, COUNT(*) FILTER (WHERE NOT in_boston AND NOT "
            "shore_review) AS outside FROM ev_brand_place GROUP BY ALL ORDER BY ALL",
        ),
        "address_points": one("SELECT COUNT(*) FROM stg_address_point"),
        "address_points_with_building": one(
            "SELECT COUNT(*) FROM stg_address_point WHERE building_name IS NOT NULL"
        ),
        "license_lines": sum(r["kind"] == "license row" for r in checklist),
        "evidence_only_lines": sum(r["kind"] != "license row" for r in checklist),
        "evidence_only_open": sum(r["priority"] == 2 for r in checklist),
        "evidence_only_closed_or_unknown": sum(r["priority"] == 3 for r in checklist),
        "license_lines_with_evidence": sum(
            r["kind"] == "license row" and bool(r["evidence"]) for r in checklist
        ),
    }


def write_outputs(checklist, s, checks, run_id, report_dir: Path, field_dir: Path) -> None:
    from coffee.identity.locators import has_fills, read_checklist

    field_dir.mkdir(parents=True, exist_ok=True)
    cols = list(checklist[0].keys())
    target = field_dir / "review3_locator_checklist.csv"
    if target.exists() and has_fills(read_checklist(target)):
        # Never overwrite your filled checks: write the regenerated list beside the review files.
        target = ROOT / "data" / "interim" / "review" / "review3_locator_checklist_regenerated.csv"
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"evidence: the filled checklist is kept; the regenerated one is at {target}")
    with target.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(checklist)
    ov = s["overture"]
    lines = [
        "# Phase 2 task 3: evidence for every possible outlet",
        "",
        f"Run `{run_id}`. Counts are **observed** records in each source. Nothing is matched or "
        "merged here; candidate pairs and the matching model are task 5. Locators enter only as "
        "your dated manual checks (review 3).",
        "",
        "## Observation tables",
        "",
        "| Source | Table | Rows | Notes |",
        "| --- | --- | ---: | --- |",
        f"| S01 licenses | obs_license | {s['licenses']} | The parsed substring set |",
        f"| S02 Overture 2026-12-16.0 | obs_overture | {ov['all']} | Brand name "
        f"{ov.get('brand_name', 0)}, "
        f"Wikidata {ov.get('wikidata', 0)}, name only {ov.get('name_pattern', 0)}; "
        f"Dunkin’ {ov['by_brand'].get('Dunkin', 0)}, Starbucks "
        f"{ov['by_brand'].get('Starbucks', 0)}; all categories |",
        f"| S11 OpenStreetMap | obs_osm | {s['osm']['brand'] + s['osm']['cafe']} | "
        f"{s['osm']['brand']} brand "
        f"nodes and ways, {s['osm']['cafe']} other `amenity=cafe` (for task 9) |",
        f"| S05 MassGIS address points | stg_address_point | {s['address_points']:,} | Boston "
        "only; "
        f"{s['address_points_with_building']:,} carry a building name |",
        "",
        f"OSM brand Wikidata tags: Starbucks Q37158 on {s['osm']['starbucks_wikidata']} features, "
        f"Dunkin’ Q847743 on {s['osm']['dunkin_wikidata']}.",
        "",
        "Brand places by city membership (S08 water-included polygon; shore review = outside but "
        "within 100 m [D41]):",
        "",
        "| Brand | Source | In Boston | Shore review | Outside (buffer only) |",
        "| --- | --- | ---: | ---: | ---: |",
        *[
            f"| {r['brand']} | {r['source_id']} | {r['in_boston']} | {r['shore']} | {r['outside']} "
            "|"
            for r in s["places"]
        ],
        "",
        "Top Overture categories among brand places (the brand also appears on non-coffee "
        "places, which the matching review sorts out):",
        "",
        *[f"- {r['brand']}: {r['category']} ({r['n']})" for r in ov["categories"]],
        "",
        "## Row 1004 check (review 2)",
        "",
        (
            "No franchisee label among the license rows matches a building name, Overture place or "
            "OSM name at or near its address, so row 1004 stays a masked franchisee."
            if not s["franchisee_label_place_hits"]
            else "Franchisee labels that also name a nearby place: rows "
            f"{s['franchisee_label_place_hits']}. "
            "These need your call."
        ),
        "",
        "## Review 3: the locator checklist",
        "",
        "`field/review3_locator_checklist.csv` has "
        f"{s['license_lines'] + s['evidence_only_lines']} "
        f"lines: {s['license_lines']} license rows ({s['license_lines_with_evidence']} already "
        "have "
        f"Overture or OSM evidence within {COVER_M} m or at the same street address) and "
        f"{s['evidence_only_lines']} evidence-only lines, where Overture or OSM shows a brand "
        "place "
        f"in Boston (or within 100 m of it) with no same-brand license row within {COVER_M} m or "
        "at "
        f"the same street address. Evidence-only places of one brand within {CLUSTER_M} m share a "
        "line.",
        "",
        "## Reconciliation checks (sql/02\\_identity\\_evidence.sql)",
        "",
        *[f"- {c.name}: {'passed' if c.passed else 'FAILED'}" for c in checks],
        "",
        "Attribution: OpenStreetMap data (c) OpenStreetMap contributors, ODbL; Overture Maps "
        "Places, CDLA Permissive 2.0 with source credits; MassGIS address points.",
    ]
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "02_evidence.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
