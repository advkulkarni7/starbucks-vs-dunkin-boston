"""Build the publishable copy: a scrubbed FRESH CLONE outside this repository [D42, D68, D72].

    python scripts/scrub_history.py --target <folder outside this repository> --keep \
        --noreply <github-id>+<login>@users.noreply.github.com   (or: --noreply gh)

1. Clones this repository (all branches and tags) into --target; the working repository's history is
   never rewritten.
2. Runs `git filter-repo` on the clone with the replacement list that
   `python -m coffee export --steps scrub` wrote to the gitignored data/interim/scrub/replace_text.txt
   (restricted names -> [franchisee], one staff email and presigned download queries removed), in
   every file of every commit and in every commit message. With --noreply, a mailmap also rewrites
   every author, committer and tagger email to that GitHub noreply address (names are kept);
   `--noreply gh` reads the address from the signed-in gh CLI.
3. Runs the full scrub on the clone: every commit (names, secrets, emails), every message, every
   identity, the checked-out tree, `public_data/` and `site/`. Prints counts only; no restricted
   name is ever printed. The summary goes to data/interim/scrub/publish_check.json.
4. Pushes nothing. On the user's "publish", the copy is pushed and GitHub Pages enabled.

Exit codes: 0 every check passes; 1 a check fails; 3 everything passes but the identities still
carry a private email because no --noreply address was given.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SCRUB = ROOT / "data" / "interim" / "scrub"


def _git(*args: str, cwd: Path) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=True).stdout  # fmt: skip


def noreply_from_gh() -> str:
    gh = shutil.which("gh") or str(Path(sys.executable).parent / "Library" / "bin" / "gh.exe")
    out = subprocess.run([gh, "api", "user", "--jq", '"\\(.id)+\\(.login)@users.noreply.github.com"'],
                         capture_output=True, text=True, check=True)  # fmt: skip
    return out.stdout.strip()


def write_mailmap(clone: Path, noreply: str) -> Path:
    from coffee.export.scrub import ALLOWED_EMAIL, NOREPLY

    idents = set(_git("log", "--all", "--format=%ae%n%ce", cwd=clone).split())
    idents |= set(_git("for-each-ref", "--format=%(taggeremail:trim)", "refs/tags", cwd=clone).split())
    old = sorted(e for e in idents if e and e.lower() not in ALLOWED_EMAIL and not e.lower().endswith(NOREPLY))
    SCRUB.mkdir(parents=True, exist_ok=True)
    path = SCRUB / "mailmap.txt"  # gitignored: it holds the old addresses
    path.write_text("".join(f"<{noreply}> <{e}>\n" for e in old), encoding="utf-8")
    return path


def _rmtree(path: Path) -> None:
    """Delete a clone; Git's pack files are read-only on Windows."""
    import os
    import stat

    def unlock(fn, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        fn(p)

    shutil.rmtree(path, onexc=unlock)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True, help="empty folder outside this repository")
    ap.add_argument("--keep", action="store_true", help="keep the scrubbed clone (default: delete it after)")
    ap.add_argument("--noreply", help="GitHub noreply address for every identity, or 'gh' to read it")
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
    subprocess.run(["git", "fetch", "--quiet", "--tags", "origin", "+refs/heads/*:refs/heads/*"],
                   cwd=target, check=False)  # fmt: skip
    fr = shutil.which("git-filter-repo") or str(Path(sys.executable).parent / "Scripts" / "git-filter-repo.exe")
    cmd = [fr, "--force", "--quiet", "--replace-text", str(plan), "--replace-message", str(plan)]
    if noreply:
        cmd += ["--mailmap", str(write_mailmap(target, noreply))]
    subprocess.run(cmd, cwd=target, check=True)
    from coffee.db import connect
    from coffee.export.scrub import restricted_names, scan_history, scan_public, scan_tree

    con = connect(read_only=True)
    names = restricted_names(con)
    con.close()
    hist = scan_history(names, repo=target)
    tree = scan_tree(names, repo=target)
    pub = scan_public(names, root=target)
    checks = {
        "history_names": hist["commits_with_names"],
        "history_secrets": hist["commits_with_secret_pattern"],
        "history_emails": hist["commits_with_email"],
        "messages_names": hist["commit_messages_with_names"],
        "messages_emails": hist["commit_messages_with_email"],
        "tree_names": len(tree["name_hits"]),
        "tree_emails": len(tree["email_hits"]),
        "tree_secrets": len(tree["secret_hits"]),
        "tree_forbidden": len(tree["forbidden_tracked"]),
        "public_names": len(pub["name_hits"]),
        "public_email_or_phone": len(pub["email_or_phone_hits"]),
        "public_owner_columns": len(pub["owner_like_columns"]),
        "public_attribution_missing": len(pub["attribution_missing"]),
        "identities_not_noreply": hist["identity_emails_not_noreply"],
    }
    remotes = _git("remote", cwd=target).split()
    summary = {"target": str(target), "commits": hist["commits"], "noreply_rewrite": bool(noreply),
               "remotes": remotes, "files_scanned": tree["files_scanned"], "public_files": pub["files"],
               "checks": checks, "email_or_phone_files": sorted(pub["email_or_phone_hits"])}  # fmt: skip
    rest = {k: v for k, v in checks.items() if k != "identities_not_noreply"}
    ok = all(v == 0 for v in rest.values())
    ident_ok = checks["identities_not_noreply"] == 0
    summary["result"] = "PASS" if ok and ident_ok else ("PASS except identities (no --noreply)" if ok else "FAIL")
    SCRUB.mkdir(parents=True, exist_ok=True)
    (SCRUB / "publish_check.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "target"}, indent=2))
    if not a.keep:
        _rmtree(target)
    return 0 if ok and ident_ok else (3 if ok else 1)


if __name__ == "__main__":
    sys.exit(main())
