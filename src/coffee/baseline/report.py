"""reports/04_access.md: the Phase 4A access baseline, with its gate checks [D51, D59]."""

from __future__ import annotations

import numpy as np

from coffee import ROOT
from coffee.baseline import metrics as mt

LABEL = {"pop": "2020 residents (observed)", "jobs": "jobs (observed, LODES 2024)",
         "pop_now": "current residents (modeled)"}  # fmt: skip
SETN = {"primary_set": "primary", "secondary_set": "primary + secondary"}


def _pct(x: float) -> str:
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{100 * x:.1f}%"


def _min(s: float) -> str:
    return "over 20 min" if not np.isfinite(s) or s > 1200 else f"{s / 60:.1f} min"


def gate_checks(q1: dict, res: dict) -> dict:
    """The four groups plus unknown add up to the base; lower <= upper; reach never falls as
    the threshold grows; at least 98% of each weight sits in a reviewed route state."""
    sums, bounds, mono = True, True, True
    for rr in q1.values():
        sums &= abs(sum(rr["groups"].values()) - rr["total"]) <= 1e-6 * max(1.0, rr["total"])
        for b in mt.BRANDS:
            bounds &= rr[b]["lower"] <= rr[b]["upper"] + 1e-9
    for setcol in {k[0] for k in q1}:
        for w in {k[1] for k in q1}:
            for b in mt.BRANDS:
                seq = [q1[(setcol, w, th)][b]["reach"] for th in mt.THRESHOLDS]
                mono &= all(a <= c + 1e-9 for a, c in zip(seq, seq[1:], strict=False))
    reviewed = all(v >= 0.98 for v in res["reviewed_share"].values())
    return {"groups_sum": bool(sums), "bounds_ordered": bool(bounds), "monotone": bool(mono),
            "reviewed_98": bool(reviewed)}  # fmt: skip


def write(con, o, q1, adv, quant, options, gap, q2, q3, sig, diag, res, weights, run_id) -> None:
    g = gate_checks(q1, res)
    res["gate"] = g
    L = [
        "# Phase 4A: access baseline",
        "",
        f"Run `{run_id}`. Walk times are **modeled** (80 m/min on the D55 OSM graph, connectors at "
        "both ends); residents and jobs are **observed**; current residents, where shown, are "
        "**modeled** (4B). Every call is decided by the automated process, not human-reviewed (D51). Unknown "
        "weight (failed or excluded snaps) stays in every denominator: the lower bound counts it "
        "as not reached, the upper bound as reached.",
        "",
        "## Gate checks",
        "",
        f"- The four groups plus unknown add up to the base for every weight: "
        f"**{'yes' if g['groups_sum'] else 'NO'}**.",
        "- At least 98% of each weight sits in a reviewed route state: **"
        + ("yes" if g["reviewed_98"] else "NO")
        + "** ("
        + ", ".join(f"{LABEL[w]} {_pct(v)}" for w, v in res["reviewed_share"].items())
        + ").",
        f"- Bounds ordered: **{'yes' if g['bounds_ordered'] else 'NO'}**; reach never falls as the "
        f"threshold grows: **{'yes' if g['monotone'] else 'NO'}**.",
        "",
        "## Q1: who has the shorter walk citywide",
        "",
        "Decision rule (D59): the leader is the brand with the higher 10-minute resident reach "
        "under the primary set; within 1 percentage point is a tie. **Leader: "
        f"{res['q1_leader']}.**",
        "",
        "| Set | Weight | Minutes | Dunkin' reach | Starbucks reach | Dunkin' only | Starbucks only "
        "| Both | Neither | Unknown |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for (s, w, th), rr in q1.items():
        gtot = rr["total"] or 1
        gr = rr["groups"]
        L.append(
            f"| {SETN[s]} | {LABEL[w]} | {th // 60} | {_pct(rr['Dunkin']['share'])} | "
            f"{_pct(rr['Starbucks']['share'])} | {_pct(gr['dunkin_only'] / gtot)} | "
            f"{_pct(gr['starbucks_only'] / gtot)} | {_pct(gr['both'] / gtot)} | "
            f"{_pct(gr['neither'] / gtot)} | {_pct(gr['unknown'] / gtot)} |"
        )
    L += ["", "Relative walk advantage (Starbucks seconds minus Dunkin' seconds; ±60 s is a tie):",
          "", "| Set | Weight | Dunkin' closer | Starbucks closer | Tie | Neither within 20 min "
          "| Unknown |", "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]  # fmt: skip
    for (s, w), a in adv.items():
        tot = sum(a.values()) or 1
        L.append(f"| {SETN[s]} | {LABEL[w]} | {_pct(a['dunkin_closer'] / tot)} | "
                 f"{_pct(a['starbucks_closer'] / tot)} | {_pct(a['tie'] / tot)} | "
                 f"{_pct(a['neither_within_20_min'] / tot)} | {_pct(a['unknown'] / tot)} |")  # fmt: skip
    L += ["", "Median and 90th-percentile walk to the nearest door (2020 residents):", "",
          "| Set | Brand | Median | 90th percentile |", "| --- | --- | ---: | ---: |"]  # fmt: skip
    for (s, b), q in quant.items():
        L.append(f"| {SETN[s]} | {b} | {_min(q[0.5])} | {_min(q[0.9])} |")
    tot = float(o["pop"].sum())
    L += ["", "Options within 10 minutes (primary set, 2020 residents):", "",
          "| Brand | 0 | 1 | 2+ |", "| --- | ---: | ---: | ---: |",
          *[f"| {b} | {_pct(v['0'] / tot)} | {_pct(v['1'] / tot)} | {_pct(v['2+'] / tot)} |"
            for b, v in options.items()],  # fmt: skip
          "", "Café gap: no Dunkin', Starbucks or narrow coffee-first competitor (D53) within reach "
          "(primary set): " + "; ".join(
              f"{th // 60} min: " + ", ".join(f"{LABEL[w]} {_pct(v / o[w].sum())}"
                                              for w, v in gp.items())
              for th, gp in gap.items()) + ".", ""]  # fmt: skip
    L += ["## Q2: the equal-footprint test", "",
          "k = the smaller chain's in-city outlet count; 1,000 draws of k from the larger chain "
          "(seed 20261223); 10-minute reach. The lead splits into extra stores (full larger chain "
          "minus the mean draw) and placement (mean draw minus the smaller chain).", "",
          "| Set | Weight | External stores | Larger chain (n) | k | Lead | Extra stores | Placement "
          "| Draws beating the smaller chain |",
          "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"]  # fmt: skip
    for (s, w, ext), q in q2.items():
        t = q["total"] or 1
        L.append(f"| {SETN[s]} | {LABEL[w]} | {ext} | {q['larger']} ({q['n_larger']}) | {q['k']} | "
                 f"{_pct(q['lead'] / t)} | {_pct(q['extra_stores'] / t)} | "
                 f"{_pct(q['placement'] / t)} | {_pct(q['share_draws_beating_smaller'])} |")  # fmt: skip
    L += [
        "",
        "## Q3: where the leader changes (by neighborhood, 10 minutes, primary set)",
        "",
        "| Neighborhood | Residents | Leader (residents) | Leader (jobs) | Leader (2-minute "
        "detour) |",
        "| --- | ---: | --- | --- | --- |",
        *[
            f"| {r.neighborhood} | {r.pop:,.0f} | {r.leader_pop} | {r.leader_jobs} | "
            f"{r.leader_detour} |"
            for r in q3.itertuples()
        ],  # fmt: skip
        "",
    ]
    s0 = sig["primary_set"]
    L += ["## Signature question: coffee on the way to rapid transit", "",
          f"Eligible origins: within 15 minutes of a rapid-transit entrance (GTFS route types 0 and "
          f"1), the nearest entrance fixed for both brands; {s0['eligible']:,} origin points, "
          f"{s0['pop']['eligible_weight']:,.0f} residents. Share of eligible weight whose extra walk "
          "to pass the brand's door is within each budget:", "",
          "| Set | Weight | Brand | 1 min | 2 min | 3 min | 5 min |",
          "| --- | --- | --- | ---: | ---: | ---: | ---: |"]  # fmt: skip
    for s, sg in sig.items():
        for w in [x for x in ("pop", "pop_now", "jobs") if x in sg]:
            for b in mt.BRANDS:
                v = sg[w][b]
                L.append(f"| {SETN[s]} | {LABEL[w]} | {b} | {_pct(v['60'])} | {_pct(v['120'])} | "
                         f"{_pct(v['180'])} | {_pct(v['300'])} |")  # fmt: skip
    L += ["", "Origins where the nearest door is not the smallest detour (primary set): "
          + ", ".join(f"{b} {n:,}" for b, n in s0["nearest_not_smallest_detour"].items()) + ".",
          "Alternate scenarios (2-minute budget, residents, primary set): "
          + "; ".join(f"{k.replace('_', ' ')}: Dunkin' {_pct(s0[k]['Dunkin'])}, Starbucks "
                      f"{_pct(s0[k]['Starbucks'])} of {s0[k]['origins']:,} origins"
                      for k in ("alternate_entrance", "alternate_station")) + ".", ""]  # fmt: skip
    d = diag
    L += ["## Diagnostics", "",
          f"- Head-to-head: {_pct(d['head_to_head_Dunkin'])} of Dunkin' outlets have a Starbucks "
          f"within 5 minutes; {_pct(d['head_to_head_Starbucks'])} of Starbucks outlets have a "
          "Dunkin' within 5 minutes.",
          f"- Same-brand density: on average {d['same_brand_within_5_Dunkin']:.2f} other Dunkin' and "
          f"{d['same_brand_within_5_Starbucks']:.2f} other Starbucks outlets within 5 minutes.",
          "- Straight-line error (residents): "
          + "; ".join(f"{b}: 800 m radius {v['radius_800m']:,.0f} vs 600 s by network "
                      f"{v['network_600s']:,.0f} (radius only {v['radius_only']:,.0f}, network only "
                      f"{v['network_only']:,.0f})"
                      for b, v in ((b, d[f'straight_line_{b}']) for b in mt.BRANDS)) + ".",
          "- Border effect, 10-minute resident reach: "
          + "; ".join(f"{k.replace('border_', '').replace('_', ' ')}: Dunkin' "
                      f"{d[k]['Dunkin']:,.0f}, Starbucks {d[k]['Starbucks']:,.0f}"
                      for k in ("border_boston_only", "border_plus_2_5km", "border_plus_4km"))
          + ". Allston only: "
          + "; ".join(f"{k.replace('border_allston_', '').replace('_', ' ')}: Dunkin' "
                      f"{d[k]['Dunkin']:,.0f}, Starbucks {d[k]['Starbucks']:,.0f}"
                      for k in ("border_allston_boston_only", "border_allston_plus_2_5km",
                                "border_allston_plus_4km")) + ".",
          "- Backup access (10 minutes): "
          + "; ".join(f"{b}: {d[f'backup_{b}']['with_second_option']:,.0f} of "
                      f"{d[f'backup_{b}']['reached']:,.0f} reached residents have a second option"
                      for b in mt.BRANDS) + ".",
          "- Remove-one-outlet impact (residents who lose their only 10-minute door): "
          + "; ".join(f"{x['brand']} {x['door_id']} {x['lost_pop']:,.0f}" for x in d["remove_one"][:5])
          + ".",
          f"- Logan: of {d['logan_east_boston_pop']:,.0f} East Boston residents, the street-only "
          f"map gives Dunkin' {d['logan_street_only']['Dunkin']:,.0f} and Starbucks "
          f"{d['logan_street_only']['Starbucks']:,.0f} within 10 minutes; a naive map that treats "
          f"Logan counters as walk-up gives {d['logan_naive_with_logan']['Dunkin']:,.0f} and "
          f"{d['logan_naive_with_logan']['Starbucks']:,.0f}.",
          ""]  # fmt: skip
    (ROOT / "reports" / "04_access.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
