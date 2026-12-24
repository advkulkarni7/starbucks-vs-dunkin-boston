# Phase 2 task 9: competitor layer

Run `r20261224T083844Z`. The coffee-first mapping (D53) was **decided by the automated process, not human-reviewed (D51)**. Counts are **observed** listings in Overture (release 2026-12-16.0, Boston plus 4 km) and OSM (`amenity=cafe` in the Boston area). Dunkin' and Starbucks are the subject and are left out. A missing brand never means independent.

## Candidates by class and source

| Class | Source | Candidates |
| --- | --- | ---: |
| coffee_first | S02 | 462 |
| coffee_first | S11 | 213 |
| comparison | S02 | 1081 |
| comparison | S11 | 212 |
| excluded | S02 | 373 |
| excluded | S11 | 62 |
| lead | S02 | 500 |

Overture categories behind each class (10 or more places):

| Class | Overture category | Places |
| --- | --- | ---: |
| coffee_first | coffee_shop | 398 |
| coffee_first | cafe | 61 |
| comparison | bakery | 465 |
| comparison | cafe | 426 |
| comparison | bagel_shop | 68 |
| comparison | donut_shop | 49 |
| comparison | tea_room | 40 |
| comparison | coffee_shop | 22 |
| excluded | bubble_tea_shop | 119 |
| excluded | smoothie_juice_bar | 111 |
| excluded | dessert_shop | 82 |
| excluded | cafeteria | 59 |
| lead | restaurant | 128 |
| lead | american_restaurant | 29 |
| lead | pizza_restaurant | 22 |
| lead | chinese_restaurant | 22 |
| lead | italian_restaurant | 18 |
| lead | sandwich_shop | 18 |
| lead | thai_restaurant | 14 |
| lead | bar | 10 |
| lead | breakfast_and_brunch_restaurant | 10 |

## The layer (`comp_place`, one row per place, EPSG:26986)

| Class | In Boston | Active | Places |
| --- | --- | --- | ---: |
| coffee_first | False | False | 10 |
| coffee_first | False | True | 211 |
| coffee_first | True | False | 14 |
| coffee_first | True | True | 283 |
| comparison | False | False | 18 |
| comparison | False | True | 564 |
| comparison | True | False | 15 |
| comparison | True | True | 566 |

Active coffee-first places in Boston: 283 (87 confirmed by both Overture and OSM); within 4 km outside Boston: 211. Name-only leads (500) are not in the layer.

## Alias review

Seed aliases found (active places):

| Alias | Class | In Boston | Places |
| --- | --- | --- | ---: |
| blue_bottle | coffee_first | False | 3 |
| blue_bottle | coffee_first | True | 3 |
| caffe_nero | coffee_first | False | 9 |
| caffe_nero | coffee_first | True | 20 |
| flour | coffee_first | True | 1 |
| flour | comparison | False | 4 |
| flour | comparison | True | 8 |
| tatte | coffee_first | False | 2 |
| tatte | coffee_first | True | 1 |
| tatte | comparison | False | 9 |
| tatte | comparison | True | 12 |

Names repeated at three or more active coffee-first places with no alias (chains the seed list lacks; a candidate list for Phase 5, not a judgement of independence):

- pavement coffeehouse: 10
- blank street: 10
- peets tea: 7
- peets: 7
- george howell: 6
- well house: 6
- marylous: 5
- break: 4
- allegro: 4
- seattles best: 4
- kohi: 4
- jaho roaster wine bar: 4
- ps gourmet: 3
- flat black: 3
- wfm bar: 3
- fuel america: 3
- barismo: 3
- red barn roasters: 3
- gracenote: 3
- revival kitchen: 3

## First audit: the mapping before its D53 revision (20 included, 20 excluded)

**Verdicts decided by the automated process, not human-reviewed (D51)**, written from each listing's name, category and tags and general knowledge, with no visit or web check, before the key was opened. The mapping's author and the auditor are the same system, so this measures consistency, not independent validity.

- Included places the verdict calls coffee-first: 10 of 17 sure verdicts.
- Excluded places the verdict calls not coffee-first: 17 of 18.
- Unsure: 5.

Disagreements:

| Line | Side | Name | Category | Verdict | Reason |
| --- | --- | --- | --- | --- | --- |
| CA-08 | included | Cafe Fleuri | cafe | no | a hotel brunch restaurant named café |
| CA-14 | included | Au Bon Pain | cafe | no | Au Bon Pain is a bakery-café chain built on sandwiches (comparison set) |
| CA-15 | included | Rebecca's Cafe | cafe | no | Rebecca's Cafe is a sandwich café chain; coffee is a side line |
| CA-22 | included | Argo Tea | coffee_shop | no | Argo Tea is tea-first (comparison set) |
| CA-23 | included | Rebecca's Cafe | cafe | no | Rebecca's Cafe is a sandwich café chain; coffee is a side line |
| CA-28 | excluded | WFM Coffee Bar | grocery_store | yes | a coffee bar counter inside a grocery store |
| CA-31 | included | Madame Tea | cafe | no | a tea shop by name |
| CA-39 | included | Eat Your Coffee | coffee_shop | no | 'Eat Your Coffee' makes coffee snack bars; not a shop (moderate confidence) |

## Second audit: the revised mapping, a fresh sample (20 included, 20 excluded)

**Verdicts decided by the automated process, not human-reviewed (D51)**, written from each listing's name, category and tags and general knowledge, with no visit or web check, before the key was opened. The mapping's author and the auditor are the same system, so this measures consistency, not independent validity.

- Included places the verdict calls coffee-first: 16 of 18 sure verdicts.
- Excluded places the verdict calls not coffee-first: 14 of 16.
- Unsure: 6.

Disagreements:

| Line | Side | Name | Category | Verdict | Reason |
| --- | --- | --- | --- | --- | --- |
| CA-01 | included | Juicygreens | cafe | no | a juice bar that also serves coffee |
| CA-11 | included | Capital One ATM | coffee_shop | no | a bank ATM listing, not a café |
| CA-18 | excluded | Caffe dello Sport | cafe | yes | an Italian espresso café (moderate confidence) |
| CA-34 | excluded | WFM Coffee Bar | grocery_store | yes | a coffee bar counter inside a grocery store |
