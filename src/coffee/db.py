"""DuckDB connections for the pipeline.

Every connection loads the spatial and httpfs extensions and sets
``geometry_always_xy = true``. DuckDB 2.0 refuses ST_Transform until the axis order is set
explicitly; with this setting coordinates are always (longitude, latitude), as the playbook
requires.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from coffee import ROOT

DEFAULT_DB = ROOT / "data" / "marts" / "coffee.duckdb"
EXTENSIONS = ("spatial", "httpfs")


def connect(
    path: str | Path = DEFAULT_DB,
    *,
    read_only: bool = False,
    extensions: tuple[str, ...] = EXTENSIONS,
) -> duckdb.DuckDBPyConnection:
    """Open a DuckDB connection with the project's required settings."""
    target = str(path)
    if target != ":memory:":
        Path(target).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(target, read_only=read_only)
    for ext in extensions:
        try:
            con.execute(f"LOAD {ext}")
        except duckdb.Error:
            con.execute(f"INSTALL {ext}")
            con.execute(f"LOAD {ext}")
    con.execute("SET geometry_always_xy = true")
    return con
