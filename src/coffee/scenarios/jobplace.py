"""D73: is a flagged job block a payroll recorded at one address, or a really dense block?

For each block D69 flags (at least half of some candidate's 10-minute jobs and at least 1,000 jobs),
the FY26 assessment (N03) gives the non-residential gross floor area of the parcels overlapping the
block, each in proportion to its area inside the block: land use C, CC, I, E and EA, leaving out exempt
residential buildings (apartments, dormitories, rectories, Boston Housing Authority property), plus
the non-living part of RC parcels. Only land use, its description, building type and floor area are
read; no owner field. Jobs per 1,000 sq ft above 10 (about 100 sq ft per worker), or under 5,000
sq ft with none missing, is "likely administrative geocoding"; at or below 10, "plausible density".
A built parcel with no recorded gross area makes the floor area a lower bound: a density still
above the threshold is then "floor area unknown", never zero. Sensitivity at 6. Observed jobs are
not changed. Decided by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from coffee import ROOT

THRESHOLD = 10.0  # jobs per 1,000 sq ft (about 100 sq ft per worker)
SENSITIVITY = 6.0
MIN_FLOOR = 5000.0  # sq ft: "almost no non-residential floor area"
NONRES_LU = {"C", "CC", "I", "E", "EA"}
EXEMPT_RES = re.compile(r"DWELL|FAM|APT|DORMITORY|RECTORY|CONVENT|RESIDEN|CONDO|LODGING|ROOMING", re.I)
NO_BUILDING = {"NoBld", "99 - Vacant"}
FIELDS = ["PID", "GIS_ID", "LU", "LU_DESC", "BLDG_TYPE", "GROSS_AREA", "LIVING_AREA"]  # no owner field
ADMIN, PLAUSIBLE, UNKNOWN = "likely administrative geocoding", "plausible density", "floor area unknown"


def parcels(con) -> pd.DataFrame:
    """FY26 parcels with their non-residential floor area (sq ft) and whether it is missing."""
    path = con.execute("""SELECT path FROM source_manifest WHERE source_id = 'N03' AND status = 'accepted'
                          AND label = 'FY26'""").fetchall()[0][0]  # fmt: skip
    cols = ", ".join(f'"{c}"' for c in FIELDS)
    a = con.execute(f"""SELECT {cols} FROM read_csv('{(ROOT / path).as_posix()}', all_varchar = true,
                                                    header = true)""").df()  # fmt: skip
    num = lambda s: pd.to_numeric(s.astype(str).str.replace(r"[$, ]", "", regex=True), errors="coerce")  # noqa: E731
    gross, living = num(a["GROSS_AREA"]), num(a["LIVING_AREA"])
    lu = a["LU"].fillna("").str.split(" - ").str[0].str.strip()
    bt, desc = a["BLDG_TYPE"].fillna(""), a["LU_DESC"].fillna("")
    exempt_res = lu.isin(["E", "EA"]) & (bt.str.contains(EXEMPT_RES) | desc.str.upper().str.startswith("BOS HOUSING"))
    nonres = lu.isin(NONRES_LU) & ~exempt_res
    rc = lu == "RC"
    built = (bt != "") & ~bt.isin(NO_BUILDING)
    area = np.where(nonres, gross, np.where(rc, (gross - living.fillna(0)).clip(lower=0), np.nan))
    missing = (nonres | rc) & gross.isna() & built
    area = np.where((nonres | rc) & gross.isna() & ~built, 0.0, area)  # no building: no floor area
    out = pd.DataFrame({"parcel": a["GIS_ID"].where(a["GIS_ID"].notna() & (a["GIS_ID"] != ""), a["PID"]).str.zfill(10),
                        "nonres_sqft": area, "missing": missing.to_numpy(), "counted": (nonres | rc).to_numpy()})  # fmt: skip
    return out[out["counted"]]


def floor_area(con, blocks: list[str], min_share: float = 0.01) -> pd.DataFrame:
    """Non-residential floor area on each block: every S12 parcel that overlaps the block, in
    proportion to the share of the parcel's area inside it (slivers under 1% left out). A parcel
    point would leave blocks under large campus parcels with no parcel at all."""
    ids = ", ".join(repr(g) for g in blocks)
    ov = con.execute(f"""
        WITH b AS (SELECT geoid20, geom FROM stg_block2020 WHERE geoid20 IN ({ids})),
             p AS (SELECT gis_id AS parcel, ST_Union_Agg(geom) AS geom FROM geo_parcel GROUP BY 1)
        SELECT b.geoid20, p.parcel,
               ST_Area(ST_Intersection(p.geom, b.geom)) / NULLIF(ST_Area(p.geom), 0) AS share
        FROM b JOIN p ON ST_Intersects(p.geom, b.geom)""").df()  # fmt: skip
    ov = ov[ov["share"] > min_share]
    m = ov.merge(parcels(con), on="parcel", how="inner")
    m["sqft"] = m["share"] * m["nonres_sqft"]
    g = m.groupby("geoid20")
    fa = pd.DataFrame({"nonres_sqft": g["sqft"].sum(min_count=1), "parcels_nonres": g["parcel"].nunique(),
                       "parcels_missing_area": g["missing"].sum()}).reindex(blocks)  # fmt: skip
    fa["parcels_on_block"] = ov.groupby("geoid20")["parcel"].nunique().reindex(blocks).fillna(0).astype(int).to_numpy()
    return fa.fillna({"nonres_sqft": 0.0, "parcels_nonres": 0, "parcels_missing_area": 0}).rename_axis("geoid20")


def label(jobs: float, sqft: float, missing: int, threshold: float = THRESHOLD) -> str:
    density = jobs / (sqft / 1000.0) if sqft > 0 else np.inf
    if missing == 0:
        return ADMIN if (sqft < MIN_FLOOR or density > threshold) else PLAUSIBLE
    return PLAUSIBLE if density <= threshold else UNKNOWN  # known area is a lower bound


def classify(blocks: pd.DataFrame, fa: pd.DataFrame) -> pd.DataFrame:
    """blocks: geoid20, neighborhood, jobs (observed). Returns one row per flagged block."""
    b = blocks.merge(fa.reset_index(), on="geoid20", how="left")
    b["jobs_per_1000sqft"] = np.where(b["nonres_sqft"] > 0, b["jobs"] / (b["nonres_sqft"] / 1000.0), np.nan)
    b["sqft_per_job"] = np.where(b["jobs"] > 0, b["nonres_sqft"] / b["jobs"], np.nan)
    b["label"] = [label(j, s, int(m)) for j, s, m in zip(b["jobs"], b["nonres_sqft"], b["parcels_missing_area"], strict=True)]
    b["label_at_6"] = [label(j, s, int(m), SENSITIVITY)
                       for j, s, m in zip(b["jobs"], b["nonres_sqft"], b["parcels_missing_area"], strict=True)]  # fmt: skip
    b["floor_area_is_lower_bound"] = b["parcels_missing_area"] > 0
    return b
