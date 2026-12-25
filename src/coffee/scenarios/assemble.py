"""Phase 5J: decision assembly [D27, D31, D51].

Per brand: up to three shortlisted corridors under the shortlist rule (D31), one reserve with the
condition that would promote it, one rejection (an attractive-looking candidate that fails a check),
the baseline-sensitive corridors, the best single site, the best pair under the access and the
projected-sales objectives, the earlier-opening verdict, the reversal, the field checklist and the
stop condition. Every finalist gets an evidence card in `mart_candidate_card`; each card field names
the metric it came from. Walk times, gains and scores are **modeled**; sales are **projected**;
counts of stores are **observed**. Every call is decided by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from coffee import ROOT

SHORTLIST = 3
NEAR_SHOWN = 3  # corridors closest to the robust bar, shown when fewer than three qualify
STRAIGHT_M = 800.0  # 10 minutes at 80 m/min, as the crow flies (H3)


def _summary(con, table: str) -> dict:
    out: dict = {}
    for b, k, v in con.execute(f"SELECT brand, key, value FROM {table}").fetchall():
        out.setdefault(b, {})[k] = json.loads(v)
    return out


def _population_kept() -> bool:
    p = sorted((ROOT / "reports" / "runs").glob("*_models_population.json"))
    if not p:
        return False
    return bool(json.loads(p[-1].read_text(encoding="utf-8")).get("keep", False))


def shortlist(robust: pd.DataFrame, best: pd.DataFrame, pop_kept: bool,
              confirmed: set | None = None) -> pd.DataFrame:  # fmt: skip
    """D31 for one brand. `robust` has corridor_id, runs_2020, runs_modeled; `best` has each
    corridor's best candidate with its status; `confirmed` holds corridors whose housing change a
    desk check confirmed (D65). Robust-under-both corridors fill the shortlist first; a corridor
    robust only under modeled current residents can take a remaining slot, labeled
    baseline-sensitive, only if the population model was kept and its housing change is confirmed.
    Returns every corridor with a role."""
    confirmed = confirmed or set()
    r = robust.merge(best, on="corridor_id", how="left").copy()
    r["robust_2020"] = r["runs_2020"] >= 63
    r["robust_modeled"] = r["runs_modeled"] >= 63
    r["disputed"] = r["status"].fillna("candidate") != "candidate"
    r["total_runs"] = r["runs_2020"] + r["runs_modeled"]
    r = r.sort_values(["total_runs", "corridor_id"], ascending=[False, True]).reset_index(drop=True)
    role = [""] * len(r)
    n = 0
    for i, x in enumerate(r.itertuples()):
        if x.disputed:
            role[i] = "excluded: access dispute (" + str(x.status) + ")"
        elif x.robust_2020 and x.robust_modeled:
            role[i] = "shortlisted" if n < SHORTLIST else "robust, beyond the three-corridor limit"
            n = min(n + 1, SHORTLIST)
        elif x.robust_2020:
            role[i] = "reserve at most (robust under 2020 counts only)"
        elif not x.robust_modeled:
            role[i] = "not robust"
    for i, x in enumerate(r.itertuples()):
        if role[i]:
            continue
        if not pop_kept:
            role[i] = "not eligible: population model dropped"
        elif x.corridor_id in confirmed and n < SHORTLIST:
            role[i] = "shortlisted (baseline-sensitive; housing change confirmed by desk check)"
            n += 1
        elif x.corridor_id in confirmed:
            role[i] = (
                "baseline-sensitive: housing change confirmed, beyond the three-corridor limit"
            )
        else:
            role[i] = "baseline-sensitive: eligible only after the housing change is confirmed"
    r["role"] = role
    return r


def straight_vs_walk(con, cand: pd.DataFrame) -> pd.DataFrame:
    """H3: residents and jobs within 800 m as the crow flies against within 10 minutes walking."""
    o = con.execute("""SELECT p.point_id, p.x, p.y, m.pop, m.jobs FROM net_point p
                       JOIN mart_origin_access m ON m.point_id = p.point_id""").df()
    t = cKDTree(o[["x", "y"]].to_numpy())
    w = o["pop"].to_numpy() + o["jobs"].to_numpy()
    idx = t.query_ball_point(cand[["fx", "fy"]].to_numpy(), STRAIGHT_M)
    cand = cand.copy()
    cand["straight_people"] = [float(w[i].sum()) if i else 0.0 for i in idx]
    walk = con.execute("""SELECT k.candidate_id, SUM(m.pop + m.jobs) AS walk_people
                          FROM cand_catchment k JOIN mart_origin_access m ON m.point_id = k.origin_id
                          WHERE k.total_s <= 600 GROUP BY 1""").df()
    cand = cand.merge(walk, on="candidate_id", how="left")
    cand["walk_people"] = cand["walk_people"].fillna(0.0)  # no origin within 10 minutes is a real 0
    cand["walk_share"] = cand["walk_people"] / cand["straight_people"].replace(0, np.nan)
    return cand


def rejection(con, brand: str, sv: pd.DataFrame, review: pd.DataFrame) -> dict | None:
    """An attractive-looking candidate that fails a check: among the brand's 50 best by straight-line
    reach, the one whose walking reach keeps the smallest share of it (a detour), or that the desk
    review flags (zoning question, shore review)."""
    top = sv.sort_values("straight_people", ascending=False).head(50)
    flagged = top[(top["status"] != "candidate") | top["zoning_question"].astype(bool)]
    if len(flagged):
        x = flagged.iloc[0]
        why = (
            f"status {x['status']}"
            if x["status"] != "candidate"
            else f"zoning question ({x['zoning']})"
        )
        return {"candidate_id": x["candidate_id"], "check_failed": why, "straight_people": float(x["straight_people"]),
                "walk_people": float(x["walk_people"])}  # fmt: skip
    x = top.sort_values("walk_share").iloc[0]
    return {"candidate_id": x["candidate_id"],
            "check_failed": f"walking detour: 10-minute walk reaches {x['walk_share']:.0%} of the people "
                            f"within 800 m as the crow flies (H3)",
            "straight_people": float(x["straight_people"]), "walk_people": float(x["walk_people"])}  # fmt: skip


H3_NEAR_M, H3_EXTRA_M = 400.0, 400.0  # near a station; "fails on its detour" = 5+ extra minutes


def h3(con) -> dict:
    """H3, wrong side of the tracks: for candidates within 400 m (straight line) of a rapid-transit
    entrance, the walk to that same entrance against the straight line. Supported if a promising site
    (top 50 of either brand at alpha 0.5) walks at least twice the straight line and 400 m more."""
    ent = con.execute("""SELECT point_id, x, y FROM net_point WHERE kind = 'station_entrance'
                         AND point_id IN (SELECT entrance_id FROM cand_entrance)""").df()
    c = con.execute("SELECT candidate_id, fx, fy, street, corridor_id FROM cand_point").df()
    d, i = cKDTree(ent[["x", "y"]].to_numpy()).query(c[["fx", "fy"]].to_numpy())
    c["entrance_id"], c["straight_m"] = ent["point_id"].to_numpy()[i], d
    ce = con.execute("SELECT candidate_id, entrance_id, total_s FROM cand_entrance").df()
    c = c.merge(ce, on=["candidate_id", "entrance_id"], how="left")
    c["walk_m"] = c["total_s"] * 80.0 / 60.0  # modeled walk time back to metres at 80 m/min
    near = c[c["straight_m"] <= H3_NEAR_M].copy()
    near["ratio"] = near["walk_m"] / near["straight_m"].clip(lower=25.0)
    near["extra_m"] = near["walk_m"] - near["straight_m"]
    rk = con.execute("""SELECT candidate_id FROM cand_rank
                        QUALIFY row_number() OVER (PARTITION BY brand ORDER BY score_a50 DESC) <= 50""").df()
    near["promising"] = near["candidate_id"].isin(set(rk["candidate_id"]))
    near["fails_detour"] = (near["ratio"] >= 2) & (near["extra_m"] >= H3_EXTRA_M)
    gaps = near.sort_values("extra_m", ascending=False).head(8)
    return {"near_station": int(len(near)), "no_route": int(near["walk_m"].isna().sum()),
            "fail_detour": int(near["fails_detour"].sum()),
            "promising_fail": near.loc[near["promising"] & near["fails_detour"], "candidate_id"].tolist(),
            "supported": bool((near["promising"] & near["fails_detour"]).any()),
            "largest_gaps": gaps[["candidate_id", "street", "entrance_id", "straight_m", "walk_m", "extra_m",
                                  "promising"]].to_dict("records")}  # fmt: skip


def leaders_by_weight(con, brand: str) -> list[dict]:
    """Top site under each residents/jobs weighting at 10 minutes, 80 m/min, primary set, 2020."""
    df = con.execute(f"""SELECT alpha, top_site, top_score, top3_corridors FROM opt_runs
                         WHERE brand = '{brand}' AND resident_baseline = 'pop' AND limit_min = 10
                           AND speed = 80 AND venue_set = 'primary_set' ORDER BY alpha DESC""").df()
    return df.to_dict("records")


def jobs_concentration(con, sales: pd.DataFrame) -> dict:
    """Diagnostic: LODES puts an employer's jobs at its reported block, so a few blocks hold very
    large counts. Set each of the three largest job blocks aside in turn (out of numerator and
    denominator: placement unknown) and recompute the base-setting pick; also report how much of
    the top projected-sales site's 10-minute jobs come from one block. Observed data unchanged."""
    mart = con.execute("SELECT * FROM mart_origin_access").df().set_index("point_id")
    catch = con.execute(
        "SELECT candidate_id, origin_id FROM cand_catchment WHERE total_s <= 600"
    ).df()
    rk = con.execute("SELECT candidate_id, brand FROM cand_rank").df()
    big = mart["jobs"].sort_values(ascending=False).head(3)
    out = {}
    for b in ("Dunkin", "Starbucks"):
        served = mart[f"t_{b.lower()}_primary_set"] <= 600
        c = catch[catch["candidate_id"].isin(rk.loc[rk["brand"] == b, "candidate_id"])]
        c = c[~c["origin_id"].map(served).fillna(False).astype(bool)]
        c = c.join(mart[["pop", "jobs"]], on="origin_id")

        def pick(drop=None, c=c):
            jobs = c["jobs"].where(c["origin_id"] != drop, 0.0)
            tj = mart["jobs"].sum() - (mart.loc[drop, "jobs"] if drop else 0.0)
            sc = (0.5 * c["pop"] / mart["pop"].sum() + 0.5 * jobs / tj).groupby(
                c["candidate_id"]
            ).sum() * 100
            return sc.idxmax(), float(sc.max())

        base = pick()
        rows = []
        for o_id, j in big.items():
            p_, s_ = pick(o_id)
            rows.append({"block_origin": o_id, "jobs": float(j), "share_city_jobs": float(j / mart["jobs"].sum()),
                         "neighborhood": mart.loc[o_id, "neighborhood"], "pick_without": p_,
                         "score_without": s_, "pick_changes": p_ != base[0]})  # fmt: skip
        top_sale = sales[sales["brand"] == b].sort_values("net_p50", ascending=False)
        ts = None
        if len(top_sale):
            sid = top_sale["candidate_id"].iloc[0]
            cj = catch[catch["candidate_id"] == sid].join(mart[["jobs"]], on="origin_id")
            ts = {"site": sid, "jobs_10min": float(cj["jobs"].sum()),
                  "largest_block": cj.sort_values("jobs", ascending=False)["origin_id"].iloc[0],
                  "largest_block_share": float(cj["jobs"].max() / cj["jobs"].sum()) if cj["jobs"].sum() else None}  # fmt: skip
        out[b] = {
            "base_pick": base[0],
            "base_score": base[1],
            "set_aside": rows,
            "top_sales_site": ts,
        }
    return out


def run(con, run_id: str) -> dict:
    pop_kept = _population_kept()
    opt = _summary(con, "opt_summary")
    hrs = _summary(con, "desk_hours_summary")
    robust = con.execute("SELECT * FROM opt_robust").df()
    cp = con.execute("SELECT * FROM cand_point").df()
    rk = con.execute("SELECT * FROM cand_rank").df()
    gain = con.execute("SELECT * FROM cand_gain").df()
    review = con.execute("SELECT * FROM desk_site_review").df()
    surv = con.execute("SELECT * FROM pred_survival").df()
    suit = con.execute("SELECT * FROM pred_suitability").df()
    sales = con.execute("SELECT * FROM proj_sales").df()
    have = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    sales_d73 = con.execute("SELECT * FROM proj_sales_d73").df() if "proj_sales_d73" in have else None
    main = {}
    if "diag_rank_set_aside" in have:  # [D73] the main reading's base-setting pick (same tie rule as strategy)
        dr = con.execute("SELECT * FROM diag_rank_set_aside").df()
        if "rank_d73" in dr:
            main = {b: dr.loc[dr.loc[dr["brand"] == b, "rank_d73"].idxmin(), "candidate_id"] for b in ("Dunkin", "Starbucks")}
    # [D77] the cards follow the main reading: near misses, new jobs and the best projected sales site
    near_main, reach, best_sales = {}, None, {}
    if {"opt_robust_readings", "diag_rank_set_aside"} <= have:
        rr = con.execute("SELECT * FROM opt_robust_readings WHERE jobs = 'likely administrative set aside'").df()
        rr["total"] = rr["runs_2020"] + rr["runs_modeled"]
        for b in ("Dunkin", "Starbucks"):
            top = rr[rr["brand"] == b].sort_values(["total", "corridor_id"], ascending=[False, True]).head(NEAR_SHOWN)
            ds = dr[dr["brand"] == b]
            near_main[b] = [(c, ds.loc[ds.loc[ds["corridor_id"] == c, "rank_d73"].idxmin(), "candidate_id"])
                            for c in top["corridor_id"]]  # fmt: skip
    if "cand_new_reach_readings" in have:
        reach = con.execute("SELECT * FROM cand_new_reach_readings").df().set_index(["brand", "candidate_id"])
    if sales_d73 is not None:
        best_sales = {b: sales_d73.loc[sales_d73.loc[sales_d73["brand"] == b, "net_p50"].idxmax(), "candidate_id"]
                      for b in ("Dunkin", "Starbucks")}  # fmt: skip
    ctype = con.execute("SELECT corridor_id, corridor_type FROM corridor_type").df()
    growth = (con.execute("SELECT * FROM proj_growth_corridor").df() if con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'proj_growth_corridor'"
    ).fetchall()[0][0] else pd.DataFrame(columns=["brand", "corridor_id", "housing_change_confirmed"]))  # fmt: skip
    if "jobs" in growth:  # [D77] growth now covers every job reading; D27 roles use every block
        growth = growth[growth["jobs"] == "all blocks"]
    sv = straight_vs_walk(con, cp)
    jc = jobs_concentration(con, sales)
    out, cards, added = {"population_model_kept": pop_kept, "h3": h3(con)}, [], []
    for b in ("Dunkin", "Starbucks"):
        r = (
            rk[rk["brand"] == b]
            .drop(columns=["status", "street"], errors="ignore")
            .merge(cp[["candidate_id", "status", "street"]], on="candidate_id")
        )
        best = (r.sort_values("score_a50", ascending=False).groupby("corridor_id").head(1)
                [["corridor_id", "candidate_id", "status", "street"]])  # fmt: skip
        conf = set(
            growth.loc[(growth["brand"] == b) & growth["housing_change_confirmed"], "corridor_id"]
        )
        sl = shortlist(robust[robust["brand"] == b], best, pop_kept, conf)
        sl = sl.merge(ctype, on="corridor_id", how="left")
        short = sl[sl["role"].str.startswith("shortlisted")]
        reserve_pool = sl[sl["role"].isin(["robust, beyond the three-corridor limit",
                                           "reserve at most (robust under 2020 counts only)"])]  # fmt: skip
        sens = sl[sl["role"].str.startswith("baseline-sensitive")]
        reserve = None
        if len(reserve_pool):
            x = reserve_pool.iloc[0]
            cond = ("a shortlisted corridor fails its stop condition" if x["role"].startswith("robust")
                    else "the modeled-current-resident baseline also puts it in the top three in 63 of 90 runs")  # fmt: skip
            reserve = {"corridor_id": x["corridor_id"], "candidate_id": x["candidate_id"],
                       "runs_2020": int(x["runs_2020"]), "runs_modeled": int(x["runs_modeled"]),
                       "promote_if": cond}  # fmt: skip
        g = gain[(gain["brand"] == b)].pivot_table(index="candidate_id", columns="weight",
                                                    values=["new", "neither", "rival_only", "new_uncertain_inventory"])  # fmt: skip
        near = sl[~sl["role"].str.startswith(("shortlisted", "excluded"))].head(
            NEAR_SHOWN if len(short) < SHORTLIST else 0
        )
        stop = []
        for x in pd.concat([short, near]).itertuples():
            c = x.candidate_id
            new_p = float(g.loc[c, ("new", "pop")]) if c in g.index else 0.0
            unc = float(g.loc[c, ("new_uncertain_inventory", "pop")]) if c in g.index else 0.0
            checks = {
                "frontage_inaccessible": False,  # every candidate kept has a frontage connector within 60 m (D64)
                "route_invalid": new_p <= 0,
                "missed_store_covers_it": new_p > 0 and unc < 0.5 * new_p,
                "robust_label_fails": not str(x.role).startswith("shortlisted"),
            }  # fmt: skip
            stop.append({"corridor_id": x.corridor_id, "candidate_id": c, "role": x.role, **checks,
                         "drop": any(checks.values())})  # fmt: skip
        rej = rejection(
            con, b, sv.merge(rk[rk["brand"] == b][["candidate_id"]], on="candidate_id"), review
        )
        o = opt.get(b, {})
        h = hrs.get(b, {})
        eo = h.get("best_earlier_opening")
        out[b] = {
            "shortlisted": short[["corridor_id", "candidate_id", "street", "corridor_type", "runs_2020",
                                  "runs_modeled", "role"]].to_dict("records"),
            "shortlist_count": int(len(short)),
            "fewer_than_three": int(len(short)) < SHORTLIST,
            "reserve": reserve, "rejection": rej,
            "baseline_sensitive": sens[["corridor_id", "runs_2020", "runs_modeled", "role"]].to_dict("records"),
            "best_single": o.get("best_single"), "best_pair_access": o.get("best_pair_access"),
            "best_pair_sales": o.get("best_pair_sales"), "pair_baselines": o.get("baselines"),
            "pick": o.get("pick"), "pick_top_in_runs": o.get("pick_is_top_in_runs"),
            "regret_worst": o.get("regret_worst"),
            "reversal": o.get("reversal_single_changes") or ["no tested single change flips it"],
            "earlier_opening": {
                "earlier_people": None if not eo else eo.get("people"),
                "earlier_person_minutes": None if not eo else eo.get("person_minutes"),
                "earlier_outlet": None if not eo else eo.get("outlet_id"),
                "new_store_people": h.get("new_store_people_same_hour"),
                "new_store_person_minutes": h.get("new_store_person_minutes"),
            },
            "stop_condition": stop,
            "closest_not_robust": near[["corridor_id", "candidate_id", "street", "corridor_type", "runs_2020",
                                        "runs_modeled", "role"]].to_dict("records"),
            "leaders_by_weight": leaders_by_weight(con, b),
            "jobs_concentration": jc[b],
        }  # fmt: skip
        # one evidence card per finalist (shortlisted corridor sites, the pick, reserve, rejection)
        ids = {x.candidate_id: f"shortlist: {x.corridor_id}" for x in short.itertuples()}
        if o.get("pick"):
            ids.setdefault(o["pick"], "base-setting pick")
        if main.get(b):  # [D73] the main reading's pick (likely administrative job blocks set aside)
            ids.setdefault(main[b], "main pick (D73)")
        if reserve:
            ids.setdefault(reserve["candidate_id"], f"reserve: {reserve['corridor_id']}")
        if near_main.get(b):  # [D77] near misses under the main reading
            for corridor, cid in near_main[b]:
                ids.setdefault(cid, f"closest to the robust bar (main reading), not robust: {corridor}")
        else:
            for x in near.itertuples():
                ids.setdefault(
                    x.candidate_id, f"closest to the robust bar, not robust: {x.corridor_id}"
                )
        if best_sales.get(b):  # [D77] shown beside the pick: picks are chosen by new reach, not sales
            ids.setdefault(best_sales[b], "best projected sales (main reading)")
        if rej:
            ids.setdefault(rej["candidate_id"], f"rejection: {rej['check_failed']}")
        missing = [(b, cid, role) for cid, role in ids.items()
                   if not ((review["brand"] == b) & (review["candidate_id"] == cid)).any()]  # fmt: skip
        if missing:  # reserve and rejection sites get the same desk review as the finalists
            from coffee.scenarios.field import review_rows

            extra = review_rows(
                con, pd.DataFrame(missing, columns=["brand", "candidate_id", "why"])
            )
            review = pd.concat([review, extra], ignore_index=True)
            added.append(extra)
        for cid, role in ids.items():
            c = _card(b, cid, role, cp, rk, g, surv, suit, sales, review, sv, ctype)
            c["main_reading"] = cid == main.get(b)  # [D73] the pick the memo leads with
            c["best_sales_main"] = cid == best_sales.get(b)  # [D77]
            c["cannibalized_share_d73"] = (_num(sales_d73, cid, b, "cannibalized_share_p50")
                                           if sales_d73 is not None and "cannibalized_share_p50" in sales_d73 else None)
            c["new_jobs_10min_d73"] = (float(reach.loc[(b, cid), "new_jobs_d73"])
                                       if reach is not None and (b, cid) in reach.index else None)  # fmt: skip
            for q in ("p10", "p50", "p90"):
                c[f"net_sales_{q}_d73"] = _num(sales_d73, cid, b, f"net_{q}") if sales_d73 is not None else None
            c["m_sales_d73"] = "proj_sales_d73.net_p10/p50/p90"
            cards.append(c)
    if added:
        from coffee.scenarios.cards import field_site_lines

        con.register("_f", review)
        con.execute("CREATE OR REPLACE TABLE desk_site_review AS SELECT * FROM _f")
        con.unregister("_f")
        path = ROOT / "reports" / "05_field.md"
        lines = ["## Added at assembly (near-miss, reserve and rejection sites)", ""]
        for x in pd.concat(added, ignore_index=True).itertuples():
            lines += field_site_lines(x)
        text = path.read_text(encoding="utf-8").split("## Added at assembly")[0].rstrip("\n")
        path.write_text(text + "\n\n" + "\n".join(lines), encoding="utf-8", newline="\n")
    out["strategy"] = _strategy(con)
    out["model_status"] = _model_status(suit, surv)
    mart = pd.DataFrame(cards)
    con.register("_m", mart)
    con.execute("CREATE OR REPLACE TABLE mart_candidate_card AS SELECT * FROM _m")
    con.unregister("_m")
    from coffee.export.extracts import site_labels
    from coffee.scenarios.cards import decision_report

    decision_report(out, mart, run_id, site_labels(con).to_dict())  # [D79] sites by name
    return {"cards": int(len(mart)), **{b: {"shortlisted": out[b]["shortlist_count"], "pick": out[b]["pick"],
                                            "closest_not_robust": [x["corridor_id"] for x in out[b]["closest_not_robust"]],
                                            "jobs_concentration": out[b]["jobs_concentration"]}
                                        for b in ("Dunkin", "Starbucks")}}  # fmt: skip


def _strategy(con) -> dict | None:
    """[D69] The post hoc per-strategy labels and the job-block set-aside, if the step has run."""
    have = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    if not {"opt_strategy_robust", "diag_rank_set_aside", "diag_job_block"} <= have:
        return None
    sr = con.execute("SELECT * FROM opt_strategy_robust WHERE label = 'robust'").df()
    rs = con.execute("SELECT * FROM diag_rank_set_aside").df()
    blk = con.execute("SELECT COUNT(*), SUM(jobs) FROM diag_job_block").fetchall()[0]
    out = {"flagged_blocks": int(blk[0]), "flagged_jobs": float(blk[1] or 0)}
    for b in ("Dunkin", "Starbucks"):
        s, r = sr[sr["brand"] == b], rs[rs["brand"] == b]
        pick = r.loc[r["rank_all"].idxmin()]
        out[b] = {"robust_all": [(float(x.alpha), x.corridor_id) for x in s[s["jobs"] == "all blocks"].itertuples()],
                  "robust_set_aside": [(float(x.alpha), x.corridor_id) for x in s[s["jobs"] == "flagged blocks set aside"].itertuples()],
                  "robust_d73": [(float(x.alpha), x.corridor_id) for x in s[s["jobs"] == "likely administrative set aside"].itertuples()],
                  "main_pick": r.loc[r["rank_d73"].idxmin(), "candidate_id"] if "rank_d73" in r else None,
                  "main_pick_corridor": r.loc[r["rank_d73"].idxmin(), "corridor_id"] if "rank_d73" in r else None,
                  "pick_rank_d73": int(pick["rank_d73"]) if "rank_d73" in r else None,
                  "pick": pick["candidate_id"], "pick_rank_set_aside": int(pick["rank_set_aside"]),
                  "leader_set_aside": r.loc[r["rank_set_aside"].idxmin(), "candidate_id"],
                  "leader_set_aside_corridor": r.loc[r["rank_set_aside"].idxmin(), "corridor_id"]}  # fmt: skip
    return out


def _model_status(suit: pd.DataFrame, surv: pd.DataFrame) -> dict:
    """[D70] Status of the models whose outputs sit on the cards."""
    st = {}
    for b in ("Dunkin", "Starbucks"):
        s = suit.loc[suit["brand"] == b, "status"] if "status" in suit else pd.Series(dtype=str)
        v = surv.loc[surv["brand"] == b, "status"] if "status" in surv else pd.Series(dtype=str)
        st[b] = {"suitability": s.iloc[0] if len(s) else "kept", "survival": v.iloc[0] if len(v) else "kept"}
    return st


def _num(df, cid, brand, col):
    m = df[(df["candidate_id"] == cid) & (df["brand"] == brand)]
    return float(m[col].iloc[0]) if len(m) and pd.notna(m[col].iloc[0]) else None


def _card(b, cid, role, cp, rk, g, surv, suit, sales, review, sv, ctype) -> dict:
    p = cp.set_index("candidate_id").loc[cid]
    rv = review[(review["candidate_id"] == cid) & (review["brand"] == b)]
    s = sv.set_index("candidate_id").loc[cid]

    def gv(metric, w):
        return (
            float(g.loc[cid, (metric, w)]) if cid in g.index and (metric, w) in g.columns else None
        )

    return {
        "brand": b, "candidate_id": cid, "role": role, "corridor_id": p["corridor_id"],
        "corridor_type": (ctype.set_index("corridor_id")["corridor_type"].get(p["corridor_id"])),
        "street": p["street"], "status": p["status"],
        "new_residents_10min_modeled": gv("new", "pop"), "m_new_residents": "cand_gain.new[pop]",
        "new_jobs_10min_modeled": gv("new", "jobs"), "m_new_jobs": "cand_gain.new[jobs]",
        "neither_residents_modeled": gv("neither", "pop"), "m_neither": "cand_gain.neither[pop]",
        "rival_only_residents_modeled": gv("rival_only", "pop"), "m_rival_only": "cand_gain.rival_only[pop]",
        "new_residents_now_modeled": gv("new", "pop_now"), "m_new_now": "cand_gain.new[pop_now]",
        "score_a50_modeled": _num(rk, cid, b, "score_a50"), "m_score": "cand_rank.score_a50",
        "survival_3y_modeled": _num(surv, cid, b, "s3_modeled"), "m_s3": "pred_survival.s3_modeled",
        "survival_5y_modeled": _num(surv, cid, b, "s5_modeled"), "m_s5": "pred_survival.s5_modeled",
        "suitability_pct_modeled": _num(suit, cid, b, "suitability_pct"), "m_suit": "pred_suitability.suitability_pct",
        "net_sales_p10_projected": _num(sales, cid, b, "net_p10"),
        "net_sales_p50_projected": _num(sales, cid, b, "net_p50"),
        "net_sales_p90_projected": _num(sales, cid, b, "net_p90"), "m_sales": "proj_sales.net_p10/p50/p90",
        "sales_unit": (sales.loc[sales["brand"] == b, "unit"].iloc[0] if (sales["brand"] == b).any() else None),
        "straight_people_800m": float(s["straight_people"]), "walk_people_10min": float(s["walk_people"]),
        "m_h3": "assemble.straight_vs_walk",
        "field_entrance": rv["entrance"].iloc[0] if len(rv) else None,
        "field_barriers": rv["barriers"].iloc[0] if len(rv) else None,
        "field_nearby_cafes": rv["nearby_cafes"].iloc[0] if len(rv) else None,
        "field_zoning": rv["zoning"].iloc[0] if len(rv) else p["zoning"],
        "field_availability": "not observable at a desk (no site visit, D51)",
        "m_field": "desk_site_review",
        "provenance": "decided by the automated process, not human-reviewed (D51); desk check, no site visit",
    }  # fmt: skip
