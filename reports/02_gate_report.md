# Phase 2 gate report: Store inventory, matching model and store history

Prepared 24 Dec 2026.

**Provenance [D51]:**
- From 24 Dec 2026 every review, label and adjudication call, including this gate's checks and the tag, was **decided by the automated process, not human-reviewed**.
- Labels from reviews 4 to 6 were drafted by the automated process and confirmed by the user before D51, and keep that provenance.
- Accuracy figures that rest on automated labels are agreement with automated labels.

## Gate checklist

| Gate item | Status | Evidence |
| --- | --- | --- |
| Every included outlet has a decision and a plausible public entrance | **Met** | See note 1. |
| Matching precision, recall and F1 reported on held-out labeled pairs, against the rule baseline | **Met** | See note 2. |
| Store-history coverage recorded and the survival go or no-go confirmed: at least 50 real closures among observed openings, lower "same business" count [D34, D39] | **Met (go)** | See note 3. |
| Every source record has a disposition in the waterfall | **Met** | 884 of 884 records have exactly one disposition (`idn_disposition`). The waterfall sums. `reports/02_inventory.md` |

1. **Outlets and entrances.**
   - 118 outlets are included: 89 primary (street) and 29 secondary (a counter in a public host).
   - All 118 have an access tier and an operating status, and every one has an entrance within 60 m inside Boston.
   - The entrances are a **desk check**: 14 from OSM entrance tags, 113 from the parcel frontage facing the street, and 4 set-back points. QGIS review 8 was replaced under D51.
   - `reports/02_outlets.md`, `reports/02_entrances.md`
2. **Matching accuracy** on the frozen 60-pair test set (40 sure non-Logan pairs):

   | Model | Precision | Recall | F1 |
   | --- | ---: | ---: | ---: |
   | Rule baseline | 1.000 | 0.909 | 0.952 |
   | Logistic regression | 0.955 | 0.955 | 0.955 |
   | Splink | — | — | 0.731 |

   - The logistic regression is kept but is statistically indistinguishable from the rule (in paired resamples it scores higher 53%, tied 12%, lower 35%). Under D46 it only orders review 6.
   - The test labels were AI-drafted and user-confirmed.
   - The blind audit of the rule's links agrees on 40 of 40 (95% interval 91–100%). That is agreement with automated labels, and the labeler is the rule's author.
   - `models/matching/model_card.md`, `reports/02_blind_audit.md`
3. **Store history.**
   - 563 coffee-first licenses form 487 lives (split reading) and 464 (joined reading).
   - Real closures among observed openings: split 100, joined 87. The lower count, **87**, is at least 50, so **go**.
   - Brand closures are few (Dunkin' 13, Starbucks 10), so the survival model rests mostly on other coffee-first stores.
   - D54 keeps the bulk administrative "HE_NotReq" stamps out of the evidence.
   - `reports/02_store_history.md`

## Questions answered

- **Logan (counter count).** Massport's current maps list 20 counters: 13 Dunkin' and 7 Starbucks.
  - 5 are pre-security: Dunkin' at Terminal A Arrivals, near Terminal B door B211, at Terminal C Arrivals and at Terminal E Level 1, plus the pre-security Starbucks in Terminal B.
  - There are 21 active licenses; the extra one is a Starbucks at 45 Transportation Way that no Massport map shows.
  - None is a neighborhood walk-up, so all stay in the travel view.
  - `reports/02_case_logan.md`
- **North Station / West End.** Two Dunkin' counters on the public station concourse, not in the arena. Both are secondary and open at 6 a.m. on weekdays. Whether both still operate is unverified (a 2019 source). `reports/02_case_north_station.md`
- **Longwood (access status).**

  | Counter | Tier |
  | --- | --- |
  | Longwood Galleria Dunkin' | secondary (opens 6:30 a.m. via the mall) |
  | Children's Hospital Starbucks | controlled campus (badge rules) |
  | Starbucks Bike | unresolved |
  | BIDMC counters | unresolved (hours not stated) |

  `reports/02_case_longwood.md`
- **H1 (records to outlets).**
  - The 153 license hits are 153 licensed counters; the portal search finds 149.
  - 532 in-scope records resolve into 259 outlets: 153 licensed and 106 evidence-only candidates.
  - Qualified street outlets: **65 Dunkin', 24 Starbucks** (observed). With the secondary set: 87 Dunkin', 31 Starbucks.
  - `reports/02_inventory.md`

## Commands run

```powershell
conda activate coffee
python -m coffee inventory --config config/boston.json --steps normalize,evidence,locators,geography,pairs,parcels,decisions
python -m coffee inventory --config config/boston.json --steps logan,resolve,cases,entrances,competitors,history,qa
python -m pytest
python -m pytest -m network
ruff check .
```

The match step was last run before D47's retrain (run `r20261224T070918Z`). After the D48 relabel, the D50 parser change and D51, it was deliberately not rerun: there was no retrain and no new evaluation.

## Exact row counts

| Table | Rows |
| --- | ---: |
| idn_record | 884 |
| idn_pair / idn_decision | 1,064 |
| lbl_pair (reviews 4 and 5) | 150 |
| dim_outlet | 259 |
| dim_venue | 228 |
| dim_entrance | 131 |
| bridge_outlet_evidence | 532 |
| idn_disposition | 884 |
| comp_candidate | 2,903 |
| comp_place | 1,681 |
| fact_store_history (both readings) | 951 |
| geo_logan_terminal | 6 |
| geo_campus_parcel | 589 |

Link decisions:

| Decision | Pairs |
| --- | ---: |
| auto-accept | 195 |
| auto-reject | 417 |
| labeled match | 128 |
| labeled non_match | 176 |
| labeled unsure | 148 |

The labeled pairs come from reviews 4 to 7 and the short checklist.

## Test results

- `python -m pytest`: 231 passed (offline).
- `python -m pytest -m network`: 5 passed.
- `ruff check .`: clean.

## Exceptions

- No exception is open.
- EX0014 and EX0016 (the blank full review 3 checklist) were resolved as superseded: D45 deferred it, and under D51 and D52 the short checklist was answered by desk checks.

## Data lineage

| Source | Stage | Result |
| --- | --- | --- |
| S01 licenses | `stg_license_norm` | `obs_license` |
| S02 Overture | evidence | `obs_overture` |
| S11 OSM | evidence | `obs_osm` |
| all three | `geo_observation` (S08, S16), `idn_record` | `idn_pair` |
| | S12 parcels | `geo_record_parcel`, `geo_campus_parcel` (S32, S34) |
| | D46 rule, reviews 4–7 and the short checklist | `idn_decision` |
| | D52, plus `config/overrides/outlet_calls.csv` | `dim_outlet`, `dim_venue`, `bridge_outlet_evidence` |
| | OSM entrances and parcels | `dim_entrance` |

- **Competitor layer:** S02 and S11 → `comp_candidate` → `comp_place` (D53).
- **Store history:** N01 → `stg_inspection` → `fact_store_history` (D34, D39, D54).
- **Desk evidence** (web pages read 24 Dec 2026) is quoted with its URLs and dates in the case notes. The working notes are in `data/interim/case_evidence/` (not committed).

## Decisions taken in Phase 2

- D39 to D50: as logged during the reviews.
- D51: the automated process decides.
- D52: outlet resolution.
- D53: coffee-first mapping.
- D54: store-history evidence.

## Open items for the user (none blocks the gate)

1. **Massport feed.**
   - The Logan counts use Massport's public JSON map feed. Its HTML pages show a bot check, which was not bypassed.
   - Massport's terms were not reviewed. Only the 38 brand rows were kept, and nothing re-fetches the feed.
   - You may want to confirm this source is acceptable.
2. **Locator checks were not possible.** The Starbucks terms bar automated access, and the Dunkin' terms page could not be read. Brand presence without a license stays "evidence only" (106 candidates). The task 11 sensitivity check shows the effect.
3. **D50 versus labels.** Three review 6 pairs labeled unsure (R6-008, R6-059, R6-082) would now be auto-accepted by the rule; their labels stand (D46).
4. **Same-system checks.** The blind audit, the competitor audits and all D51 calls were made by the same system that wrote the rules. They measure consistency, not independent validity.

## Erratum (D70, 24 Dec 2026, after the `phase-2` tag)

Decided by the automated process, not human-reviewed (D51). The v1 review added a margin to every keep rule (D70): a
model is kept only if it beats its baseline in at least 80% of 4,000 paired bootstrap resamples of its
test set. On the 40 sure, non-Logan test pairs, the logistic matching model (F1 0.955) beats the
name-plus-75 m rule (F1 0.952) in **53.3%** of resamples (tied 12.6%, lower 34.1%). It is now
**tied, context only**, not kept. Nothing downstream moves: under D46 the rule decides links, and the
review 6 lines were each decided on their own evidence. Run `r20261224T202657Z`
(`models --steps matching_margin`); card: `models/matching/model_card.md`. Phase 2 was not rerun.
