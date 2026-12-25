# Tableau Public dashboard: build spec (10 views in 6 chapters)

Written by the automated process, not human-reviewed (D51). **Built (D75):** [`boston_coffee_run.twbx`](boston_coffee_run.twbx) implements this spec as a Tableau story in 6 chapters (seventeen sheets, 6 dashboards), written from `public_data/` by `python -m coffee export --steps tableau` and checked in Tableau Desktop; screenshots are in [`screens/`](screens/). It opens in Tableau Desktop and the free Tableau Public app with the CSVs packed inside. The design rules below hold, on a plain white page (the author asked for light only). Differences from the spec are listed at the end.

## Design rules (docs/plan.md, Phase 6)

<!-- settings -->
- Cream background `#fbf7ee`, charcoal text `#2b2b2b`, muted text `#6b6b6b`, grid `#e4dfd2`.
- Dunkin' = orange `#d9731f` **circles**; Starbucks = green `#0b6236` **squares**; both = purple
  `#7048c8` with a diagonal pattern; neither = gray `#9a9a9a`; unknown = a hatch. The three hues pass
  the dataviz validator on the cream surface (lightness band, chroma, protan separation 14.9,
  normal-vision separation 28.8, contrast at least 3:1). Shapes and text labels carry meaning, so the
  views still work in grayscale.
<!-- /settings -->
- **Tooltip on every metric:** `metric_id`, numerator, denominator, `scenario`, `source_dates` and
  `label` (observed, modeled, projected). Where a file has no numerator or denominator, the tooltip
  says "n/a", never 0.
- Missing data shows as missing (empty marks, a "no data" label), never as zero.
- Default view: 10 minutes, street entrances only (primary set), 2020 residents.
- Only `public_data/` is a data source. Its column meanings are in `docs/data_dictionary.md` and its
  credits in `public_data/ATTRIBUTION.md` (OpenStreetMap data stay under the ODbL).

## Chapter 1. Decision

**View 1, Executive decision: where should each brand scout first?**
- Data: `decision_corridors.csv` (cards), `candidates.csv` (map points).
- Marks: map of candidate points (brand shape and color), the near-miss corridors labeled; a
  dot plot of top-three runs against the 63-of-90 bar (preview: `06_robustness.png`); evidence cards
  as a text table (role, gains, survival, suitability, projected sales P10–P50–P90, zoning, field
  notes).
- Interaction: brand toggle; objective toggle (access, projected sales, commuter) switching the
  card set; click a corridor to filter the cards.
- Headline text (from `reports/06_memo.md`): no corridor is robust for either brand; both
  base-setting picks are on zoning hold.

## Chapter 2. Compare

**View 2, From license to door: which outlets count?**
- Data: `outlet_waterfall.csv`.
- Marks: waterfall per brand (steps from license hits to qualified street entrances), plus a
  completeness bar per step.
- Interaction: raw against reviewed layers (step filter).

**View 3, Who has the shorter walk?**
- Data: `access_by_neighborhood.csv`, `coverage_curves.csv` (preview: `06_coverage.png`).
- Marks: four-group stacked bars by neighborhood (Dunkin' only, Starbucks only, both, neither,
  unknown, a 2px surface gap between segments); coverage curves (minutes 1 to 20); dumbbells of
  Dunkin' against Starbucks share per neighborhood.
- Interaction: 5, 10 or 15 minutes; 2020 residents, modeled current residents or jobs; venue set
  (street only, or street plus secondary).

**View 4, Does size explain the lead?**
- Data: `equal_footprint.csv` (the `q2_lead_*`, `q2_extra_stores_*` and `q2_placement_*` metrics).
- Marks: lead split bar (extra stores against placement); remove-one-outlet bars from the cross-check
  (`reports/06_export.md`).
- Interaction: weight (residents, jobs).

## Chapter 3. Commute

**View 5, Coffee on the way: who can stop on the way to the T?**
- Data: `signature_detour.csv`.
- Marks: detour curve (share of eligible residents by extra seconds allowed) per brand; the Phase 3 showcase route as an image (`reports/figures/03_*.png`).
- Interaction: venue set; weight.

## Chapter 4. Predict

**View 6, Foot traffic and survival**
- Data: `survival_curves.csv` (Kaplan-Meier by category, observed openings only). Foot-traffic
  segments are not exported: the segment table (`rows_pred_foot_traffic` in `report_metric`) is too
  large for the repository, so the view shows the model's validation from `model_validation.csv`
  and links the model card; a builder can export segments for a map with the same columns.
- Marks: step lines of survival by category; a validation table.
- Interaction: category.

**View 7, Projections: what could a site sell, and which corridors grow?**
- Data: `sales_finalists.csv` (preview: `06_sales_ranges.png`), `growth_corridors.csv`.
- Marks: P10–P50–P90 interval per site, Starbucks in USD and Dunkin' as an index in **separate
  panels** (no shared axis); growth intervals per corridor.
- Interaction: brand; the assumption ranges are listed beside the chart (from `reports/05_sales.md`),
  not editable (the Monte Carlo is precomputed).

## Chapter 5. Expand

**View 8, Find the next corridor: which anchor adds the most?**
- Data: `candidates.csv`.
- Marks: Pareto scatter of new residents against new jobs (frontier highlighted); stacked gains;
  corridor type as a text label.
- Interaction: pick a candidate to see its card.

**View 9, Pick two sites: which pair works best together?**
- Data: `pair_partners.csv`.
- Marks: for a locked first site, its best partner's union score against the naive partner's.
- Interaction: lock the first site (a parameter over the top sites per brand in the file).

## Chapter 6. Verify

**View 10, Can we trust this? What would change the answer?**
- Data: `rank_heatmap.csv`, `model_validation.csv`, `source_dates.csv`, `field_desk_review.csv`.
- Marks: heatmap of corridor rank over the 90 runs per resident baseline; validation table; source
  dates; desk review notes (labeled "desk check, decided by the automated process, not human-reviewed").
- Interaction: filter failures; flip the main assumption (alpha 1 against alpha 0).

## Differences in the Tableau build (D75)

- Brands are told apart by color and labels: every mark is a filled circle or bar, and the subtitles name the colors (Dunkin' orange, Starbucks green, both purple).
- Brand, resident baseline, venue set, walk time and job reading are workbook parameters (one control serves every sheet on a dashboard); the main job reading (D73) is the default.
- View 1 plots D27 counts under the chosen job reading (`robust_readings.csv`) for corridors in the top three in at least 10 of 90 runs, with the 63-run bar as a reference line; the map shows the cards' sites (`decision_corridors.csv` carries their frontage points). The objective toggle is not built (the exported cards are one set).
- View 2 shows outlets per step for each brand on one shared scale; no completeness bar was exported.
- View 4 shows the lead split; the remove-one-outlet bars stay in `reports/06_export.md`.
- View 6 shows each model's bootstrap margin (D70, `model_status.csv`) with the 80% keep line.
- View 7 ranks sites under the main job reading (D73, `sales_set_aside.csv`); Starbucks in USD, Dunkin' as an index, in separate sheets; growth to 2030 sits with View 8 on the Expand dashboard.
- View 9 lists each top site's best partner and the next-best single site (corridor names added to `pair_partners.csv`).
- View 10 shows top-three runs per weighting under the chosen job reading (D69, `strategy_robust.csv`) and the flagged job blocks by floor-area density (D73); source dates and desk notes stay in their CSVs.

## Changes after the author's Tableau review (D76, D77)

- Every view follows one job reading, the main reading by default: the decision cards (near misses, new jobs, sales), the Expand view (frontier, pairs, growth corridors) and the Verify view.
- Each brand's best projected-sales site sits beside its pick on the cards, with a sentence on why picks are chosen by new reach, not sales.
- The sales panels draw the average-store line ($2.41M for Starbucks, 100 for the Dunkin' index) and a plain caveat; the sales model itself was corrected (D76).
- Plain words: no decision or source codes and no site IDs in titles, text, controls or tooltips; sites on one corridor are numbered west to east; the map shows numbers that match the cards.

## Differences in the web build (D71)

- View 1 adds the post hoc per-strategy panel (D69, `strategy_robust.csv`) and a job-block toggle; the
  objective toggle is not built, because the exported cards are the base-setting pick, the near misses and
  the rejection, not one card set per objective.
- View 2 shows no completeness bar: no completeness measure was exported.
- View 4 omits the remove-one-outlet bars (they live in `reports/06_export.md`, not in `public_data/`).
- View 6 shows each model's bootstrap margin (D70, `model_status.csv`) instead of a plain validation table.
- View 7 can set the flagged job blocks aside (D69, `sales_set_aside.csv`).
- View 10 adds the flagged job blocks (`job_blocks.csv`).

## Before publishing (the user's call)

1. Open `boston_coffee_run.twbx` in Tableau; publishing it to Tableau Public needs the author's own sign-in.
2. Run `python -m coffee export --steps trace,scrub` again; both must pass for the files used.
3. Publish only when the user says so (D51, D72); then fill the last resume bullet's "published" wording.
