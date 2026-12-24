# Phase 2 task 11: inventory quality checks

Run `r20261224T084739Z`. Every call behind these counts after 24 Dec 2026 was **decided by the automated process, not human-reviewed (D51)**; labels from reviews 4-6 were drafted by the automated process and confirmed by the user. Counts are **observed** records and outlets.

## Waterfall: license hits to qualified street outlets

| Step | Dunkin' | Starbucks |
| --- | ---: | ---: |
| License hits (substring set, S01) | 109 | 44 |
| less: Logan counters (travel view) | 13 | 8 |
| less: controlled campus or host | 5 | 3 |
| less: unresolved (hospital, mobile, no coordinates) | 4 | 2 |
| less: not operating (temporarily closed or disputed) | 0 | 0 |
| less: under boundary or shore review | 0 | 0 |
| less: counters inside a public host (secondary set) | 22 | 7 |
| Qualified street outlets (primary set) | 65 | 24 |

The steps sum: yes. The portal word search finds Dunkin 107 of 109; Starbucks 42 of 44 (the substring rule adds the slash-joined venue names). The qualified street outlets still need Phase 3 snapping; secondary counters keep host hours.

## Every source record has one disposition

884 records, 0 without a disposition.

| Disposition | S01 | S02 | S11 |
| --- | ---: | ---: | ---: |
| Logan terminal-level evidence (no counter named) | 0 | 15 | 19 |
| context: outside Boston (cross-border, D44) | 0 | 189 | 163 |
| evidence only: duplicate listing | 0 | 2 | 1 |
| evidence only: listed_closed (listed_closed) | 0 | 11 | 1 |
| evidence only: listed_open (corroborated) | 0 | 8 | 9 |
| evidence only: listed_open (other_license_at_address) | 0 | 22 | 7 |
| evidence only: listed_open (single_source) | 0 | 26 | 0 |
| evidence only: operating (other_license_at_address) | 0 | 5 | 4 |
| evidence only: unknown (corroborated) | 0 | 2 | 2 |
| evidence only: unknown (other_license_at_address) | 0 | 8 | 2 |
| evidence only: unknown (single_source) | 0 | 19 | 4 |
| licensed outlet: controlled_campus | 6 | 0 | 0 |
| licensed outlet: controlled_campus, temporarily_closed | 2 | 0 | 0 |
| licensed outlet: primary | 89 | 0 | 0 |
| licensed outlet: secondary | 29 | 0 | 0 |
| licensed outlet: travel_view | 21 | 0 | 0 |
| licensed outlet: unresolved | 6 | 0 | 0 |
| linked to a licensed outlet (controlled_campus) | 0 | 4 | 3 |
| linked to a licensed outlet (primary) | 0 | 81 | 63 |
| linked to a licensed outlet (secondary) | 0 | 27 | 21 |
| linked to a licensed outlet (travel_view) | 0 | 1 | 0 |
| linked to a licensed outlet (unresolved) | 0 | 4 | 1 |
| unconfirmed duplicate of a licensed outlet (D52) | 0 | 4 | 3 |

## Source overlap (outlets by the sources that list them)

| Sources | Brand | Outlets |
| --- | --- | ---: |
| S01 | Dunkin | 22 |
| S01 | Starbucks | 12 |
| S01+S02 | Dunkin | 21 |
| S01+S02 | Starbucks | 12 |
| S01+S02+S11 | Dunkin | 62 |
| S01+S02+S11 | Starbucks | 17 |
| S01+S11 | Dunkin | 4 |
| S01+S11 | Starbucks | 3 |
| S02 | Dunkin | 40 |
| S02 | Starbucks | 36 |
| S02+S11 | Dunkin | 8 |
| S02+S11 | Starbucks | 16 |
| S11 | Dunkin | 3 |
| S11 | Starbucks | 1 |

Overture and OSM are treated as independent listings; a source that republishes another would not be (playbook 4.3).

## Unresolved outlets in Boston by neighborhood

| Neighborhood | Licensed | Evidence only |
| --- | ---: | ---: |
| Allston | 1 | 3 |
| Back Bay | 0 | 7 |
| Beacon Hill | 0 | 2 |
| Brighton | 1 | 6 |
| Charlestown | 0 | 3 |
| Dorchester | 0 | 6 |
| Downtown | 0 | 22 |
| East Boston | 0 | 6 |
| Fenway | 0 | 7 |
| Hyde Park | 0 | 1 |
| Jamaica Plain | 0 | 2 |
| Longwood | 2 | 2 |
| Mattapan | 0 | 2 |
| Mission Hill | 0 | 1 |
| Roslindale | 0 | 1 |
| Roxbury | 0 | 3 |
| South Boston | 0 | 4 |
| South Boston Waterfront | 0 | 4 |
| South End | 1 | 1 |
| West End | 0 | 2 |
| West Roxbury | 0 | 3 |

## Sensitivity: plausible unresolved outlets included

| Brand | Primary set | Primary + secondary | Plausible evidence-only | Licensed but unresolved | Primary + secondary + both |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dunkin | 65 | 87 | 19 | 4 | 110 |
| Starbucks | 24 | 31 | 25 | 1 | 57 |

Plausible evidence-only means corroborated by Overture and OSM, or an active food license under another name at the address; listed-closed and duplicate listings are left out. Phase 5 reports how recommendations move when these are added.

Matching accuracy is in `models/matching/model_card.md` (frozen test set; rule baseline F1 0.952, logistic regression 0.955, statistically indistinguishable) and the blind audit in `reports/02_blind_audit.md` (40/40 agreement with automated labels). Sample accuracy cannot establish that the directory is complete (playbook 4.3).
