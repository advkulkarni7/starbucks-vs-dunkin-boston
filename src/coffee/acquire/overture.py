"""Overture Places through DuckDB httpfs: bounding box first, then the exact buffered clip."""

from __future__ import annotations

import re
from pathlib import Path

from coffee.acquire.adapters import Item
from coffee.acquire.http import Fetched, RejectedDownload, sha256_file
from coffee.db import connect

BUCKET_LIST = "https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/"


def listed_releases(session) -> list[str]:
    resp = session.get(
        BUCKET_LIST, params={"list-type": "2", "prefix": "release/", "delimiter": "/"}, timeout=60
    )
    resp.raise_for_status()
    return sorted(set(re.findall(r"release/([0-9][0-9.\-]+)/", resp.text)))


def _q(path) -> str:
    return str(path).replace("\\", "/").replace("'", "''")


def fetch_overture(session, access: dict, dest: Path, boundary_path: Path) -> list[Item]:
    releases = listed_releases(session)
    release = access["release"]
    if release not in releases:
        raise RejectedDownload(
            f"Overture release {release} is not listed; available: "
            f"{releases[-3:]}. Pin the nearest supported release and log it."
        )
    con = connect(":memory:")
    con.execute(f"SET s3_region = '{access['s3_region']}'")
    con.execute(f"""
        CREATE TABLE clip AS
        SELECT ST_Transform(ST_Buffer(ST_Transform(ST_Union_Agg(geom), 'EPSG:4326', 'EPSG:26986'),
                                      {float(access["buffer_m"])}),
                            'EPSG:26986', 'EPSG:4326') AS g
        FROM ST_Read('{_q(boundary_path)}', allowed_drivers = ['GeoJSONSeq'])""")
    xmin, ymin, xmax, ymax = con.execute(
        "SELECT ST_XMin(g), ST_YMin(g), ST_XMax(g), ST_YMax(g) FROM clip"
    ).fetchone()
    s3 = access["s3_path"].format(release=release)
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"places_boston_{int(access['buffer_m'])}m.parquet"
    con.execute(f"""
        COPY (
            SELECT p.*
            FROM read_parquet('{s3}', hive_partitioning = true) AS p, clip
            WHERE p.bbox.xmin <= {xmax} AND p.bbox.xmax >= {xmin}
              AND p.bbox.ymin <= {ymax} AND p.bbox.ymax >= {ymin}
              AND ST_Intersects(p.geometry, clip.g)
        ) TO '{_q(target)}' (FORMAT parquet)""")
    rows = con.execute(f"SELECT COUNT(*) FROM read_parquet('{_q(target)}')").fetchone()[0]
    schema = [
        [r[0], r[1]]
        for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{_q(target)}')").fetchall()
    ]
    fetched = Fetched(
        s3, s3, target, sha256_file(target), target.stat().st_size, "application/vnd.apache.parquet"
    )
    return [
        Item(
            label="places",
            fetched=fetched,
            expect="parquet",
            kind="parquet",
            method="overture",
            release=release,
            resource=s3,
            row_count=int(rows),
            schema=schema,
            detail={
                "bbox": [xmin, ymin, xmax, ymax],
                "buffer_m": access["buffer_m"],
                "boundary": str(boundary_path),
                "releases_listed": releases[-3:],
                "older_release_listed": access.get("older_release") in releases,
            },
        )
    ]
