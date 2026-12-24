"""Phase 2 task 5: pair features, distance bands, and the frozen stratified test set."""

import json

from coffee.identity.pairs import band, draw_test_set, features, freeze


def rec(source, name, address, zip_code=None, gate=None):
    from coffee.identity.normalize import norm_address, norm_text

    a = norm_address(address, zip_code)
    return {
        "source_id": source,
        "name_norm": norm_text(name),
        "house_number": a["house_number"],
        "street_core": a["street_core"],
        "zip5": a["zip5"],
        "gate": gate,
    }


def test_features_compare_name_address_gate_and_source():
    a = rec("S01", "Dunkin Donuts", "509 Cambridge", "02134")
    b = rec("S02", "Dunkin'", "509 Cambridge St", "02134")
    f = features(a, b, 5.04)
    assert f["distance_m"] == 5.0 and f["source_pair"] == "S01-S02"
    assert (f["house_number"], f["street"], f["zip"], f["gate"]) == (
        "same",
        "same",
        "same",
        "missing",
    )
    assert f["address_overlap"] == 1.0 and 0.8 < f["name_jw"] <= 1.0
    g = features(
        rec("S01", "Dunkin Gate C 29", "300 Terminal", gate="C29"),
        rec("S01", "Dunkin Gate C25", "300 Terminal", gate="C25"),
        None,
    )
    assert g["gate"] == "different" and g["distance_m"] is None


def test_bands():
    assert [band(d) for d in (None, 0, 25, 25.1, 75, 150, 300)] == [
        "no distance",
        "0-25 m",
        "0-25 m",
        "25-75 m",
        "25-75 m",
        "75-150 m",
        "150-300 m",
    ]


def pairs(n_per_band=30):
    out = []
    for b, sp in (
        ("0-25 m", "S01-S02"),
        ("25-75 m", "S02-S11"),
        ("75-150 m", "S01-S11"),
        ("150-300 m", "S01-S02"),
        ("no distance", "S01-S01"),
    ):
        for i in range(n_per_band):
            out.append(
                {"pair_id": f"{b[:3]}{i:03d}", "band": b, "source_pair": sp if i % 3 else "S02-S02"}
            )
    return out


def test_test_set_is_stratified_weighted_and_deterministic():
    p = pairs()
    a, b = draw_test_set(p), draw_test_set(p)
    assert a == b  # same seed, same sample
    assert len(a) == 60 and len({t["pair_id"] for t in a}) == 60
    per_band = {t["band"] for t in a}
    assert per_band == {"0-25 m", "25-75 m", "75-150 m", "150-300 m", "no distance"}
    assert all(sum(t["band"] == bd for t in a) == 12 for bd in per_band)
    assert all(t["weight"] == 2.5 for t in a)  # 30 pairs per band, 12 picks
    assert any(t["source_pair"] == "S02-S02" for t in a)  # the minority source pair is drawn


def test_small_bands_give_their_share_to_the_others():
    p = pairs(30)[:-25]  # leave 5 "no distance" pairs
    a = draw_test_set(p)
    assert sum(t["band"] == "no distance" for t in a) == 5 and len(a) == 60
    assert sorted(sum(t["band"] == b for t in a) for b in {t["band"] for t in a}) == [
        5,
        13,
        14,
        14,
        14,
    ]


def test_frozen_set_is_never_redrawn(tmp_path):
    path = tmp_path / "test_set.json"
    first = freeze(draw_test_set(pairs()), pairs(), path)
    again = freeze(draw_test_set(pairs(40)), pairs(40), path)
    assert again == first == json.loads(path.read_text(encoding="utf-8"))
