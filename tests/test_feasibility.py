"""Task 9: ML label feasibility on synthetic inspections, counts and a 10-K snippet."""

import json

import pytest

from coffee import ROOT
from coffee.db import connect
from coffee.feasibility import tenk_benchmark
from coffee.sqlrun import run_sql_file

INSP_HEADER = (
    "businessname,dbaname,legalowner,namelast,namefirst,licenseno,issdttm,expdttm,"
    "licstatus,licensecat,descript,result,resultdttm,violation,viol_level,violdesc,"
    "violdttm,viol_status,status_date,comments,address,city,state,zip,property_id,"
    "location\n"
)


def insp(name, lic, status, issued, address):
    return (
        f"{name},,Owner LLC,Doe,Jane,{lic},{issued},2027-01-01,{status},FT,x,Pass,"
        f"{issued},,,,,,,,{address},Boston,MA,02108,1,\n"
    )


@pytest.fixture
def files(tmp_path):
    rows = [
        insp("Dunkin'", "L1", "Inactive", "2012-02-15", "1 Main"),  # replaced at same address
        insp("Dunkin'", "L2", "Active", "2015-01-01", "1 Main"),
        insp("Dunkin'", "L3", "Inactive", "2010-05-01", "9 Elm"),  # closure candidate
        insp("Starbucks", "L4", "Inactive", "2012-02-15", "2 Oak"),  # closure candidate
        insp("Tatte Bakery", "L5", "Active", "2018-01-01", "3 Pine"),
        insp("Pizza Place", "L6", "Inactive", "2011-01-01", "4 Ash"),  # not a coffee lead
    ]
    (tmp_path / "insp.csv").write_text(INSP_HEADER + "".join(rows), encoding="utf-8")
    slots = [f"cnt_{h:02d}{m:02d}" for h in range(6, 21) for m in (0, 15, 30, 45)][2:]
    header = (
        "id,OID_,FID,objectid,bp_loc_id,count_id,description,temperature,sky,count_type,"
        "town,from_st_name,from_st_dir,to_st_name,to_st_dir,count_date,count_dow,"
        + ",".join(slots)
        + ",cnt_total\n"
    )

    def count(loc, ctype, date, dow, full=True):
        vals = ["5" if (full or not s.startswith("cnt_08")) else "" for s in slots]
        return (
            f"1,1,f,1,{loc},{loc}{date},,,,{ctype},Boston,A,,B,,{date},{dow},"
            + ",".join(vals)
            + ",9\n"
        )

    counts = [
        count("10", "P", "2019-05-07", "Tue"),
        count("11", "P", "2005-05-07", "Sat"),
        count("12", "P", "2021-05-04", "Tue"),
        count("13", "B", "2016-05-03", "Tue"),
        count("14", "P", "2019-05-08", "Wed", full=False),
    ]
    (tmp_path / "counts.csv").write_text(header + "".join(counts), encoding="utf-8")
    locs = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [-71.06, 42.35]},
                "properties": {
                    "loc_id": int(i),
                    "town": "Boston",
                    "description": "",
                    "mpo": "",
                    "facility_name": "",
                    "facility_type": "",
                    "latitude": 42.35,
                    "longitude": -71.06,
                },
            }
            for i in ("10", "12")
        ],
    }
    (tmp_path / "locs.geo.json").write_text(json.dumps(locs), encoding="utf-8")
    return tmp_path


def run(files):
    con = connect(":memory:")
    checks = run_sql_file(
        con,
        ROOT / "sql" / "01_sources_labels.sql",
        {
            "inspections_path": files / "insp.csv",
            "counts_path": files / "counts.csv",
            "locations_path": files / "locs.geo.json",
        },
    )
    return con, {c.name: c.passed for c in checks}


def test_closure_candidates_and_personal_fields(files):
    con, checks = run(files)
    assert all(checks.values()), checks
    got = {
        r[0]: r[1:]
        for r in con.execute(
            "SELECT lead_group, licenses, inactive, closure_candidates FROM feas_survival"
        ).fetchall()
    }
    assert got["Dunkin"] == (3, 2, 1)
    assert got["Starbucks"] == (1, 1, 1)
    assert got[None] == (5, 3, 2)  # the pizza place is not a coffee-first lead


def test_pedestrian_rule_weekday_full_morning_p_only(files):
    con, _ = run(files)
    rows = con.execute(
        "SELECT DISTINCT bp_loc_id FROM feas_counts WHERE town = 'Boston' AND "
        "weekday AND covers_7_9 AND count_type = 'P' ORDER BY 1"
    ).fetchall()
    assert [r[0] for r in rows] == ["10", "12"]  # 11 is Saturday, 13 is bikes, 14 lacks 8 a.m.
    years = dict(con.execute("SELECT count_year, p_locations FROM feas_counts_by_year").fetchall())
    assert years == {2019: 1, 2021: 1, 2016: 0}


def test_10k_extraction(tmp_path):
    snippet = (
        "<html><body><p>Segment Information Results of operations by segment (in millions) : "
        "North America Fiscal Year Ended Sep 27, 2026 Sep 28, 2025 Sep 27, 2026 Sep 28, 2025 As a "
        "% of North America Total Net Revenues Net revenues: Company-operated coffeehouses $ "
        "26,363.9 $ 24,793.0 91.2 % 90.6 % Licensed coffeehouses 2,529.1 2,575.6 8.8 9.4 Other "
        "4.8 4.5 0.0 0.0 Total net revenues 28,897.8 27,373.1 100.0 100.0</p>"
        "<p>Total North America 11,018 230 (346) — (116) 10,902 "
        "International: China</p><p>North America total net revenues for fiscal 2026 increased "
        "$1.5 billion, or 6%, primarily driven by an increase in company-operated coffeehouses "
        "revenue due to a 6.6% increase in comparable coffeehouse sales ($1.6 billion), driven by "
        "a 3.6% increase in comparable transactions and a 3.0% increase in average ticket</p>"
        "</body></html>"
    )
    path = tmp_path / "k.htm"
    path.write_text(snippet, encoding="ascii", errors="replace")
    b = tenk_benchmark(path)
    assert b["extracted"]
    assert b["na_company_operated_revenue_usd"] == pytest.approx(26_363.9e6)
    assert (b["na_company_operated_start"], b["na_company_operated_end"]) == (11_018, 10_902)
    assert b["derived_avg_revenue_per_coffeehouse_usd"] == pytest.approx(26_363.9e6 / 10_960)
    assert b["average_ticket_pct"] == 3.0
    # [D38] the extracted figure is the company-operated line, not the segment total
    assert b["na_total_net_revenue_usd"] == pytest.approx(28_897.8e6)
    assert b["na_licensed_revenue_usd"] == pytest.approx(2_529.1e6)
    assert b["company_operated_line_confirmed"] is True
