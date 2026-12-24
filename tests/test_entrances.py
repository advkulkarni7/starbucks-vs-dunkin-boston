"""Task 8: the GeoPackage export round-trips IDs and CRS; an edited point re-imports dated."""

from coffee.db import connect
from coffee.identity import entrances


def _db():
    con = connect(":memory:")
    con.execute("""CREATE TABLE dim_outlet AS SELECT 'O-1' AS outlet_id, 'V-1' AS venue_id,
                   'Dunkin' AS brand, 'street_cafe' AS format, 'primary' AS access_tier,
                   'operating' AS operating_status, 'licensed' AS plausibility,
                   ST_Point(236000, 900000) AS geom""")
    con.execute("""CREATE TABLE dim_entrance AS SELECT 'N-1' AS entrance_id, 'O-1' AS outlet_id,
                   'parcel_frontage' AS method, 'x' AS evidence, '' AS restriction,
                   TRUE AS plausible, 'desk check' AS review, '2026-12-24' AS checked_date,
                   ST_Point(236010, 900000) AS geom""")
    return con


def test_export_round_trips_ids_and_crs(tmp_path):
    con = _db()
    files = entrances.export_gpkg(con, tmp_path)
    back = con.execute(f"SELECT entrance_id, ST_X(geom) FROM ST_Read('{files[1].as_posix()}')"
                       ).fetchall()  # fmt: skip
    assert back == [("N-1", 236010.0)]
    srs = con.execute(
        f"SELECT layers[1].geometry_fields[1].crs.auth_code FROM ST_Read_Meta('{files[1].as_posix()}')"  # noqa: E501
    ).fetchall()[0][0]
    assert str(srs) == "26986"


def test_edited_point_reimports_with_its_date(tmp_path):
    con = _db()
    files = entrances.export_gpkg(con, tmp_path)
    edited = tmp_path / "edited.gpkg"
    con.execute(f"""COPY (SELECT 'N-1' AS entrance_id, ST_Point(236020, 900005) AS geom)
                    TO '{edited.as_posix()}' (FORMAT GDAL, DRIVER 'GPKG', SRS 'EPSG:26986')""")
    assert entrances.import_edits(con, edited, "2027-01-05") == 1
    row = con.execute("SELECT method, checked_date, ST_X(geom) FROM dim_entrance").fetchall()[0]
    assert row == ("edited", "2027-01-05", 236020.0)
    assert files  # the export ran first
