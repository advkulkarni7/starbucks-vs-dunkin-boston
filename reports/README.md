# Reports

Start with [`06_memo.md`](06_memo.md), the decision memo, then [`05_decision.md`](05_decision.md),
each brand's decision in full.

Everything else here is a working record, kept so every number and call can be traced:

| Files | What they are |
| --- | --- |
| `0N_gate_report.md` | each phase's gate: commands run, row counts, tests, exceptions and lineage, as of that gate |
| `01_*.md` to `06_*.md` | the step reports each phase writes (sources, store records, walking network, access, scenarios, export) |
| `runs/` | one log per pipeline run; the number tables in the memo and appendix cite these run IDs |
| `figures/` | charts used in the memo and the step reports |
| `qgis/`, `*.xlsx` | map layers and the cross-check workbooks |
| `source_manifest.csv` | every source file: where it came from, when, and its checksum |

Gate reports describe the project as it stood at each gate, so later changes (for example the
Tableau workbook that replaced the web dashboard) appear only in later reports.
