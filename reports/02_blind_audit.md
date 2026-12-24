# Review 11: blind audit of the rule's links

**Provenance [D51]: the 40 labels were decided by the automated process in a separate chat, without the answer key, and are not human-reviewed.** The figures below are agreement between the D46 rule and automated labels, not accuracy against human ground truth.

The file `field/review11_blind_audit.csv` showed the evidence only (sources, names, addresses, details and points; no decision, draft, pair id or distance). The answer key `data/interim/review/review11_blind_audit_key.csv` (SHA-256 `884f1b0dafb880c9310a5a6f39715ef7932deb305c6e104d66a4d79379fdd787`) was opened after the labels were written. An auto-accept agrees with a match label, an auto-reject with a non_match label; unsure labels are left out (0).

| Group | Agreement with the rule |
| --- | --- |
| All sure labels | 40/40 = 100% (95% interval 91%-100%) |
| Auto-accepted links | 20/20 = 100% (95% interval 84%-100%) |
| Auto-rejected links | 20/20 = 100% (95% interval 84%-100%) |
| brand: Dunkin | 20/20 = 100% (95% interval 84%-100%) |
| brand: Starbucks | 20/20 = 100% (95% interval 84%-100%) |
| venue: campus_venue | 8/8 = 100% (95% interval 68%-100%) |
| venue: logan | 3/3 = 100% (95% interval 44%-100%) |
| venue: street | 29/29 = 100% (95% interval 88%-100%) |

## Disagreements (0)

None: every sure label agrees with the rule's decision.

With 20 links per side, an interval this wide is the honest reading: the audit can rule out a poor rule, not certify a near-perfect one. The labeler and the rule's author are the same system (the automated process), and the map points carry the distance the rule uses, so agreement here measures consistency, not independent validity.
