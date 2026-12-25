# Phase 6 export: extracts, documents and checks

Run `r20261225T043229Z`. Built and checked by the automated process, not human-reviewed (D51).

## Trace check

- Documents: 4; numbers checked: 177; problems: 0.
- Extracts: 22 files; problems: 0.
- Result: **pass**.

## Public-release scrub

Restricted names checked: 8 (read from the restricted table; never printed).

| Scope | Finding |
| --- | --- |
| `public_data/` (25 files) | names: 0 files; emails or phones: 0; owner-like columns: 0; attribution missing: none |
| Working tree (646 files) | names: 0 files; emails: 0 files; secret patterns: 0 files; raw or restricted files tracked: 0 |
| Git history (81 commits) | commits whose content holds a restricted name: 6; commit messages: 0; secret patterns: 4; personal emails in content: 6; distinct author emails: 2 |

- Public data: **pass**. Working tree: **pass**. History: **fail**.
- History rewrite (D68): **not run**. The replacement list (10 entries) is in the gitignored `data/interim/scrub/replace_text.txt` for `git filter-repo --replace-text`; it runs on a fresh clone before a first push, when the user asks for one.
- Author emails in commit metadata are the committer's own choice; they are not printed here and stay the user's call before a push.
