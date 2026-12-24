"""config/boston.json: source register, settings, controls, forms and the test fixture (D15).

The pydantic models here are the single validation point; every command loads config through
``load_config``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from coffee import ROOT

DEFAULT_CONFIG = ROOT / "config" / "boston.json"

Tier = Literal["core", "required", "optional", "phase7"]
Phase1Action = Literal["download", "check", "manual", "later"]
Method = Literal[
    "ckan", "arcgis", "http", "overture", "lodes", "census_api", "gtfs_archive", "manual"
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Access(BaseModel):
    """Adapter parameters. ``method`` picks the adapter; other keys are adapter-specific."""

    model_config = ConfigDict(extra="allow")
    method: Method


class Source(Strict):
    id: str = Field(pattern=r"^[SN]\d{2}$")
    name: str
    tier: Tier
    phases: list[int]
    vintage: str
    used_for: str
    phase1: Phase1Action
    access: Access
    license_note: str
    confirmed: str | None = None
    disables: str | None = None
    notes: str | None = None
    decisions: list[str] = []

    @model_validator(mode="after")
    def _optional_says_what_it_disables(self) -> Source:
        if self.tier == "optional" and not self.disables:
            raise ValueError(f"{self.id}: an optional source must say what it disables")
        return self


class Setting(Strict):
    value: Any
    origin: str


class FixtureOrigin(Strict):
    id: str
    reached_by: list[str]
    residents: int
    jobs: int
    already_served: bool


class FixtureExpectation(Strict):
    selection: list[str]
    new_residents: int
    new_jobs: int


class FixtureWrong(Strict):
    selection: list[str]
    new_residents: int
    meaning: str


class Fixture(Strict):
    note: str
    totals: dict[str, int]
    already_served: dict[str, int]
    origins: list[FixtureOrigin]
    expected: list[FixtureExpectation]
    known_wrong: list[FixtureWrong]

    @model_validator(mode="after")
    def _totals_match_origins(self) -> Fixture:
        res = sum(o.residents for o in self.origins)
        jobs = sum(o.jobs for o in self.origins)
        if (res, jobs) != (self.totals["residents"], self.totals["jobs"]):
            raise ValueError(f"fixture totals {res}/{jobs} differ from stated {self.totals}")
        served = [o for o in self.origins if o.already_served]
        got = (sum(o.residents for o in served), sum(o.jobs for o in served))
        if got != (self.already_served["residents"], self.already_served["jobs"]):
            raise ValueError(f"fixture already-served {got} differs from {self.already_served}")
        return self


class Form(Strict):
    grain: str
    columns: list[tuple[str, str]]


class Config(Strict):
    version: str
    project: dict[str, Any]
    sources: list[Source]
    settings: dict[str, Setting]
    controls: dict[str, dict[str, Any]]
    forms: dict[str, Form | str]
    fixture: Fixture

    @model_validator(mode="after")
    def _unique_source_ids(self) -> Config:
        ids = [s.id for s in self.sources]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate source IDs: {dupes}")
        return self

    def source(self, source_id: str) -> Source:
        for s in self.sources:
            if s.id == source_id:
                return s
        raise KeyError(source_id)

    def setting(self, name: str) -> Any:
        return self.settings[name].value


def load_config(path: str | Path = DEFAULT_CONFIG) -> Config:
    with open(path, encoding="utf-8") as fh:
        return Config.model_validate(json.load(fh))
