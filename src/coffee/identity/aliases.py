"""Brand and competitor aliases (config/brand_aliases.json)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from pydantic import BaseModel, ConfigDict, field_validator

from coffee import ROOT

ALIASES = ROOT / "config" / "brand_aliases.json"
PATTERN = re.compile(r"^[a-z0-9 ]+$")  # patterns are written in normalized form


class Alias(BaseModel):
    model_config = ConfigDict(extra="allow")
    key: str
    display: str
    name_patterns: list[str]
    wikidata: str | None = None

    @field_validator("name_patterns")
    @classmethod
    def normalized(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("at least one name pattern")
        bad = [p for p in value if not PATTERN.match(p)]
        if bad:
            raise ValueError(
                f"patterns must be normalized (lowercase ASCII, no punctuation): {bad}"
            )
        return value


class Aliases(BaseModel):
    model_config = ConfigDict(extra="allow")
    version: str
    brands: list[Alias]
    competitor_seed: list[Alias]
    operators: list[Alias] = []

    @field_validator("brands")
    @classmethod
    def two_brands(cls, value: list[Alias]) -> list[Alias]:
        if sorted(a.key for a in value) != ["dunkin", "starbucks"]:
            raise ValueError("brands must be exactly dunkin and starbucks (same rules for both)")
        return value

    def all(self) -> list[Alias]:
        return [*self.brands, *self.competitor_seed, *self.operators]

    def operator_patterns(self) -> tuple[str, ...]:
        return tuple(p for a in self.operators for p in a.name_patterns)


def load_aliases(path: Path = ALIASES) -> Aliases:
    data = Aliases.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))
    keys = [a.key for a in data.all()]
    if len(keys) != len(set(keys)):
        raise ValueError(f"duplicate alias keys: {keys}")
    return data
