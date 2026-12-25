"""[D82] The one-minute tour: short, captioned with the workbook's own headlines,
ending on the disclosure."""

import json

from coffee.export import video as v
from coffee.export.tableau import chapter_titles
from coffee.export.wording import DISCLOSURE, mentions


def test_timeline_is_short_and_follows_the_story():
    segs = v.timeline()
    total = sum(s.seconds for s in segs) - v.FADE * (len(segs) - 1)
    assert 45 <= total <= 65, total
    assert [s.kind for s in segs] == ["title"] + ["chapter"] * 6 + ["end"]
    assert [(s.name, s.title, s.shot) for s in segs if s.kind == "chapter"] == chapter_titles()


def test_end_card_carries_labels_caveat_and_disclosure():
    text = v.end_text()
    assert DISCLOSURE in text and "not revenue forecasts" in text
    assert "observed" in text and "projected" in text
    assert not mentions(text)


def test_focus_never_crops_the_dashboard_width():
    assert all(fw >= 1280 for _, _, fw in v.FOCUS.values())


def test_committed_video_is_current():
    stamp = json.loads((v.OUT / "tour.json").read_text(encoding="utf-8"))
    assert stamp["fingerprint"] == v.fingerprint()
    assert (v.OUT / "tour.mp4").stat().st_size == stamp["bytes"]
    assert (v.OUT / "poster.png").exists()
