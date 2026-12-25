"""[D80] The project page: docs/index.html, served by GitHub Pages from the docs/ folder.

One light page that points to the live dashboard and the repository: the six chapter titles of
the Tableau story (the same titles the workbook shows) with their screenshots, the author line,
the methodology disclosure and the data credits. It loads nothing from outside (no fonts, scripts
or trackers) and carries no result numbers of its own: those live in the dashboard and the memo,
where they are traced to metrics. Built by the automated process, not human-reviewed.
"""

from __future__ import annotations

import html
import json
import shutil

from coffee import ROOT
from coffee.export.tableau import AUTHOR, TITLE, chapter_titles
from coffee.export.wording import DISCLOSURE

DOCS = ROOT / "docs"
SCREENS = ROOT / "tableau" / "screens"
LINKS = ROOT / "config" / "links.json"

CSS = """
:root { --ink: #191919; --muted: #5f5f5f; --rule: #e4e4e4; --accent: #0b6236; --dunkin: #d9731f; }
* { box-sizing: border-box; }
body { margin: 0; background: #ffffff; color: var(--ink); font: 17px/1.55 "Segoe UI", system-ui, -apple-system, Helvetica, Arial, sans-serif; }
.wrap { max-width: 1120px; margin: 0 auto; padding: 40px 24px 56px; }
h1 { font-size: 34px; line-height: 1.2; margin: 0 0 6px; }
.by { color: var(--muted); margin: 0 0 18px; }
.lede { max-width: 780px; margin: 0 0 22px; }
.links { display: flex; flex-wrap: wrap; gap: 10px; margin: 0 0 36px; }
.links a { display: inline-block; padding: 9px 14px; border: 1px solid var(--rule); border-radius: 6px; color: var(--ink); text-decoration: none; }
.links a.primary { background: var(--accent); border-color: var(--accent); color: #ffffff; }
.links a:hover, .links a:focus { border-color: var(--ink); }
section { border-top: 1px solid var(--rule); padding: 26px 0 8px; }
h2 { font-size: 15px; letter-spacing: .04em; text-transform: uppercase; color: var(--muted); margin: 0 0 4px; }
.claim { font-size: 23px; line-height: 1.3; margin: 0 0 14px; }
img, video { display: block; width: 100%; height: auto; border: 1px solid var(--rule); border-radius: 4px; }
footer { border-top: 1px solid var(--rule); margin-top: 28px; padding-top: 18px; color: var(--muted); font-size: 14px; }
footer a, .lede a { color: var(--ink); }
"""


def links() -> dict:
    return json.loads(LINKS.read_text(encoding="utf-8"))


def page() -> str:
    lk = links()
    repo = lk["repo"].rstrip("/")
    e = html.escape
    buttons = []
    if lk.get("tableau_public"):
        buttons.append(f'<a class="primary" href="{e(lk["tableau_public"])}">Open the interactive dashboard on Tableau Public</a>')
    buttons += [f'<a href="{repo}">Code and data on GitHub</a>',
                f'<a href="{repo}/blob/main/reports/06_memo.md">Decision memo</a>',
                f'<a href="{repo}/raw/main/tableau/boston_coffee_run.twbx">Download the Tableau workbook</a>',
                f'<a href="{repo}/blob/main/docs/technical_appendix.md">Technical appendix</a>']  # fmt: skip
    sections = "\n".join(
        f'<section id="{name.lower()}">\n<h2>{i} {name}</h2>\n<p class="claim">{e(title)}</p>\n'
        f'<a href="screens/{shot}"><img src="screens/{shot}" alt="{e(name)}: {e(title)}" width="1280" height="800" '
        f'loading="{"eager" if i == 1 else "lazy"}"></a>\n</section>'
        for i, (name, title, shot) in enumerate(chapter_titles(), 1))  # fmt: skip
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(TITLE)}</title>
<meta name="description" content="A Tableau case study of walk-up morning coffee access in Boston: where Dunkin' and Starbucks could open next, built from public data.">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
<h1>{e(TITLE)}</h1>
<p class="by">By {e(AUTHOR)}. An independent case study; neither chain commissioned it.</p>
<p class="lede">This case study maps walk-up morning coffee access in Boston for Dunkin' and Starbucks and tests where
each brand could open next. It is a Tableau story in six chapters, built from public data: store licenses, the
walking network, census residents and jobs, and the city's development pipeline.</p>
<nav class="links">
{chr(10).join(buttons)}
</nav>
</header>
<main>
<section id="tour">
<h2>One-minute tour</h2>
<p class="claim">The six chapters of the story, with captions (no sound).</p>
<video controls preload="metadata" poster="media/poster.png" width="1280" height="720">
<source src="media/tour.mp4" type="video/mp4">
<a href="media/tour.mp4">Download the tour (MP4)</a>
</video>
</section>
{sections}
</main>
<footer>
<p>Counts are observed, walk times modeled and sales projected as ranges. {e(DISCLOSURE)}</p>
<p>Data: OpenStreetMap contributors (ODbL), Overture Maps Foundation, City of Boston, Boston Planning, MassGIS,
U.S. Census Bureau, MBTA and the Boston Region MPO. Full credits are in
<a href="{repo}/blob/main/public_data/ATTRIBUTION.md">ATTRIBUTION.md</a>.</p>
</footer>
</div>
</body>
</html>
"""


def write() -> dict:
    """docs/index.html, docs/.nojekyll (the Markdown in docs/ is served as is) and the screenshots."""
    out = DOCS / "screens"
    out.mkdir(parents=True, exist_ok=True)
    shots = [shot for _, _, shot in chapter_titles()]
    for shot in shots:
        shutil.copyfile(SCREENS / shot, out / shot)
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    (DOCS / "index.html").write_text(page(), encoding="utf-8", newline="\n")
    return {"page": "docs/index.html", "screens": shots, "tableau_public": links().get("tableau_public")}
