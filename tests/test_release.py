"""D72: the release identity check. [D79] The web dashboard and video tests went with them."""

from __future__ import annotations

import subprocess
import sys

from coffee import ROOT
from coffee.export import scrub

NOREPLY = scrub.NOREPLY  # built at run time, so this file holds no address


def _commit(repo, email, msg, text):
    (repo / "f.txt").write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "f.txt"], cwd=repo, check=True)
    subprocess.run(["git", "-c", f"user.email={email}", "-c", "user.name=Test", "commit", "-q", "-m", msg],
                   cwd=repo, check=True)  # fmt: skip


def test_identity_check_counts_private_emails_only(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    _commit(tmp_path, "someone@example.com", "first", "one")
    r = scrub.scan_history(["zzzz-not-a-name"], repo=tmp_path)
    assert r["identity_emails_not_noreply"] == 1
    _commit(tmp_path, "12345+tester" + NOREPLY, "second", "two")
    r = scrub.scan_history(["zzzz-not-a-name"], repo=tmp_path)
    assert r["identity_emails_not_noreply"] == 1  # the first commit still carries the private one
    assert r["commits_with_email"] == 0  # example.com in a patch is a documentation domain


def test_message_email_is_counted(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    _commit(tmp_path, "1+t" + NOREPLY, "contact person" + "@uni-test.edu for data", "x")
    r = scrub.scan_history([], repo=tmp_path)
    assert r["commit_messages_with_email"] == 1 and r["identity_emails_not_noreply"] == 0


def test_publish_script_refuses_inside_the_repository():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "scrub_history.py"), "--target", str(ROOT / "x")],
                         capture_output=True, text=True)  # fmt: skip
    assert out.returncode == 2 and "outside" in out.stderr
