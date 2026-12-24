"""Live source checks (opt in): python -m pytest -m network

They confirm the endpoints in config/boston.json still answer the way the adapters expect.
Nothing is written to data/raw or the project database.
"""

import pytest

from coffee.acquire import adapters
from coffee.acquire.http import make_session
from coffee.acquire.overture import listed_releases
from coffee.config import load_config

pytestmark = pytest.mark.network


@pytest.fixture(scope="module")
def session():
    return make_session()


@pytest.fixture(scope="module")
def cfg():
    return load_config()


def test_ckan_resolves_license_resource(session, cfg):
    access = cfg.source("S01").access.model_extra
    meta = adapters.ckan_resource(session, access["base"], access["resources"][0]["resource_id"])
    assert meta["url"].endswith(".csv")


def test_arcgis_neighborhoods_count(session, cfg):
    layer = cfg.source("S09").access.model_extra["layers"][0]
    body = adapters.arcgis_json(session, layer["url"] + "/query",
                                params={"where": "1=1", "returnCountOnly": "true", "f": "json"})
    assert body["count"] == 26


def test_overture_release_is_listed(session, cfg):
    assert cfg.source("S02").access.model_extra["release"] in listed_releases(session)


def test_lodes_publishes_2024_and_a_checksum(session, cfg):
    access = cfg.source("S17").access.model_extra
    years = adapters.lodes_years(session, access["base"], access["file_pattern"])
    assert 2024 in years and min(years) <= 2009
    xwalk = cfg.source("S18").access.model_extra["files"][0]
    assert session.get(xwalk["sha256_url"], timeout=60).status_code == 200


def test_massgis_bucket_serves_census_blocks(session, cfg):
    spec = cfg.source("S10").access.model_extra["files"][0]
    head = session.head(spec["url"], allow_redirects=True, timeout=60)
    assert head.status_code == 200 and int(head.headers["Content-Length"]) > 10_000_000
