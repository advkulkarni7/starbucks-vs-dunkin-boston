"""Task 2: config/boston.json validates and matches docs/plan.md."""

import json
import re

import pytest
from pydantic import ValidationError

from coffee import ROOT
from coffee.config import Config, load_config

PLAN = ROOT / "docs" / "plan.md"


@pytest.fixture(scope="module")
def cfg():
    return load_config()


def plan_source_ids() -> set[str]:
    """Source IDs in the plan's Data sources table, with ranges like S39–S40 expanded."""
    text = PLAN.read_text(encoding="utf-8")
    section = text.split("## Data sources", 1)[1].split("## Architecture", 1)[0]
    ids: set[str] = set()
    for row in re.findall(r"^\| ([SN]\d{2}(?:–[SN]\d{2})?) \|", section, flags=re.M):
        if "–" in row:
            lo, hi = row.split("–")
            ids.update(f"{lo[0]}{n:02d}" for n in range(int(lo[1:]), int(hi[1:]) + 1))
        else:
            ids.add(row)
    return ids


def test_config_validates(cfg):
    assert cfg.project["seed"] == 20261223
    assert cfg.project["crs_analysis"] == "EPSG:26986"


def test_source_ids_match_the_plan_table(cfg):
    assert {s.id for s in cfg.sources} == plan_source_ids()


def test_source_count_matches_plan_text(cfg):
    v1 = [s for s in cfg.sources if s.tier != "phase7"]
    p7 = [s for s in cfg.sources if s.tier == "phase7"]
    # 38 plan entries feed v1; S39 and S40 share one entry, so 39 IDs.
    assert (len(v1), len(p7)) == (39, 2)


def test_optional_sources_match_the_plan_list(cfg):
    text = PLAN.read_text(encoding="utf-8")
    line = next(ln for ln in text.splitlines() if ln.startswith("- Optional sources:"))
    listed = set(re.findall(r"[SN]\d{2}", line))
    assert {s.id for s in cfg.sources if s.tier == "optional"} == listed


def test_playbook_core_sources_are_core(cfg):
    playbook_core = {f"S{n:02d}" for n in (1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 17, 18, 23)}
    assert {s.id for s in cfg.sources if s.tier == "core"} == playbook_core


def test_appendix_settings_present(cfg):
    for name in (
        "robust_label",
        "shortlist_rule",
        "earlier_opening_window",
        "foot_traffic_station_feature",
        "foot_traffic_count_years",
        "tie_band_s",
    ):
        assert name in cfg.settings
    assert cfg.setting("robust_label") == {
        "top_k": 3,
        "min_runs": 63,
        "of_runs": 90,
        "per_resident_baseline": True,
    }
    assert cfg.setting("walking_speed_m_per_min")["base"] == 80


def test_controls(cfg):
    ref = cfg.controls["license_audit_2026_12_23"]
    assert ref["business_name_matches"] == {"dunkin": 107, "starbucks": 42, "both": 149}
    assert ref["missing_both_coordinates"]["both"] == 18
    assert ref["terminal_or_logan_rows"] == {"dunkin": 11, "starbucks": 7, "both": 18}
    assert cfg.controls["resident_control"]["boston_pop20"] == 675647


def test_five_forms(cfg):
    forms = {k for k, v in cfg.forms.items() if not isinstance(v, str)}
    assert forms == {
        "outlet_review",
        "posted_hours",
        "field_observation",
        "price_check",
        "site_review",
    }


def test_fixture_totals(cfg):
    assert cfg.fixture.totals == {"residents": 450, "jobs": 370}
    assert cfg.fixture.already_served == {"residents": 50, "jobs": 115}


def test_bad_fixture_total_is_rejected():
    raw = json.loads((ROOT / "config" / "boston.json").read_text(encoding="utf-8"))
    raw["fixture"]["origins"][0]["residents"] += 1
    with pytest.raises(ValidationError):
        Config.model_validate(raw)


def test_optional_source_must_say_what_it_disables():
    raw = json.loads((ROOT / "config" / "boston.json").read_text(encoding="utf-8"))
    src = next(s for s in raw["sources"] if s["tier"] == "optional")
    src.pop("disables")
    with pytest.raises(ValidationError):
        Config.model_validate(raw)
