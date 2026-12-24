"""Union-first coverage gain for a set of candidate sites.

Rule (playbook 8.4): union the newly reachable origin IDs across every site in the set first,
drop origins the brand already serves, then add each origin's weight exactly once. Summing
per-site gains double-counts overlap; including served origins inflates the gain.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol


class Origin(Protocol):
    id: str
    residents: int
    jobs: int
    already_served: bool


@dataclass(frozen=True)
class Gain:
    new_residents: int
    new_jobs: int
    origin_ids: frozenset[str]


def reach_by_site(origins: Iterable[Origin], reached_by: Mapping[str, Iterable[str]]) -> dict:
    """Invert origin -> sites into site -> set of origin IDs."""
    sites: dict[str, set[str]] = {}
    for origin in origins:
        for site in reached_by[origin.id]:
            sites.setdefault(site, set()).add(origin.id)
    return sites


def union_gain(selection: Iterable[str], origins: Iterable[Origin],
               site_reach: Mapping[str, set[str]]) -> Gain:
    """New residents and jobs for a set of sites, counting each origin once."""
    by_id = {o.id: o for o in origins}
    covered: set[str] = set()
    for site in set(selection):
        covered |= site_reach.get(site, set())
    new_ids = frozenset(i for i in covered if not by_id[i].already_served)
    return Gain(
        new_residents=sum(by_id[i].residents for i in new_ids),
        new_jobs=sum(by_id[i].jobs for i in new_ids),
        origin_ids=new_ids,
    )
