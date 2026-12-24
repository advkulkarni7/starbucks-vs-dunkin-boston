# Phase 5H: opening hours and earlier opening (desk check)

Run `r20261224T111623Z`. **Desk check (OSM tags), decided by the automated process, not human-reviewed (D51).** Hours come from OpenStreetMap opening_hours tags on records linked to each outlet; no posted hours were collected in person and no locator was checked (D52). A missing or unreadable tag is unknown, never closed.

Outlets in scope (primary, secondary, controlled campus): 130; with an OSM hours tag: 75; parsed: 68.

| Snapshot | Open | Closed | Unknown |
| --- | ---: | ---: | ---: |
| Tu 06:30 | 64 | 4 | 62 |
| Tu 07:30 | 67 | 1 | 62 |
| Tu 12:30 | 67 | 1 | 62 |
| Tu 17:30 | 48 | 20 | 62 |
| Sa 09:30 | 61 | 3 | 66 |
| Su 08:30 | 58 | 4 | 68 |

## Earlier opening (D28): the hour before each known Tuesday opening, 15-minute steps

Outlets tested (known Tuesday opening): 50. Other outlets with unknown hours are treated as open (so the gain is a lower bound).

- Dunkin: best earlier opening O-b24d4248ff0d39ef (opens 06:00): 20,062 residents gain a door, 1,203,720 person-minutes; the best new site over the same hour reaches 10,385 new residents (623,100 person-minutes).
- Starbucks: best earlier opening O-8f4ec3adb8bfc1b9 (opens 06:30): 14,773 residents gain a door, 886,380 person-minutes; the best new site over the same hour reaches 13,297 new residents (797,820 person-minutes).

Longwood at 06:30 Tuesday: of 4,356 residents, 4,356 are within 10 minutes of a door open or of unknown hours with institutional counters, 4,337 without them (open or unknown at 06:30 counts as reachable (an upper bound)).
