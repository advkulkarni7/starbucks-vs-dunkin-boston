"""HTTP download core: streamed, hashed, size-checked and type-sniffed.

A web challenge page (HTML where a CSV, ZIP, gzip, Parquet or PBF was expected) or a truncated
body is rejected and quarantined, never accepted as data.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from coffee import USER_AGENT

CHUNK = 1 << 20
# An XML declaration and comments may precede <html> (SEC inline-XBRL filings do this).
HTML_RE = re.compile(
    rb"^\s*(?:<\?xml[^>]*>\s*)?(?:<!--.*?-->\s*)*(<!doctype\s+html|<html|<head|<body)", re.I | re.S
)


class RejectedDownload(Exception):
    """A response that must not be accepted as source data."""

    def __init__(self, reason: str, path: Path | None = None):
        super().__init__(reason)
        self.reason = reason
        self.path = path


@dataclass
class Fetched:
    url: str
    final_url: str
    path: Path
    sha256: str
    bytes: int
    content_type: str | None = None
    last_modified: str | None = None
    etag: str | None = None


def make_session(retries: int = 3) -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    retry = Retry(
        total=retries,
        backoff_factor=2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "HEAD", "POST"),
    )
    for prefix in ("https://", "http://"):
        session.mount(prefix, HTTPAdapter(max_retries=retry))
    return session


def stream_to(
    session, url: str, dest: Path, *, method: str = "GET", params=None, data=None, timeout=(30, 600)
) -> Fetched:
    """Stream a response body to ``dest`` (via a .part file), hashing as it goes."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    digest, size = hashlib.sha256(), 0
    with session.request(
        method, url, params=params, data=data, stream=True, timeout=timeout
    ) as resp:
        resp.raise_for_status()
        expected = resp.headers.get("Content-Length")
        encoded = resp.headers.get("Content-Encoding")
        with open(tmp, "wb") as fh:
            for chunk in resp.iter_content(CHUNK):
                if chunk:
                    fh.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
        if expected and not encoded and int(expected) != size:
            tmp.unlink(missing_ok=True)
            raise RejectedDownload(f"truncated body: {size} of {expected} bytes from {url}")
        fetched = Fetched(
            url,
            resp.url,
            dest,
            digest.hexdigest(),
            size,
            resp.headers.get("Content-Type"),
            resp.headers.get("Last-Modified"),
            resp.headers.get("ETag"),
        )
    os.replace(tmp, dest)
    return fetched


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def md5_file(path: Path) -> str:
    digest = hashlib.md5()  # publisher checksum format (Geofabrik), not a security use
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sniff(path: Path) -> str:
    """Classify a file by its first bytes."""
    with open(path, "rb") as fh:
        head = fh.read(4096)
    if head.startswith(b"PK\x03\x04") or head.startswith(b"PK\x05\x06"):
        return "zip"
    if head.startswith(b"\x1f\x8b"):
        return "gzip"
    if head.startswith(b"PAR1"):
        return "parquet"
    if b"OSMHeader" in head[:64]:
        return "pbf"
    body = head.lstrip(b"\xef\xbb\xbf")
    if HTML_RE.match(body):
        return "html"
    if body.lstrip()[:1] in (b"{", b"["):
        return "json"
    try:
        body.decode("utf-8")
    except UnicodeDecodeError:
        try:
            body.decode("latin-1")
        except UnicodeDecodeError:
            return "binary"
    return "text"


EXPECT_TO_KIND = {
    "zip": {"zip"},
    "xlsx": {"zip"},
    "gzip": {"gzip"},
    "parquet": {"parquet"},
    "pbf": {"pbf"},
    "json": {"json"},
    "csv": {"text"},
    "html": {"html"},
    "txt": {"text"},
}


def check_expected(path: Path, expect: str, content_type: str | None = None) -> str:
    """Raise RejectedDownload unless the file looks like ``expect``; return the sniffed kind."""
    kind = sniff(path)
    allowed = EXPECT_TO_KIND.get(expect)
    if allowed is None:
        raise ValueError(f"unknown expected type {expect!r}")
    if kind not in allowed:
        hint = " (looks like a web challenge or error page)" if kind == "html" else ""
        raise RejectedDownload(
            f"expected {expect}, got {kind}{hint}; content-type {content_type}", path
        )
    if expect == "csv":
        with open(path, "rb") as fh:
            first = fh.readline(65536).decode("utf-8", errors="replace")
        if "," not in first and "\t" not in first and ";" not in first:
            raise RejectedDownload(
                f"expected csv, first line has no delimiter: {first[:80]!r}", path
            )
    return kind
