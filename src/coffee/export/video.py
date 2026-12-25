"""[D82] A one-minute silent tour of the Tableau story: docs/media/tour.mp4, shown on the project page.

A title card, the six dashboards (each held, then slowly zoomed onto its main chart) and an end card
with the links and the methodology disclosure. Captions are burned in, so it reads with the sound
off. The captions are the workbook's own chapter headlines and carry no other numbers, so the
video cannot disagree with the dashboard. Frames are drawn with Pillow and encoded with ffmpeg
(H.264, 1280x720, 30 fps). Built by the automated process, not human-reviewed.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from coffee import ROOT
from coffee.export.tableau import AUTHOR, DUNKIN, STARBUCKS, TITLE, chapter_titles
from coffee.export.wording import DISCLOSURE

W, H, FPS = 1280, 720, 30
FADE = 0.5  # seconds of cross-fade between segments
SCREENS = ROOT / "tableau" / "screens"
OUT = ROOT / "docs" / "media"
LINKS = ROOT / "config" / "links.json"
INK, MUTED, RULE = (25, 25, 25), (95, 95, 95), (228, 228, 228)
BAND = 104  # caption band height, px

# Where each dashboard's gentle push-in ends: (center x, top y, width) in screenshot pixels (1280 x 800).
# Full screenshot width, so no axis label at either edge is cut; the push trims the white page margins
# and the dashboard headline (the caption repeats it), and the caption band covers only the footer.
FOCUS = {name: (640, 80, 1280) for name in ("Decide", "Compare", "Commute", "Predict", "Expand", "Verify")}


@dataclass
class Segment:
    kind: str  # title | chapter | end
    seconds: float
    name: str = ""
    title: str = ""
    shot: str = ""


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Segoe UI where Windows has it (as the project page uses), else the DejaVu font matplotlib ships."""
    win = Path("C:/Windows/Fonts") / ("segoeuib.ttf" if bold else "segoeui.ttf")
    if win.exists():
        return ImageFont.truetype(str(win), size)
    import matplotlib

    dv = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    return ImageFont.truetype(str(dv), size)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        nxt = f"{cur} {word}".strip()
        if draw.textlength(nxt, font=font) <= width or not cur:
            cur = nxt
        else:
            lines.append(cur)
            cur = word
    return lines + ([cur] if cur else [])


def timeline() -> list[Segment]:
    return ([Segment("title", 4.0)]
            + [Segment("chapter", 8.0, name, title, shot) for name, title, shot in chapter_titles()]
            + [Segment("end", 7.0)])  # fmt: skip


def links() -> dict:
    return json.loads(LINKS.read_text(encoding="utf-8"))


def _bars(d: ImageDraw.ImageDraw, y: int) -> None:
    d.rectangle([96, y, 96 + 120, y + 8], fill=DUNKIN)
    d.rectangle([96 + 128, y, 96 + 248, y + 8], fill=STARBUCKS)


def title_card() -> Image.Image:
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    _bars(d, 230)
    y = 262
    for line in _wrap(d, TITLE, _font(54, True), W - 192):
        d.text((96, y), line, font=_font(54, True), fill=INK)
        y += 70
    y += 18
    for line in _wrap(d, "A Tableau case study of walk-up morning coffee in Boston, and where each brand could open "
                         "next.", _font(28), W - 192):  # fmt: skip
        d.text((96, y), line, font=_font(28), fill=MUTED)
        y += 40
    d.text((96, y + 16), f"By {AUTHOR}. Independent; neither chain commissioned it.", font=_font(24), fill=MUTED)
    return im


def end_text() -> str:
    return ("Counts are observed, walk times modeled and sales projected as ranges. Sales figures compare sites; they are "
            f"not revenue forecasts. {DISCLOSURE}")  # fmt: skip


def end_card() -> Image.Image:
    lk = links()
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    _bars(d, 120)
    d.text((96, 150), "Explore the interactive dashboard", font=_font(46, True), fill=INK)
    y = 232
    rows = [("Tableau Public", "public.tableau.com, profile " + lk["tableau_public"].split("/profile/")[1].split("/")[0])
            if lk.get("tableau_public") else None,
            ("Project page", lk["page"].removeprefix("https://").rstrip("/")),
            ("Code and data", lk["repo"].removeprefix("https://"))]  # fmt: skip
    for label, value in [r for r in rows if r]:
        d.text((96, y), label, font=_font(22, True), fill=MUTED)
        d.text((300, y - 3), value, font=_font(28), fill=INK)
        y += 52
    y += 34
    d.line([96, y, W - 96, y], fill=RULE, width=2)
    y += 22
    small = _font(19)
    for line in _wrap(d, end_text(), small, W - 192):
        d.text((96, y), line, font=small, fill=MUTED)
        y += 28
    return im


def _band(seg: Segment, i: int) -> Image.Image:
    """The caption band: chapter number and name, then its headline."""
    band = Image.new("RGBA", (W, BAND), (255, 255, 255, 255))
    d = ImageDraw.Draw(band)
    d.line([0, 0, W, 0], fill=RULE + (255,), width=2)
    d.text((48, 14), f"{i}  {seg.name.upper()}", font=_font(19, True), fill=MUTED + (255,))
    d.text((48, 42), seg.title, font=_font(34, True), fill=INK + (255,))
    return band


def _page(shot: str) -> Image.Image:
    """The screenshot centered on a white page of the video's aspect ratio (1422 x 800)."""
    img = Image.open(SCREENS / shot).convert("RGB")
    pw = round(img.height * W / H)
    page = Image.new("RGB", (pw, img.height), "white")
    page.paste(img, ((pw - img.width) // 2, 0))
    return page


def _ease(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def chapter_frame(page: Image.Image, seg: Segment, band: Image.Image, t: float) -> Image.Image:
    """Hold the whole dashboard, then zoom slowly onto its main chart, then hold."""
    pw, ph = page.size
    off = (pw - 1280) // 2
    cx, top, fw = FOCUS[seg.name]
    fh = fw * H / W
    fx0 = min(max(cx + off - fw / 2, 0), pw - fw)
    fy0 = min(max(top, 0), ph - fh)
    k = _ease((t - 2.2) / 4.2)
    x0, y0 = k * fx0, k * fy0
    w = pw + k * (fw - pw)
    h = w * H / W
    frame = page.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")
    frame.alpha_composite(band, (0, H - BAND))
    return frame.convert("RGB")


def frames():
    """Every frame in order, with a short cross-fade between segments."""
    segs = timeline()
    cache, bands, n = {}, {}, 0
    for i, s in enumerate(segs):
        if s.kind == "chapter":
            cache[i], bands[i] = _page(s.shot), _band(s, n := n + 1)
    title, end = title_card(), end_card()

    def draw(i: int, t: float) -> Image.Image:
        s = segs[i]
        if s.kind == "title":
            return title
        if s.kind == "end":
            return end
        return chapter_frame(cache[i], s, bands[i], t)

    for i, s in enumerate(segs):
        steps = round(s.seconds * FPS) - (round(FADE * FPS) if i < len(segs) - 1 else 0)
        for f in range(steps):
            t = f / FPS
            im = draw(i, t)
            fade = round(FADE * FPS)
            if i > 0 and f < fade:  # blend in from the previous segment's last moments
                prev = segs[i - 1]
                im = Image.blend(draw(i - 1, prev.seconds - FADE + t), im, (f + 1) / (fade + 1))
            yield im


def _ffmpeg() -> str:
    exe = Path(sys.prefix) / "Library" / "bin" / "ffmpeg.exe"
    return str(exe) if exe.exists() else (shutil.which("ffmpeg") or "ffmpeg")


VERSION = 1  # bump when the drawing code changes, so the video is rebuilt


def fingerprint() -> str:
    """Everything the video shows: screenshots, chapter headlines, links, the disclosure, the drawing version."""
    import hashlib

    h = hashlib.sha256(json.dumps({"v": VERSION, "segments": [vars(s) for s in timeline()], "links": links(),
                                   "end": end_text(), "focus": FOCUS}, sort_keys=True).encode())  # fmt: skip
    for _, _, shot in chapter_titles():
        h.update((SCREENS / shot).read_bytes())
    return h.hexdigest()


def render(path: Path | None = None) -> dict:
    out = path or OUT / "tour.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    stamp = out.with_suffix(".json")
    fp = fingerprint()
    if out.exists() and stamp.exists() and json.loads(stamp.read_text(encoding="utf-8")).get("fingerprint") == fp:
        return {"video": out.name, "skipped": "nothing the video shows has changed"}
    cmd = [_ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "25", "-tune",
           "stillimage", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-map_metadata", "-1",
           "-metadata", f"title={TITLE}", "-metadata", f"artist={AUTHOR}", str(out)]  # fmt: skip
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    count = 0
    for im in frames():
        p.stdin.write(im.tobytes())
        count += 1
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    title_card().save(out.parent / "poster.png", optimize=True)
    res = {"video": out.name, "frames": count, "seconds": round(count / FPS, 1), "bytes": out.stat().st_size}
    stamp.write_text(json.dumps({"fingerprint": fp, **res}, indent=2) + "\n", encoding="utf-8", newline="\n")
    return res
