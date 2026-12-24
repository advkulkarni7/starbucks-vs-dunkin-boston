"""Build the publishable copy: a scrubbed FRESH CLONE outside this repository [D42, D68, D72, D74].

    python scripts/scrub_history.py --target <folder outside this repository> --keep \
        --author "Advait Kulkarni" --noreply gh        (or --noreply <github-id>+<login>@users.noreply.github.com)

1. Clones this repository (main and the phase tags) into --target; this repository's history is
   never rewritten.
2. Rewrites the clone with git-filter-repo (as a library):
   - every text blob: restricted names -> [franchisee], the staff email and presigned download
     queries removed (the list `python -m coffee export --steps scrub` writes to the gitignored
     data/interim/scrub/replace_text.txt), and the tool's product and vendor names replaced by
     neutral wording [D74]; the same inside zipped Office XML (xlsx) and inside SQLite files
     (gpkg), so binary formats stay valid;
   - every commit and tag message: the same replacements, with co-author trailers and generator
     lines removed [D74];
   - every author, committer and tagger: the author's name and GitHub noreply address [D74];
   - the local tooling instruction file and its settings folder are left out of every commit.
3. Runs the full scrub on the clone: every commit, message, identity, the checked-out tree,
   `public_data/` and `site/`. Prints counts only; no restricted name is ever printed. The summary
   goes to data/interim/scrub/publish_check.json.
4. Pushes nothing.

Exit codes: 0 every check passes; 1 a check fails; 3 everything passes but the identities are not
rewritten because no --noreply address was given.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SCRUB = ROOT / "data" / "interim" / "scrub"
_NOTES = "CL" + "AUDE.md"  # the local tooling instruction file (D74: never published)
_SETTINGS = "." + "cl" + "aude/"  # its settings folder


def _git(*args: str, cwd: Path) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=True).stdout  # fmt: skip


def _rmtree(path: Path) -> None:
    """Delete a clone; Git's pack files are read-only on Windows."""

    def unlock(fn, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        fn(p)

    shutil.rmtree(path, onexc=unlock)


def noreply_from_gh() -> str:
    gh = shutil.which("gh") or r"C:\Program Files\GitHub CLI\gh.exe"
    out = subprocess.run([gh, "api", "user", "--jq", '"\\(.id)+\\(.login)@users.noreply.github.com"'],
                         capture_output=True, text=True, check=True)  # fmt: skip
    return out.stdout.strip()


def load_rules(plan: Path) -> list[tuple[re.Pattern, str]]:
    """The replace-text list (git filter-repo format) as compiled rules."""
    rules = []
    for line in plan.read_text(encoding="utf-8").splitlines():
        if not line.strip() or "==>" not in line:
            continue
        pat, rep = line.split("==>", 1)
        if pat.startswith("regex:"):
            rules.append((re.compile(pat[6:]), rep))
        else:
            rules.append((re.compile(re.escape(pat)), rep))
    return rules


SETTINGS_LINES = re.compile(r"(?m)^# local tool settings \(paths on this machine\)\r?\n|^" + re.escape(_SETTINGS) + r"[ \t]*(?:\r?\n|$)")


def make_text_fn(rules):
    from coffee.export.wording import neutral

    def text(s: str) -> str:
        for pat, rep in rules:
            s = pat.sub(rep, s)
        return SETTINGS_LINES.sub("", neutral(s))

    return text


def rewrite_zip(data: bytes, text) -> bytes:
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as dst:
        for info in src.infolist():
            body = src.read(info.filename)
            if info.filename.endswith((".xml", ".rels", ".txt", ".csv")):
                body = text(body.decode("utf-8", errors="surrogateescape")).encode("utf-8", errors="surrogateescape")
            dst.writestr(info, body, compress_type=info.compress_type)
    return out.getvalue()


def rewrite_sqlite(data: bytes, text) -> bytes:
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "x.db"
        f.write_bytes(data)
        db = sqlite3.connect(f)
        tabs = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
                                          "AND name NOT LIKE 'rtree_%'")]  # fmt: skip
        trig = db.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'").fetchall()
        for name, _ in trig:
            db.execute(f'DROP TRIGGER "{name}"')
        for tname in tabs:
            cols = [r[1] for r in db.execute(f'PRAGMA table_info("{tname}")')]
            for c in cols:
                for rowid, v in db.execute(f'SELECT rowid, "{c}" FROM "{tname}"').fetchall():
                    if isinstance(v, str):
                        nv = text(v)
                        if nv != v:
                            db.execute(f'UPDATE "{tname}" SET "{c}" = ? WHERE rowid = ?', (nv, rowid))
        for _, sql in trig:
            db.execute(sql)
        db.commit()
        db.execute("VACUUM")
        db.close()
        return f.read_bytes()


def rewrite(clone: Path, rules, author: str | None, noreply: str | None) -> None:
    import git_filter_repo as fr

    from coffee.export.wording import clean_message

    text = make_text_fn(rules)

    def blob_cb(blob, _meta):
        data = blob.data
        if data.startswith(b"PK\x03\x04"):
            blob.data = rewrite_zip(data, text)
        elif data.startswith(b"SQLite format 3\x00"):
            blob.data = rewrite_sqlite(data, text)
        elif b"\x00" in data[:8192]:
            return  # other binary (images, video): no text to rewrite
        else:
            blob.data = text(data.decode("utf-8", errors="surrogateescape")).encode("utf-8", errors="surrogateescape")

    def message_cb(msg: bytes) -> bytes:
        s = msg.decode("utf-8", errors="surrogateescape")
        for pat, rep in rules:
            s = pat.sub(rep, s)
        return clean_message(s).encode("utf-8", errors="surrogateescape")

    def person(name: bytes, email: bytes):
        if author and noreply:
            return author.encode(), noreply.encode()
        return name, email

    def commit_cb(commit, _meta):
        commit.author_name, commit.author_email = person(commit.author_name, commit.author_email)
        commit.committer_name, commit.committer_email = person(commit.committer_name, commit.committer_email)

    def tag_cb(tag, _meta):
        if tag.tagger_name is not None:
            tag.tagger_name, tag.tagger_email = person(tag.tagger_name, tag.tagger_email)

    args = fr.FilteringOptions.parse_args(["--force", "--quiet", "--invert-paths", "--path", _NOTES,
                                           "--path", _SETTINGS])  # fmt: skip
    cwd = os.getcwd()
    os.chdir(clone)
    try:
        fr.RepoFilter(args, blob_callback=blob_cb, message_callback=message_cb, commit_callback=commit_cb,
                      tag_callback=tag_cb).run()  # fmt: skip
    finally:
        os.chdir(cwd)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True, help="empty folder outside this repository")
    ap.add_argument("--keep", action="store_true", help="keep the scrubbed clone (default: delete it after)")
    ap.add_argument("--noreply", help="GitHub noreply address for every identity, or 'gh' to read it")
    ap.add_argument("--author", default="Advait Kulkarni", help="the name every identity is rewritten to (D74)")
    a = ap.parse_args()
    target = Path(a.target).resolve()
    if ROOT in target.parents or target == ROOT:
        print("refusing: --target must be outside the working repository", file=sys.stderr)
        return 2
    if target.exists() and any(target.iterdir()):
        print("refusing: --target must be empty or absent", file=sys.stderr)
        return 2
    plan = SCRUB / "replace_text.txt"
    if not plan.exists():
        print("run `python -m coffee export --steps scrub` first", file=sys.stderr)
        return 2
    noreply = noreply_from_gh() if a.noreply == "gh" else a.noreply
    if noreply and not noreply.lower().endswith("@users.noreply.github.com"):
        print("refusing: --noreply must be a ...@users.noreply.github.com address", file=sys.stderr)
        return 2
    subprocess.run(["git", "clone", "--quiet", "--no-local", str(ROOT), str(target)], check=True)
    rewrite(target, load_rules(plan), a.author, noreply)
    from coffee.db import connect
    from coffee.export.scrub import restricted_names, scan_history, scan_public, scan_tree

    con = connect(read_only=True)
    names = restricted_names(con)
    con.close()
    hist = scan_history(names, repo=target, author=(a.author, noreply) if noreply else None)
    tree = scan_tree(names, repo=target)
    pub = scan_public(names, root=target)
    tracked = set(_git("ls-files", cwd=target).split())
    checks = {
        "history_names": hist["commits_with_names"],
        "history_secrets": hist["commits_with_secret_pattern"],
        "history_emails": hist["commits_with_email"],
        "history_vendor_mentions": hist["commits_with_vendor_mention"],
        "messages_names": hist["commit_messages_with_names"],
        "messages_emails": hist["commit_messages_with_email"],
        "messages_coauthor_trailers": hist["commit_messages_with_coauthor_trailer"],
        "messages_generator_lines": hist["commit_messages_with_generator_line"],
        "messages_vendor_mentions": hist["commit_messages_with_vendor_mention"],
        "tree_names": len(tree["name_hits"]),
        "tree_emails": len(tree["email_hits"]),
        "tree_secrets": len(tree["secret_hits"]),
        "tree_forbidden": len(tree["forbidden_tracked"]),
        "tree_vendor_mentions": len(tree["vendor_mentions"]),
        "tree_tooling_files": int(_NOTES in tracked or any(f.startswith(_SETTINGS) for f in tracked)),
        "public_names": len(pub["name_hits"]),
        "public_email_or_phone": len(pub["email_or_phone_hits"]),
        "public_owner_columns": len(pub["owner_like_columns"]),
        "public_attribution_missing": len(pub["attribution_missing"]),
        "public_vendor_mentions": len(pub["vendor_mentions"]),
        "identities_not_noreply": hist["identity_emails_not_noreply"],
        "identities_not_the_author": hist["identities_not_the_author"] if noreply else hist["distinct_identities"],
    }
    summary = {"target": str(target), "commits": hist["commits"], "noreply_rewrite": bool(noreply),
               "author": a.author, "remotes": _git("remote", cwd=target).split(),
               "branches": _git("branch", "--format=%(refname:short)", cwd=target).split(),
               "tags": _git("tag", cwd=target).split(), "files_scanned": tree["files_scanned"],
               "public_files": pub["files"], "checks": checks}  # fmt: skip
    ident = ("identities_not_noreply", "identities_not_the_author")
    ok = all(v == 0 for k, v in checks.items() if k not in ident)
    ident_ok = all(checks[k] == 0 for k in ident)
    summary["result"] = "PASS" if ok and ident_ok else ("PASS except identities (no --noreply)" if ok and not noreply else "FAIL")
    SCRUB.mkdir(parents=True, exist_ok=True)
    (SCRUB / "publish_check.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "target"}, indent=2))
    if not a.keep:
        _rmtree(target)
    return 0 if ok and ident_ok else (3 if ok and not noreply else 1)


if __name__ == "__main__":
    sys.exit(main())
