"""Phase 2 task 10: store history (fact_store_history) and the survival go or no-go [D34, D39].

A store life is the same business at the same address, reissued within 12 months:

- licenses are the N01 inspection history (stg_inspection), one row per license number;
- the same business is the same brand (Dunkin', Starbucks) or, for other coffee-first stores, the
  same normalized name. Two readings run side by side: "split" (a name change at one address is a
  new life) and "joined" (name changes at one address of the same category join one life). No
  owner field is used;
- a license joins the life before it when it opens no more than 12 months after that life's last
  inspection (the window covers the 304-day 90th-percentile gap between inspections);
- opening = the earlier of the issue date and the first inspection; a license with no issue date
  uses its first inspection. The history starts 2007-01-01; a life first seen before 2008-01-01
  has an unknown opening, enters on 2007-01-01 (delayed entry) and is excluded from the Cox and
  random survival forest models (descriptive counts only) [D21, D39];
- [D54] only inspection results that show an operating store count as evidence: the bulk
  "HE_NotReq" stamps of 2022, data errors and closed-file notes do not, and an out-of-business
  finding (HE_OutBus) is an upper bound on the closure date;
- a life ends in a closure only when no license of it is active, it is not a relocation (the same
  business reopening within 400 m and 12 months), its last evidence is more than 12 months before
  the snapshot (otherwise it is censored), and no active license of the same business or open
  Overture listing of the same name stands at the address today. Closure dates are bounds:
  closed_after = the last inspection; closed_by = the earliest of the next business's first
  evidence at the address, the license expiry and an out-of-business finding, or unknown.

Go: at least 50 real closures among lives with an observed opening, using the lower of the two
readings [D34, D39]. The coffee-first scope uses names: Dunkin', Starbucks, and names that say
coffee, espresso or roaster or carry a coffee-chain alias (D53: a bare "cafe" is a lead only).
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from math import cos, radians

import pandas as pd

from coffee import ROOT
from coffee.identity.normalize import CORPORATE, norm_address, norm_text

HISTORY_START = date(2007, 1, 1)
OPENING_KNOWN_FROM = date(2008, 1, 1)
REISSUE = timedelta(days=365)
RECENT = timedelta(days=365)
RELOCATION_M = 400
MIN_CLOSURES = 50
# [D54] results that are not evidence a store operated: an administrative "not required" stamp
# (bulk close-outs on 15 Mar, 13 Jun and 14 Sep 2022), data errors and closed-file notes
NOT_OPERATING = ("HE_NotReq", "DATAERR", "Closed", "HE_OutBus")
OUT_OF_BUSINESS = "HE_OutBus"  # found out of business: an upper bound on the closure date
OTHER = re.compile(
    r"\b(coffee|espresso|roasters?|roastery|coffeehouse)\b|caffe nero|cafe nero|blue bottle"
    r"|flour bakery|\bpeets\b|pavement|gracenote|thinking cup|george howell|\bjaho\b|tatte"
    r"|blank street|la colombe|render coffee"
)


@dataclass
class License:
    licenseno: str
    category: str  # Dunkin, Starbucks, other_coffee_first
    name_key: str
    address_key: str
    status: str | None
    issued: date | None
    first_inspection: date | None
    last_inspection: date | None
    expires: date | None
    lat: float | None = None
    lon: float | None = None
    out_of_business: date | None = None

    @property
    def opening(self) -> date | None:
        days = [d for d in (self.issued, self.first_inspection) if d]
        return min(days) if days else None

    @property
    def last_evidence(self) -> date | None:
        days = [d for d in (self.last_inspection, self.issued) if d]
        return max(days) if days else None


@dataclass
class Life:
    life_id: str
    category: str
    business: str
    address_key: str
    licenses: list[License] = field(default_factory=list)

    @property
    def opened(self) -> date:
        return min(lic.opening for lic in self.licenses if lic.opening)

    @property
    def last_evidence(self) -> date:
        return max(lic.last_evidence for lic in self.licenses if lic.last_evidence)

    @property
    def names(self) -> set[str]:
        """The business names in the life (one in the split reading; a name change adds one)."""
        return {lic.name_key for lic in self.licenses}

    @property
    def active(self) -> bool:
        return any(lic.status == "Active" for lic in self.licenses)

    @property
    def expires(self) -> date | None:
        days = [lic.expires for lic in self.licenses if lic.expires]
        return max(days) if days else None

    @property
    def out_of_business(self) -> date | None:
        """The first out-of-business finding after the life's last evidence."""
        days = [x.out_of_business for x in self.licenses
                if x.out_of_business and x.out_of_business >= self.last_evidence]  # fmt: skip
        return min(days) if days else None

    @property
    def point(self) -> tuple[float, float] | None:
        for lic in sorted(self.licenses, key=lambda x: x.opening or date.max, reverse=True):
            if lic.lat is not None:
                return lic.lat, lic.lon
        return None


def category_of(name: str) -> str | None:
    n = norm_text(name)
    if re.search(r"\bdunkin\b", n):
        return "Dunkin"
    if re.search(r"\bstarbucks\b", n):
        return "Starbucks"
    if OTHER.search(n):
        return "other_coffee_first"
    return None


def name_key(name: str, category: str) -> str:
    """The same-business key: the brand, or the normalized name without legal suffixes."""
    if category in ("Dunkin", "Starbucks"):
        return category
    words = [w for w in norm_text(name).split() if w not in CORPORATE and w not in {"dba"}]
    return " ".join(words)


def address_key(address: str | None, zip_code: str | None) -> str:
    a = norm_address(address, zip_code)
    return " ".join(x for x in (a["house_number"], a["street_core"], a["street_type"]) if x) + (
        f"|{a['zip5']}" if a["zip5"] else ""
    )


def build_lives(licenses: list[License], reading: str) -> list[Life]:
    """Join licenses into lives. ``reading`` is "split" (same name at the same address) or
    "joined" (same category at the same address: name changes join one life)."""
    groups: dict[tuple, list[License]] = defaultdict(list)
    for lic in licenses:
        if lic.opening is None:
            continue
        who = lic.category if reading == "joined" else lic.name_key
        groups[(lic.category, who, lic.address_key)].append(lic)
    lives: list[Life] = []
    for (cat, who, addr), lics in sorted(groups.items()):
        lics.sort(key=lambda x: (x.opening, x.licenseno))
        current: Life | None = None
        for lic in lics:
            if current is not None and lic.opening <= current.last_evidence + REISSUE:
                current.licenses.append(lic)
                continue
            current = Life(f"{reading[0]}-{len(lives) + 1:05d}", cat, who, addr, [lic])
            lives.append(current)
    return lives


def _metres(a: tuple[float, float], b: tuple[float, float]) -> float:
    dx = (a[1] - b[1]) * 111_320 * cos(radians((a[0] + b[0]) / 2))
    dy = (a[0] - b[0]) * 110_540
    return (dx * dx + dy * dy) ** 0.5


def classify(
    lives: list[Life],
    snapshot: date,
    standing: set[tuple[str, str]],
    next_evidence: dict[str, list[date]],
) -> list[dict]:
    """One row per life with its event (censored, relocated, closed or contradicted) and the
    closure bounds. A relocation and a standing business are matched by business name (the
    brand, or the normalized name), never by category alone. ``standing`` holds (name,
    address_key) pairs with an active license or an open listing today; ``next_evidence`` maps an
    address to the first-evidence dates of every license there (any business)."""
    by_name: dict[str, list[Life]] = defaultdict(list)
    for life in lives:
        for n in life.names:
            by_name[n].append(life)
    rows = []
    for life in lives:
        opened, last = life.opened, life.last_evidence
        observed = opened >= OPENING_KNOWN_FROM
        row = {
            "store_life_id": life.life_id, "category": life.category, "business": life.business,
            "address_key": life.address_key, "licenses": len(life.licenses),
            "opened": opened, "opening_observed": observed,
            "entry_date": opened if observed else HISTORY_START,
            "last_evidence": last, "closed_after": None, "closed_by": None,
            "event": None, "evidence": "",
            "lat": (life.point or (None, None))[0], "lon": (life.point or (None, None))[1],
        }  # fmt: skip
        if life.active:
            row.update(event="censored", evidence="an active license")
        elif last > snapshot - RECENT:
            row.update(event="censored", evidence="last evidence within 12 months of the snapshot")
        else:
            moved = None
            here = life.point
            others = {id(o): o for n in life.names for o in by_name[n]}.values()
            for other in others:
                if other is life or other.address_key == life.address_key:
                    continue
                if not (last - REISSUE <= other.opened <= last + REISSUE):
                    continue
                there = other.point
                if here and there and _metres(here, there) <= RELOCATION_M:
                    moved = other
                    break
            if moved:
                row.update(event="relocated", evidence=f"reopened as {moved.life_id} within "
                           f"{RELOCATION_M} m and 12 months")  # fmt: skip
            elif any((n, life.address_key) in standing for n in life.names):
                row.update(event="contradicted", evidence="an active license or open listing "
                           "of the same business at the address today")  # fmt: skip
            else:
                after = life.last_evidence
                later = [d for d in next_evidence.get(life.address_key, []) if d > after]
                bounds = [d for d in (min(later) if later else None, life.expires,
                                      life.out_of_business) if d]  # fmt: skip
                by = min((d for d in bounds if d >= after), default=None)
                row.update(
                    event="closed", closed_after=after, closed_by=by,
                    evidence="no active license; not a relocation; not contradicted",
                )  # fmt: skip
        rows.append(row)
    return rows


def _date(x) -> date | None:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return None
    return x.date() if hasattr(x, "date") else x


def load_licenses(con) -> list[License]:
    skip = ", ".join(f"'{r}'" for r in NOT_OPERATING)
    rows = con.execute(f"""
        SELECT licenseno, arg_max(businessname, result_at) AS b, arg_max(dbaname, result_at) AS d,
               arg_max(address, result_at) AS address, arg_max(zip, result_at) AS zip,
               arg_max(licstatus, result_at) AS status,
               MIN(issued_at) AS issued,
               MIN(result_at) FILTER (WHERE result NOT IN ({skip})) AS first_insp,
               MAX(result_at) FILTER (WHERE result NOT IN ({skip})) AS last_insp,
               MAX(expires_at) AS expires, arg_max(location, result_at) AS location,
               MIN(result_at) FILTER (WHERE result = '{OUT_OF_BUSINESS}') AS out_bus
        FROM stg_inspection GROUP BY licenseno""").fetchall()
    out = []
    for lno, b, d, addr, zip_, status, iss, f, last, exp, loc, ob in rows:
        name = " ".join(x for x in (b, d) if x)
        cat = category_of(name)
        if cat is None:
            continue
        lat = lon = None
        m = re.match(r"\(\s*(-?\d+\.\d+),\s*(-?\d+\.\d+)\s*\)", loc or "")
        if m:
            lat, lon = float(m.group(1)), float(m.group(2))
        key = name_key(b or d or "", cat)
        out.append(License(lno, cat, key, address_key(addr, zip_), status, _date(iss),
                           _date(f), _date(last), _date(exp), lat, lon, _date(ob)))  # fmt: skip
    return out


def standing_today(con, licenses: list[License]) -> set[tuple[str, str]]:
    """(business, address) pairs that stand today: an active S01 license of the same business,
    or an open Overture listing of the same business at the address."""
    out = set()
    for name, addr, zip_ in con.execute(
        "SELECT businessname_raw, address_raw, zip_raw FROM stg_license"
    ).fetchall():
        cat = category_of(name or "")
        if cat:
            out.add((name_key(name, cat), address_key(addr, zip_)))
    for name, addr, pc in con.execute("""
        SELECT names.primary, addresses[1].freeform, addresses[1].postcode
        FROM read_parquet(?) WHERE coalesce(operating_status, 'open') = 'open'""",
                                      [_overture_path()]).fetchall():  # fmt: skip
        cat = category_of(name or "")
        if cat:
            out.add((name_key(name, cat), address_key(addr, pc)))
    return out


def _overture_path() -> str:
    import glob

    return sorted(glob.glob((ROOT / "data/raw/S02/*/places_boston_4000m.parquet").as_posix()))[-1]


def next_evidence_by_address(con) -> dict[str, list[date]]:
    """Every license's first evidence by address (any business): the next business's arrival."""
    out: dict[str, list[date]] = defaultdict(list)
    for addr, zip_, iss, f in con.execute("""
        SELECT arg_max(address, result_at), arg_max(zip, result_at), MIN(issued_at),
               MIN(result_at) FROM stg_inspection GROUP BY licenseno""").fetchall():
        days = [d for d in (_date(iss), _date(f)) if d]
        if days:
            out[address_key(addr, zip_)].append(min(days))
    return out


def run_history(cfg, con, run_id: str, args=None) -> dict:
    snapshot = con.execute("SELECT MAX(result_at) FROM stg_inspection").fetchall()[0][0].date()
    licenses = load_licenses(con)
    standing = standing_today(con, licenses)
    nxt = next_evidence_by_address(con)
    cats = dict(Counter(x.category for x in licenses))
    tables = []
    summary = {"snapshot": str(snapshot), "licenses": len(licenses), "licenses_by_category": cats}
    for reading in ("split", "joined"):
        rows = classify(build_lives(licenses, reading), snapshot, standing, nxt)
        for r in rows:
            r["reading"] = reading
        tables += rows
        real = [r for r in rows if r["event"] == "closed" and r["opening_observed"]]
        summary[reading] = {
            "lives": len(rows),
            "events": dict(Counter(r["event"] for r in rows)),
            "opening_observed": sum(r["opening_observed"] for r in rows),
            "real_closures_observed_opening": len(real),
            "by_category": dict(Counter(r["category"] for r in real)),
        }
    lower = min(summary[r]["real_closures_observed_opening"] for r in ("split", "joined"))
    summary["go"] = lower >= MIN_CLOSURES
    summary["go_count"] = lower
    df = pd.DataFrame(tables)
    con.register("_h", df)
    con.execute("CREATE OR REPLACE TABLE fact_store_history AS SELECT * FROM _h")
    con.unregister("_h")
    write_report(con, summary, run_id)
    print(f"history: {summary}")
    return summary


def write_report(con, s: dict, run_id: str) -> None:
    q = lambda x: con.execute(x).fetchall()  # noqa: E731
    by_year = q("""
        SELECT reading, year(closed_after) AS y, COUNT(*) FILTER (WHERE opening_observed),
               COUNT(*) FROM fact_store_history WHERE event = 'closed'
        GROUP BY ALL ORDER BY 1, 2""")
    cats = q("""
        SELECT reading, category, COUNT(*), COUNT(*) FILTER (WHERE opening_observed),
               COUNT(*) FILTER (WHERE event = 'closed'),
               COUNT(*) FILTER (WHERE event = 'closed' AND opening_observed),
               COUNT(*) FILTER (WHERE event = 'relocated'),
               COUNT(*) FILTER (WHERE event = 'contradicted'),
               COUNT(*) FILTER (WHERE event = 'censored'),
               COUNT(*) FILTER (WHERE event = 'closed' AND closed_by IS NULL)
        FROM fact_store_history GROUP BY ALL ORDER BY 1, 2""")
    lines = [
        "# Phase 2 task 10: store history and the survival go or no-go",
        "",
        f"Run `{run_id}`. Source: N01 inspection history (`stg_inspection`), snapshot "
        f"{s['snapshot']}. {s['licenses']} coffee-first licenses by name: "
        + ", ".join(f"{k} {v}" for k, v in sorted(s["licenses_by_category"].items()))
        + ". Counts are **observed** license records joined into lives by the D34 and D39 rules; "
        "closure dates are bounds, never a guessed day.",
        "",
        "## Go or no-go",
        "",
        f"Real closures among lives with an observed opening (first seen 2008 or later): split "
        f"reading {s['split']['real_closures_observed_opening']}, joined reading "
        f"{s['joined']['real_closures_observed_opening']}. The lower count is "
        f"**{s['go_count']}** against the threshold of {MIN_CLOSURES}: **"
        + ("go" if s["go"] else "no-go: survival is descriptive only")
        + "** [D34, D39]. The call is decided by the automated process, not human-reviewed (D51).",
        "",
        "## Lives by category and reading",
        "",
        "| Reading | Category | Lives | Opening observed | Closed | Closed, opening observed "
        "| Relocated | Contradicted | Censored | Closed with no upper bound |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        *[f"| {' | '.join(str(x) for x in r)} |" for r in cats],
        "",
        "## Closures by calendar year of the last inspection (descriptive)",
        "",
        "| Reading | Year | Closed, opening observed | Closed, all |",
        "| --- | --- | ---: | ---: |",
        *[f"| {a} | {b} | {c} | {d} |" for a, b, c, d in by_year],
        "",
        "**Administrative records [D54].** "
        + "; ".join(
            f"{d}: {n} 'HE_NotReq' stamps"
            for d, n in q("""
            SELECT result_at::DATE, COUNT(*) FROM stg_inspection WHERE result = 'HE_NotReq'
            GROUP BY 1 ORDER BY 2 DESC LIMIT 3""")
        )
        + ". These bulk 'inspection not required' stamps closed out licenses that were already "
        "inactive; counted as evidence, they would have placed most closures in 2022. Only "
        "results that show an operating store count; an out-of-business finding bounds the "
        "closure date.",
        "",
        "Cross-check: Overture's current release (2026-12-16.0) is used to contradict closures "
        "of businesses still listed open at the address. The older release named in the config "
        "(2026-11-18.0) is not downloaded, so the cross-check covers only today's listings, not "
        "closures dated by an older release.",
        "",
    ]
    (ROOT / "reports" / "02_store_history.md").write_text(
        "\n".join(lines), encoding="utf-8", newline="\n"
    )
