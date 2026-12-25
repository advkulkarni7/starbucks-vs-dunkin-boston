"""D71: the 150-second walkthrough, rendered as a captioned video (no narration is recorded).

Inputs: the timed script (`docs/walkthrough_script.md`, numbers rendered from `report_metric`) and
the dashboard's own screens, captured with headless Microsoft Edge in the page's `?shot=` mode.
Each script line becomes one or more caption cards timed by length within its segment; captions
are burned in and written as WebVTT. Output: `site/media/walkthrough.mp4`, `walkthrough.vtt` and
`poster.png`. ffmpeg comes from conda-forge. Built by the automated process, not human-reviewed (D51).
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from coffee import ROOT

WORK = ROOT / "data" / "interim" / "video"
MEDIA = ROOT / "site" / "media"
W, H, BAND = 1920, 1080, 230
FPS = 30
EDGE = [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")]  # fmt: skip
SHOTS = {  # the script's Screen column -> the dashboard views shown (and page settings)
    "Decision": ("tiles", ""),
    "Outlet waterfall": ("from-license-to-door-which-outlets-count", ""),
    "Showcase route": ("coffee-on-the-way-to-the-t,showcase", ""),
    "Models and projections": ("does-each-model-beat-its-baseline-d70", ""),
    "Per-strategy robustness": ("choose-a-strategy-then-see-what-holds-post-hoc-d69", "&brand=dunkin&alpha=0.25"),
    "Pair view": ("pick-two-sites-which-partner-works-best-with-the-first", "&ebrand=starbucks"),
    "Rank heatmap": ("corridor-rank-over-the-90-runs", "&vbrand=dunkin"),
    "Desk review": ("desk-review-of-the-finalists", ""),
    "End card": (None, ""),  # [D74] a title card with the author, drawn here, not a dashboard view
}  # fmt: skip
AUTHOR = "Advait Kulkarni"
BG = (255, 255, 255)


def segments(path: Path | None = None) -> list[dict]:
    """Rows of the script table: start and end seconds, screen and caption text."""
    text = (path or ROOT / "docs" / "walkthrough_script.md").read_text(encoding="utf-8")
    out = []
    for line in text.splitlines():
        m = re.match(r"^\| (\d+)–(\d+) s \| ([^|]+) \| (.+) \|$", line)
        if m:
            out.append({"start": int(m[1]), "end": int(m[2]), "screen": m[3].strip(), "text": m[4].strip()})
    if not out or out[0]["start"] != 0:
        raise RuntimeError("no timed rows in the walkthrough script")
    for a, b in zip(out, out[1:], strict=False):
        if a["end"] != b["start"]:
            raise RuntimeError(f"gap in the script timing at {a['end']} s")
    return out


def chunks(text: str, limit: int = 175) -> list[str]:
    """Split narration into caption cards: whole sentences (two caption lines hold about 175
    characters); a longer sentence is cut at a clause break."""
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    out = []
    for p in parts:
        while len(p) > limit:
            cut = max(p.rfind("; ", 0, limit), p.rfind(", ", 0, limit))
            cut = cut if cut > limit // 3 else p.rfind(" ", 0, limit)
            out.append(p[:cut].rstrip(" ,;"))
            p = p[cut:].lstrip(" ,;")
        out.append(p)
    return out


def timings(segs: list[dict]) -> list[dict]:
    cues = []
    for s in segs:
        cs = chunks(s["text"])
        total = sum(len(c) for c in cs)
        t = float(s["start"])
        for i, c in enumerate(cs):
            d = (s["end"] - s["start"]) * len(c) / total
            end = float(s["end"]) if i == len(cs) - 1 else t + d
            cues.append({"start": t, "end": end, "text": c, "screen": s["screen"]})
            t = end
    return cues


def vtt(cues: list[dict]) -> str:
    def ts(x: float) -> str:
        ms = round(x * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"

    L = ["WEBVTT", "", "NOTE Captions for the walkthrough (D71); no narration is recorded.", ""]
    for i, c in enumerate(cues, 1):
        L += [str(i), f"{ts(c['start'])} --> {ts(c['end'])}", c["text"], ""]
    return "\n".join(L)


def _edge() -> Path:
    for p in EDGE:
        if p.exists():
            return p
    raise FileNotFoundError("Microsoft Edge is needed for the dashboard screenshots")


def screenshot(shot: str, extra: str, out: Path) -> Path:
    url = (ROOT / "site" / "index.html").as_uri() + f"?shot={shot}{extra}"
    prof = WORK / "edge-profile"
    prof.mkdir(parents=True, exist_ok=True)
    cmd = [str(_edge()), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
           "--disable-extensions", f"--user-data-dir={prof}", "--force-device-scale-factor=1.5",
           "--window-size=1500,1400", "--virtual-time-budget=8000", f"--screenshot={out}", url]  # fmt: skip
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    if not out.exists():
        raise RuntimeError(f"no screenshot for {shot}")
    return out


def end_card(out: Path) -> Path:
    """The closing title card: project, author and the methodology disclosure (D74)."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1500, 700), BG)
    d = ImageDraw.Draw(img)
    d.text((750, 170), "Boston's Morning Coffee Run", font=_font(84, True), fill=(43, 43, 43), anchor="ma")
    d.text((750, 290), "Dunkin' vs Starbucks", font=_font(48), fill=(107, 107, 107), anchor="ma")
    d.text((750, 400), f"By {AUTHOR}", font=_font(60, True), fill=(43, 43, 43), anchor="ma")
    for i, line in enumerate(["Walk times and gains modeled · sales projected · counts observed",
                              "Early store-matching labels: AI-drafted, confirmed by the author",
                              "Every later review, label and call: automated, AI-assisted, not human-reviewed"]):  # fmt: skip
        d.text((750, 500 + i * 46), line, font=_font(30), fill=(107, 107, 107), anchor="ma")
    img.save(out)
    return out


def _font(size: int, bold: bool = False):
    from PIL import ImageFont

    for name in (("segoeuib.ttf" if bold else "segoeui.ttf"), "arial.ttf"):
        p = Path(r"C:\Windows\Fonts") / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def _wrap(draw, text: str, font, width: int) -> list[str]:
    words, lines, line = text.split(), [], ""
    for w in words:
        trial = (line + " " + w).strip()
        if draw.textlength(trial, font=font) <= width:
            line = trial
        else:
            lines.append(line)
            line = w
    return [*lines, line]


_FIT: dict = {}


def fitted(shot_png: Path):
    """The screenshot cropped to its content (anything not the page background), scaled to fit
    above the caption band; cached per screen."""
    if shot_png in _FIT:
        return _FIT[shot_png]
    import numpy as np
    from PIL import Image

    img = Image.open(shot_png).convert("RGB")
    a = np.asarray(img).astype(int)
    bg = a[-5, 5]
    ys, xs = np.nonzero(np.abs(a - bg).sum(axis=2) > 24)
    pad = 24
    box = (0, 0, img.width, img.height) if not len(xs) else (
        max(0, xs.min() - pad), max(0, ys.min() - pad), min(img.width, xs.max() + pad), min(img.height, ys.max() + pad))
    content = img.crop(box)
    avail_w, avail_h = W - 80, H - BAND - 70
    s = min(avail_w / content.width, avail_h / content.height)
    _FIT[shot_png] = content.resize((max(1, int(content.width * s)), max(1, int(content.height * s))), Image.LANCZOS)
    return _FIT[shot_png]


def frame(shot_png: Path, cue: dict, seg_label: str, out: Path) -> Path:
    from PIL import Image, ImageDraw

    content = fitted(shot_png)
    avail_h = H - BAND - 70
    canvas = Image.new("RGB", (W, H), BG)
    canvas.paste(content, ((W - content.width) // 2, 60 + (avail_h - content.height) // 2))
    d = ImageDraw.Draw(canvas)
    d.text((40, 18), seg_label, font=_font(26, True), fill=(43, 43, 43))
    d.text((W - 40, 18), f"{AUTHOR} · independent case study · modeled · projected · observed", font=_font(22), fill=(107, 107, 107),
           anchor="ra")  # fmt: skip
    d.rectangle((0, H - BAND, W, H), fill=(29, 27, 23))
    f = _font(40)
    lines = _wrap(d, cue["text"], f, W - 200)[:3]
    y0 = H - BAND + (BAND - len(lines) * 52) // 2
    for i, ln in enumerate(lines):
        d.text((W // 2, y0 + i * 52), ln, font=f, fill=(250, 247, 240), anchor="ma")
    canvas.save(out)
    return out


def _ffmpeg() -> str:
    import sys

    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    cand = Path(sys.prefix) / "Library" / "bin" / "ffmpeg.exe"
    if cand.exists():
        return str(cand)
    raise FileNotFoundError("ffmpeg (conda-forge) is needed to encode the video")


def render() -> dict:
    segs = segments()
    cues = timings(segs)
    WORK.mkdir(parents=True, exist_ok=True)
    MEDIA.mkdir(parents=True, exist_ok=True)
    shots = {}
    for i, s in enumerate(segs):
        if s["screen"] not in SHOTS:
            raise KeyError(f"no dashboard view for the script's screen {s['screen']!r}")
        key, extra = SHOTS[s["screen"]]
        shots[s["screen"]] = (end_card(WORK / f"shot_{i:02d}.png") if key is None
                              else screenshot(key, extra, WORK / f"shot_{i:02d}.png"))  # fmt: skip
    frames = []
    for i, c in enumerate(cues):
        seg_i = next(j for j, s in enumerate(segs) if s["start"] <= c["start"] < s["end"])
        s = segs[seg_i]
        label = f"{seg_i + 1}/{len(segs)} · {s['screen']}"
        frames.append(frame(shots[s["screen"]], c, label, WORK / f"frame_{i:03d}.png"))
    lst = WORK / "frames.txt"
    lines = []
    for fr, c in zip(frames, cues, strict=True):
        lines += [f"file '{fr.as_posix()}'", f"duration {c['end'] - c['start']:.3f}"]
    lines.append(f"file '{frames[-1].as_posix()}'")
    lst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    mp4 = MEDIA / "walkthrough.mp4"
    cmd = [_ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
           "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "24",
           "-t", str(segs[-1]["end"]), "-movflags", "+faststart", str(mp4)]  # fmt: skip
    subprocess.run(cmd, check=True, timeout=600)
    (MEDIA / "walkthrough.vtt").write_text(vtt(cues), encoding="utf-8", newline="\n")
    from PIL import Image

    Image.open(frames[0]).resize((960, 540)).save(MEDIA / "poster.png")
    probe = subprocess.run([_ffmpeg().replace("ffmpeg", "ffprobe"), "-v", "error", "-show_entries",
                            "format=duration", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True)  # fmt: skip
    from coffee.export.site import write

    site = write()  # the page now links the video
    return {"duration_s": float(probe.stdout.strip() or 0), "cues": len(cues), "segments": len(segs),
            "bytes": mp4.stat().st_size, "site": site}  # fmt: skip
