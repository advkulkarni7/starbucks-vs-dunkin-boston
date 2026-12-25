"""Phase 6G: the public-release scrub [D42, D51, D68].

Checks the working tree, `public_data/` and the whole Git history for franchisee names (read from
the restricted table `rst_license_franchisee` only, so no name is ever written into this code,
and never printed: findings are counted and identified by a short hash),
personal fields (emails, phone numbers, owner or mailing columns), secrets, raw or restricted
data files, and unlicensed bulk content; and checks that attribution is present. The history
rewrite is not run here (D68): `rewrite_plan` writes what a rewrite would replace, outside the
repository. Run by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import hashlib
import re
import subprocess

import pandas as pd

from coffee import ROOT

EMAIL = re.compile(
    r"(?<![\w.%+-])[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"
)
PHONE = re.compile(r"(?<!\d)\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)")
SECRET = re.compile(r"(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['\"][^'\"\s]{8,}|"
                    r"BEGIN (RSA|OPENSSH|EC|DSA) PRIVATE KEY|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|sk-[A-Za-z0-9]{24,}",
                    re.IGNORECASE)  # fmt: skip
FORBIDDEN = re.compile(
    r"^(data/(raw|interim|marts)/(?!\.gitkeep$)|mlruns/|mlartifacts/|mlflow\.db$|\.env$|.*\.duckdb$)"
)
OWNER_COLS = re.compile(r"owner|mail|phone|email|franchis|business|address", re.IGNORECASE)
ATTRIBUTION = ["OpenStreetMap", "ODbL", "Overture", "City of Boston", "MassGIS", "Census", "MBTA",
               "Boston Region MPO", "BPDA", "Massport"]  # fmt: skip
ALLOWED_EMAIL: set[str] = set()  # [D74] no address is exempt: co-author trailers are not allowed
RESERVED = (
    "@example.com",
    "@example.org",
    "@example.net",
)  # RFC 2606 documentation domains (tests)


def _git(*args: str, repo=None) -> str:
    return subprocess.run(["git", *args], cwd=repo or ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=True).stdout  # fmt: skip


def restricted_names(con) -> list[str]:
    rows = con.execute(
        "SELECT DISTINCT lower(trim(franchisee_label)) FROM rst_license_franchisee"
    ).fetchall()
    names = {r[0] for r in rows if r[0] and len(r[0]) >= 4}
    return sorted(names)


def _tag(name: str) -> str:
    return hashlib.sha256(name.encode()).hexdigest()[:8]


BINARY = {".png", ".jpg", ".xlsx", ".gpkg", ".parquet", ".zip", ".gz", ".mp4", ".webm", ".ico", ".twbx"}
NOREPLY = "@users.noreply.github.com"  # GitHub's private commit address (D72)


def _files(repo=None) -> list[str]:
    tracked = _git("ls-files", repo=repo).splitlines()
    untracked = _git("ls-files", "--others", "--exclude-standard", repo=repo).splitlines()
    return sorted(set(tracked) | set(untracked))


def scan_tree(names: list[str], repo=None) -> dict:
    """Every tracked or untracked (not ignored) file of a checkout: this one, or a clone (D72)."""
    root = repo or ROOT
    hits, emails, secrets, forbidden, vendor = {}, {}, {}, [], {}
    files = _files(repo)
    for f in files:
        if FORBIDDEN.match(f):
            forbidden.append(f)
        p = root / f
        if not p.is_file() or p.suffix.lower() in BINARY:
            continue
        if f.endswith(".lock.txt"):
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        lo = t.lower()
        for n in names:
            if n in lo:
                hits.setdefault(f, set()).add(_tag(n))
        e = {
            m
            for m in EMAIL.findall(t)
            if m.lower() not in ALLOWED_EMAIL and not m.lower().endswith(RESERVED)
        }
        if e:
            emails[f] = len(e)
        if SECRET.search(t):
            secrets[f] = len(SECRET.findall(t))
        from coffee.export.wording import mentions

        if mentions(t):
            vendor[f] = mentions(t)
    return {"files_scanned": len(files), "name_hits": {k: sorted(v) for k, v in hits.items()},
            "email_hits": emails, "secret_hits": secrets, "forbidden_tracked": forbidden,
            "vendor_mentions": vendor}  # fmt: skip


def scan_public(names: list[str], root=None) -> dict:
    """`public_data/` and the Tableau workbook's XML (D75, D79): what a reader of the release sees."""
    root = root or ROOT
    from coffee.export.wording import mentions

    out = {"files": 0, "name_hits": {}, "email_or_phone_hits": {}, "owner_like_columns": {}, "vendor_mentions": {}}
    import zipfile

    texts = [(p, p.read_text(encoding="utf-8", errors="replace")) for p in sorted((root / "public_data").glob("*"))
             if p.is_file() and p.name != ".gitkeep" and p.suffix.lower() not in BINARY]  # fmt: skip
    for wb in sorted((root / "tableau").glob("*.twbx")):
        with zipfile.ZipFile(wb) as z:
            texts += [(wb.parent / f"{wb.name}:{n}", z.read(n).decode("utf-8", errors="replace"))
                      for n in z.namelist() if n.endswith(".twb")]  # fmt: skip
    for p, t in texts:
        out["files"] += 1
        lo = t.lower()
        h = [_tag(n) for n in names if n in lo]
        if h:
            out["name_hits"][p.name] = h
        if EMAIL.search(t) or PHONE.search(t):
            out["email_or_phone_hits"][p.name] = len(EMAIL.findall(t)) + len(PHONE.findall(t))
        if mentions(t):
            out["vendor_mentions"][p.name] = mentions(t)
        if p.suffix == ".csv":
            cols = [c for c in pd.read_csv(p, nrows=0).columns if OWNER_COLS.search(c)]
            if cols:
                out["owner_like_columns"][p.name] = cols
    attr = root / "public_data" / "ATTRIBUTION.md"
    text = attr.read_text(encoding="utf-8") if attr.exists() else ""
    out["attribution_missing"] = [a for a in ATTRIBUTION if a not in text]
    return out


def scan_history(names: list[str], repo=None, author: tuple[str, str] | None = None) -> dict:
    """Every commit's patch and message, and every identity. ``author`` (name, email) makes the
    identity check strict [D74]: any other author, committer or tagger fails it."""
    from coffee.export.wording import GENERATOR, TRAILER, mentions

    log = _git("log", "--all", "-p", "--no-color", "--format=@@COMMIT %H", repo=repo)
    commits, cur, buf = {}, None, []

    def flush():
        if cur is None:
            return
        lo = "\n".join(buf).lower()
        found = {_tag(n) for n in names if n in lo}
        text = "\n".join(buf)
        sec = bool(SECRET.search(text))
        mail = any(
            m.lower() not in ALLOWED_EMAIL and not m.lower().endswith(RESERVED)
            for m in EMAIL.findall(text)
        )
        vendor = mentions(text) > 0
        if found or sec or mail or vendor:
            commits[cur] = {"names": sorted(found), "secret_pattern": sec, "email": mail, "vendor": vendor}

    for line in log.splitlines():
        if line.startswith("@@COMMIT "):
            flush()
            cur, buf = line.split()[1], []
        else:
            buf.append(line)
    flush()
    msgs = _git("log", "--all", "--format=%H%x00%B%x00", repo=repo)
    msg_hits = msg_mail = msg_trailer = msg_generator = msg_vendor = 0
    for chunk in msgs.split("\x00\n"):
        if any(n in chunk.lower() for n in names):
            msg_hits += 1
        if any(m.lower() not in ALLOWED_EMAIL and not m.lower().endswith(RESERVED) for m in EMAIL.findall(chunk)):
            msg_mail += 1
        msg_trailer += bool(TRAILER.search(chunk))
        msg_generator += bool(GENERATOR.search(chunk))
        msg_vendor += mentions(chunk) > 0
    authors = {a for a in _git("log", "--all", "--format=%ae", repo=repo).splitlines() if a}
    idents = {a for a in _git("log", "--all", "--format=%ae%n%ce", repo=repo).splitlines() if a}
    tagger = {a for a in _git("for-each-ref", "--format=%(taggeremail:trim)", "refs/tags", repo=repo).splitlines() if a}
    private = {a for a in idents | tagger if not a.lower().endswith(NOREPLY) and a.lower() not in ALLOWED_EMAIL}
    people = set(_git("log", "--all", "--format=%an|%ae%n%cn|%ce", repo=repo).splitlines())
    people |= {x for x in _git("for-each-ref", "--format=%(taggername)|%(taggeremail:trim)", "refs/tags",
                               repo=repo).splitlines() if x.strip("|")}  # fmt: skip
    others = None if author is None else len({x for x in people if x and x != f"{author[0]}|{author[1]}"})
    total = len(_git("rev-list", "--all", repo=repo).splitlines())
    return {"commits": total, "commits_with_names": len([c for c in commits.values() if c["names"]]),
            "commits_with_secret_pattern": len([c for c in commits.values() if c["secret_pattern"]]),
            "commits_with_email": len([c for c in commits.values() if c["email"]]),
            "commits_with_vendor_mention": len([c for c in commits.values() if c.get("vendor")]),
            "commit_messages_with_names": msg_hits, "commit_messages_with_email": msg_mail,
            "commit_messages_with_coauthor_trailer": msg_trailer, "commit_messages_with_generator_line": msg_generator,
            "commit_messages_with_vendor_mention": msg_vendor,
            "distinct_author_emails": len(authors), "identity_emails_not_noreply": len(private),
            "distinct_identities": len(people), "identities_not_the_author": others,
            }  # fmt: skip


def rewrite_plan(con) -> dict:
    """Write the replacement list a history rewrite would use (git filter-repo --replace-text),
    outside the repository (gitignored data/interim/), and return only its size."""
    names = restricted_names(con)
    path = ROOT / "data" / "interim" / "scrub" / "replace_text.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"regex:(?i){re.escape(n)}==>[franchisee]" for n in names]
    lines.append(
        r"regex:[A-Za-z0-9][A-Za-z0-9._%+-]*@ctps\.org==>(the data contact listed at www.ctps.org)"
    )
    lines.append(r"regex:\?[^\s|\"']*X-Amz-[^\s|\"']*==>?[presigned query removed]")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"replacements": len(lines), "file": path.relative_to(ROOT).as_posix(), "run": False}


def run(con) -> dict:
    names = restricted_names(con)
    tree, pub, hist = scan_tree(names), scan_public(names), scan_history(names)
    plan = rewrite_plan(con)
    public_pass = not (pub["name_hits"] or pub["email_or_phone_hits"] or pub["owner_like_columns"]
                       or pub["attribution_missing"])  # fmt: skip
    tree_pass = not (
        tree["name_hits"] or tree["email_hits"] or tree["secret_hits"] or tree["forbidden_tracked"]
    )
    return {"names_checked": len(names), "tree": tree, "public_data": pub, "history": hist,
            "rewrite_plan": plan, "public_data_pass": public_pass, "tree_pass": tree_pass,
            "history_pass": hist["commits_with_names"] == 0 and hist["commits_with_secret_pattern"] == 0
                            and hist["commit_messages_with_names"] == 0 and hist["commits_with_email"] == 0}  # fmt: skip
