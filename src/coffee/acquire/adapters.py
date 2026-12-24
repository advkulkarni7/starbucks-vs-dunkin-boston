"""Source adapters. Each returns a list of ``Item`` objects: one accepted file each.

All network access goes through the ``session`` argument (a requests.Session in production, a
fake in tests). Nothing here writes to the database; the orchestrator records manifest rows.
"""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urlparse

from coffee.acquire.http import Fetched, RejectedDownload, check_expected, md5_file, stream_to


@dataclass
class Item:
    label: str
    fetched: Fetched
    expect: str
    kind: str = ""
    release: str | None = None
    source_date: str | None = None
    resource: str | None = None
    method: str = ""
    row_count: int | None = None
    schema: list | None = None
    detail: dict = field(default_factory=dict)
    note: str | None = None


def sha256_gunzipped(path: Path) -> str:
    import gzip
    import hashlib

    digest = hashlib.sha256()
    with gzip.open(path, "rb") as fh:
        while chunk := fh.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def _ext(url: str, fallback: str) -> str:
    suffixes = Path(urlparse(url).path).suffixes
    return "".join(suffixes[-2:]) if suffixes else fallback


def _ms_to_iso(ms) -> str | None:
    if not ms:
        return None
    return datetime.fromtimestamp(int(ms) / 1000, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- CKAN (Analyze Boston) ---------------------------------------------------------------------


def ckan_resource(session, base: str, resource_id: str) -> dict:
    resp = session.get(f"{base}/api/3/action/resource_show", params={"id": resource_id}, timeout=60)
    resp.raise_for_status()
    body = resp.json()
    if not body.get("success"):
        raise RejectedDownload(f"CKAN resource_show failed for {resource_id}: {body.get('error')}")
    return body["result"]


def fetch_ckan(session, access: dict, dest: Path) -> list[Item]:
    items = []
    for res in access["resources"]:
        meta = ckan_resource(session, access["base"], res["resource_id"])
        url = meta["url"]  # resolved at run time; the file name is temporary
        target = dest / f"{res['label']}{_ext(url, '.' + res['expect'])}"
        fetched = stream_to(session, url, target)
        kind = check_expected(target, res["expect"], fetched.content_type)
        items.append(
            Item(
                label=res["label"],
                fetched=fetched,
                expect=res["expect"],
                kind=kind,
                source_date=meta.get("last_modified") or meta.get("metadata_modified"),
                resource=res["resource_id"],
                method="ckan",
                detail={"ckan_name": meta.get("name"), "ckan_url": url},
            )
        )
    return items


# --- ArcGIS REST -------------------------------------------------------------------------------


def arcgis_json(session, url: str, *, post: dict | None = None, params: dict | None = None):
    resp = (
        session.post(url, data=post, timeout=300)
        if post is not None
        else session.get(url, params=params, timeout=120)
    )
    resp.raise_for_status()
    body = resp.json()
    if isinstance(body, dict) and "error" in body:
        raise RejectedDownload(f"ArcGIS error from {url}: {body['error']}")
    return body


def fetch_arcgis_layer(
    session, layer: dict, dest: Path, *, batch_size: int | None = None, where: str = "1=1"
) -> Item:
    """Count, then object IDs, then stable ID batches; check unique IDs against the count."""
    url = layer["url"].rstrip("/")
    meta = arcgis_json(session, url, params={"f": "json"})
    oid = meta.get("objectIdField") or next(
        (f["name"] for f in meta.get("fields", []) if f.get("type") == "esriFieldTypeOID"), None
    )
    max_rc = int(meta.get("maxRecordCount") or 1000)
    size = min(batch_size or max_rc, max_rc)
    count = arcgis_json(
        session, f"{url}/query", params={"where": where, "returnCountOnly": "true", "f": "json"}
    )["count"]
    ids = (
        arcgis_json(
            session, f"{url}/query", post={"where": where, "returnIdsOnly": "true", "f": "json"}
        ).get("objectIds")
        or []
    )
    ids = sorted(ids)
    out_fields = layer.get("out_fields", "*")
    if isinstance(out_fields, list):
        out_fields = ",".join(dict.fromkeys([oid, *out_fields]))
    target = dest / f"{layer['label']}.geojsonl"
    tmp = target.with_name(target.name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)
    seen: set = set()
    import hashlib

    digest, nbytes = hashlib.sha256(), 0
    with open(tmp, "wb") as fh:
        for start in range(0, len(ids), size):
            chunk = ids[start : start + size]
            fc = arcgis_json(
                session,
                f"{url}/query",
                post={
                    "objectIds": ",".join(str(i) for i in chunk),
                    "outFields": out_fields,
                    "outSR": "4326",
                    "returnGeometry": "true",
                    "f": "geojson",
                },
            )
            for feat in fc.get("features", []):
                fid = feat.get("id", (feat.get("properties") or {}).get(oid))
                if fid in seen:
                    raise RejectedDownload(f"duplicate object ID {fid} from {url}")
                seen.add(fid)
                line = (json.dumps(feat, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
                fh.write(line)
                digest.update(line)
                nbytes += len(line)
    if not (count == len(ids) == len(seen)):
        tmp.unlink(missing_ok=True)
        raise RejectedDownload(
            f"spatial completeness failed for {url}: count {count}, IDs {len(ids)}, "
            f"features written {len(seen)}"
        )
    tmp.replace(target)
    edit = meta.get("editingInfo") or {}
    fields = [[f["name"], f.get("type")] for f in meta.get("fields", [])]
    if layer.get("out_fields", "*") != "*":
        keep = set(out_fields.split(","))
        fields = [f for f in fields if f[0] in keep]
    sr = (meta.get("extent") or {}).get("spatialReference") or {}
    return Item(
        label=layer["label"],
        fetched=Fetched(url, url, target, digest.hexdigest(), nbytes, "application/geo+json"),
        expect="geojsonl",
        kind="geojsonl",
        method="arcgis",
        resource=url,
        row_count=len(seen),
        source_date=_ms_to_iso(edit.get("dataLastEditDate") or edit.get("lastEditDate")),
        schema=fields,
        detail={
            "layer_name": meta.get("name"),
            "geometry": meta.get("geometryType"),
            "max_record_count": max_rc,
            "batch_size": size,
            "service_count": count,
            "native_wkid": sr.get("latestWkid") or sr.get("wkid"),
            "output_crs": "EPSG:4326",
        },
    )


def fetch_arcgis(session, access: dict, dest: Path) -> list[Item]:
    return [fetch_arcgis_layer(session, layer, dest) for layer in access["layers"]]


# --- Plain HTTP files --------------------------------------------------------------------------


def fetch_http(session, access: dict, dest: Path) -> list[Item]:
    items = []
    for spec in access["files"]:
        target = dest / spec["name"]
        fetched = stream_to(session, spec["url"], target)
        kind = check_expected(target, spec["expect"], fetched.content_type)
        detail: dict = {"final_url": fetched.final_url}
        if spec.get("md5_url"):
            published = session.get(spec["md5_url"], timeout=60).text.split()[0].lower()
            got = md5_file(target)
            if got != published:
                raise RejectedDownload(
                    f"MD5 mismatch for {spec['url']}: {got} vs {published}", target
                )
            detail["publisher_md5"] = "verified"
        if spec.get("sha256_url"):
            resp = session.get(spec["sha256_url"], timeout=60)
            if resp.status_code == 200:
                published = resp.text.split()[0].lower()
                # LODES publishes the checksum of the uncompressed CSV (verified 23 Dec 2026).
                if published == fetched.sha256:
                    detail["publisher_sha256"] = "verified (file as downloaded)"
                elif kind == "gzip" and published == sha256_gunzipped(target):
                    detail["publisher_sha256"] = "verified (uncompressed content)"
                else:
                    raise RejectedDownload(f"SHA-256 mismatch for {spec['url']}", target)
            else:
                detail["publisher_sha256"] = f"absent (HTTP {resp.status_code})"
        release = None
        match = re.search(r"-(\d{6})\.osm\.pbf$", fetched.final_url)
        if match:
            release = "20" + match.group(1)
        items.append(
            Item(
                label=Path(spec["name"]).stem.split(".")[0],
                fetched=fetched,
                expect=spec["expect"],
                kind=kind,
                method="http",
                release=release,
                resource=spec["url"],
                source_date=fetched.last_modified,
                detail=detail,
            )
        )
    return items


# --- LODES -------------------------------------------------------------------------------------


def lodes_years(session, base: str, pattern: str) -> list[int]:
    html = session.get(base, timeout=60).text
    regex = re.escape(pattern).replace(r"\{year\}", r"(\d{4})")
    return sorted({int(y) for y in re.findall(regex, html)})


def fetch_lodes(session, access: dict, dest: Path) -> list[Item]:
    items = []
    years = lodes_years(session, access["base"], access["file_pattern"])
    for year in access["years"]:
        name = access["file_pattern"].format(year=year)
        spec = {
            "url": access["base"] + name,
            "name": name,
            "expect": "gzip",
            "sha256_url": access["base"] + name.replace(".csv.gz", ".csv.sha256sum"),
        }
        item = fetch_http(session, {"files": [spec]}, dest)[0]
        item.label, item.release, item.method = f"wac_{year}", f"LODES8 {year}", "lodes"
        item.detail["years_published"] = years
        items.append(item)
    return items


# --- Census API (keyless) ----------------------------------------------------------------------


def fetch_census_api(session, access: dict, dest: Path) -> list[Item]:
    items = []
    for group in access["groups"]:
        url = f"{access['base']}/{access['year']}/{access['dataset']}"
        params = {"get": f"NAME,group({group})", "for": access["for"], "in": access["in"]}
        resp = session.get(url, params=params, timeout=120)
        resp.raise_for_status()
        try:
            rows = resp.json()
        except ValueError as exc:
            raise RejectedDownload(
                f"Census API did not return JSON for {group}: {resp.text[:120]!r}"
            ) from exc
        target = dest / f"{group}_{access['year']}.csv"
        target.parent.mkdir(parents=True, exist_ok=True)
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows(rows)
        data = buf.getvalue().encode("utf-8")
        target.write_bytes(data)
        import hashlib

        fetched = Fetched(
            resp.url, resp.url, target, hashlib.sha256(data).hexdigest(), len(data), "text/csv"
        )
        items.append(
            Item(
                label=f"{group}_{access['year']}",
                fetched=fetched,
                expect="csv",
                kind="text",
                method="census_api",
                release=f"ACS 5-year {access['year']}",
                resource=resp.url,
                row_count=len(rows) - 1,
                schema=[[c, "VARCHAR"] for c in rows[0]],
            )
        )
    return items


def census_api_years(session, base: str, dataset: str, group: str, first: int, last: int):
    found = []
    for year in range(first, last + 1):
        resp = session.get(f"{base}/{year}/{dataset}/groups/{group}.json", timeout=60)
        if resp.status_code == 200:
            found.append(year)
    return found


# --- MBTA GTFS archive -------------------------------------------------------------------------


def parse_gtfs_index(text: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(text)))


def pick_gtfs_version(rows: list[dict], reference: date) -> dict:
    ref = reference.strftime("%Y%m%d")
    matches = [r for r in rows if r["feed_start_date"] <= ref <= r["feed_end_date"]]
    if not matches:
        raise RejectedDownload(f"no archived GTFS version covers {reference}")
    return matches[0]  # the index lists the newest version first


def fetch_gtfs_archive(session, access: dict, dest: Path) -> list[Item]:
    index = fetch_http(
        session,
        {"files": [{"url": access["index_url"], "name": "archived_feeds.txt", "expect": "csv"}]},
        dest,
    )[0]
    index.label, index.method = "archive_index", "gtfs_archive"
    rows = parse_gtfs_index(index.fetched.path.read_text(encoding="utf-8"))
    chosen = pick_gtfs_version(rows, date.fromisoformat(access["reference_date"]))
    feed = fetch_http(
        session,
        {
            "files": [
                {
                    "url": chosen["archive_url"],
                    "name": f"gtfs_{chosen['feed_start_date']}.zip",
                    "expect": "zip",
                }
            ]
        },
        dest,
    )[0]
    feed.label, feed.method = "gtfs_feed", "gtfs_archive"
    feed.release = chosen["feed_version"]
    feed.source_date = chosen["feed_start_date"]
    years = sorted({int(r["feed_start_date"][:4]) for r in rows})
    feed.detail |= {
        "feed_start_date": chosen["feed_start_date"],
        "feed_end_date": chosen["feed_end_date"],
        "reference_date": access["reference_date"],
        "archive_years": [years[0], years[-1]],
        "archive_versions": len(rows),
    }
    return [index, feed]
