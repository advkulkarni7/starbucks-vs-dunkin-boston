"""D71 and D72: the web dashboard's data, the video's caption timing and the release identity check."""

from __future__ import annotations

import re
import subprocess
import sys

import pytest

from coffee import ROOT
from coffee.export import scrub, site, video

NOREPLY = scrub.NOREPLY  # built at run time, so this file holds no address


def test_dashboard_reads_only_public_data_and_keeps_missing_as_null():
    b = site.bundle()  # unpacked: every row carries its own label and metric ID
    assert set(b["tables"]) == set(site.VIEWS) - {"headline_metrics"}
    for name, rows in b["tables"].items():
        assert rows, name
        assert all("metric_id" in r and "label" in r for r in rows), name
    ids = {m["metric_id"] for m in b["headline"]}
    from coffee.export.extracts import HEADLINE

    assert set(HEADLINE) <= ids
    text = repr(b)
    assert "nan" not in re.findall(r"\bnan\b", text.lower())


def test_dashboard_loads_nothing_from_outside():
    for f in ("index.html", "app.js", "style.css"):
        t = (site.ASSETS / f).read_text(encoding="utf-8")
        urls = re.findall(r"https?://[^\s\"')]+", t)
        assert all(u.startswith("http://www.w3.org/2000/svg") for u in urls), (f, urls)
        assert "@import" not in t and "cdn" not in t.lower()


def test_dashboard_tooltips_carry_metric_label_scenario_sources():
    t = (site.ASSETS / "app.js").read_text(encoding="utf-8")
    for k in ('"metric"', '"label"', '"scenario"', '"sources"', '"numerator"', '"denominator"'):
        assert k in t
    assert "textContent" in t and "innerHTML" not in t


def test_caption_cues_cover_the_script_without_gaps(tmp_path):
    p = tmp_path / "script.md"
    p.write_text("| Time | Screen | Narration |\n| --- | --- | --- |\n"
                 "| 0–15 s | Decision | First sentence here. A second, longer sentence that goes on for a while "
                 "with clauses, commas and more words than one caption line can hold, so it must be split. |\n"
                 "| 15–35 s | Outlet waterfall | Short. |\n", encoding="utf-8")  # fmt: skip
    segs = video.segments(p)
    cues = video.timings(segs)
    assert cues[0]["start"] == 0 and cues[-1]["end"] == 35
    assert all(abs(a["end"] - b["start"]) < 1e-9 for a, b in zip(cues, cues[1:], strict=False))
    assert all(len(c["text"]) <= 175 for c in cues)
    assert video.vtt(cues).startswith("WEBVTT")


def test_script_gap_is_refused(tmp_path):
    p = tmp_path / "script.md"
    p.write_text("| 0–15 s | Decision | A. |\n| 20–35 s | Outlet waterfall | B. |\n", encoding="utf-8")
    with pytest.raises(RuntimeError):
        video.segments(p)


def test_every_script_screen_has_a_dashboard_view():
    for s in video.segments():
        assert s["screen"] in video.SHOTS, s["screen"]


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
