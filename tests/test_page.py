"""[D80] The project page: current, self-contained, plain words, and carrying the disclosure."""

import re

from coffee.export import page as pg
from coffee.export.wording import DISCLOSURE, mentions


def test_committed_page_is_current():
    assert (pg.DOCS / "index.html").read_text(encoding="utf-8") == pg.page()


def test_page_loads_nothing_from_outside():
    text = pg.page()
    assert not re.search(r"<(script|link|iframe)\b", text, re.I)
    assert not re.search(r"""src=["']https?://""", text)
    assert "@import" not in text and "url(" not in text


def test_page_links_and_images():
    text = pg.page()
    for shot in re.findall(r'src="screens/([^"]+)"', text):
        assert (pg.DOCS / "screens" / shot).exists(), shot
        assert (pg.DOCS / "screens" / shot).read_bytes() == (pg.SCREENS / shot).read_bytes(), shot
    hosts = {h for h in re.findall(r'href="https?://([^/"]+)', text)}
    assert hosts <= {"github.com", "public.tableau.com"}, hosts


def test_page_plain_words_and_disclosure():
    text = pg.page()
    assert DISCLOSURE.replace("'", "&#x27;") in text and pg.AUTHOR in text
    assert not mentions(text) and "@" not in text
    assert not re.search(r"\b[DSN]\d{2}\b|\bK-\d{6,}", re.sub(r"<[^>]+>", " ", text))
