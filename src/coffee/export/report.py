"""reports/06_export.md: what the Phase 6 export built and what its checks found [D51, D68].
Scrub findings are counts and short hashes only; no restricted name is ever printed."""

from __future__ import annotations

from coffee import ROOT


def write(run_id: str, state: dict) -> dict:
    L = [
        "# Phase 6 export: extracts, documents and checks",
        "",
        f"Run `{run_id}`. Built and checked by the automated process, not human-reviewed (D51).",
        "",
    ]
    if "metrics" in state:
        L += [f"- Metrics registered this run: {state['metrics']['metrics_registered']}.", ""]
    if "extracts" in state:
        L += ["## Public extracts (`public_data/`)", "", "| File | Rows |", "| --- | ---: |",
              *[f"| `{k}.csv` | {v:,} |" for k, v in state["extracts"].items()], "",
              "Column meanings: `docs/data_dictionary.md`. Attribution: `public_data/ATTRIBUTION.md`.", ""]  # fmt: skip
    if "charts" in state:
        L += [
            "## Static previews",
            "",
            *[f"- `reports/figures/{f}`" for f in state["charts"]["figures"]],
            "",
        ]
    if "excel" in state:
        e = state["excel"]
        L += ["## SQL, Python and Excel agreement", "",
              f"Workbook `reports/{e['workbook']}`, recalculated by Excel.", "",
              "| Check | Excel | SQL | Python | Agree |", "| --- | ---: | ---: | ---: | --- |",
              *[f"| {x['check']} | {x['excel']:,.6f} | {x['sql']:,.6f} | {x['python']:,.6f} | "
                f"{'yes' if x['agree'] else '**no**'} |" for x in e["checks"]], "",
              f"All agree: **{'yes' if e['all_agree'] else 'no'}**.", ""]  # fmt: skip
    if "trace" in state:
        t = state["trace"]
        L += ["## Trace check", "",
              f"- Documents: {t['docs']['documents']}; numbers checked: {t['docs']['numbers_checked']}; problems: "
              f"{len(t['docs']['problems'])}.",
              f"- Extracts: {t['extracts']['files']} files; problems: {len(t['extracts']['problems'])}.",
              *[f"  - {p}" for p in t["docs"]["problems"] + t["extracts"]["problems"]],
              f"- Result: **{'pass' if t['pass'] else 'fail'}**.", ""]  # fmt: skip
    if "scrub" in state:
        s = state["scrub"]
        tr, pub, hi = s["tree"], s["public_data"], s["history"]
        L += ["## Public-release scrub", "",
              f"Restricted names checked: {s['names_checked']} (read from the restricted table; never printed).", "",
              "| Scope | Finding |", "| --- | --- |",
              f"| `public_data/` ({pub['files']} files) | names: {len(pub['name_hits'])} files; emails or phones: "
              f"{len(pub['email_or_phone_hits'])}; owner-like columns: {len(pub['owner_like_columns'])}; attribution "
              f"missing: {', '.join(pub['attribution_missing']) or 'none'} |",
              f"| Working tree ({tr['files_scanned']} files) | names: {len(tr['name_hits'])} files; emails: "
              f"{len(tr['email_hits'])} files; secret patterns: {len(tr['secret_hits'])} files; raw or restricted files "
              f"tracked: {len(tr['forbidden_tracked'])} |",
              f"| Git history ({hi['commits']} commits) | commits whose content holds a restricted name: "
              f"{hi['commits_with_names']}; commit messages: {hi['commit_messages_with_names']}; secret patterns: "
              f"{hi['commits_with_secret_pattern']}; personal emails in content: {hi['commits_with_email']}; distinct author "
              f"emails: {hi['distinct_author_emails']} |", "",
              f"- Public data: **{'pass' if s['public_data_pass'] else 'fail'}**. Working tree: "
              f"**{'pass' if s['tree_pass'] else 'fail'}**. History: **{'pass' if s['history_pass'] else 'fail'}**.",
              *([f"  - Working-tree files with findings: {', '.join(sorted(set(tr['name_hits']) | set(tr['email_hits']) | set(tr['secret_hits'])))}"]
                if not s["tree_pass"] else []),
              f"- History rewrite (D68): **not run**. The replacement list ({s['rewrite_plan']['replacements']} "
              f"entries) is in the gitignored `{s['rewrite_plan']['file']}` for `git filter-repo --replace-text`; "
              "it runs on a fresh clone before a first push, when the user asks for one.",
              "- Author emails in commit metadata are the committer's own choice; they are not printed here and stay "
              "the user's call before a push.", ""]  # fmt: skip
    (ROOT / "reports" / "06_export.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    return {"report": "reports/06_export.md"}
