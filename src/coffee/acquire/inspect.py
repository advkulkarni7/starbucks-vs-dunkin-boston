"""Row counts and schema signatures for accepted files (manifest: rows, schema, signature)."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from coffee.db import connect


def signature(schema: list | None) -> str | None:
    if not schema:
        return None
    return hashlib.sha256(json.dumps(schema).encode()).hexdigest()[:16]


def _q(path: Path | str) -> str:
    return str(path).replace("\\", "/").replace("'", "''")


def _gdal_layers(con, gdal_path: str) -> list[dict]:
    row = con.execute(f"SELECT layers FROM ST_Read_Meta('{_q(gdal_path)}')").fetchone()
    layers = []
    for layer in (row[0] if row else []) or []:
        count = layer["feature_count"]
        if count is None or count < 0:
            count = con.execute(
                f"SELECT COUNT(*) FROM ST_Read('{_q(gdal_path)}', layer='{layer['name']}')"
            ).fetchone()[0]
        geoms = layer["geometry_fields"] or []
        crs = geoms[0]["crs"] if geoms and geoms[0]["crs"] else None
        layers.append(
            {
                "layer": layer["name"],
                "rows": int(count),
                "geometry": geoms[0]["type"] if geoms else None,
                "crs": f"{crs['auth_name']}:{crs['auth_code']}"
                if crs and crs["auth_code"]
                else None,
                "schema": [[f["name"], f["type"]] for f in layer["fields"]],
            }
        )
    return layers


def _csv(con, path: Path) -> dict:
    src = _q(path)
    try:
        rows = con.execute(
            f"SELECT COUNT(*) FROM read_csv('{src}', all_varchar=true, header=true)"
        ).fetchone()[0]
        note = None
    except Exception as exc:  # malformed rows: count leniently and say so
        rows = con.execute(
            f"SELECT COUNT(*) FROM read_csv('{src}', all_varchar=true, header=true, "
            "ignore_errors=true, null_padding=true)"
        ).fetchone()[0]
        note = f"strict CSV read failed ({type(exc).__name__}); lenient count used"
    schema = [
        [r[0], r[1]]
        for r in con.execute(f"DESCRIBE SELECT * FROM read_csv('{src}', header=true)").fetchall()
    ]
    return {"rows": int(rows), "schema": schema, "detail": {"note": note} if note else None}


def describe(path: Path, kind: str, workdir: Path | None = None) -> dict:
    """Return ``{"rows", "schema", "detail"}`` for a downloaded file."""
    con = connect(":memory:")
    name = path.name.lower()
    if kind in ("text", "gzip") and name.endswith((".csv", ".csv.gz", ".dat", ".txt")):
        return _csv(con, path)  # DuckDB detects comma, pipe or tab delimiters
    if kind == "parquet":
        src = _q(path)
        rows = con.execute(f"SELECT COUNT(*) FROM read_parquet('{src}')").fetchone()[0]
        schema = [
            [r[0], r[1]]
            for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{src}')").fetchall()
        ]
        return {"rows": int(rows), "schema": schema, "detail": None}
    if name.endswith((".geojsonl", ".geo.json", ".geojson")):
        layers = _gdal_layers(con, str(path))
        layer = layers[0]
        return {
            "rows": layer["rows"],
            "schema": layer["schema"],
            "detail": {"geometry": layer["geometry"], "crs": layer["crs"]},
        }
    if kind == "pbf":
        counts = dict(
            con.execute(
                f"SELECT kind, COUNT(*) FROM ST_ReadOSM('{_q(path)}') GROUP BY kind"
            ).fetchall()
        )
        return {
            "rows": int(sum(counts.values())),
            "schema": [["osm_pbf", "entities"]],
            "detail": {"entities": {str(k): int(v) for k, v in counts.items()}},
        }
    if kind == "zip" and not name.endswith(".xlsx"):
        return _zip(con, path, workdir)
    return {"rows": None, "schema": None, "detail": None}


def _zip(con, path: Path, workdir: Path | None) -> dict:
    with zipfile.ZipFile(path) as zf:
        infos = zf.infolist()
        members = [{"name": i.filename, "bytes": i.file_size} for i in infos if not i.is_dir()]
        gdbs = sorted(
            {i.filename.split(".gdb/")[0] + ".gdb" for i in infos if ".gdb/" in i.filename}
        )
        shps = [i.filename for i in infos if i.filename.lower().endswith(".shp")]
        csvs = [i.filename for i in infos if i.filename.lower().endswith(".csv")]
        layers: list[dict] = []
        for member in shps:
            for layer in _gdal_layers(con, f"/vsizip/{path.as_posix()}/{member}"):
                layer["member"] = member
                layers.append(layer)
        for gdb in gdbs:
            for layer in _gdal_layers(con, f"/vsizip/{path.as_posix()}/{gdb}"):
                layer["member"] = gdb
                layers.append(layer)
        if csvs and workdir is not None:
            workdir.mkdir(parents=True, exist_ok=True)
            for member in csvs[:40]:
                target = workdir / Path(member).name
                if not target.exists():
                    with zf.open(member) as src, open(target, "wb") as dst:
                        while chunk := src.read(1 << 20):
                            dst.write(chunk)
                info = _csv(con, target)
                layers.append(
                    {
                        "member": member,
                        "layer": Path(member).stem,
                        "rows": info["rows"],
                        "schema": info["schema"],
                    }
                )
    rows = layers[0]["rows"] if len(layers) == 1 else None
    schema = (
        layers[0]["schema"]
        if len(layers) == 1
        else [[lyr["member"] + ":" + lyr["layer"], signature(lyr["schema"])] for lyr in layers]
    )
    detail = {
        "members": members[:200],
        "member_count": len(members),
        "layers": [
            {k: v for k, v in lyr.items() if k != "schema"}
            | {"schema_signature": signature(lyr["schema"])}
            for lyr in layers
        ],
    }
    return {"rows": rows, "schema": schema, "detail": detail}
