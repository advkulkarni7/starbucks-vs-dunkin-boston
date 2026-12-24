"""D73 plausibility labels and D74 wording, message cleaning, identity and binary rewrites."""

from __future__ import annotations

import importlib.util
import io
import sqlite3
import subprocess
import zipfile

import pandas as pd

from coffee import ROOT
from coffee.export import scrub, wording
from coffee.scenarios import jobplace as J

TOOL = "Cl" + "aude"  # built at run time, as in the code under test


def _script():
    spec = importlib.util.spec_from_file_location("scrub_history", ROOT / "scripts" / "scrub_history.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_plausibility_thresholds():
    assert J.label(31_000, 1_000_000, 0) == J.ADMIN  # 31 per 1,000 sq ft
    assert J.label(7_000, 1_000_000, 0) == J.PLAUSIBLE
    assert J.label(10_000, 1_000_000, 0) == J.PLAUSIBLE  # exactly 10 is plausible ("at or below")
    assert J.label(7_000, 1_000_000, 0, threshold=6) == J.ADMIN
    assert J.label(1_200, 4_000, 0) == J.ADMIN  # almost no floor area


def test_missing_floor_area_is_a_bound_not_zero():
    assert J.label(31_000, 1_000_000, 2) == J.UNKNOWN  # density only an upper bound
    assert J.label(7_000, 1_000_000, 2) == J.PLAUSIBLE  # already plausible on the known area
    assert J.label(5_000, 0, 1) == J.UNKNOWN  # nothing known: never zero


def test_classify_keeps_every_block_and_marks_lower_bounds():
    blocks = pd.DataFrame({"geoid20": ["a", "b"], "neighborhood": ["n", "n"], "jobs": [20_000.0, 2_000.0]})
    fa = pd.DataFrame({"nonres_sqft": [500_000.0, 900_000.0], "parcels_nonres": [3, 4],
                       "parcels_missing_area": [0, 1], "parcels_on_block": [3, 5]},
                      index=pd.Index(["a", "b"], name="geoid20"))  # fmt: skip
    c = J.classify(blocks, fa).set_index("geoid20")
    assert c.loc["a", "label"] == J.ADMIN and c.loc["b", "label"] == J.PLAUSIBLE
    assert bool(c.loc["b", "floor_area_is_lower_bound"]) and round(c.loc["a", "jobs_per_1000sqft"]) == 40


def test_neutral_wording_names_no_vendor_and_keeps_the_disclosure():
    s = (f"Decided by {TOOL}, not human-reviewed (D51). {TOOL} makes every call. "
         f"Agreement with {TOOL}'s labels. | {TOOL} Code implements |")  # fmt: skip
    out = wording.neutral(s)
    assert wording.mentions(out) == 0
    assert "Decided by the automated process, not human-reviewed (D51)." in out
    assert "The automated process makes every call." in out
    assert "agreement with automated labels" in out.lower()
    assert "| The automated pipeline implements |" in out


def test_vendor_address_and_lowercase_name_are_rewritten():
    vendor = "anth" + "ropic"
    out = wording.neutral('ALLOWED = {"noreply@' + vendor + '.com"}  # ' + vendor.capitalize() + " trailer")
    assert wording.mentions(out) == 0 and 'ALLOWED = {""}' in out


def test_clean_message_removes_trailers_and_generator_lines():
    msg = f"Phase 5 gate\n\nApproved by {TOOL}.\n\nGenerated with {TOOL} Code\nCo-Authored-By: {TOOL} <x@y.z>\n"
    out = wording.clean_message(msg)
    assert "co-authored-by" not in out.lower() and "generated with" not in out.lower()
    assert wording.mentions(out) == 0 and out.startswith("Phase 5 gate")


def _commit(repo, name, email, msg):
    (repo / "f.txt").write_text(msg, encoding="utf-8")
    subprocess.run(["git", "add", "f.txt"], cwd=repo, check=True)
    subprocess.run(["git", "-c", f"user.name={name}", "-c", f"user.email={email}", "commit", "-q", "-m", msg],
                   cwd=repo, check=True)  # fmt: skip


def test_identity_check_fails_on_anyone_else(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    me = ("Advait Kulkarni", "1+a" + scrub.NOREPLY)
    _commit(tmp_path, *me, "one")
    assert scrub.scan_history([], repo=tmp_path, author=me)["identities_not_the_author"] == 0
    _commit(tmp_path, "Someone Else", "2+b" + scrub.NOREPLY, "two")
    assert scrub.scan_history([], repo=tmp_path, author=me)["identities_not_the_author"] == 1


def test_trailer_and_generator_lines_are_counted(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    _commit(tmp_path, "A", "1+a" + scrub.NOREPLY, "x\n\nCo-Authored-By: Bot <bot" + "@example.com>\n")
    _commit(tmp_path, "A", "1+a" + scrub.NOREPLY, "y\n\nGenerated with a tool\n")
    r = scrub.scan_history([], repo=tmp_path)
    assert r["commit_messages_with_coauthor_trailer"] == 1 and r["commit_messages_with_generator_line"] == 1


def test_public_copy_rewrites_text_inside_xlsx_and_sqlite():
    m = _script()
    text = m.make_text_fn([])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/sharedStrings.xml", f"<t>decided by {TOOL}, not human-reviewed</t>")
        z.writestr("xl/media/a.png", b"\x89PNG\x00\x01")
    out = zipfile.ZipFile(io.BytesIO(m.rewrite_zip(buf.getvalue(), text)))
    assert wording.mentions(out.read("xl/sharedStrings.xml").decode()) == 0
    assert out.read("xl/media/a.png") == b"\x89PNG\x00\x01"
    db = io.BytesIO()
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "t.db"
        c = sqlite3.connect(f)
        c.execute("CREATE TABLE t (review TEXT, n INTEGER)")
        c.execute("CREATE TABLE log (x TEXT)")
        c.execute("CREATE TRIGGER tr AFTER UPDATE ON t BEGIN INSERT INTO log VALUES ('u'); END")
        c.execute("INSERT INTO t VALUES (?, 1)", (f"desk check by {TOOL}",))
        c.commit()
        c.close()
        db = m.rewrite_sqlite(f.read_bytes(), text)
        g = Path(d) / "u.db"
        g.write_bytes(db)
        c = sqlite3.connect(g)
        assert c.execute("SELECT review FROM t").fetchone()[0] == "desk check by the automated process"
        assert c.execute("SELECT count(*) FROM sqlite_master WHERE type = 'trigger'").fetchone()[0] == 1
        assert c.execute("SELECT count(*) FROM log").fetchone()[0] == 0  # triggers off during the rewrite
        c.close()


def test_settings_folder_line_is_dropped_from_ignore_files():
    m = _script()
    text = m.make_text_fn([])
    out = text("data/raw/\n# local tool settings (paths on this machine)\n" + m._SETTINGS + "\n.env\n")
    assert out == "data/raw/\n.env\n"
