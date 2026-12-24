"""Task 4: adapters and manifest, offline (fake HTTP session)."""

import gzip
import hashlib
import io
import json
import zipfile
from datetime import date

import pytest

from coffee.acquire import adapters, run_acquire
from coffee.acquire.http import RejectedDownload, check_expected, sniff, stream_to
from coffee.config import Config
from coffee.db import connect
from coffee.governance import ensure_tables
from tests.fakes import FakeResponse, FakeSession

CSV = (
    b"businessname,address,latitude,longitude\n"
    b"Dunkin',1 Main St,42.35,-71.06\nStarbucks,2 Elm St,,\n"
)
HTML = b"<!DOCTYPE html><html><head><title>Not allowed</title></head><body></body></html>"


def test_stream_to_hashes_and_counts(tmp_path):
    s = FakeSession({("GET", "https://x/f.csv"): FakeResponse(CSV)})
    got = stream_to(s, "https://x/f.csv", tmp_path / "f.csv")
    assert got.sha256 == hashlib.sha256(CSV).hexdigest()
    assert got.bytes == len(CSV) == (tmp_path / "f.csv").stat().st_size


def test_truncated_body_is_rejected(tmp_path):
    resp = FakeResponse(CSV, headers={"Content-Length": str(len(CSV) + 10)})
    s = FakeSession({("GET", "https://x/f.csv"): resp})
    with pytest.raises(RejectedDownload, match="truncated"):
        stream_to(s, "https://x/f.csv", tmp_path / "f.csv")
    assert not (tmp_path / "f.csv").exists()


def test_challenge_page_is_rejected_where_csv_expected(tmp_path):
    path = tmp_path / "licenses.csv"
    path.write_bytes(HTML)
    with pytest.raises(RejectedDownload, match="challenge"):
        check_expected(path, "csv", "text/html")


@pytest.mark.parametrize(
    "data,kind",
    [
        (b"PK\x03\x04rest", "zip"),
        (gzip.compress(b"a,b\n"), "gzip"),
        (b"PAR1....", "parquet"),
        (b"\x00\x00\x00\x0d\x0a\x09OSMHeader\x18", "pbf"),
        (b'{"a": 1}', "json"),
        (b"\xef\xbb\xbfa,b\n1,2\n", "text"),
        (HTML, "html"),
        (
            b"<?xml version='1.0' encoding='ASCII'?>\n<!--XBRL Document-->\n<!--Copyright-->\n"
            b"<html xmlns='http://www.w3.org/1999/xhtml'>",
            "html",
        ),
    ],
)
def test_sniff(tmp_path, data, kind):
    path = tmp_path / "f"
    path.write_bytes(data)
    assert sniff(path) == kind


def test_ckan_resolves_the_download_url_at_run_time(tmp_path):
    meta = {
        "success": True,
        "result": {
            "url": "https://data/download/tmpabc123.csv",
            "last_modified": "2026-12-23T15:48:25",
            "name": "Active Food Establishment Licenses",
        },
    }
    s = FakeSession(
        {
            ("GET", "https://data/api/3/action/resource_show"): FakeResponse(meta),
            ("GET", "https://data/download/tmpabc123.csv"): FakeResponse(CSV),
        }
    )
    access = {
        "base": "https://data",
        "resources": [{"resource_id": "rid", "label": "licenses", "expect": "csv"}],
    }
    [item] = adapters.fetch_ckan(s, access, tmp_path)
    assert item.fetched.path.name == "licenses.csv"
    assert item.source_date == "2026-12-23T15:48:25"
    assert s.calls[0][2] == {"id": "rid"}


def arcgis_routes(features, count=None, max_rc=2):
    base = "https://gis/FeatureServer/0"
    meta = {
        "name": "Layer",
        "objectIdField": "OBJECTID",
        "maxRecordCount": max_rc,
        "geometryType": "esriGeometryPoint",
        "fields": [
            {"name": "OBJECTID", "type": "esriFieldTypeOID"},
            {"name": "NAME", "type": "esriFieldTypeString"},
        ],
    }

    def query(params, data):
        if params and params.get("returnCountOnly"):
            return FakeResponse({"count": len(features) if count is None else count})
        if data and data.get("returnIdsOnly"):
            return FakeResponse({"objectIds": [f["id"] for f in features]})
        wanted = {int(i) for i in data["objectIds"].split(",")}
        return FakeResponse(
            {"type": "FeatureCollection", "features": [f for f in features if f["id"] in wanted]}
        )

    return base, {
        ("GET", base): FakeResponse(meta),
        ("GET", base + "/query"): query,
        ("POST", base + "/query"): query,
    }


def feature(i):
    return {
        "type": "Feature",
        "id": i,
        "properties": {"OBJECTID": i, "NAME": f"n{i}"},
        "geometry": {"type": "Point", "coordinates": [-71.0 - i / 100, 42.3]},
    }


def test_arcgis_pages_by_object_id_and_checks_completeness(tmp_path):
    base, routes = arcgis_routes([feature(i) for i in (5, 1, 3, 2, 4)])
    s = FakeSession(routes)
    item = adapters.fetch_arcgis_layer(s, {"url": base, "label": "pts"}, tmp_path)
    batches = [c for c in s.calls if c[0] == "POST" and c[3].get("objectIds")]
    assert [c[3]["objectIds"] for c in batches] == ["1,2", "3,4", "5"]
    assert all(c[3]["outSR"] == "4326" for c in batches)
    lines = item.fetched.path.read_text(encoding="utf-8").splitlines()
    assert item.row_count == len(lines) == 5


def test_arcgis_count_mismatch_is_rejected(tmp_path):
    base, routes = arcgis_routes([feature(i) for i in (1, 2, 3)], count=4)
    with pytest.raises(RejectedDownload, match="spatial completeness"):
        adapters.fetch_arcgis_layer(FakeSession(routes), {"url": base, "label": "p"}, tmp_path)


def test_arcgis_requests_only_listed_fields(tmp_path):
    base, routes = arcgis_routes([feature(1)])
    s = FakeSession(routes)
    item = adapters.fetch_arcgis_layer(
        s, {"url": base, "label": "p", "out_fields": ["NAME"]}, tmp_path
    )
    batch = next(c for c in s.calls if c[0] == "POST" and c[3].get("objectIds"))
    assert batch[3]["outFields"] == "OBJECTID,NAME"
    assert [f[0] for f in item.schema] == ["OBJECTID", "NAME"]


@pytest.mark.parametrize("checksum_of,ok", [("uncompressed", True), ("gz", True), ("other", False)])
def test_publisher_sha256_on_compressed_or_uncompressed(tmp_path, checksum_of, ok):
    gz = gzip.compress(CSV)
    digest = {
        "uncompressed": hashlib.sha256(CSV).hexdigest(),
        "gz": hashlib.sha256(gz).hexdigest(),
        "other": "0" * 64,
    }[checksum_of]
    s = FakeSession(
        {
            ("GET", "https://l/x.csv.gz"): FakeResponse(gz),
            ("GET", "https://l/x.csv.sha256sum"): FakeResponse(f"{digest}  x.csv"),
        }
    )
    spec = {
        "url": "https://l/x.csv.gz",
        "name": "x.csv.gz",
        "expect": "gzip",
        "sha256_url": "https://l/x.csv.sha256sum",
    }
    if ok:
        [item] = adapters.fetch_http(s, {"files": [spec]}, tmp_path)
        assert item.detail["publisher_sha256"].startswith("verified")
    else:
        with pytest.raises(RejectedDownload, match="SHA-256 mismatch"):
            adapters.fetch_http(s, {"files": [spec]}, tmp_path)


def test_gtfs_archive_picks_the_newest_version_covering_the_date():
    text = (
        "feed_start_date,feed_end_date,feed_version,archive_url,archive_note\n"
        '20250920,20251220,"Fall 2025 v2",https://a/2.zip,\n'
        '20250920,20251220,"Fall 2025 v1",https://a/1.zip,\n'
        '20250601,20250919,"Summer 2025",https://a/0.zip,\n'
    )
    rows = adapters.parse_gtfs_index(text)
    assert adapters.pick_gtfs_version(rows, date(2025, 10, 1))["feed_version"] == "Fall 2025 v2"
    with pytest.raises(RejectedDownload):
        adapters.pick_gtfs_version(rows, date(2024, 1, 1))


def test_lodes_years_parsed_from_listing():
    html = (
        '<a href="ma_wac_S000_JT01_2002.csv.gz">x</a><a href="ma_wac_S000_JT01_2024.csv.gz">'
        '</a><a href="ma_wac_S000_JT00_2024.csv.gz"></a>'
    )
    s = FakeSession({("GET", "https://l/wac/"): FakeResponse(html)})
    years = adapters.lodes_years(s, "https://l/wac/", "ma_wac_S000_JT01_{year}.csv.gz")
    assert years == [2002, 2024]


def mini_config(url: str) -> Config:
    raw = {
        "version": "t",
        "project": {"raw_dir": "data/raw"},
        "settings": {},
        "controls": {},
        "forms": {},
        "fixture": {
            "note": "",
            "totals": {"residents": 0, "jobs": 0},
            "already_served": {"residents": 0, "jobs": 0},
            "origins": [],
            "expected": [],
            "known_wrong": [],
        },
        "sources": [
            {
                "id": "S01",
                "name": "t",
                "tier": "core",
                "phases": [1],
                "vintage": "v",
                "used_for": "u",
                "phase1": "download",
                "license_note": "PDDL",
                "access": {
                    "method": "http",
                    "files": [{"url": url, "name": "f.csv", "expect": "csv"}],
                },
            }
        ],
    }
    return Config.model_validate(raw)


def run_once(tmp_path, session, run_id, cfg):
    con = connect(tmp_path / "t.duckdb")
    ensure_tables(con)
    out = run_acquire(
        cfg,
        con,
        run_id=run_id,
        session=session,
        raw_root=tmp_path / "raw",
        interim_root=tmp_path / "interim",
        manifest_csv=tmp_path / "m.csv",
        log=lambda _: None,
    )
    return con, out


def test_manifest_row_then_same_day_reuse(tmp_path, monkeypatch):
    import coffee.acquire as acq

    monkeypatch.setattr(acq, "ROOT", tmp_path)
    cfg = mini_config("https://x/f.csv")
    s = FakeSession(
        {
            ("GET", "https://x/f.csv"): FakeResponse(
                CSV, headers={"Last-Modified": "Wed, 23 Dec 2026 10:00:00 GMT"}
            )
        }
    )
    con, out = run_once(tmp_path, s, "r1", cfg)
    assert out["S01"].startswith("downloaded")
    row = con.execute(
        "SELECT status, row_count, bytes, sha256, schema_signature, license_note "
        "FROM source_manifest"
    ).fetchone()
    assert row[:3] == ("accepted", 2, len(CSV))
    assert row[3] == hashlib.sha256(CSV).hexdigest() and row[4] and row[5] == "PDDL"
    con.close()
    con, out = run_once(tmp_path, s, "r2", cfg)
    assert out["S01"].startswith("reused")
    assert con.execute("SELECT COUNT(*) FROM source_manifest").fetchone()[0] == 1


def test_challenge_page_is_quarantined_and_logged(tmp_path, monkeypatch):
    import coffee.acquire as acq

    monkeypatch.setattr(acq, "ROOT", tmp_path)
    s = FakeSession({("GET", "https://x/f.csv"): FakeResponse(HTML)})
    con, out = run_once(tmp_path, s, "r1", mini_config("https://x/f.csv"))
    assert out["S01"].startswith("rejected")
    assert con.execute("SELECT COUNT(*) FROM source_manifest").fetchone()[0] == 0
    exc = con.execute("SELECT entity, severity, resolution FROM audit_exceptions").fetchone()
    assert exc[0] == "S01" and exc[1] == "error" and "_rejected" in exc[2]
    assert list((tmp_path / "raw" / "_rejected" / "S01" / "r1").iterdir())


def test_manual_file_is_registered(tmp_path, monkeypatch):
    import coffee.acquire as acq

    monkeypatch.setattr(acq, "ROOT", tmp_path)
    manual = tmp_path / "official.csv"
    manual.write_bytes(CSV)
    con = connect(tmp_path / "t.duckdb")
    ensure_tables(con)
    out = run_acquire(
        mini_config("https://x/f.csv"),
        con,
        run_id="r1",
        session=FakeSession({}),
        manual={"S01": manual},
        raw_root=tmp_path / "raw",
        interim_root=tmp_path / "i",
        manifest_csv=tmp_path / "m.csv",
        log=lambda _: None,
    )
    assert out["S01"] == "manual file registered"
    method, rows = con.execute("SELECT method, row_count FROM source_manifest").fetchone()
    assert (method, rows) == ("manual", 2)


def test_zip_bundle_lists_members(tmp_path):
    from coffee.acquire.inspect import describe

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("GSE_by_year/GSE_2025.csv", "station,entries\nA,1\nB,2\n")
        zf.writestr("readme.txt", "x")
    path = tmp_path / "b.zip"
    path.write_bytes(buf.getvalue())
    info = describe(path, "zip", tmp_path / "w")
    assert info["rows"] == 2
    assert info["detail"]["member_count"] == 2
    assert json.dumps(info["schema"])
