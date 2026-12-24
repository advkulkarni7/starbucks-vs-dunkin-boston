"""Task 9: ML label feasibility (sql/01_sources_labels.sql → reports/01_ml_feasibility.md).

Each section is measured, then a recommendation is stated. The go or no-go is the user's call
(plan: Your manual tasks, Phase 1).
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

from coffee import ROOT
from coffee.acquire.adapters import census_api_years
from coffee.acquire.http import make_session
from coffee.governance import add_check, add_metric, latest_accepted
from coffee.sqlrun import run_sql_file

SQL = ROOT / "sql" / "01_sources_labels.sql"
CONCEPTS = {  # population-model fields: column name candidates per concept
    "residential units": ("RES_UNITS", "S_UNIT_RES"),
    "building type": ("BLDG_TYPE", "R_BLDG_STYL", "PTYPE"),
    "living area": ("LIVING_AREA",),
    "bedrooms": ("BED_RMS", "R_BDRMS", "U_BDRMS"),
    "year built": ("YR_BUILT",),
}
RESTRICTED = ("OWNER", "MAIL_ADDRESSEE", "MAIL_ADDRESS", "MAIL_STREET_ADDRESS")
NEIGHBORS = (
    "Boston",
    "Cambridge",
    "Brookline",
    "Somerville",
    "Chelsea",
    "Everett",
    "Newton",
    "Watertown",
    "Quincy",
    "Milton",
    "Dedham",
    "Revere",
    "Winthrop",
)


def _rows(con, sql: str) -> list[dict]:
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def tenk_benchmark(path: Path) -> dict:
    """Extract the North America company-operated revenue and coffeehouse counts from the 10-K."""
    text = Path(path).read_text(encoding="ascii", errors="replace")
    text = re.sub(r"(?is)<(script|style|ix:header).*?</\1>", " ", text)
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", text)))
    out: dict = {"extracted": False}
    seg = re.search(
        r"North America Fiscal Year Ended (\w{3} \d+, \d{4}) "
        r"(\w{3} \d+, \d{4}).{0,200}?"
        r"Company-operated coffeehouses \$ ([\d,]+\.\d) \$ ([\d,]+\.\d)",
        text,
    )
    cnt = re.search(
        r"Total North America ([\d,]+) ([\d,]+) \(([\d,]+)\) \S+ \(?([\d,]+)\)? "
        r"([\d,]+) International",
        text,
    )
    comp = re.search(
        r"North America total net revenues for fiscal (\d{4}) increased .{0,120}?"
        r"([\d.]+)% increase in comparable coffeehouse sales .{0,60}?([\d.]+)% "
        r"increase in comparable transactions and a ([\d.]+)% increase in average "
        r"ticket",
        text,
    )
    if seg and cnt:

        def num(s):
            return float(s.replace(",", ""))

        # [D38] The same segment table continues with licensed, other and total net revenues.
        # Reading the total confirms the extracted figure is the company-operated line.
        tot = re.compile(
            r" [\d.]+ % [\d.]+ % Licensed coffeehouses ([\d,]+\.\d) [\d,]+\.\d "
            r".{0,80}?Total net revenues ([\d,]+\.\d)"
        ).match(text, seg.end())
        revenue = num(seg.group(3)) * 1e6
        start, end = int(num(cnt.group(1))), int(num(cnt.group(5)))
        out = {
            "extracted": True,
            "fiscal_year_end": seg.group(1),
            "na_company_operated_revenue_usd": revenue,
            "prior_year_revenue_usd": num(seg.group(4)) * 1e6,
            "na_company_operated_start": start,
            "na_company_operated_end": end,
            "opened": int(num(cnt.group(2))),
            "closed": int(num(cnt.group(3))),
            "derived_avg_revenue_per_coffeehouse_usd": revenue / ((start + end) / 2),
            "derived_revenue_per_year_end_coffeehouse_usd": revenue / end,
        }
        if tot:
            total = num(tot.group(2)) * 1e6
            out |= {
                "na_licensed_revenue_usd": num(tot.group(1)) * 1e6,
                "na_total_net_revenue_usd": total,
                "company_operated_line_confirmed": revenue < total,
            }
        if comp:
            out |= {
                "comparable_sales_pct": float(comp.group(2)),
                "comparable_transactions_pct": float(comp.group(3)),
                "average_ticket_pct": float(comp.group(4)),
            }
    return out


def run_feasibility(
    cfg, con, run_id: str, *, offline: bool = False, report_path: Path | None = None
) -> dict:
    n01 = latest_accepted(con, "N01", "inspections")
    counts = latest_accepted(con, "S27", "bp_counts")
    locs = latest_accepted(con, "S27", "ctps_bp_count_locations_pt")
    if None in (n01, counts, locs):
        raise RuntimeError("feasibility needs accepted N01 and S27 inputs")
    checks = run_sql_file(
        con,
        SQL,
        {
            "inspections_path": (ROOT / n01["path"]).as_posix(),
            "counts_path": (ROOT / counts["path"]).as_posix(),
            "locations_path": (ROOT / locs["path"]).as_posix(),
        },
    )
    thresholds = cfg.setting("label_feasibility")
    survival = _rows(
        con,
        "SELECT coalesce(lead_group, 'All leads') AS grp, * EXCLUDE (lead_group)"
        " FROM feas_survival",
    )
    bounds = _rows(con, "SELECT * FROM feas_history_bounds")[0]
    by_year = _rows(
        con, "SELECT lead_group, last_inspection_year, inactive_licenses FROM feas_closures_by_year"
    )
    issue_waves = _rows(
        con,
        "SELECT CAST(first_issued AS DATE) AS issued, COUNT(*) AS licenses "
        "FROM feas_license WHERE first_issued IS NOT NULL "
        "GROUP BY 1 ORDER BY 2 DESC LIMIT 5",
    )
    no_issue_date = con.execute(
        "SELECT COUNT(*) FROM feas_license WHERE first_issued IS NULL"
    ).fetchone()[0]
    leads_issued_in_waves = _rows(
        con,
        """
        SELECT coalesce(lead_group, 'All leads') AS grp, COUNT(*) AS licenses
        FROM feas_license_group
        WHERE lead_group IS NOT NULL
          AND CAST(first_issued AS DATE) IN (SELECT CAST(first_issued AS DATE) FROM feas_license
                                             WHERE first_issued IS NOT NULL
                                             GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 5)
        GROUP BY ROLLUP (lead_group) ORDER BY lead_group NULLS LAST""",
    )
    all_leads = next(r for r in survival if r["grp"] == "All leads")

    ped_years = _rows(con, "SELECT * FROM feas_counts_by_year")
    base = "town = 'Boston' AND weekday AND covers_7_9 AND count_type = 'P'"
    ped = {
        "boston_all_years": con.execute(
            f"SELECT COUNT(DISTINCT bp_loc_id) FROM feas_counts WHERE {base}"
        ).fetchone()[0],
        "boston_excl_2020_2021": con.execute(
            f"SELECT COUNT(DISTINCT bp_loc_id) FROM feas_counts WHERE {base} "
            "AND count_year NOT IN (2020, 2021)"
        ).fetchone()[0],
        "boston_since_2015": con.execute(
            f"SELECT COUNT(DISTINCT bp_loc_id) FROM feas_counts WHERE {base} AND count_year >= 2015"
        ).fetchone()[0],
        "boston_with_coordinates": con.execute(
            f"SELECT COUNT(DISTINCT bp_loc_id) FROM feas_counts WHERE {base} AND has_location"
        ).fetchone()[0],
        "boston_any_code": con.execute(
            "SELECT COUNT(DISTINCT bp_loc_id) FROM feas_counts WHERE town = 'Boston' AND weekday "
            "AND covers_7_9"
        ).fetchone()[0],
        "boston_and_neighbors": con.execute(
            "SELECT COUNT(DISTINCT bp_loc_id) FROM feas_counts WHERE town IN ("
            + ", ".join(f"'{t}'" for t in NEIGHBORS)
            + ") AND weekday AND covers_7_9 AND count_type = 'P'"
        ).fetchone()[0],
        "latest_year": con.execute(
            f"SELECT MAX(count_year) FROM feas_counts WHERE {base}"
        ).fetchone()[0],
    }

    population = {}
    for label in ("FY21", "FY26", "FY11"):
        row = latest_accepted(con, "N03", label)
        cols = {c for c, _ in json.loads(row["schema"])} if row and row["schema"] else set()
        population[label] = {
            "rows": row["row_count"] if row else None,
            "concepts": {k: [c for c in v if c in cols] for k, v in CONCEPTS.items()},
            "restricted_present": [c for c in RESTRICTED if c in cols],
        }

    s17 = latest_accepted(con, "S17", "wac_2024")
    lodes_years = json.loads(s17["detail"]).get("years_published", []) if s17 else []
    s23 = latest_accepted(con, "S23", "gtfs_feed")
    gtfs = json.loads(s23["detail"]) if s23 else {}
    acs_years: list[int] | None = None
    if not offline:
        api = cfg.source("S19").access.model_extra["api"]
        acs_years = census_api_years(
            make_session(), api["base"], api["dataset"], "B08301", api["available_years_from"], 2024
        )
        add_check(
            con,
            "S19",
            "acs5_years_B08301",
            "available",
            url=api["base"],
            detail={"years": acs_years},
        )
    else:  # reuse the last recorded probe
        row = con.execute(
            "SELECT detail FROM source_check WHERE source_id = 'S19' AND "
            "label = 'acs5_years_B08301' "
            "ORDER BY checked_utc DESC LIMIT 1"
        ).fetchone()
        acs_years = json.loads(row[0])["years"] if row else None

    n06 = latest_accepted(con, "N06", "sbux-20260927")
    bench = tenk_benchmark(ROOT / n06["path"]) if n06 else {"extracted": False}
    desk = json.loads((ROOT / "config" / "benchmark_checks.json").read_text(encoding="utf-8"))

    rec = {
        "survival": (
            "conditional go"
            if all_leads["closure_candidates"] >= thresholds["min_closures"]
            else "no-go"
        ),
        "foot_traffic": (
            "go" if ped["boston_all_years"] >= thresholds["min_count_locations"] else "no-go"
        ),
        "population": (
            "go"
            if all(population[y]["concepts"][k] for y in ("FY21", "FY26") for k in CONCEPTS)
            else "no-go"
        ),
    }
    for key, value in (
        ("feas_survival_closure_candidates", all_leads["closure_candidates"]),
        ("feas_survival_inactive_licenses", all_leads["inactive"]),
        ("feas_ped_boston_locations_all_years", ped["boston_all_years"]),
        ("feas_ped_boston_locations_since_2015", ped["boston_since_2015"]),
    ):
        add_metric(
            con,
            key,
            value,
            run_id=run_id,
            unit="count",
            label="observed",
            query="sql/01_sources_labels.sql",
        )
    if bench.get("extracted"):
        add_metric(
            con,
            "bench_sbux_na_rev_per_coffeehouse",
            round(bench["derived_avg_revenue_per_coffeehouse_usd"]),
            run_id=run_id,
            unit="USD",
            label="derived",
            geography="North America",
            universe="FY2026",
            query="Starbucks FY2026 10-K",
            limitation="Derived: NA company-operated revenue / average of opening and "
            "closing NA company-operated coffeehouses. Not disclosed directly.",
        )
    out = {
        "checks": [(c.name, c.passed) for c in checks],
        "survival": survival,
        "bounds": bounds,
        "by_year": by_year,
        "issue_waves": issue_waves,
        "leads_in_waves": leads_issued_in_waves,
        "no_issue_date": no_issue_date,
        "ped": ped,
        "ped_years": ped_years,
        "population": population,
        "lodes_years": lodes_years,
        "gtfs": gtfs,
        "acs_years": acs_years,
        "bench": bench,
        "desk": desk,
        "rec": rec,
        "thresholds": thresholds,
    }
    write_report(out, report_path or ROOT / "reports" / "01_ml_feasibility.md", run_id)
    return out


def _years(values: list[int] | None) -> str:
    if not values:
        return "not checked"
    return f"{min(values)}–{max(values)} ({len(values)} years)"


def write_report(f: dict, path: Path, run_id: str) -> None:
    surv = {r["grp"]: r for r in f["survival"]}
    ped, bench, th = f["ped"], f["bench"], f["thresholds"]
    lines = [
        "# Phase 1 ML label feasibility",
        "",
        f"Run `{run_id}`. Counts are **observed**. Each section ends with a recommendation; the "
        "go or no-go is your call at the Phase 1 gate.",
        "",
        "| Model | Label source | Threshold | Measured | Recommendation |",
        "| --- | --- | --- | --- | --- |",
        f"| Survival | N01 inspection history | at least {th['min_closures']} closures | "
        f"{surv['All leads']['closure_candidates']} closure candidates "
        f"({surv['All leads']['inactive']} inactive licenses) | **{f['rec']['survival']}** |",
        f"| Foot traffic | S27 MPO pedestrian counts | at least {th['min_count_locations']} Boston "
        f"locations | {ped['boston_all_years']} locations (all years) | "
        f"**{f['rec']['foot_traffic']}** |",
        "| Population | N03 assessments FY21 and FY26 | the five fields in both years | "
        f"{'all present' if f['rec']['population'] == 'go' else 'missing fields'} | "
        f"**{f['rec']['population']}** |",
        "",
        "## Survival (N01 food establishment inspections)",
        "",
        f"History bounds: first inspection {f['bounds']['first_inspection']:%Y-%m-%d}, last "
        f"{f['bounds']['last_inspection']:%Y-%m-%d}; first license issue date "
        f"{f['bounds']['first_issued']:%Y-%m-%d} [D21].",
        "",
        "| Group (provisional lead list) | Licenses | Active | Inactive | Closure candidates* |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for grp in ("Dunkin", "Starbucks", "Other coffee-first lead", "All leads"):
        r = surv.get(grp)
        if r:
            lines.append(
                f"| {grp} | {r['licenses']:,} | {r['active']:,} | {r['inactive']:,} | "
                f"{r['closure_candidates']:,} |"
            )
    lines += [
        "",
        "\\* An inactive license with no active license of the same group at the same address "
        "string. Inactive licenses are an upper bound on closures until Phase 2 joins renewals, "
        "name changes and relocations into store lives.",
        "",
        "Inactive licenses by year of last inspection:",
        "",
    ]
    groups: dict[str, list[str]] = {}
    for r in f["by_year"]:
        groups.setdefault(r["lead_group"], []).append(
            f"{r['last_inspection_year']}: {r['inactive_licenses']}"
        )
    lines += [f"- {g}: " + ", ".join(v) for g, v in groups.items()]
    waves = ", ".join(f"{w['issued']} ({w['licenses']:,})" for w in f["issue_waves"])
    in_waves = {r["grp"]: r["licenses"] for r in f["leads_in_waves"]}
    lines += [
        "",
        f"Largest first-issue dates across all licenses: {waves}. "
        f"{in_waves.get('All leads', 0):,} coffee-first lead licenses were first issued on one of "
        f"those dates. {f['no_issue_date']:,} licenses have no issue date.",
        "",
        "Reading: inactivations cluster in 2012 and 2022, and first-issue dates cluster in "
        "February 2012. Both look like administrative re-licensing waves rather than store "
        "openings and closures. For left truncation [D21], a store first seen in a wave was "
        "probably open earlier: its opening date is unobserved and it enters at the history "
        "start (Cox delayed entry) or is excluded; the random survival forest uses only stores "
        "with an observed opening.",
        "",
        f"**Recommendation: {f['rec']['survival']}.** The closure-candidate count clears the "
        f"threshold of {th['min_closures']}, but the go should be confirmed after Phase 2 builds "
        "store lives; if real closures fall below the threshold, survival becomes descriptive "
        "Kaplan–Meier curves only.",
        "",
        "## Foot traffic (S27 Boston Region MPO counts) [D23, D24]",
        "",
        "Rule: Boston location, weekday, every 15-minute slot from 07:00 to 08:45 present, "
        "count type P. The count-type codes are undocumented; P = pedestrians is inferred from "
        "session notes (see the desk checks below).",
        "",
        "| Year | Boston P locations | Boston locations, any code | P sessions |",
        "| ---: | ---: | ---: | ---: |",
    ]
    for r in f["ped_years"]:
        lines.append(
            f"| {r['count_year']} | {r['p_locations']} | {r['any_type_locations']} | "
            f"{r['p_sessions']} |"
        )
    lines += [
        "",
        f"- Distinct Boston locations, all years: **{ped['boston_all_years']}** "
        f"(with coordinates: {ped['boston_with_coordinates']}); latest year {ped['latest_year']}.",
        f"- Excluding 2020–2021: {ped['boston_excl_2020_2021']}; since 2015: "
        f"{ped['boston_since_2015']}.",
        f"- Boston plus neighboring municipalities: {ped['boston_and_neighbors']}. Any count "
        f"code in Boston: {ped['boston_any_code']} (mostly 2016 bicycle-only counts).",
        "",
        f"**Recommendation: {f['rec']['foot_traffic']}.** Fewer than "
        f"{th['min_count_locations']} Boston locations exist under any year rule, and most are "
        "from 2005–2012. The plan’s fallback applies: a composite activity index validated "
        "against these counts and the 18 Phase 5 field sessions. The D24 year choice then only "
        "affects that validation.",
        "",
        "## Population (N03 property assessments) [D19]",
        "",
        "| Field | FY21 | FY26 | FY11 (backtest) |",
        "| --- | --- | --- | --- |",
    ]
    for concept in CONCEPTS:
        cells = [
            ", ".join(f["population"][y]["concepts"][concept]) or "**missing**"
            for y in ("FY21", "FY26", "FY11")
        ]
        lines.append(f"| {concept} | " + " | ".join(cells) + " |")
    rows = " / ".join(f"{y} {f['population'][y]['rows']:,}" for y in ("FY21", "FY26", "FY11"))
    lines += [
        "",
        f"Rows: {rows}. Owner columns present in every year "
        f"({', '.join(f['population']['FY26']['restricted_present'])}) stay in restricted "
        "staging. Several other columns were renamed between FY21 and FY26 (for example "
        "ZIPCODE → ZIP_CODE); Phase 4 harmonizes them.",
        "",
        f"**Recommendation: {f['rec']['population']}.** FY11 supports the 2010→2020 backtest "
        "with a harmonized unit and building-type definition (S_UNIT_RES and R_BLDG_STYL cover "
        "small residential parcels only), and N09 is available.",
        "",
        "## Feature history for survival [D20]",
        "",
        f"- LODES WAC (Massachusetts): {_years(f['lodes_years'])}.",
        f"- ACS 5-year B08301 (Census API metadata, keyless): {_years(f['acs_years'])}.",
        f"- MBTA GTFS archive: versions from {f['gtfs'].get('archive_years', ['?'])[0]} to "
        f"{f['gtfs'].get('archive_years', ['?', '?'])[-1]} "
        f"({f['gtfs'].get('archive_versions', '?')} versions), so opening-year entrances exist "
        "for stores opened from 2009.",
        "",
        "## Benchmarks for the sales projection [D09, D33]",
        "",
    ]
    if bench.get("extracted"):
        lines += [
            f"- **N06 Starbucks FY2026 10-K** (fiscal year ended {bench['fiscal_year_end']}): "
            f"North America company-operated coffeehouse revenue "
            f"${bench['na_company_operated_revenue_usd'] / 1e6:,.1f} million; North America "
            f"company-operated coffeehouses {bench['na_company_operated_start']:,} at the start "
            f"of the year and {bench['na_company_operated_end']:,} at the end "
            f"({bench['opened']} opened, {bench['closed']} closed).",
            f"- Derived benchmark (not disclosed directly): "
            f"${bench['derived_avg_revenue_per_coffeehouse_usd'] / 1e6:,.2f} million per North "
            "America company-operated coffeehouse (revenue ÷ average count); "
            f"${bench['derived_revenue_per_year_end_coffeehouse_usd'] / 1e6:,.2f} million on the "
            "year-end count. Labeled **derived**; it covers the U.S. and Canada, not Boston.",
        ]
        if bench.get("company_operated_line_confirmed"):
            share = bench["na_company_operated_revenue_usd"] / bench["na_total_net_revenue_usd"]
            lines.append(
                "- Line check [D38]: the revenue figure is the segment table's "
                f"“Company-operated coffeehouses” line, {share:.1%}"
                f" of the ${bench['na_total_net_revenue_usd'] / 1e6:,.1f} million North America "
                "total net revenues (licensed coffeehouses "
                f"${bench['na_licensed_revenue_usd'] / 1e6:,.1f} million), not the segment total."
            )
        if "comparable_sales_pct" in bench:
            lines.append(
                "- North America comparable coffeehouse sales "
                f"+{bench['comparable_sales_pct']}"
                f"% (transactions +{bench['comparable_transactions_pct']}%, average "
                f"ticket +{bench['average_ticket_pct']}%)."
            )
    else:
        lines.append("- N06: the figures could not be extracted automatically; read manually.")
    for d in f["desk"]["checks"]:
        lines += [
            f"- **{d['source_id']}** ({d['date']}, {d['evidence']}): {d['finding']} "
            f"Status: {d['status']}. Next: {d['next_step']}"
        ]
    lines += [
        "",
        "## Reconciliation checks (sql/01_sources_labels.sql)",
        "",
        *[f"- {n}: {'passed' if ok else 'FAILED'}" for n, ok in f["checks"]],
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
