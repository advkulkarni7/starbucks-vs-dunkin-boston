"""[D75] The Tableau workbook: well formed, built only from public_data/, and every sheet valid."""

import re
import xml.etree.ElementTree as ET
import zipfile

import pytest

from coffee.export import tableau as t
from coffee.export.wording import mentions

ROOT = t.ROOT


@pytest.fixture(scope="module")
def twb() -> str:
    return t.workbook()


@pytest.fixture(scope="module")
def tree(twb) -> ET.Element:
    return ET.fromstring(twb.encode("utf-8"))


def test_structure(tree):
    sheets = tree.findall("./worksheets/worksheet")
    boards = tree.findall("./dashboards/dashboard")
    stories = [d for d in boards if d.get("type") == "storyboard"]
    assert len(sheets) == 18
    assert len(boards) - len(stories) == 6 and len(stories) == 1
    points = stories[0].findall(".//story-point")
    assert [p.get("captured-sheet") for p in points] == ["1 Decide", "2 Compare", "3 Commute", "4 Predict", "5 Expand", "6 Verify"]


def test_every_sheet_has_its_own_source_first(tree):
    # Tableau takes the first listed data source as the sheet's primary one; Parameters there breaks the sheet
    for ws in tree.findall("./worksheets/worksheet"):
        first = ws.find("./table/view/datasources/datasource")
        assert first.get("name").startswith("federated."), ws.get("name")


def test_dashboards_name_real_sheets(tree):
    names = {ws.get("name") for ws in tree.findall("./worksheets/worksheet")}
    for d in tree.findall("./dashboards/dashboard"):
        for z in d.iter("zone"):
            if z.get("name") and z.get("type-v2") is None:
                assert z.get("name") in names, (d.get("name"), z.get("name"))


def test_sources_are_public_data_only(tree):
    """[D81] Every data source is a packed extract built from a public_data/ file; no live connection."""
    kinds = {c.get("class") for c in tree.iter("connection")} - {"federated"}
    assert kinds == {"hyper"}, kinds
    for c in tree.iter("connection"):
        if c.get("class") == "hyper":
            db = c.get("dbname")
            assert db.startswith("Data/Extracts/") and db.endswith(".hyper"), db
            assert (t.DATA / (db.removeprefix("Data/Extracts/").removesuffix(".hyper") + ".csv")).exists(), db


def test_fields_exist(tree):
    """Every column a sheet depends on is a CSV column or a defined calculation."""
    for ds in tree.findall("./datasources/datasource"):
        if ds.get("name") == "Parameters":
            continue
        cols = {r.findtext("remote-name") for r in ds.iter("metadata-record")}
        calcs = {c.get("name").strip("[]") for c in ds.findall("column") if c.find("calculation") is not None}
        for ws in tree.findall("./worksheets/worksheet"):
            for dep in ws.findall(f"./table/view/datasource-dependencies[@datasource='{ds.get('name')}']"):
                for c in dep.findall("column"):
                    assert c.get("name").strip("[]") in cols | calcs, (ws.get("name"), c.get("name"))


def test_parameters_cover_their_uses(tree):
    params = {c.get("name") for c in tree.find("./datasources/datasource[@name='Parameters']").findall("column")}
    for f in tree.iter("calculation"):
        for p in re.findall(r"\[Parameters\]\.(\[[^\]]+\])", f.get("formula") or ""):
            assert p in params


def test_author_disclosure_and_no_vendor(twb):
    assert t.AUTHOR in twb and "not human-reviewed" in twb
    assert not mentions(twb)
    assert "@" not in re.sub(r"xmlns:user='[^']+'", "", twb)


def test_package(tmp_path):
    out = t.package(tmp_path / "w.twbx")
    with zipfile.ZipFile(out) as z:
        names = set(z.namelist())
    assert "w.twb" in names
    assert {s.hyper for s in t.build()[0]} <= names
    assert not any(n.endswith(".csv") for n in names)


def test_extract_keeps_rows_and_missing_values(tmp_path):
    """[D81] An extract holds the CSV's rows, and a missing value stays NULL, never zero."""
    import pandas as pd

    src = next(s for s in t.build()[0] if s.file == "decision_corridors.csv")
    n = t.write_extract(src, tmp_path / "x.hyper")
    df = pd.read_csv(t.DATA / src.file)
    assert n == len(df)
    h = t._hyper_api()
    with (h.HyperProcess(h.Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_config": ""}) as hp,
          h.Connection(hp.endpoint, str(tmp_path / "x.hyper")) as con):
        col = next(c for c in src.order if df[c].isna().any() and src.types[c] != "string")
        nulls = con.execute_scalar_query(f'SELECT COUNT(*) FROM "Extract"."Extract" WHERE "{col}" IS NULL')
        zeros = con.execute_scalar_query(f'SELECT COUNT(*) FROM "Extract"."Extract" WHERE "{col}" = 0')
    assert nulls == df[col].isna().sum() and zeros == (df[col] == 0).sum()


def test_committed_workbook_is_current():
    """The workbook in tableau/ matches what the generator writes from today's public_data/."""
    path = t.OUT / f"{t.NAME}.twbx"
    with zipfile.ZipFile(path) as z:
        assert z.read(f"{t.NAME}.twb").decode("utf-8") == t.workbook()


def test_plain_words(tree):
    """[D77] What a viewer can read (titles, text, captions, parameter values, story captions,
    field captions) carries no decision or source codes and no site IDs."""
    shown = [r.text or "" for r in tree.iter("run")]
    shown += [sp.get("caption") for sp in tree.iter("story-point")]
    for ds in tree.findall("./datasources/datasource"):
        for c in ds.findall("column"):
            shown.append(c.get("caption") or "")
            shown += [m.get("value") for m in c.iter("member")]
    for s in shown:
        assert not re.search(r"\b[DSN]\d{2}\b|\bK-\d{6,}", s), s
