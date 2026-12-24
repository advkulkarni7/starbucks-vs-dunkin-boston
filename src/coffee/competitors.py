"""Phase 2 task 9: the competitor layer [D51, D53].

Coffee-first mapping (decided by the automated process, not human-reviewed; D53):

- Overture: primary category coffee_shop, coffee_roastery or cafe is coffee-first; a bakery, donut,
  bagel, tea-room or patisserie place is coffee-first only when its alternate categories list
  coffee_shop or cafe (a bakery-café), else it is the comparison set; an internet café, bubble
  tea, juice, dessert or cafeteria place is excluded; any other place whose name says coffee,
  espresso or café is a lead only, never included on its name.
- OSM amenity=cafe: coffee-first when the cuisine includes coffee_shop or is not given; tea only
  is comparison; bubble tea or ice cream only is excluded.
- Own brands (Dunkin', Starbucks) are the subject, not competitors. Missing brand metadata never
  means independent: a place is "chain" when an alias or a brand Wikidata id names it, otherwise
  "unbranded (not known to be independent)".
- An Overture and an OSM record within 50 m whose names agree (token-set ratio of at least 80)
  are one place. Permanently closed places stay in the table for the store history but are not in
  the active layer.

Tables: comp_candidate (every candidate, with its class and reason) and comp_place (one row per
place, EPSG:26986). The 20 included and 20 excluded audit lines are drawn with the seed.
"""

from __future__ import annotations

import csv
import glob
import json
import random
import re
from collections import Counter
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

from coffee import ROOT, SEED
from coffee.identity.normalize import BRAND_RE, norm_text

COFFEE = {"coffee_shop", "coffee_roastery", "cafe"}
COMPARISON = {"bakery", "donut_shop", "bagel_shop", "tea_room", "patisserie_cake_shop",
              "hong_kong_style_cafe"}  # fmt: skip
EXCLUDED = {"internet_cafe", "bubble_tea_shop", "smoothie_juice_bar", "dessert_shop", "cafeteria"}
NAME_LEAD = re.compile(r"\b(coffee|espresso|cafe|caffe|cafes|roasters?)\b")
OWN_WIKIDATA = {"Q847743", "Q37158"}
SAME_PLACE_M, NAME_AGREE = 50, 80
AUDIT_N = 20
DECIDED = "decided by the automated process, not human-reviewed (D51)"
KEY = ROOT / "data" / "interim" / "review" / "review9_competitor_audit_key.csv"


TEA_FIRST = re.compile(r"\b(tea|teahouse|teas|boba|bubble)\b")
COFFEE_WORD = re.compile(r"\b(coffee|espresso|roasters?|roastery|coffeehouse)\b")
COMPARISON_CHAINS = ("au bon pain", "panera", "rebeccas")  # sandwich-led cafe chains [D53]


def _coffee_led(name: str) -> bool:
    return bool(COFFEE_WORD.search(norm_text(name)))


def classify_overture(
    primary: str | None, alternates: list[str] | None, name: str, osm_coffee: bool = False
) -> tuple[str, str]:
    """[D53, revised after the first audit] coffee_shop and coffee_roastery are coffee-first
    unless the name is tea-first; cafe is coffee-first only when coffee is shown to lead (a
    coffee_shop alternate, a coffee word in the name, or an OSM coffee_shop cafe at the place)."""
    alts = set(alternates or [])
    n = norm_text(name)
    if any(c in n for c in COMPARISON_CHAINS):
        return "comparison", "a sandwich-led cafe chain"
    if primary in ("coffee_shop", "coffee_roastery"):
        if TEA_FIRST.search(n) and not _coffee_led(name):
            return "comparison", f"Overture {primary}, tea-first name"
        return "coffee_first", f"Overture category {primary}"
    if primary == "cafe":
        if "coffee_shop" in alts or _coffee_led(name) or osm_coffee:
            why = (
                "alternate coffee_shop"
                if "coffee_shop" in alts
                else "coffee in the name"
                if _coffee_led(name)
                else "OSM tags it coffee_shop"
            )
            return "coffee_first", f"Overture cafe, {why}"
        if TEA_FIRST.search(n):
            return "comparison", "Overture cafe, tea-first name"
        return "comparison", "Overture cafe, coffee not shown to lead"
    if primary in COMPARISON:
        if alts & {"coffee_shop"}:
            return "coffee_first", f"Overture {primary} with alternate coffee_shop"
        return "comparison", f"Overture category {primary}"
    if primary in EXCLUDED:
        return "excluded", f"Overture category {primary}"
    if NAME_LEAD.search(n):
        return "lead", f"name says coffee or cafe; category {primary or 'none'}"
    return "excluded", f"Overture category {primary or 'none'}"


def classify_osm(cuisine: str | None, name: str = "") -> tuple[str, str]:
    """[D53, revised] OSM amenity=cafe: coffee-first when the cuisine includes coffee_shop, or
    when no cuisine is given and the name is coffee-led; tea is comparison; bubble tea or ice
    cream only is excluded; a cafe with other food and no coffee shown is comparison."""
    kinds = {c.strip() for c in (cuisine or "").split(";") if c.strip()}
    n = norm_text(name)
    if any(c in n for c in COMPARISON_CHAINS):
        return "comparison", "a sandwich-led cafe chain"
    if "coffee_shop" in kinds:
        return "coffee_first", f"OSM amenity=cafe, cuisine {cuisine}"
    if kinds and kinds <= {"bubble_tea", "ice_cream"}:
        return "excluded", f"OSM amenity=cafe, cuisine {cuisine}"
    if (kinds and kinds <= {"tea"}) or TEA_FIRST.search(n):
        return "comparison", "OSM amenity=cafe, tea-first"
    if _coffee_led(name):
        return "coffee_first", "OSM amenity=cafe, coffee in the name"
    return "comparison", "OSM amenity=cafe, coffee not shown to lead" + (
        f" (cuisine {cuisine})" if kinds else "")  # fmt: skip


def own_brand(name: str, wikidata: str | None) -> bool:
    if wikidata in OWN_WIKIDATA:
        return True
    n = norm_text(name)
    return any(rx.search(n) for rx in BRAND_RE.values())


def chain_of(name: str, wikidata: str | None, aliases: list[dict]) -> str | None:
    n = norm_text(name)
    for a in aliases:
        if (a.get("wikidata") and a["wikidata"] == wikidata) or any(
            p in n for p in a["name_patterns"]
        ):
            return a["key"]
    return None


def load_aliases() -> list[dict]:
    d = json.loads((ROOT / "config" / "brand_aliases.json").read_text(encoding="utf-8"))
    return d["competitor_seed"]


def _osm_coffee_points(con) -> list[tuple[float, float, str]]:
    return con.execute("""SELECT lon, lat, name FROM obs_osm WHERE amenity = 'cafe'
                          AND cuisine LIKE '%coffee_shop%' AND name IS NOT NULL""").fetchall()


def _osm_says_coffee(lon, lat, name, points) -> bool:
    from math import cos, radians

    for x, y, n in points:
        dx = (x - lon) * 111_320 * cos(radians(lat))
        dy = (y - lat) * 110_540
        if dx * dx + dy * dy <= SAME_PLACE_M**2 and (
            fuzz.token_set_ratio(norm_text(n), norm_text(name)) >= NAME_AGREE
        ):
            return True
    return False


def candidates(con, overture_path: str, aliases: list[dict]) -> list[dict]:
    rows = []
    osm_coffee = _osm_coffee_points(con)
    for r in con.execute(f"""
        SELECT id, names.primary AS name, taxonomy.primary AS cat, taxonomy.alternates AS alts,
               brand.wikidata AS wikidata, operating_status, confidence,
               ST_X(geometry) AS lon, ST_Y(geometry) AS lat
        FROM read_parquet('{overture_path}')
        WHERE regexp_matches(lower(coalesce(names.primary, '')),
                             '\\b(coffee|espresso|caf[eé]|caffe|roasters?)\\b')
           OR taxonomy.primary IN ({",".join(f"'{c}'" for c in COFFEE | COMPARISON | EXCLUDED)})
           OR list_has_any(coalesce(taxonomy.alternates, []), ['coffee_shop', 'cafe'])
        """).fetchall():  # fmt: skip
        pid, name, cat, alts, wd, status, conf, lon, lat = r
        name = name or ""
        if own_brand(name, wd):
            continue
        oc = cat == "cafe" and _osm_says_coffee(lon, lat, name, osm_coffee)
        cls, why = classify_overture(cat, alts, name, oc)
        rows.append({"source": "S02", "source_record": pid, "name": name, "category": cat,
                     "detail": ";".join(alts or []), "class": cls, "reason": why,
                     "chain": chain_of(name, wd, aliases), "wikidata": wd,
                     "operating_status": status or "", "confidence": conf,
                     "lon": lon, "lat": lat})  # fmt: skip
    for oid, name, cuisine, wd, lon, lat in con.execute("""
        SELECT observation_id, name, cuisine, brand_wikidata, lon, lat FROM obs_osm
        WHERE brand IS NULL AND amenity = 'cafe'""").fetchall():
        name = name or ""
        if own_brand(name, wd):
            continue
        cls, why = classify_osm(cuisine, name)
        rows.append({"source": "S11", "source_record": oid, "name": name, "category": "cafe",
                     "detail": cuisine or "", "class": cls, "reason": why,
                     "chain": chain_of(name, wd, aliases), "wikidata": wd,
                     "operating_status": "", "confidence": None,
                     "lon": lon, "lat": lat})  # fmt: skip
    return rows


def dedupe(con) -> None:
    """comp_place: Overture places plus OSM cafés that no Overture place within 50 m names alike."""
    pairs = con.execute(f"""
        SELECT o.source_record, m.source_record, o.name, m.name
        FROM comp_candidate o JOIN comp_candidate m
          ON o.source = 'S02' AND m.source = 'S11'
         AND ST_DWithin(o.geom, m.geom, {SAME_PLACE_M})""").fetchall()
    same = {}
    for ov, osm, n1, n2 in pairs:
        score = fuzz.token_set_ratio(norm_text(n1), norm_text(n2))
        if score >= NAME_AGREE and (osm not in same or score > same[osm][1]):
            same[osm] = (ov, score)
    con.register("_same", pd.DataFrame([{"osm": k, "ov": v[0]} for k, v in same.items()],
                                       columns=["osm", "ov"]))  # fmt: skip
    con.execute("""
        CREATE OR REPLACE TABLE comp_place AS  -- EPSG:26986
        SELECT 'C-' || substr(sha256(c.source_record), 1, 12) AS place_id, c.*,
               (SELECT string_agg(s.osm, ' ') FROM _same s WHERE s.ov = c.source_record)
                   AS osm_also,
               c.operating_status <> 'permanently_closed' AS active
        FROM comp_candidate c
        WHERE c.class IN ('coffee_first', 'comparison')
          AND NOT (c.source = 'S11' AND c.source_record IN (SELECT osm FROM _same))""")
    con.unregister("_same")


def build(con) -> dict:
    over = glob.glob(
        (ROOT / "data" / "raw" / "S02" / "*" / "places_boston_4000m.parquet").as_posix()
    )
    if not over:
        raise RuntimeError("competitors needs the S02 Overture extract")
    rows = candidates(con, sorted(over)[-1], load_aliases())
    con.register("_c", pd.DataFrame(rows))
    con.execute("""
        CREATE OR REPLACE TABLE comp_candidate AS  -- EPSG:26986
        SELECT c.*, g.geom, ST_Within(g.geom, b.geom) AS in_boston
        FROM _c c,
             LATERAL (SELECT ST_Transform(ST_Point(c.lon, c.lat), 'EPSG:4326', 'EPSG:26986')
                      AS geom) g,
             geo_boundary b""")
    con.unregister("_c")
    dedupe(con)
    q = lambda s: con.execute(s).fetchall()  # noqa: E731
    return {
        "candidates": len(rows),
        "by_class": dict(Counter(r["class"] for r in rows)),
        "places": q("SELECT COUNT(*) FROM comp_place")[0][0],
        "active_coffee_first_boston": q("""SELECT COUNT(*) FROM comp_place WHERE active
                                           AND class = 'coffee_first' AND in_boston""")[0][0],
        "active_coffee_first_context": q("""SELECT COUNT(*) FROM comp_place WHERE active
                                            AND class = 'coffee_first' AND NOT in_boston""")[0][0],
    }


def draw_audit(con, path: Path, key_path: Path | None = None, exclude: set | None = None) -> int:
    """field/review9_competitor_audit.csv: 20 included (active coffee-first in Boston) and 20
    excluded (other candidates in Boston), drawn with the seed, stratified by source and class.
    The field file shows the evidence only (name, category, tags); which side a line came from
    and its class are in a gitignored key. The verdict: is it a coffee-first business?"""
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            if any((r.get("verdict") or "").strip() for r in csv.DictReader(f)):
                print(f"competitors: {path} has verdicts; it is kept as is")
                return 0
    rng = random.Random(SEED)
    cols = "source, source_record, name, category, detail, class, chain"
    key_path = key_path or KEY
    skip = exclude or set()
    inc = [
        r
        for r in con.execute(f"""SELECT {cols} FROM comp_place WHERE active
                          AND class = 'coffee_first' AND in_boston
                          ORDER BY source_record""").fetchall()
        if r[1] not in skip
    ]
    exc = [
        r
        for r in con.execute(f"""SELECT {cols} FROM comp_candidate
                          WHERE class <> 'coffee_first' AND in_boston
                          AND operating_status <> 'permanently_closed'
                          ORDER BY source_record""").fetchall()
        if r[1] not in skip
    ]

    def strat(rows, key, n):
        groups: dict = {}
        for r in rows:
            groups.setdefault(r[key], []).append(r)
        keys = sorted(groups)
        take = {k: max(1, round(n * len(groups[k]) / len(rows))) for k in keys}
        while sum(take.values()) > n:
            take[max(take, key=lambda k: (take[k], k))] -= 1
        while sum(take.values()) < n:
            take[max(keys, key=lambda k: (len(groups[k]) - take[k], k))] += 1
        out = []
        for k in keys:
            out += rng.sample(groups[k], min(take[k], len(groups[k])))
        return out

    picked = [("included", r) for r in strat(inc, 0, AUDIT_N)]
    picked += [("excluded", r) for r in strat(exc, 5, AUDIT_N)]
    rng.shuffle(picked)
    out, key = [], []
    for i, (side, r) in enumerate(picked, 1):
        out.append({"audit_id": f"CA-{i:02d}", "source": r[0], "source_record": r[1],
                    "name": r[2], "category": r[3], "detail": r[4], "verdict": "",
                    "reason": "", "checked_date": "", "notes": ""})  # fmt: skip
        key.append({"audit_id": f"CA-{i:02d}", "side": side, "class": r[5], "chain": r[6] or ""})
    for target, rows in ((path, out), (key_path, key)):
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    return len(out)


ROUND2 = ROOT / "field" / "review9_competitor_audit_round2.csv"
KEY2 = ROOT / "data" / "interim" / "review" / "review9_competitor_audit_round2_key.csv"


def _has_verdicts(path: Path) -> bool:
    if not path.exists():
        return False
    with path.open(encoding="utf-8") as f:
        return any((r.get("verdict") or "").strip() for r in csv.DictReader(f))


def run_competitors(cfg, con, run_id: str, args=None) -> dict:
    """Build the layer; the first audit (on the mapping before its D53 revision) stays as it is,
    and the second audit, drawn fresh without the first 40 places, tests the revised mapping."""
    out = build(con)
    field = ROOT / "field" / "review9_competitor_audit.csv"
    out["audit_lines"] = draw_audit(con, field)
    with field.open(encoding="utf-8") as f:
        first = {r["source_record"] for r in csv.DictReader(f)}
    out["audit2_lines"] = draw_audit(con, ROUND2, KEY2, exclude=first)
    scored = [
        score_audit(field) if _has_verdicts(field) and KEY.exists() else None,
        score_audit(ROUND2, KEY2) if _has_verdicts(ROUND2) and KEY2.exists() else None,
    ]
    for i, sc in enumerate(scored, 1):
        if sc:
            out[f"audit{i}"] = {k: sc[k] for k in ("included", "excluded", "unsure")}
    write_report(con, out, scored, run_id, ROOT / "reports" / "02_competitors.md")
    print(f"competitors: {out}")
    return out


def score_audit(field: Path, key: Path = KEY) -> dict:
    """Agreement of the audit verdicts with the mapping: an included place agrees with yes, an
    excluded one with no; unsure verdicts are counted and left out. Agreement with the automated process's
    verdicts (D51), not accuracy against ground truth."""
    with field.open(encoding="utf-8") as f:
        verdicts = {r["audit_id"]: r for r in csv.DictReader(f)}
    with key.open(encoding="utf-8") as f:
        keyed = list(csv.DictReader(f))
    lines = []
    for k in keyed:
        v = verdicts[k["audit_id"]]
        want = "yes" if k["side"] == "included" else "no"
        agrees = None if v["verdict"] in ("", "unsure") else v["verdict"] == want
        lines.append({**k, **{x: v[x] for x in ("name", "category", "detail", "verdict",
                                                "reason")}, "agrees": agrees})  # fmt: skip
    out = {"lines": lines, "unsure": sum(x["agrees"] is None for x in lines)}
    for side in ("included", "excluded"):
        sure = [x for x in lines if x["side"] == side and x["agrees"] is not None]
        out[side] = {"agree": sum(x["agrees"] for x in sure), "n": len(sure)}
    return out


def alias_review(con, aliases: list[dict]) -> tuple[list, list]:
    """Seed aliases found, and names repeated at three or more coffee-first places (chains the
    seed list lacks)."""
    found = con.execute("""
        SELECT chain, class, in_boston, COUNT(*) FROM comp_place
        WHERE chain IS NOT NULL AND active GROUP BY ALL ORDER BY ALL""").fetchall()
    names = Counter()
    for (n,) in con.execute("""SELECT name FROM comp_place WHERE active AND class = 'coffee_first'
                               AND chain IS NULL""").fetchall():
        key = re.sub(r"\s+", " ", BRAND_RE_STRIP.sub(" ", norm_text(n))).strip()
        if key:
            names[key] += 1
    repeated = [(k, v) for k, v in names.most_common() if v >= 3]
    return found, repeated


BRAND_RE_STRIP = re.compile(r"\b(boston|cafe|caffe|coffee|company|co|the|at|of|and)\b|\d+")


def write_report(con, out: dict, scored: list | None, run_id: str, target: Path) -> None:
    q = lambda s: con.execute(s).fetchall()  # noqa: E731
    cls = q("""SELECT class, source, COUNT(*) FROM comp_candidate GROUP BY ALL ORDER BY ALL""")
    layer = q("""SELECT class, in_boston, active, COUNT(*) FROM comp_place
                 GROUP BY ALL ORDER BY ALL""")
    cats = q("""SELECT class, category, COUNT(*) FROM comp_candidate WHERE source = 'S02'
                GROUP BY ALL HAVING COUNT(*) >= 10 ORDER BY 1, 3 DESC""")
    found, repeated = alias_review(con, load_aliases())
    lic = q("""SELECT COUNT(*) FROM comp_place WHERE active AND class = 'coffee_first'
               AND in_boston AND osm_also IS NOT NULL""")[0][0]
    lines = [
        "# Phase 2 task 9: competitor layer",
        "",
        f"Run `{run_id}`. The coffee-first mapping (D53) was **decided by the automated process, not "
        "human-reviewed (D51)**. Counts are **observed** listings in Overture (release "
        "2026-12-16.0, Boston plus 4 km) and OSM (`amenity=cafe` in the Boston area). Dunkin' and "
        "Starbucks are the subject and are left out. A missing brand never means independent.",
        "",
        "## Candidates by class and source",
        "",
        "| Class | Source | Candidates |",
        "| --- | --- | ---: |",
        *[f"| {c} | {s} | {n} |" for c, s, n in cls],
        "",
        "Overture categories behind each class (10 or more places):",
        "",
        "| Class | Overture category | Places |",
        "| --- | --- | ---: |",
        *[f"| {c} | {k} | {n} |" for c, k, n in cats],
        "",
        "## The layer (`comp_place`, one row per place, EPSG:26986)",
        "",
        "| Class | In Boston | Active | Places |",
        "| --- | --- | --- | ---: |",
        *[f"| {c} | {b} | {a} | {n} |" for c, b, a, n in layer],
        "",
        f"Active coffee-first places in Boston: {out['active_coffee_first_boston']} "
        f"({lic} confirmed by both Overture and OSM); within 4 km outside Boston: "
        f"{out['active_coffee_first_context']}. Name-only leads ({out['by_class'].get('lead', 0)}) "
        "are not in the layer.",
        "",
        "## Alias review",
        "",
        "Seed aliases found (active places):",
        "",
        "| Alias | Class | In Boston | Places |",
        "| --- | --- | --- | ---: |",
        *[f"| {a} | {c} | {b} | {n} |" for a, c, b, n in found],
        "",
        "Names repeated at three or more active coffee-first places with no alias (chains the "
        "seed list lacks; a candidate list for Phase 5, not a judgement of independence):",
        "",
        *([f"- {k}: {n}" for k, n in repeated[:25]] or ["- none"]),
        "",
    ]
    titles = ("First audit: the mapping before its D53 revision",
              "Second audit: the revised mapping, a fresh sample")  # fmt: skip
    for title, sc in zip(titles, scored or [], strict=False):
        if not sc:
            continue
        inc, exc = sc["included"], sc["excluded"]
        off = [x for x in sc["lines"] if x["agrees"] is False]
        lines += [
            f"## {title} (20 included, 20 excluded)",
            "",
            "**Verdicts decided by the automated process, not human-reviewed (D51)**, written from each listing's "
            "name, category and tags and general knowledge, with no visit or web check, before "
            "the key was opened. The mapping's author and the auditor are the same system, so "
            "this measures consistency, not independent validity.",
            "",
            f"- Included places the verdict calls coffee-first: {inc['agree']} of {inc['n']} "
            "sure verdicts.",
            f"- Excluded places the verdict calls not coffee-first: {exc['agree']} of {exc['n']}.",
            f"- Unsure: {sc['unsure']}.",
            "",
            "Disagreements:",
            "",
            "| Line | Side | Name | Category | Verdict | Reason |",
            "| --- | --- | --- | --- | --- | --- |",
            *[
                f"| {x['audit_id']} | {x['side']} | {x['name']} | {x['category']} | "
                f"{x['verdict']} | {x['reason']} |"
                for x in off
            ],  # fmt: skip
            "",
        ]
    target.write_text("\n".join(lines), encoding="utf-8", newline="\n")
