"""Phase 6D: static previews of the dashboard views [D12, D68].

Design rules (docs/plan.md, Phase 6): cream surface, charcoal text; Dunkin' = orange circles,
Starbucks = green squares, both = purple. The palette was run through the dataviz validator on the
cream surface (all checks pass: protan separation 14.9, contrast >= 3:1). Shapes and direct labels
carry identity, so the charts read in grayscale. Missing values are left out, never drawn as zero.
Built by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import pandas as pd  # noqa: E402

from coffee import ROOT  # noqa: E402

FIG = ROOT / "reports" / "figures"
SURFACE, TEXT, MUTED, GRID = "#fbf7ee", "#2b2b2b", "#6b6b6b", "#e4dfd2"
BRAND = {"Dunkin": ("#d9731f", "o", "Dunkin'"), "Starbucks": ("#0b6236", "s", "Starbucks")}


def _style(ax, title: str, subtitle: str | None = None) -> None:
    ax.set_facecolor(SURFACE)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title(
        title, loc="left", color=TEXT, fontsize=11, fontweight="bold", pad=18 if subtitle else 8
    )
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, color=MUTED, fontsize=8.5)


def _fig(w, h, n=1):
    fig, axes = plt.subplots(1, n, figsize=(w, h), facecolor=SURFACE)
    return fig, (axes if n > 1 else [axes])


def robustness(con) -> str:
    rob = con.execute("SELECT * FROM opt_robust").df()
    fig, axes = _fig(10, 4.2, 2)
    for ax, b in zip(axes, ("Dunkin", "Starbucks"), strict=True):
        color, marker, name = BRAND[b]
        r = rob[rob["brand"] == b].assign(t=lambda d: d["runs_2020"] + d["runs_modeled"])
        r = r.sort_values(["t", "corridor_id"], ascending=[False, True]).head(6).iloc[::-1]
        y = range(len(r))
        ax.hlines(y, r[["runs_2020", "runs_modeled"]].min(axis=1), r[["runs_2020", "runs_modeled"]].max(axis=1),
                  color=GRID, linewidth=2)  # fmt: skip
        y2 = [v + 0.14 for v in y]
        ym = [v - 0.14 for v in y]
        ax.scatter(r["runs_2020"], y2, marker=marker, s=60, color=color, edgecolor=SURFACE, linewidth=2,
                   zorder=3, label="2020 residents")  # fmt: skip
        ax.scatter(r["runs_modeled"], ym, marker=marker, s=60, facecolor=SURFACE, edgecolor=color, linewidth=2,
                   zorder=3, label="current residents (modeled)")  # fmt: skip
        ax.axvline(63, color=TEXT, linestyle=(0, (4, 3)), linewidth=1)
        ax.text(63.8, len(r) - 0.6, "needed:\n63 of 90 runs", color=TEXT, fontsize=8, va="top")
        ax.set_yticks(list(y), [c.replace("Commonwealth Avenue Frontage Road Eastbound", "Comm. Ave Frontage Rd EB")
                                for c in r["corridor_id"]], color=TEXT, fontsize=8.5)  # fmt: skip
        ax.set_xlim(0, 92)
        ax.set_xlabel("runs (of 90) in the top three", color=MUTED, fontsize=8.5)
        _style(ax, name, "no corridor reaches 63")
        ax.legend(loc="lower right", fontsize=7.5, frameon=False, labelcolor=TEXT)
    fig.suptitle("Top-three finishes in 90 runs for the leading corridors, all jobs counted (modeled walk times)",
                 x=0.01, ha="left", color=MUTED, fontsize=9)  # fmt: skip
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    path = FIG / "06_robustness.png"
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    return path.name


def coverage(con) -> str:
    cc = pd.read_csv(ROOT / "public_data" / "coverage_curves.csv")
    c = cc[(cc["weight"] == "pop") & (cc["venue_set"] == "primary_set")]
    fig, (ax,) = _fig(6.4, 4)
    for b in ("Dunkin", "Starbucks"):
        color, marker, name = BRAND[b]
        s = c[c["brand"] == b.lower()].sort_values("minutes")
        ax.plot(s["minutes"], s["share"] * 100, color=color, linewidth=2)
        k = s[s["minutes"].isin([5, 10, 15, 20])]
        ax.scatter(k["minutes"], k["share"] * 100, marker=marker, s=40, color=color, edgecolor=SURFACE,
                   linewidth=2, zorder=3)  # fmt: skip
        last = s.iloc[-1]
        ax.text(20.4, last["share"] * 100, name, color=TEXT, fontsize=9, va="center")
        ten = s[s["minutes"] == 10].iloc[0]
        ax.annotate(f"{ten['share']:.1%}", (10, ten["share"] * 100), xytext=(-8, 8), textcoords="offset points",
                    color=TEXT, fontsize=8.5, ha="right")  # fmt: skip
    ax.set_xlim(0, 23)
    ax.set_ylim(0, 100)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_xlabel(
        "walking minutes to the nearest street-entrance outlet (80 m/min)",
        color=MUTED,
        fontsize=8.5,
    )
    ax.set_ylabel("% of 2020 residents", color=MUTED, fontsize=8.5)
    _style(
        ax, "More than twice as many residents live near a Dunkin'", "modeled walk times, observed 2020 residents, street stores"
    )
    fig.tight_layout()
    path = FIG / "06_coverage.png"
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    return path.name


def earlier_vs_new(vals: dict) -> str:
    fig, (ax,) = _fig(6.4, 3.2)
    rows = []
    for b in ("Dunkin", "Starbucks"):
        rows += [(b, "best existing store opens an hour earlier", vals[f"early_people_{b.lower()}"]["value"], False),
                 (b, "best new site (all jobs counted), same hour", vals[f"early_new_store_people_{b.lower()}"]["value"], True)]  # fmt: skip
    for i, (b, lab, v, hatch) in enumerate(rows[::-1]):
        color, _, name = BRAND[b]
        ax.barh(i, v, height=0.6, color=SURFACE if hatch else color, edgecolor=color, linewidth=1.5,
                hatch="////" if hatch else None)  # fmt: skip
        ax.text(v + 300, i, f"{v:,.0f}", va="center", color=TEXT, fontsize=8.5)
        ax.text(-300, i, f"{name}: {lab}", va="center", ha="right", color=TEXT, fontsize=8.5)
    ax.set_yticks([])
    ax.set_xlim(0, max(r[2] for r in rows) * 1.18)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel(
        "residents gaining a door within 10 minutes in that hour (modeled)",
        color=MUTED,
        fontsize=8.5,
    )
    _style(ax, "An hour earlier against a new site, over the same hour",
           "store hours from OpenStreetMap tags (desk check), unknown hours count as open")  # fmt: skip
    fig.tight_layout()
    path = FIG / "06_earlier_vs_new.png"
    fig.savefig(path, dpi=160, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    return path.name


def sales_ranges(con) -> str:
    s = con.execute(
        """SELECT s.*, c.street FROM proj_sales s JOIN cand_point c USING (candidate_id)"""
    ).df()
    from coffee.export.extracts import site_labels

    s["site"] = s["candidate_id"].map(site_labels(con)).fillna(s["street"])  # [D79] plain names, no site IDs
    fig, axes = _fig(11, 3.8, 2)
    for ax, b in zip(axes, ("Starbucks", "Dunkin"), strict=True):
        color, marker, name = BRAND[b]
        t = s[s["brand"] == b].sort_values("net_p50", ascending=False).head(8).iloc[::-1]
        scale = 1e6 if b == "Starbucks" else 1.0
        y = range(len(t))
        ax.hlines(y, t["net_p10"] / scale, t["net_p90"] / scale, color=color, linewidth=2)
        ax.scatter(
            t["net_p50"] / scale,
            y,
            marker=marker,
            s=50,
            color=color,
            edgecolor=SURFACE,
            linewidth=2,
            zorder=3,
        )
        ax.set_yticks(
            list(y),
            list(t["site"]),
            color=TEXT,
            fontsize=7.5,
        )
        unit = (
            "projected net new, $M a year (low, middle, high)"
            if b == "Starbucks"
            else "projected net new, index, average store = 100 (low, middle, high)"
        )
        ax.set_xlabel(unit, color=MUTED, fontsize=8.5)
        _style(ax, f"{name}: top projected sites")
    fig.suptitle("Projected net new sales, all jobs counted. Low, middle and high are the 10th, 50th and 90th percentiles of 10,000 simulations.", x=0.01, ha="left",
                 color=MUTED, fontsize=9)  # fmt: skip
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    path = FIG / "06_sales_ranges.png"
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    return path.name


def build(con, vals: dict) -> dict:
    FIG.mkdir(parents=True, exist_ok=True)
    return {"figures": [robustness(con), coverage(con), earlier_vs_new(vals), sales_ranges(con)]}
