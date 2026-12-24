"""Phase 2 task 1: brand aliases and the inventory command."""

import json

import pytest
from pydantic import ValidationError

from coffee import __main__ as cli
from coffee import inventory
from coffee.identity.aliases import ALIASES, load_aliases


def test_aliases_load_with_both_brands_and_the_seed_list():
    a = load_aliases()
    assert [b.key for b in a.brands] == ["dunkin", "starbucks"]
    assert {c.key for c in a.competitor_seed} == {"tatte", "caffe_nero", "blue_bottle", "flour"}
    assert a.brands[0].wikidata == "Q847743" and a.brands[1].wikidata == "Q37158"


def test_alias_patterns_must_be_normalized(tmp_path):
    data = json.loads(ALIASES.read_text(encoding="utf-8"))
    data["brands"][0]["name_patterns"] = ["Dunkin'"]
    bad = tmp_path / "aliases.json"
    bad.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValidationError):
        load_aliases(bad)


def test_both_brands_are_required(tmp_path):
    data = json.loads(ALIASES.read_text(encoding="utf-8"))
    data["brands"] = data["brands"][:1]
    bad = tmp_path / "aliases.json"
    bad.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValidationError):
        load_aliases(bad)


def test_inventory_steps_parse_in_plan_order():
    assert list(inventory.STEPS)[:4] == ["normalize", "evidence", "locators", "geography"]
    assert inventory.parse_steps("evidence, normalize") == ["evidence", "normalize"]
    with pytest.raises(SystemExit):
        inventory.parse_steps("snap")


def test_unbuilt_inventory_step_exits_2(monkeypatch):
    monkeypatch.setattr(inventory, "BUILT", {})
    assert cli.main(["inventory", "--steps", "history"]) == 2


def test_inventory_is_no_longer_a_later_command():
    assert "inventory" not in cli.LATER
    args = cli.build_parser().parse_args(["inventory", "--steps", "normalize", "--offline"])
    assert (args.command, args.steps, args.offline) == ("inventory", "normalize", True)
