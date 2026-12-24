"""Acquisition reuse: a grown file list forces a download."""

from types import SimpleNamespace

from coffee.acquire import _missing_configured


def _src(names):
    access = SimpleNamespace(method="http", model_extra={"files": [{"name": n} for n in names]})
    return SimpleNamespace(access=access)


def test_a_new_configured_file_is_not_reused():
    rows = [{"path": "data/raw/S19/r1/a.dat"}, {"path": "data/raw/S19/r1/geos.txt"}]
    assert not _missing_configured(_src(["a.dat", "geos.txt"]), rows)
    assert _missing_configured(_src(["a.dat", "geos.txt", "b.dat"]), rows)
