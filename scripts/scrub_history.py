"""Public-release history rewrite, run on a FRESH CLONE only [D42, D68].

    python scripts/scrub_history.py --target <empty folder outside this repository>

1. Clones this repository (all branches and tags) into --target; the working repository is never
   rewritten.
2. Runs `git filter-repo --replace-text` and `--replace-message` on the clone with the list
   that `python -m coffee export --steps scrub` wrote to the gitignored
   data/interim/scrub/replace_text.txt (restricted names -> [franchisee], one staff email and
   presigned download queries removed).
3. Re-scans the clone's whole history with the same checks and prints counts only; no restricted
   name is ever printed. A first public push, when the user asks for one, would come from such a
   clone.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True, help="empty folder outside this repository")
    ap.add_argument("--keep", action="store_true",
                    help="keep the scrubbed clone (default: delete it after)")  # fmt: skip
    a = ap.parse_args()
    target = Path(a.target).resolve()
    if ROOT in target.parents or target == ROOT:
        print("refusing: --target must be outside the working repository", file=sys.stderr)
        return 2
    if target.exists() and any(target.iterdir()):
        print("refusing: --target must be empty or absent", file=sys.stderr)
        return 2
    plan = ROOT / "data" / "interim" / "scrub" / "replace_text.txt"
    if not plan.exists():
        print("run `python -m coffee export --steps scrub` first", file=sys.stderr)
        return 2
    subprocess.run(["git", "clone", "--quiet", "--no-local", str(ROOT), str(target)], check=True)
    subprocess.run(["git", "fetch", "--quiet", "--tags", "origin", "+refs/heads/*:refs/heads/*"],
                   cwd=target, check=False)  # fmt: skip
    fr = shutil.which("git-filter-repo") or str(
        Path(sys.executable).parent / "Scripts" / "git-filter-repo.exe"
    )
    subprocess.run([fr, "--force", "--quiet", "--replace-text", str(plan),
                    "--replace-message", str(plan)], cwd=target, check=True)  # fmt: skip
    from coffee.db import connect
    from coffee.export.scrub import restricted_names, scan_history

    names = restricted_names(connect())
    res = scan_history(names, repo=target)
    print({k: v for k, v in res.items()})
    keys = ("commits_with_names", "commits_with_secret_pattern", "commit_messages_with_names",
            "commits_with_email")  # fmt: skip
    ok = all(res[k] == 0 for k in keys)
    print("scrubbed clone history:", "PASS" if ok else "FAIL")
    if not a.keep:
        shutil.rmtree(target, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
