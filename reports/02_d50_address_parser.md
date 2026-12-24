# D50: address parser, street spelling (change record)

24 Dec 2026. D50 spells out directional prefixes (E/East, N/North, S/South, W/West) unless a street type follows them (North St, E St keep the name), and ends the street at the first street type after the name: the venue, store or unit words after it are dropped (a directional suffix stays: Charles St S). A missing direction is never guessed (749 Broadway stays apart from 749 E Broadway). Raw strings are unchanged.

Commands: `python -m coffee inventory --config config/boston.json --steps normalize,evidence,locators,geography,pairs,parcels,decisions` (run `r20261224T075044Z`). The match step was **not** run: no retrain, no new evaluation. Before the rerun the identity tables were copied aside; this record compares the two states.

## What changed

| Item | Before | After |
| --- | --- | --- |
| Records | 884 | 884 |
| Candidate pairs (same pair ids) | 1064 | 1064 |
| License address keys changed |  | 0 |
| Records whose street changed |  | 75 |
| Pairs whose street comparison changed (all different to same) |  | 47 |
| Pairs whose house number, distance or rule match changed |  | 0 |
| Pairs the rule alone now auto-accepts instead of sending to review 6 |  | 27 |
| Auto-accept set (effective decisions) | 195 | 195, same pairs |
| Auto-reject set (effective decisions) | 417 | 417, same pairs |
| Review 7 (Logan) | 108 | 108 |
| Full review 3 checklist (optional, blank) | 286 lines (133 evidence-only) | 281 lines (128 evidence-only) |

Every one of the 27 pairs the rule would now accept already carries a human label, and D46 keeps labels: 22 from review 6 and 5 from reviews 4-5. 24 are labeled match. **Three are labeled unsure while the rule alone would accept them: R6-008 (749 E Broadway), R6-059 (11 W Broadway) and R6-082 (750 Washington St).** Their labels stand; they were unsure under the D48 recheck because another same-brand record lies within 75 m.

Because no auto-accept or auto-reject decision changed, the blind audit keeps its draw: the same 40 links, answer key SHA-256 `884f1b0dafb880c9310a5a6f39715ef7932deb305c6e104d66a4d79379fdd787`. Its distance column was removed at the user's request (it encodes the rule's own 75 m and 150 m thresholds); the points stay, for the map.

Effective decisions now (a human label wins, D46): {'auto_accept': 195, 'auto_reject': 417, 'labeled_match': 121, 'labeled_non_match': 162, 'labeled_unsure': 61, 'review_7': 108}. The rule alone over all 1,064 pairs: {'auto_accept': 241, 'auto_reject': 451, 'review_6': 244, 'review_7': 128}. Review 6 labels now count as labels in `idn_decision`; before this run its 194 pairs read `review_6`. The four batch 2 relabels under D48 (B2-13, B2-31, B2-35, B2-40: labeled match to labeled unsure) are the only other changes in effective decisions.

The stored model scores were computed on the pre-D50 features; the model card says so. The full review 3 checklist is blank and optional; it was rewritten with the new keys. Places at one address now share a line (4 Yawkey Way, 360 Huntington Ave, 100 Morrissey Blvd, 75-101 Federal St). Three places joined a license row's evidence: 8 Park Plz City Place (license row 992), 296 State St (row 2710) and 16 Kneeland St #18 (row 924).

## The 47 pairs whose street comparison changed

| Line | Label | Brand | Metres | Record A | Record B | Rule before | Rule after | Decision now | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1-10 | match | Dunkin | 0 | 16 KNEELAND | 16 Kneeland St, #18 | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| B1-12 | match | Dunkin | 25 | 535 Freeport | 545 Freeport St Stop Andshop | review_6 | review_6 | labeled_match | house numbers differ |
| B1-14 | non_match | Dunkin | 230 | 2489 Washington | 2360 Washington St MBTA | auto_reject | auto_reject | labeled_non_match | house numbers differ |
| B2-05 | match | Starbucks | 22 | 775 Commonwealth Ave. Campus Dining Services | 775 Commonwealth Avenue | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| B2-11 | unsure | Starbucks | 169 | 296 State | 296 State St Boston Long Wharf Marrio Tt | review_6 | review_6 | labeled_unsure | more than 75 m apart |
| B2-43 | unsure | Dunkin | 88 | 4 Yawkey Way, Fenway Park 3rd Base | 4 Yawkey Way | review_6 | review_6 | labeled_unsure | more than 75 m apart |
| R6-002 | match | Dunkin | 2 | 16 Kneeland St, #18 | 16 Kneeland Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-006 | match | Dunkin | 4 | 8 Park Plz City Place | 8 Park Plaza | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-008 | unsure | Starbucks | 4 | 749 E Broadway | 749 East Broadway | review_6 | auto_accept | labeled_unsure | **label unsure kept (D46); the rule alone would accept** |
| R6-011 | match | Dunkin | 7 | 2360 Washington | 2360 Washington St MBTA | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-023 | match | Dunkin | 6 | 37 S Huntington Ave Unit #2 | 37 South Huntington Avenue | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-031 | match | Dunkin | 12 | 209 NORTH HARVARD | 209 N Harvard St | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-035 | match | Dunkin | 8 | 214 N Beacon St | 214 North Beacon Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-037 | match | Dunkin | 9 | 509 Cambridge St 7-Eleven | 509 Cambridge Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-043 | match | Dunkin | 13 | 209 N Harvard St | 209;211 North Harvard Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-047 | match | Dunkin | 15 | 100 Morrissey Blvd | 100 Morrissey Blvd UMASS Boston | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-049 | match | Dunkin | 14 | 219 Cambridge St Speedway | 219 Cambridge Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-051 | match | Dunkin | 16 | 2360 Washington St MBTA | 2360 Washington Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-052 | match | Dunkin | 15 | 775 Commonwealth Ave Boston University | 775 Commonwealth Avenue | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-054 | match | Dunkin | 22 | 145 Dartmouth | 145 Dartmouth St Back Bay Train Station @ Commuter Line | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-059 | unsure | Dunkin | 18 | 11 W Broadway | 11 West Broadway | review_6 | auto_accept | labeled_unsure | **label unsure kept (D46); the rule alone would accept** |
| R6-061 | match | Dunkin | 29 | 219 Cambridge | 219 Cambridge St Speedway | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-072 | match | Starbucks | 34 | 63-65 Court St Steaming Kettle | 63-65 Court Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-073 | match | Starbucks | 36 | 8 N Market St | 8 North Market Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-074 | match | Dunkin | 34 | 330 Brookline Ave Beth Israel Deaconess Medical Center | 330 Brookline Avenue | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-075 | match | Dunkin | 37 | 457 Brookline Ave Deaconess Hospital | 457 Brookline Avenue | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-082 | unsure | Dunkin | 70 | 750 Washington | 750 Washington St NE Medical Ctr | review_6 | auto_accept | labeled_unsure | **label unsure kept (D46); the rule alone would accept** |
| R6-092 | match | Starbucks | 70 | 75-101 Federal St Federal St | 75-101 Federal Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| R6-096 | match | Dunkin | 109 | 8 Park | 8 Park Plz City Place | review_6 | review_6 | labeled_match | more than 75 m apart |
| R6-097 | unsure | Dunkin | 82 | 360 Huntington Ave | 360 Huntington Ave, Northeastern University | review_6 | review_6 | labeled_unsure | more than 75 m apart |
| R6-100 | unsure | Dunkin | 80 | 360 Huntington Ave, Northeastern University | 360 Huntington Avenue | review_6 | review_6 | labeled_unsure | more than 75 m apart |
| R6-115 | unsure | Dunkin | 54 | 11 W Broadway | 48 West Broadway | review_6 | review_6 | labeled_unsure | house numbers differ |
| R6-129 | unsure | Dunkin | 144 | 750 Washington St NE Medical Ctr | 750 Washington Street | review_6 | review_6 | labeled_unsure | more than 75 m apart |
| R6-139 | unsure | Starbucks | 170 | 296 State St | 296 State St Boston Long Wharf Marrio Tt | review_6 | review_6 | labeled_unsure | more than 75 m apart |
| R6-151 | non_match | Dunkin | 136 | 630 Washington | 750 Washington St NE Medical Ctr | review_6 | review_6 | labeled_non_match | house numbers differ |
| R6-185 | non_match | Dunkin | 145 | 750 Washington St NE Medical Ctr | 630 Washington Street | review_6 | review_6 | labeled_non_match | house numbers differ |
| T01 | match | Dunkin | 5 | 509 Cambridge | 509 Cambridge St 7-Eleven | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| T12 | match | Dunkin | 12 | 145 Dartmouth St Back Bay Train Station @ Commuter Line | 145 Dartmouth Street | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| T29 | match | Starbucks | 47 | 142 148 Brookline Ave Trilogy | 142-148 Brookline Avenue | review_6 | auto_accept | labeled_match | label kept (D46), agrees with the rule |
| T40 | non_match | Dunkin | 150 | 750 Washington St NE Medical Ctr | 630 Washington St. | review_6 | review_6 | labeled_non_match | house numbers differ |
| T47 | match | Starbucks | 100 | 140 Brookline | 142 148 Brookline Ave Trilogy | review_6 | review_6 | labeled_match | house numbers differ |
| (unlabeled) | - | Dunkin | 236 | 2493 Washington St | 2360 Washington St MBTA | auto_reject | auto_reject | auto_reject | house numbers differ |
| (unlabeled) | - | Starbucks | 297 | 1 CHARLES ST | 97 Charles St Charles St | auto_reject | auto_reject | auto_reject | house numbers differ |
| (unlabeled) | - | Starbucks | 270 | 84 State | 296 State St Boston Long Wharf Marrio Tt | auto_reject | auto_reject | auto_reject | house numbers differ |
| (unlabeled) | - | Dunkin | 187 | 330 HUNTINGTON | 360 Huntington Ave, Northeastern University | auto_reject | auto_reject | auto_reject | house numbers differ |
| (unlabeled) | - | Starbucks | 263 | 296 State St Boston Long Wharf Marrio Tt | 84 State St | auto_reject | auto_reject | auto_reject | house numbers differ |
| (unlabeled) | - | Dunkin | 191 | 1 Harborside Drive Terminal E Arrivals | 1 Harborside Drive | review_7 | review_7 | review_7 | Logan pair (gate rule decides) |

## Street fields that changed (75 records, 73 distinct addresses)

| Raw address | Street before | Street after | Records |
| --- | --- | --- | --- |
| 1 Harborside Drive Terminal E Arrivals | harborside drive terminal e arrivals | harborside dr | 1 |
| 1 Horizon Way Encore Casino | horizon way encore casino | horizon way | 1 |
| 100 1st Ave Building #39 Building #39 | 1st ave building 39 building 39 | 1st ave | 1 |
| 100 Cambridgeside Pl Cambridgeside | cambridgeside pl cambridgeside | cambridgeside pl | 1 |
| 100 Cambridgeside Place Cambridgeside Galler | cambridgeside place cambridgeside galler | cambridgeside pl | 1 |
| 100 Morrissey Blvd UMASS Boston | morrissey blvd umass boston | morrissey blvd | 1 |
| 100 Morrissey Blvd, University of Massachusetts Boston | morrissey blvd university of massachusetts boston | morrissey blvd | 1 |
| 1001 Cambridge St Shell | cambridge st shell | cambridge st | 1 |
| 11 W Broadway | w broadway | west broadway | 2 |
| 1100 Mass Ave Stop & Shop | mass ave stop and shop | mass ave | 1 |
| 12 Charles St S (City Place - Boston) | charles st s city place boston | charles south st | 1 |
| 14 McGrath Hwy, Twin City Plaza | mcgrath hwy twin city plz | mcgrath hwy | 1 |
| 142 148 Brookline Ave Trilogy | brookline ave trilogy | brookline ave | 1 |
| 145 Dartmouth St Back Bay Train Station @ Commuter Line | dartmouth st back bay train station at commuter line | dartmouth st | 1 |
| 147-151 Massachusetts Ave Mass Avenue At Havland | massachusetts ave mass avenue at havland | massachusetts ave | 1 |
| 150 Newport Ave Ext | newport ave ext | newport ave | 1 |
| 16 Kneeland St, #18 | kneeland st 18 | kneeland st | 1 |
| 160 Providence Hwy Stop And # In | providence hwy stop and in | providence hwy | 1 |
| 165 Newbury St (165 | newbury st 165 | newbury st | 1 |
| 1655 Beacon St Brookline-Washington S # Q | beacon st brookline washington sq | beacon st | 1 |
| 1660-1670 Soldiers Field Rd Brighton/ Soldiers Fld | soldiers field rd brighton soldiers fld | soldiers field rd | 1 |
| 171 Watertown Street, In Stop & Shop | watertown street in stop and shop | watertown st | 1 |
| 209 N Harvard St | n harvard st | north harvard st | 1 |
| 210 Boylston Street Chestnut Hill S/C | boylston street chestnut hill sc | boylston st | 1 |
| 211 Congress St (211 | congress st 211 | congress st | 1 |
| 214 N Beacon St | n beacon st | north beacon st | 1 |
| 219 Cambridge St Speedway | cambridge st speedway | cambridge st | 1 |
| 2360 Washington St MBTA | washington st mbta | washington st | 1 |
| 244 Needham St Brickstone Shops | needham st brickstone shops | needham st | 1 |
| 260 Elm St Davis Square Plz | elm st davis square plz | elm st | 1 |
| 268 Summer St Ste 103 | summer st ste 103 | summer st | 1 |
| 27 School St 27 School St | school st 27 school st | school st | 1 |
| 277 Harvard St Coolidge Cor | harvard st coolidge cor | harvard st | 1 |
| 296 State St Boston Long Wharf Marrio Tt | state st boston long wharf marrio tt | state st | 1 |
| 31 Church St (31 | church st 31 | church st | 1 |
| 321 Ferry St The Corner Store Mart | ferry st the corner store mart | ferry st | 2 |
| 330 Brookline Ave Beth Israel Deaconess Medical Center | brookline ave beth israel deaconess medical center | brookline ave | 1 |
| 34 William Kelly Sq  # 34 | william kelly sq 34 | william kelly sq | 1 |
| 34 William Kelly Sq. #34 | william kelly sq 34 | william kelly sq | 1 |
| 36 Jfk St Harvard Sq | jfk st harvard sq | jfk st | 1 |
| 360 Huntington Ave, Northeastern University | huntington ave northeastern university | huntington ave | 1 |
| 37 S Huntington Ave Unit #2 | s huntington ave unit 2 | south huntington ave | 1 |
| 388 E Squantum St | e squantum st | east squantum st | 1 |
| 39 Dalton St Boston Sheraton-Main Lob By | dalton st boston sheraton main lob by | dalton st | 1 |
| 4 Yawkey Way, Fenway Park 3rd Base | yawkey way fenway park 3rd base | yawkey way | 1 |
| 41 Lee Burbank Hwy Speedway | lee burbank hwy speedway | lee burbank hwy | 1 |
| 457 Brookline Ave Deaconess Hospital | brookline ave deaconess hospital | brookline ave | 1 |
| 473 Harvard St Harvard St | harvard st harvard st | harvard st | 1 |
| 482 W Broadway | w broadway | west broadway | 1 |
| 485 Arsenal St Arsenal Mall | arsenal st arsenal mall | arsenal st | 1 |
| 5 Cambridgepark Dr MBTA | cambridgepark dr mbta | cambridgepark dr | 1 |
| 50 University Ave Amtrak | university ave amtrak | university ave | 1 |
| 509 Cambridge St 7-Eleven | cambridge st 7 eleven | cambridge st | 1 |
| 545 Freeport St Stop Andshop | freeport st stop andshop | freeport st | 1 |
| 60 Everett St Stop And | everett st stop and | everett st | 1 |
| 63-65 Court St Steaming Kettle | court st steaming kettle | court st | 1 |
| 65 Newport Ave, In Stop & Shop | newport ave in stop and shop | newport ave | 1 |
| 70 E India Row | e india row | east india row | 1 |
| 700 Grand Union Blvd Assembly Row Shops | grand union blvd assembly row shops | grand union blvd | 1 |
| 702 Commonwealth Ave, Boston University | commonwealth ave boston university | commonwealth ave | 1 |
| 709 McGrath Hwy Speedway | mcgrath hwy speedway | mcgrath hwy | 1 |
| 749 E Broadway | e broadway | east broadway | 1 |
| 75-101 Federal St Federal St | federal st federal st | federal st | 1 |
| 750 Memorial Dr Cambridge Memorial D Rive | memorial dr cambridge memorial d rive | memorial dr | 1 |
| 750 Washington St NE Medical Ctr | washington st ne medical ctr | washington st | 1 |
| 751 E Squantum St | e squantum st | east squantum st | 1 |
| 76 Middlesex Avenue Suite 101 | middlesex avenue suite 101 | middlesex ave | 1 |
| 775 Commonwealth Ave Boston University | commonwealth ave boston university | commonwealth ave | 1 |
| 775 Commonwealth Ave. Campus Dining Services | commonwealth ave campus dining services | commonwealth ave | 1 |
| 8 N Market St | n market st | north market st | 1 |
| 8 Park Plz City Place | park plz city pl | park plz | 1 |
| 97 Charles St Charles St | charles st charles st | charles st | 1 |
| 99 Charles St Stop & Shop | charles st stop and shop | charles st | 1 |
