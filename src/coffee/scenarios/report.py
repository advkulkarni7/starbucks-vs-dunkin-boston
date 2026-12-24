"""Phase 5 reports."""

from __future__ import annotations

from coffee import ROOT


def candidates(con, c, g, rk, ident, run_id: str) -> None:
    L = [
        "# Phase 5A: candidates and gains",
        "",
        f"Run `{run_id}`. Decided by the automated process, not human-reviewed (D51). Gains are **modeled** walk "
        "reach (10 minutes, 80 m/min, primary set); residents and jobs are **observed** (2020 "
        "Census, LODES 2024); current residents are **modeled** (4B).",
        "",
        f"- Candidates: {len(c):,} frontage points on FY26 commercial or mixed-use parcels (C, CC, RC) "
        "that no brand outlet occupies, at most one per 100 m; "
        + ", ".join(f"{k} {v}" for k, v in c["status"].value_counts().items())
        + ".",
        f"- Corridors (one named street spine, points within 400 m): {c['corridor_id'].nunique():,}.",
        f"- Zoning question flagged (subdistrict use not commercial, business or mixed-use): "
        f"{int(c['zoning_question'].sum()):,}. Coastal flood overlay: not checked (S35 not loaded).",
        f"- Identities hold for every candidate, brand and weight ({ident['rows']:,} rows): gross = "
        f"new + overlap **{'yes' if ident['gross_identity'] else 'NO'}**; new = rival-only + neither + "
        f"rival-unknown **{'yes' if ident['new_identity'] else 'NO'}**.",
        "",
    ]
    for b in ("Dunkin", "Starbucks"):
        top = rk[rk["brand"] == b].sort_values("score_a50", ascending=False).head(10)
        L += [f"## {b}: top 10 by score (alpha 0.5)", "",
              "| Candidate | Corridor | New residents | New jobs | Score α=0.5 | Score α=1 | Score α=0 "
              "| Commuter share | Pareto | Zoning |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
              *[f"| {x.candidate_id} | {x.corridor_id} | {x.pop:,.0f} | {x.jobs:,.0f} | "
                f"{x.score_a50:.2f} | {x.score_a100:.2f} | {x.score_a0:.2f} | "
                f"{100 * x.commuter_share:.2f}% | {'yes' if x.pareto else 'no'} | {x.zoning} |"
                for x in top.itertuples()],  # fmt: skip
              ""]  # fmt: skip
    (ROOT / "reports" / "05_candidates.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
