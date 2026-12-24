"""[D75] The Tableau workbook: the plan's 10 views in 6 chapters (D12), built from public_data/.

Writes tableau/boston_coffee_run.twbx: the workbook plus the CSVs it reads, so it opens in Tableau
Desktop or the free Tableau Public app with no other files. The XML follows the format Tableau
Desktop 2026.3 writes, checked against the sample workbooks that ship with it. Every number comes
from public_data/; observed, modeled and projected labels travel in titles and tooltips, and the
footer carries the author and the methodology disclosure (D74).
"""

from __future__ import annotations

import hashlib
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "public_data"
OUT = ROOT / "tableau"
NAME = "boston_coffee_run"
AUTHOR = "Advait Kulkarni"
TITLE = "Boston's Morning Coffee Run: Dunkin' vs Starbucks"
BUILD = "2026.3.0 (20263.26.1214.1327)"
DW, DH = 1280, 780  # dashboard size, px
SW, SH = 1300, 960  # story size, px

# Palette: plan Phase 6 hues on a plain white page (the user asked for light only)
DUNKIN, STARBUCKS, BOTH, NEITHER, UNKNOWN = "#d9731f", "#0b6236", "#7048c8", "#9a9a9a", "#d9d9d9"
INK, MUTED, FAINT, DARK = "#191919", "#666666", "#c8c8c8", "#3a3a3a"
STATUS = {"kept": DARK, "tied": "#b8860b", "dropped": FAINT}

FOOTER = (f"By {AUTHOR}. Independent case study; neither chain commissioned it. Counts are observed, walk "
          "times and gains are modeled, sales are projected as P10 to P90 ranges under stated assumptions. "
          "From D51 on, every review, label and call was made by an automated, AI-assisted process and was not "
          "human-reviewed, so accuracy figures are agreement with automated labels. Data: public_data/ "
          "(sources in ATTRIBUTION.md; OpenStreetMap data under the ODbL).")


# ---------------------------------------------------------------- XML
def esc(v) -> str:
    return (str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&apos;").replace("\n", "&#10;"))  # fmt: skip


class X:
    """An XML element written the way Tableau writes it (single quotes, sorted attributes)."""

    __slots__ = ("tag", "attrs", "kids", "text")

    def __init__(self, tag: str, attrs: dict | None = None, kids=None, text=None):
        self.tag, self.attrs, self.kids, self.text = tag, attrs or {}, [k for k in kids or [] if k is not None], text

    def add(self, *kids) -> X:
        self.kids.extend(k for k in kids if k is not None)
        return self

    def lines(self, d: int = 0) -> list[str]:
        pad = "  " * d
        a = "".join(f" {k}='{esc(v)}'" for k, v in sorted(self.attrs.items()) if v is not None)
        if self.text is not None:
            return [f"{pad}<{self.tag}{a}>{esc(self.text)}</{self.tag}>"]
        if not self.kids:
            return [f"{pad}<{self.tag}{a} />"]
        out = [f"{pad}<{self.tag}{a}>"]
        for k in self.kids:
            out += k.lines(d + 1)
        return out + [f"{pad}</{self.tag}>"]

    def render(self) -> str:
        return "\n".join(self.lines())


def uid(key: str, n: int = 28) -> str:
    num = int.from_bytes(hashlib.sha256(key.encode()).digest(), "big")
    s = ""
    while len(s) < n:
        num, r = divmod(num, 36)
        s += "0123456789abcdefghijklmnopqrstuvwxyz"[r]
    return s


def guid(key: str) -> str:
    h = hashlib.sha256(key.encode()).hexdigest().upper()
    return "{" + f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}" + "}"


def runs(*parts) -> X:
    """Formatted text: each part is a string or (text, {run attributes})."""
    out = X("formatted-text")
    for p in parts:
        text, attrs = (p, {}) if isinstance(p, str) else p
        out.add(X("run", attrs, text=text))
    return out


# ---------------------------------------------------------------- parameters
@dataclass
class Param:
    key: str
    caption: str
    values: list[str]
    default: str | None = None

    @property
    def ref(self) -> str:
        return f"[Parameters].[{self.key}]"

    def column(self) -> X:
        lit = f'"{self.default or self.values[0]}"'
        return X("column", {"caption": self.caption, "datatype": "string", "name": f"[{self.key}]",
                            "param-domain-type": "list", "role": "measure", "type": "nominal", "value": lit},
                 [X("calculation", {"class": "tableau", "formula": lit}),
                  X("members", kids=[X("member", {"value": f'"{v}"'}) for v in self.values])])  # fmt: skip


READINGS = {  # data value -> label; the first is the main reading (D73)
    "likely administrative set aside": "Main (D73): likely administrative blocks set aside",
    "all blocks": "Every job block counted",
    "flagged blocks set aside": "Every flagged block set aside",
    "likely administrative set aside (6 per 1,000 sq ft)": "D73 at 6 jobs per 1,000 sq ft",
}
P_BRAND = Param("P Brand", "Brand", ["Dunkin'", "Starbucks"])
P_WHO = Param("P Who", "Counting", ["2020 residents", "Modeled current residents", "Jobs"])
P_VENUE = Param("P Venue", "Venue set", ["Street entrances only", "Street plus counters in public hosts"])
P_MIN = Param("P Minutes", "Minutes", ["5", "10", "15"], "10")
P_JOBS = Param("P Jobs", "Job reading", list(READINGS.values()))
PARAMS = {p.key: p for p in (P_BRAND, P_WHO, P_VENUE, P_MIN, P_JOBS)}

BRAND = 'IF LOWER([brand]) = "dunkin" THEN "Dunkin\'" ELSE "Starbucks" END'
WHO = ('CASE [weight] WHEN "pop" THEN "2020 residents" WHEN "pop_now" THEN "Modeled current residents" '
       'WHEN "jobs" THEN "Jobs" END')  # fmt: skip
VENUE = 'IF [venue_set] = "primary_set" THEN "Street entrances only" ELSE "Street plus counters in public hosts" END'
READING = "CASE [jobs] " + " ".join(f'WHEN "{k}" THEN "{v}"' for k, v in READINGS.items()) + " END"


# ---------------------------------------------------------------- data sources
DER = {"none": "None", "sum": "Sum", "avg": "Avg", "min": "Min", "max": "Max", "attr": "Attribute",
       "cnt": "Count", "usr": "User"}  # fmt: skip
TYP = {"nk": "nominal", "ok": "ordinal", "qk": "quantitative"}
REFS: dict[str, Ref] = {}


class Ref:
    """A field as a sheet uses it: [datasource].[derivation:column:type]."""

    def __init__(self, src: Source, col: str, agg: str, kind: str):
        self.src, self.col, self.agg, self.kind = src, col, agg, kind
        REFS[str(self)] = self

    @property
    def inst(self) -> str:
        return f"[{self.agg}:{self.col}:{self.kind}]"

    def __str__(self) -> str:
        return f"[{self.src.name}].{self.inst}"

    def instance(self) -> X:
        return X("column-instance", {"column": f"[{self.col}]", "derivation": DER[self.agg], "name": self.inst,
                                     "pivot": "key", "type": TYP[self.kind]})  # fmt: skip


@dataclass
class Calc:
    caption: str
    formula: str
    datatype: str
    role: str
    type: str
    fmt: str | None


class Source:
    def __init__(self, file: str, caption: str, captions: dict | None = None, fmt: dict | None = None,
                 strings=(), dims=(), geo: dict | None = None):  # fmt: skip
        self.file, self.stem, self.caption = file, file.removesuffix(".csv"), caption
        df = pd.read_csv(DATA / file, dtype={c: str for c in strings})
        self.order = list(df.columns)
        self.types = {}
        for c in df.columns:
            t = df[c].dtype
            if c in strings or not pd.api.types.is_numeric_dtype(t) or pd.api.types.is_bool_dtype(t):
                self.types[c] = "string"
            elif pd.api.types.is_integer_dtype(t):
                self.types[c] = "integer"
            else:
                self.types[c] = "real"
        self.name = "federated." + uid("ds:" + file)
        self.conn = "textscan." + uid("tx:" + file)
        self.obj = f"{file}_{hashlib.sha256(file.encode()).hexdigest()[:32].upper()}"
        self.captions, self.fmt, self.dims, self.geo = captions or {}, fmt or {}, set(dims), geo or {}
        self.calcs: dict[str, Calc] = {}
        self.palettes: list[tuple[str, str, dict]] = []  # (attr, field, {value: to})

    # fields
    def calc(self, caption: str, formula: str, datatype="string", role="dimension", type_="nominal", fmt=None) -> str:
        key = "Calculation_" + str(int(hashlib.sha256(f"{self.file}:{caption}".encode()).hexdigest(), 16))[:19]
        self.calcs[key] = Calc(caption, formula, datatype, role, type_, fmt)
        return key

    def d(self, col: str) -> Ref:  # discrete dimension
        return Ref(self, col, "none", "nk")

    def o(self, col: str) -> Ref:  # discrete ordinal (a number used as a header)
        return Ref(self, col, "none", "ok")

    def c(self, col: str) -> Ref:  # continuous dimension (a number used as an axis)
        return Ref(self, col, "none", "qk")

    def m(self, col: str, agg: str = "sum") -> Ref:
        return Ref(self, col, agg, "qk")

    def u(self, key: str) -> Ref:  # an aggregate calculation
        return Ref(self, key, "usr", "qk")

    def attr(self, col: str) -> Ref:
        return Ref(self, col, "attr", "nk")

    @property
    def names(self) -> str:
        return f"[{self.name}].[:Measure Names]"

    @property
    def values(self) -> str:
        return f"[{self.name}].[Multiple Values]"

    def palette(self, attr: str, field: str, mapping: dict) -> None:
        self.palettes.append((attr, field, mapping))

    def tooltips(self) -> list[tuple[str, str]]:
        """[spec] the provenance fields every metric's tooltip carries."""
        return [("tooltip", str(self.attr(c))) for c in ("label", "metric_id", "scenario", "source_dates")
                if c in self.types]  # fmt: skip

    # XML
    def column(self, col: str) -> X:
        if col in self.calcs:
            c = self.calcs[col]
            return X("column", {"caption": c.caption, "datatype": c.datatype, "default-format": c.fmt,
                                "name": f"[{col}]", "role": c.role, "type": c.type},
                     [X("calculation", {"class": "tableau", "formula": c.formula})])  # fmt: skip
        t = self.types[col]
        numeric = t in ("integer", "real")
        role = "measure" if numeric and col not in self.dims else "dimension"
        kind = "quantitative" if role == "measure" else ("ordinal" if numeric else "nominal")
        return X("column", {"caption": self.captions.get(col), "datatype": t, "default-format": self.fmt.get(col),
                            "name": f"[{col}]", "role": role, "semantic-role": self.geo.get(col), "type": kind})  # fmt: skip

    def relation(self, tag: str) -> X:
        cols = X("columns", {"character-set": "UTF-8", "header": "yes", "locale": "en_US", "separator": ","},
                 [X("column", {"datatype": self.types[c], "name": c, "ordinal": str(i)}) for i, c in enumerate(self.order)])  # fmt: skip
        return X(tag, {"connection": self.conn, "name": self.file, "table": f"[{self.stem}#csv]", "type": "table"}, [cols])

    def xml(self) -> X:
        conn = X("connection", {"class": "federated"}, [
            X("named-connections", kids=[X("named-connection", {"caption": self.stem, "name": self.conn}, [
                X("connection", {"class": "textscan", "directory": "Data/public_data", "filename": self.file,
                                 "password": "", "server": ""})])]),
            self.relation("_.fcp.ObjectModelEncapsulateLegacy.false...relation"),
            self.relation("_.fcp.ObjectModelEncapsulateLegacy.true...relation")])  # fmt: skip
        ds = X("datasource", {"caption": self.caption, "inline": "true", "name": self.name, "version": "18.1"},
               [conn, X("aliases", {"enabled": "yes"})])
        for c in self.order:
            if c in self.captions or c in self.fmt or c in self.dims or c in self.geo:
                ds.add(self.column(c))
        for k in self.calcs:
            ds.add(self.column(k))
        ds.add(X("_.fcp.ObjectModelTableType.true...column", {
            "caption": self.stem, "datatype": "table", "name": f"[__tableau_internal_object_id__].[{self.obj}]",
            "role": "measure", "type": "quantitative"}))  # fmt: skip
        for _, field, _ in self.palettes:
            m = re.fullmatch(r"\[(none):(.+):(nk)\]", field)
            if m:
                ds.add(Ref(self, m.group(2), "none", "nk").instance())
        ds.add(X("layout", {"dim-ordering": "alphabetic", "measure-ordering": "alphabetic", "show-structure": "true"}))
        if self.palettes:
            rule = X("style-rule", {"element": "mark"})
            for attr, field, mapping in self.palettes:
                rule.add(X("encoding", {"attr": attr, "field": field, "type": "palette"},
                           [X("map", {"to": to}, [X("bucket", text=f'"{v}"')]) for v, to in mapping.items()]))
            ds.add(X("style", kids=[rule]))
        ds.add(X("semantic-values", kids=[X("semantic-value", {"key": "[Country].[Name]", "value": '"United States"'})]))
        ds.add(X("_.fcp.ObjectModelEncapsulateLegacy.true...object-graph", kids=[X("objects", kids=[
            X("object", {"caption": self.stem, "id": self.obj}, [
                X("properties", {"context": ""}, [self.relation("relation")])])])]))  # fmt: skip
        return ds

    def base_cols(self, col: str, seen: set) -> None:
        """The column and, for a calculation, every column it reads."""
        if col in seen:
            return
        seen.add(col)
        if col in self.calcs:
            for ref in re.findall(r"\[([^\]]+)\]", self.calcs[col].formula):
                if ref in self.types or ref in self.calcs:
                    self.base_cols(ref, seen)


# ---------------------------------------------------------------- sheets
def mn_filter(src: Source, refs: list[Ref]) -> X:
    return X("filter", {"class": "categorical", "column": src.names}, [
        X("groupfilter", {"function": "union", "user:op": "manual"},
          [X("groupfilter", {"function": "member", "level": "[:Measure Names]", "member": f'"{r}"'}) for r in refs])])  # fmt: skip


def mn_sort(src: Source, refs: list[Ref]) -> X:
    return X("manual-sort", {"column": src.names, "direction": "ASC"},
             [X("dictionary", kids=[X("bucket", text=f'"{r}"') for r in refs])])


def member(ref: Ref, value, context: bool = False) -> X:
    lit = "true" if value is True else f'"{value}"'
    return X("filter", {"class": "categorical", "column": str(ref), "context": "true" if context else None}, [
        X("groupfilter", {"function": "member", "level": ref.inst, "member": lit, "user:ui-domain": "database",
                          "user:ui-enumeration": "inclusive", "user:ui-marker": "enumerate"})])  # fmt: skip


def in_range(ref: Ref, lo=None, hi=None) -> X:
    return X("filter", {"class": "quantitative", "column": str(ref), "included-values": "in-range"},
             [X("min", text=str(lo)) if lo is not None else None, X("max", text=str(hi)) if hi is not None else None])


def top(ref: Ref, n: int, expression: str) -> X:
    return X("filter", {"class": "categorical", "column": str(ref)}, [
        X("groupfilter", {"count": str(n), "end": "top", "function": "end", "units": "records",
                          "user:ui-marker": "end", "user:ui-top-by-field": "true"}, [
            X("groupfilter", {"direction": "DESC", "expression": expression, "function": "order", "user:ui-marker": "order"}, [
                X("groupfilter", {"function": "level-members", "level": ref.inst, "user:ui-enumeration": "all",
                                  "user:ui-marker": "enumerate"})])])])  # fmt: skip


def manual(ref: Ref, values: list[str]) -> X:
    return X("manual-sort", {"column": str(ref), "direction": "ASC"},
             [X("dictionary", kids=[X("bucket", text=f'"{v}"') for v in values])])


def computed(ref: Ref, using: Ref, direction: str = "DESC") -> X:
    return X("computed-sort", {"column": str(ref), "direction": direction, "using": str(using)})


def pane(mark: str, enc=(), pid=None, axis: tuple[str, str] | None = None, style=(), refline: X | None = None) -> X:
    p = X("pane", {"id": pid, "selection-relaxation-option": "selection-relaxation-allow"})
    if axis:
        p.attrs[f"{axis[0]}-axis-name"] = axis[1]
    p.add(X("view", kids=[X("breakdown", {"value": "auto"})]), X("mark", {"class": mark}))
    if enc:
        p.add(X("encodings", kids=[X(t, {"column": c}) for t, c in enc]))
    p.add(refline)
    rules = list(style)
    if rules:
        p.add(X("style", kids=[X("style-rule", {"element": "mark"}, [X("format", {"attr": a, "value": v}) for a, v in rules])]))
    return p


def refline(axis_col: str, value: Ref, label: str) -> X:
    return X("reference-line", {"axis-column": axis_col, "enable-instant-analytics": "false", "formula": "min",
                                "id": "refline0", "label": label, "label-type": "custom", "scope": "per-table",
                                "value-column": str(value), "z-order": "1"})  # fmt: skip


def axis(field, scope: str, title: str | None = None, lo=None, hi=None, hide: bool = False, fold: bool = False) -> list[X]:
    out = []
    if lo is not None and hi is not None:
        out.append(X("encoding", {"attr": "space", "class": "0", "field": str(field), "field-type": "quantitative",
                                  "max": None if hi is None else str(hi), "min": None if lo is None else str(lo),
                                  "range-type": "fixed", "scope": scope, "type": "space"}))  # fmt: skip
    if fold:
        out.append(X("encoding", {"attr": "space", "class": "0", "field": str(field), "field-type": "quantitative",
                                  "fold": "true", "scope": scope, "synchronized": "true", "type": "space"}))  # fmt: skip
    if hide:
        out.append(X("format", {"attr": "display", "class": "0", "field": str(field), "scope": scope, "value": "false"}))
    if title is not None:
        out.append(X("format", {"attr": "title", "class": "0", "field": str(field), "scope": scope, "value": title}))
    return out


@dataclass
class Sheet:
    name: str
    title: str
    src: Source
    rows: str
    cols: str
    panes: list
    filters: tuple = ()
    sorts: tuple = ()
    axes: tuple = ()
    formats: tuple = ()  # (element, field, value): text formats
    is_map: bool = False
    hide_headers: tuple = ()  # fields whose header is hidden

    def xml(self) -> X:
        style = X("style")
        if self.axes:
            style.add(X("style-rule", {"element": "axis"}, list(self.axes)))
        for element in ("cell", "label"):
            fs = [X("format", {"attr": "text-format", "field": f, "value": v}) for e, f, v in self.formats if e == element]
            if fs:
                style.add(X("style-rule", {"element": element}, fs))
        if self.hide_headers:
            style.add(X("style-rule", {"element": "header"},
                        [X("format", {"attr": "display", "field": str(f), "value": "false"}) for f in self.hide_headers]))
        style.add(X("style-rule", {"element": "table"}, [X("format", {"attr": "show-null-value-warning", "value": "false"})]))
        style.add(X("style-rule", {"element": "worksheet"}, [X("format", {"attr": "display-field-labels", "scope": "cols", "value": "false"})]))
        style.add(X("style-rule", {"element": "gridline"}, [X("format", {"attr": "stroke-color", "value": "#eeeeee"})]))
        if self.is_map:
            style.add(X("style-rule", {"element": "map"}, [X("format", {"attr": "washout", "value": "0.0"}),
                                                           X("format", {"attr": "map-style", "value": "light"})]))
        table = X("table", kids=[style, X("panes", kids=self.panes), X("rows", text=self.rows), X("cols", text=self.cols)])
        body = list(self.filters) + list(self.sorts)
        text = "\n".join(table.lines() + sum((b.lines() for b in body), []))
        used = sorted({m for m in re.findall(r"\[federated\.[a-z0-9]+\]\.\[[^\]]+\]", text.replace("&quot;", '"'))
                       if m in REFS}, key=lambda m: m)  # fmt: skip
        seen: set[str] = set()
        for m in used:
            self.src.base_cols(REFS[m].col, seen)
        params = sorted({k for c in seen if c in self.src.calcs
                         for k in re.findall(r"\[Parameters\]\.\[([^\]]+)\]", self.src.calcs[c].formula)})  # fmt: skip
        view = X("view")
        dss = X("datasources", kids=[X("datasource", {"caption": self.src.caption, "name": self.src.name})])
        if params:  # the sheet's own data source comes first: Tableau takes the first as primary
            dss.add(X("datasource", {"name": "Parameters"}))
        view.add(dss)
        if self.is_map:
            view.add(X("mapsources", kids=[X("mapsource", {"name": "Tableau"})]))
        if params:
            view.add(X("datasource-dependencies", {"datasource": "Parameters"}, [PARAMS[k].column() for k in params]))
        insts = {REFS[m].inst: REFS[m].instance() for m in used}
        view.add(X("datasource-dependencies", {"datasource": self.src.name},
                   [self.src.column(c) for c in sorted(seen)] + [insts[k] for k in sorted(insts)]))
        view.add(*body)
        slices = [b.attrs["column"] for b in self.filters]
        if slices:
            view.add(X("slices", kids=[X("column", text=s) for s in slices]))
        view.add(X("aggregation", {"value": "true"}))
        table.kids.insert(0, view)
        return X("worksheet", {"name": self.name}, [
            X("layout-options", kids=[X("title", kids=[runs((self.title, {"bold": "true", "fontsize": "11", "fontcolor": INK}))])]),
            table, X("simple-id", {"uuid": guid("ws:" + self.name)})])  # fmt: skip

    def window(self, hidden: bool = True, active: bool = False) -> X:
        cards = X("cards", kids=[
            X("edge", {"name": "left"}, [X("strip", {"size": "160"}, [X("card", {"type": "pages"}), X("card", {"type": "filters"}),
                                                                        X("card", {"type": "marks"})])]),
            X("edge", {"name": "top"}, [X("strip", {"size": "2147483647"}, [X("card", {"type": "columns"})]),
                                        X("strip", {"size": "2147483647"}, [X("card", {"type": "rows"})]),
                                        X("strip", {"size": "31"}, [X("card", {"type": "title"})])])])  # fmt: skip
        return X("window", {"class": "worksheet", "hidden": "true" if hidden else None, "maximized": "true" if active else None, "name": self.name},
                 [cards, X("simple-id", {"uuid": guid("win:" + self.name)})])


# ---------------------------------------------------------------- dashboards
@dataclass
class Z:
    kind: str  # vert | horz | sheet | text | param | blank
    size: int | None = None  # px along the parent's direction; None shares what is left
    kids: tuple = ()
    name: str | None = None
    text: X | None = None
    param: Param | None = None
    margin: int = 4


def place(z: Z, x: float, y: float, w: float, h: float, ids: list[int], fixed: int | None) -> X:
    ids[0] += 1
    a = {"id": str(ids[0]), "x": str(round(x / DW * 100000)), "y": str(round(y / DH * 100000)),
         "w": str(round(w / DW * 100000)), "h": str(round(h / DH * 100000))}  # fmt: skip
    if fixed is not None:
        a |= {"fixed-size": str(fixed), "is-fixed": "true"}
    style = X("zone-style", kids=[X("format", {"attr": "border-style", "value": "none"}),
                                  X("format", {"attr": "margin", "value": str(z.margin)})])
    if z.kind in ("vert", "horz"):
        el = X("zone", a | {"param": z.kind, "type-v2": "layout-flow"})
        span = h if z.kind == "vert" else w
        free = span - sum(k.size for k in z.kids if k.size)
        share = free / max(1, sum(1 for k in z.kids if not k.size))
        pos = y if z.kind == "vert" else x
        for k in z.kids:
            s = k.size or share
            if z.kind == "vert":
                el.add(place(k, x, pos, w, s, ids, k.size))
            else:
                el.add(place(k, pos, y, s, h, ids, k.size))
            pos += s
        return el
    if z.kind == "sheet":
        return X("zone", a | {"name": z.name}, [style])
    if z.kind == "text":
        return X("zone", a | {"type-v2": "text"}, [z.text, style])
    if z.kind == "param":
        return X("zone", a | {"mode": "compact", "param": z.param.ref, "type-v2": "paramctrl"}, [style])
    return X("zone", a | {"type-v2": "empty"})


def text(*parts, size=None, margin=4) -> Z:
    return Z("text", size=size, text=runs(*parts), margin=margin)


def headline(title: str, sub: str) -> list[Z]:
    return [text((title, {"bold": "true", "fontsize": "18", "fontcolor": INK}), size=40, margin=6),
            text((sub, {"fontsize": "10", "fontcolor": MUTED}), size=48, margin=6)]


def footer() -> Z:
    return text((FOOTER, {"fontsize": "8", "fontcolor": MUTED}), size=44, margin=6)


@dataclass
class Dash:
    name: str
    layout: Z
    sheets: list[str]

    def params(self) -> list[Param]:
        out, stack = [], [self.layout]
        while stack:
            z = stack.pop()
            if z.kind == "param" and z.param not in out:
                out.append(z.param)
            stack.extend(z.kids)
        return out

    def xml(self) -> X:
        ids = [0]
        root = X("zone", {"h": "100000", "id": "0", "type-v2": "layout-basic", "w": "100000", "x": "0", "y": "0"},
                 [place(self.layout, 0, 0, DW, DH, ids, None)])
        root.attrs["id"] = str(ids[0] + 1)
        d = X("dashboard", {"_.fcp.AccessibleZoneTabOrder.true...enable-sort-zone-taborder": "true", "name": self.name}, [
            X("style"), X("size", {"maxheight": str(DH), "maxwidth": str(DW), "minheight": str(DH), "minwidth": str(DW)})])  # fmt: skip
        ps = self.params()
        if ps:
            d.add(X("datasources", kids=[X("datasource", {"name": "Parameters"})]),
                  X("datasource-dependencies", {"datasource": "Parameters"}, [p.column() for p in ps]))
        d.add(X("zones", kids=[root]), X("simple-id", {"uuid": guid("db:" + self.name)}))
        return d

    def window(self, active: bool) -> X:
        return X("window", {"class": "dashboard", "maximized": "true" if active else None, "name": self.name}, [
            X("viewpoints", kids=[X("viewpoint", {"name": s}, [X("zoom", {"type": "entire-view"})]) for s in self.sheets]),
            X("active", {"id": "-1"}), X("simple-id", {"uuid": guid("dwin:" + self.name)})])  # fmt: skip


def story(name: str, title: str, points: list[tuple[str, str]]) -> X:
    def z(v, total):
        return str(round(v / total * 100000))

    head, nav = 44, 110
    return X("dashboard", {"name": name, "type": "storyboard"}, [
        X("layout-options", kids=[X("title", kids=[runs((title, {"bold": "true", "fontsize": "18", "fontcolor": INK}))])]),
        X("style", kids=[X("style-rule", {"element": "story-point-caption"}, [X("format", {"attr": "background-color", "value": "#f3f3f3"})])]),
        X("size", {"maxheight": str(SH), "maxwidth": str(SW), "minheight": str(SH), "minwidth": str(SW)}),
        X("zones", kids=[X("zone", {"h": "100000", "id": "2", "type-v2": "layout-basic", "w": "100000", "x": "0", "y": "0"}, [
            X("zone", {"h": "100000", "id": "1", "param": "vert", "removable": "false", "type-v2": "layout-flow", "w": "100000", "x": "0", "y": "0"}, [
                X("zone", {"h": z(head, SH), "id": "3", "type-v2": "title", "w": "100000", "x": "0", "y": "0"}),
                X("zone", {"fixed-size": str(nav), "h": z(nav, SH), "id": "4", "is-fixed": "true", "paired-zone-id": "5", "removable": "false",
                           "type-v2": "flipboard-nav", "w": "100000", "x": "0", "y": z(head, SH)}),
                X("zone", {"h": z(SH - head - nav, SH), "id": "5", "paired-zone-id": "4", "removable": "false", "type-v2": "flipboard",
                           "w": "100000", "x": "0", "y": z(head + nav, SH)}, [
                    X("flipboard", {"active-id": "1", "nav-type": "caption", "show-nav-arrows": "true"}, [
                        X("story-points", kids=[X("story-point", {"caption": cap, "captured-sheet": sheet, "id": str(i)})
                                                for i, (cap, sheet) in enumerate(points, 1)])])])])])]),
        X("simple-id", {"uuid": guid("story:" + name)})])  # fmt: skip


def nice(v: float) -> float:
    """A round axis end a little above v."""
    import math

    step = 10 ** math.floor(math.log10(v * 1.08))
    return math.ceil(v * 1.08 / step * 5) * step / 5


# ---------------------------------------------------------------- the workbook
def build() -> tuple[list[Source], list[Sheet], list[Dash], X]:
    REFS.clear()
    S: list[Sheet] = []
    n0 = 'n#,##0'

    # Chapter 1: decide ------------------------------------------------------------------
    dec = Source("decision_corridors.csv", "Decision cards", strings=("main_reading",),
                 captions={"corridor_id": "Corridor", "candidate_id": "Site", "role": "Role",
                           "new_residents_10min_modeled": "New residents (10 min)", "new_jobs_10min_modeled": "New jobs (10 min)",
                           "survival_5y_modeled": "5-year survival", "net_sales_p10_d73": "Sales P10",
                           "net_sales_p50_d73": "Sales P50", "net_sales_p90_d73": "Sales P90", "field_zoning": "Zoning (desk check)",
                           "lon": "Longitude", "lat": "Latitude"},
                 fmt={"new_residents_10min_modeled": n0, "new_jobs_10min_modeled": n0, "survival_5y_modeled": "p0%",
                      "net_sales_p10_d73": n0, "net_sales_p50_d73": n0, "net_sales_p90_d73": n0},
                 geo={"lon": "[Geographical].[Longitude]", "lat": "[Geographical].[Latitude]"})  # fmt: skip
    b = dec.calc("Brand", BRAND)
    card = dec.calc("Card", 'IF [main_reading] = "True" THEN "Main pick (D73)" ELSEIF [role] = "base-setting pick" '
                            'THEN "Base-setting pick" ELSEIF CONTAINS([role], "closest") THEN "Near miss" ELSE "Rejected: zoning" END')  # fmt: skip
    unit = dec.calc("Brand (sales unit)", 'IF LOWER([brand]) = "dunkin" THEN "Dunkin\' (sales: index, avg store = 100)" '
                                            'ELSE "Starbucks (sales: USD a year)" END')  # fmt: skip
    dec.palette("color", dec.d(b).inst, {"Dunkin'": DUNKIN, "Starbucks": STARBUCKS})
    S.append(Sheet("Decision map", "Main picks, base-setting picks, near misses and the rejection (modeled)", dec,
                   rows=str(dec.m("lat", "avg")), cols=str(dec.m("lon", "avg")), is_map=True,
                   panes=[pane("Circle", [("color", str(dec.d(b))), ("lod", str(dec.d("candidate_id"))),
                                         ("text", str(dec.d("corridor_id"))), ("text", str(dec.d(card))),
                                         ("tooltip", str(dec.attr("role"))), ("tooltip", str(dec.attr("field_zoning")))] + dec.tooltips(),
                               style=[("mark-labels-show", "true"), ("mark-labels-cull", "true"), ("size", "2.4")])]))  # fmt: skip
    meas = [dec.m("new_residents_10min_modeled"), dec.m("new_jobs_10min_modeled"), dec.m("survival_5y_modeled", "avg"),
            dec.m("net_sales_p10_d73"), dec.m("net_sales_p50_d73"), dec.m("net_sales_p90_d73")]
    S.append(Sheet("Decision cards", "Evidence cards: gains and survival modeled, sales projected (P10 to P90, D73 reading)", dec,
                   rows=f"({dec.d(unit)} / {dec.d(card)} / {dec.d('corridor_id')})", cols=dec.names,
                   panes=[pane("Text", [("text", dec.values)] + dec.tooltips())],
                   filters=(mn_filter(dec, meas),),
                   sorts=(mn_sort(dec, meas), manual(dec.d(card), ["Main pick (D73)", "Base-setting pick", "Near miss", "Rejected: zoning"]))))  # fmt: skip

    rr = Source("robust_readings.csv", "Robust counts by job reading",
                captions={"corridor_id": "Corridor", "runs_2020": "2020 residents", "runs_modeled": "Modeled residents"})
    rb = rr.calc("Brand", BRAND)
    sel = rr.calc("Selected job reading", f"{READING} = [Parameters].[P Jobs]", "boolean")
    best = rr.calc("Best of the two baselines", "MAX([runs_2020], [runs_modeled])", "integer", "measure", "quantitative")
    bar = rr.calc("Robust bar (63 of 90)", "63", "integer", "measure", "quantitative")
    rmeas = [rr.m("runs_2020"), rr.m("runs_modeled")]
    rr.palette("color", "[:Measure Names]", {str(rmeas[0]): DARK, str(rmeas[1]): "#a6a6a6"})
    S.append(Sheet("Robustness", "Top-three runs of 90 (dark: 2020 residents, light: modeled); robust needs 63 under both (D27)", rr,
                   rows=f"({rr.d(rb)} / {rr.d('corridor_id')})", cols=rr.values,
                   panes=[pane("Circle", [("color", rr.names), ("lod", str(rr.m(bar, "min")))] + rr.tooltips(), style=[("size", "1.2")],
                               refline=refline(rr.values, rr.m(bar, "min"), "Robust bar: 63 of 90"))],
                   filters=(member(rr.d(sel), True), in_range(rr.c(best), 10), mn_filter(rr, rmeas)),
                   sorts=(computed(rr.d("corridor_id"), rr.m("runs_2020")),),
                   axes=tuple(axis(rr.values, "cols", "Runs with the corridor in the top three (modeled)", 0, 90))))  # fmt: skip

    # Chapter 2: compare -----------------------------------------------------------------
    wf = Source("outlet_waterfall.csv", "Outlet waterfall", captions={"step": "Step", "dunkin": "Dunkin'", "starbucks": "Starbucks"})
    wd, ws = wf.m("dunkin"), wf.m("starbucks")
    steps = pd.read_csv(DATA / "outlet_waterfall.csv")["step"].tolist()
    short = ["License hits", "less: Logan counters", "less: controlled campus or host", "less: unresolved",
             "less: not operating", "less: boundary or shore review", "less: counters in a public host", "Qualified street outlets"]
    stp = wf.calc("Step (short)", "CASE [step] " + " ".join(f'WHEN "{a}" THEN "{b}"' for a, b in zip(steps, short, strict=True)) + " END")
    S.append(Sheet("Outlets", "From license to door: which outlets count (observed)", wf,
                   rows=str(wf.d(stp)), cols=f"({wd} + {ws})",
                   panes=[pane("Bar"),
                          pane("Bar", [("text", str(wd))] + wf.tooltips(), pid="1", axis=("x", str(wd)),
                               style=[("mark-color", DUNKIN), ("mark-labels-show", "true")]),
                          pane("Bar", [("text", str(ws))] + wf.tooltips(), pid="2", axis=("x", str(ws)),
                               style=[("mark-color", STARBUCKS), ("mark-labels-show", "true")])],
                   sorts=(manual(wf.d(stp), short),),
                   axes=tuple(axis(wd, "cols", "Dunkin' outlets", 0, 120) + axis(ws, "cols", "Starbucks outlets", 0, 120))))  # fmt: skip

    cov = Source("coverage_curves.csv", "Coverage curves", captions={"minutes": "Walk time (minutes)", "share": "Share within the walk"},
                 fmt={"share": "p0%"})  # fmt: skip
    cb = cov.calc("Brand", BRAND)
    csel = cov.calc("Matches the settings", f"({WHO}) = [Parameters].[P Who] AND ({VENUE}) = [Parameters].[P Venue]", "boolean")
    cov.palette("color", cov.d(cb).inst, {"Dunkin'": DUNKIN, "Starbucks": STARBUCKS})
    S.append(Sheet("Coverage", "Share of people within a walk of each brand, 1 to 20 minutes (modeled)", cov,
                   rows=str(cov.m("share")), cols=str(cov.c("minutes")),
                   panes=[pane("Line", [("color", str(cov.d(cb))), ("text", str(cov.d(cb)))] + cov.tooltips(),
                               style=[("mark-labels-show", "true"), ("mark-labels-mode", "line-ends"), ("mark-labels-line-first", "false"), ("size", "1.2")])],
                   filters=(member(cov.d(csel), True),),
                   axes=tuple(axis(cov.m("share"), "rows", "Share (modeled)") + axis(cov.c("minutes"), "cols", "Walk time (minutes)"))))  # fmt: skip

    acc = Source("access_by_neighborhood.csv", "Access by neighborhood", captions={"neighborhood": "Neighborhood"})
    asel = acc.calc("Matches the settings", f"STR([minutes]) = [Parameters].[P Minutes] AND ({WHO}) = [Parameters].[P Who]", "boolean")
    parts = [("Dunkin' only", "dunkin_only", DUNKIN), ("Both", "both", BOTH), ("Starbucks only", "starbucks_only", STARBUCKS),
             ("Neither", "neither", NEITHER), ("Unknown", "unknown", UNKNOWN)]
    shares = [acc.u(acc.calc(cap, f"SUM([{col}]) / SUM([total])", "real", "measure", "quantitative", "p0%")) for cap, col, _ in parts]
    acc.palette("color", "[:Measure Names]", {str(r): c for r, (_, _, c) in zip(shares, parts, strict=True)})
    S.append(Sheet("Neighborhoods", "Who is within the walk, by neighborhood (modeled; unknown weight shown, never zero)", acc,
                   rows=str(acc.d("neighborhood")), cols=acc.values,
                   panes=[pane("Bar", [("color", acc.names)] + acc.tooltips(), style=[("size", "0.75")])],
                   filters=(member(acc.d(asel), True), mn_filter(acc, shares)),
                   sorts=(computed(acc.d("neighborhood"), shares[3], "ASC"), mn_sort(acc, shares[::-1])),
                   axes=tuple(axis(acc.values, "cols", "Share of the neighborhood (modeled)", 0, 1)) +
                        (X("format", {"attr": "text-format", "class": "0", "field": acc.values, "scope": "cols", "value": "p0%"}),)))  # fmt: skip

    eq = Source("equal_footprint.csv", "Equal footprint", captions={"value": "People (modeled)"}, fmt={"value": n0})
    epart = eq.calc("Part", "CASE [part] WHEN \"lead\" THEN \"Dunkin' lead\" WHEN \"extra_stores\" THEN \"From extra stores\" "
                            "ELSE \"From placement\" END")  # fmt: skip
    esel = eq.calc("Matches the settings", f'[border] = "none" AND ({WHO}) = [Parameters].[P Who] AND ({VENUE}) = [Parameters].[P Venue]', "boolean")
    eq.palette("color", eq.d(epart).inst, {"Dunkin' lead": DARK, "From extra stores": DUNKIN, "From placement": BOTH})
    S.append(Sheet("Equal footprint", "Does size explain the lead? Dunkin' lead split into extra stores and placement (modeled)", eq,
                   rows=str(eq.d(epart)), cols=str(eq.m("value")),
                   panes=[pane("Bar", [("color", str(eq.d(epart))), ("text", str(eq.m("value"))), ("tooltip", str(eq.attr("limitation"))),
                                       ("tooltip", str(eq.m("denominator", "min")))] + eq.tooltips(),
                               style=[("mark-labels-show", "true")])],
                   filters=(member(eq.d(esel), True),), sorts=(manual(eq.d(epart), ["Dunkin' lead", "From extra stores", "From placement"]),),
                   axes=tuple(axis(eq.m("value"), "cols", "People within 10 minutes (modeled)"))))  # fmt: skip

    # Chapter 3: commute -----------------------------------------------------------------
    det = Source("signature_detour.csv", "Coffee on the way",
                 captions={"budget_s": "Extra seconds allowed", "share": "Share who can stop", "numerator": "People who can stop",
                           "denominator": "People walking to the T"},
                 fmt={"share": "p0%", "numerator": n0, "denominator": n0})  # fmt: skip
    db = det.calc("Brand", BRAND)
    dsel = det.calc("Matches the settings", f"({WHO}) = [Parameters].[P Who] AND ({VENUE}) = [Parameters].[P Venue]", "boolean")
    det.palette("color", det.d(db).inst, {"Dunkin'": DUNKIN, "Starbucks": STARBUCKS})
    S.append(Sheet("Detour", "Share who can stop for coffee on the walk to rapid transit, by extra seconds allowed (modeled)", det,
                   rows=str(det.m("share")), cols=str(det.c("budget_s")),
                   panes=[pane("Line", [("color", str(det.d(db))), ("text", str(det.m("share"))), ("tooltip", str(det.m("numerator"))),
                                        ("tooltip", str(det.m("denominator")))] + det.tooltips(),
                               style=[("mark-labels-show", "true"), ("mark-markers-mode", "all"), ("size", "1.4")])],
                   filters=(member(det.d(dsel), True),),
                   axes=tuple(axis(det.m("share"), "rows", "Share who can stop (modeled)", 0, 0.6) + axis(det.c("budget_s"), "cols", "Extra seconds allowed", 0, 320))))  # fmt: skip

    # Chapter 4: predict -----------------------------------------------------------------
    sv = Source("survival_curves.csv", "Survival curves", captions={"years": "Years open", "survival": "Still open", "stores": "Stores"},
                fmt={"survival": "p0%"})  # fmt: skip
    scat = sv.calc("Category", 'CASE [category] WHEN "Dunkin" THEN "Dunkin\'" WHEN "Starbucks" THEN "Starbucks" ELSE "Other coffee-first" END')
    sv.palette("color", sv.d(scat).inst, {"Dunkin'": DUNKIN, "Starbucks": STARBUCKS, "Other coffee-first": NEITHER})
    S.append(Sheet("Survival", "Stores still open, by years since opening (observed, Kaplan-Meier)", sv,
                   rows=str(sv.m("survival")), cols=str(sv.c("years")),
                   panes=[pane("Line", [("color", str(sv.d(scat))), ("text", str(sv.d(scat))), ("tooltip", str(sv.m("stores")))] + sv.tooltips(),
                               style=[("line-interpolation", "step"), ("mark-labels-show", "true"), ("mark-labels-mode", "line-ends"), ("mark-labels-line-first", "false"), ("size", "1.2")])],
                   axes=tuple(axis(sv.m("survival"), "rows", "Still open (observed, Kaplan-Meier)", 0, 1) + axis(sv.c("years"), "cols", "Years since opening"))))  # fmt: skip

    ms = Source("model_status.csv", "Model margins", captions={"model": "Model", "beats_share": "Resamples where the model wins",
                                                                "status": "Status (D70)", "model_value": "Model", "baseline_value": "Baseline"},
                fmt={"beats_share": "p0%"})  # fmt: skip
    keep = ms.calc("Keep margin (80%)", "0.8", "real", "measure", "quantitative")
    ms.palette("color", ms.d("status").inst, STATUS)
    models = pd.read_csv(DATA / "model_status.csv")["model"].tolist()
    S.append(Sheet("Model margins", "Does each model beat its baseline? Share of 4,000 paired bootstrap resamples (D70)", ms,
                   rows=str(ms.d("model")), cols=str(ms.m("beats_share")),
                   panes=[pane("Bar", [("color", str(ms.d("status"))), ("text", str(ms.d("status"))), ("tooltip", str(ms.attr("measure"))),
                                       ("tooltip", str(ms.m("model_value"))), ("tooltip", str(ms.m("baseline_value"))),
                                       ("lod", str(ms.m(keep, "min")))] + ms.tooltips(),
                               style=[("mark-labels-show", "true")],
                               refline=refline(str(ms.m("beats_share")), ms.m(keep, "min"), "Keep margin: 80%"))],
                   sorts=(manual(ms.d("model"), models),),
                   axes=tuple(axis(ms.m("beats_share"), "cols", "Resamples where the model beats its baseline", 0, 1.15))))  # fmt: skip

    ss = Source("sales_set_aside.csv", "Projected sales",
                captions={"p10_d73": "Sales P10", "p50_d73": "Sales P50", "p90_d73": "Sales P90", "rank_d73": "Rank (D73)",
                          "corridor_id": "Corridor", "candidate_id": "Site"})  # fmt: skip
    site = ss.calc("Site", '[corridor_id] + " (" + [candidate_id] + ")"')
    sdf = pd.read_csv(DATA / "sales_set_aside.csv")
    rng = ss.calc("P10 to P90 range", "[p90_d73] - [p10_d73]", "real", "measure", "quantitative")
    for brand, label, short_label, fmt in (("Starbucks", "USD a year", "USD a year", 'c"$"#,##0.0,,"M"'),
                                           ("Dunkin", "index, average store = 100", "index, avg store = 100", n0)):
        lo, mid = ss.m("p10_d73", "min"), ss.m("p50_d73")
        top12 = sdf[(sdf["brand"] == brand) & (sdf["rank_d73"] <= 12)]
        shown = "Dunkin'" if brand == "Dunkin" else brand
        S.append(Sheet(f"Sales {brand}", f"{shown} projected sales, top 12 sites (D73; {short_label}; P10 to P90)", ss,
                       rows=str(ss.d(site)), cols=f"({lo} + {mid})",
                       panes=[pane("Automatic"),
                              pane("GanttBar", [("size", str(ss.m(rng)))] + ss.tooltips(), pid="1", axis=("x", str(lo)),
                                   style=[("size", "0.55"), ("mark-color", DUNKIN if brand == "Dunkin" else STARBUCKS), ("mark-transparency", "110")]),
                              pane("Circle", [("tooltip", str(ss.m("p90_d73"))), ("tooltip", str(ss.m("rank_d73", "min")))] + ss.tooltips(), pid="2",
                                   axis=("x", str(mid)), style=[("mark-color", DUNKIN if brand == "Dunkin" else STARBUCKS), ("size", "0.9")])],
                       filters=(member(ss.d("brand"), brand), in_range(ss.c("rank_d73"), 1, 12)),
                       sorts=(computed(ss.d(site), ss.m("rank_d73", "min"), "ASC"),),
                       axes=tuple(axis(lo, "cols", f"Projected net new sales ({label})", 0, nice(top12["p90_d73"].max())) +
                                  axis(mid, "cols", hide=True, fold=True)),
                       formats=(("cell", str(lo), fmt), ("cell", str(mid), fmt), ("label", str(mid), fmt))))  # fmt: skip

    gr = Source("growth_corridors.csv", "Growth to 2030", captions={"corridor_id": "Corridor", "growth_p10": "Growth P10",
                                                                    "growth_p50": "Growth P50", "growth_p90": "Growth P90"},
                fmt={"growth_p10": n0, "growth_p50": n0, "growth_p90": n0})  # fmt: skip
    gsel = gr.calc("Selected brand", f"{BRAND} = [Parameters].[P Brand]", "boolean")
    grng = gr.calc("P10 to P90 range", "[growth_p90] - [growth_p10]", "real", "measure", "quantitative")
    glo, gmid = gr.m("growth_p10", "min"), gr.m("growth_p50")
    S.append(Sheet("Growth", "Residents the 10 closest corridors could add by 2030 (projected, P10 to P90)", gr,
                   rows=str(gr.d("corridor_id")), cols=f"({glo} + {gmid})",
                   panes=[pane("Automatic"),
                          pane("GanttBar", [("size", str(gr.m(grng)))] + gr.tooltips(), pid="1", axis=("x", str(glo)),
                               style=[("size", "0.55"), ("mark-color", DARK), ("mark-transparency", "90")]),
                          pane("Circle", [("tooltip", str(gr.m("growth_p90"))), ("tooltip", str(gr.attr("case")))] + gr.tooltips(),
                               pid="2", axis=("x", str(gmid)), style=[("mark-color", DARK), ("size", "0.9")])],
                   filters=(member(gr.d(gsel), True),), sorts=(computed(gr.d("corridor_id"), gmid),),
                   axes=tuple(axis(glo, "cols", "Residents added by 2030 (projected)", 0,
                                   nice(pd.read_csv(DATA / "growth_corridors.csv")["growth_p90"].max())) + axis(gmid, "cols", hide=True, fold=True))))  # fmt: skip

    # Chapter 5: expand ------------------------------------------------------------------
    cand = Source("candidates.csv", "Candidates", strings=("pareto",),
                  captions={"new_residents": "New residents (10 min)", "new_jobs": "New jobs (10 min)", "corridor_id": "Corridor",
                            "corridor_type": "Corridor type", "candidate_id": "Site", "score_a50": "Score (alpha 0.5)"},
                  fmt={"new_residents": n0, "new_jobs": n0})  # fmt: skip
    ksel = cand.calc("Selected brand", f"{BRAND} = [Parameters].[P Brand]", "boolean")
    front = cand.calc("Frontier", 'IF [pareto] = "True" THEN "On the Pareto frontier" ELSE "Other candidates" END')
    cand.palette("color", cand.d(front).inst, {"On the Pareto frontier": INK, "Other candidates": FAINT})
    S.append(Sheet("Pareto", "Every candidate site: new residents vs new jobs within 10 min (modeled)", cand,
                   rows=str(cand.m("new_jobs")), cols=str(cand.m("new_residents")),
                   panes=[pane("Circle", [("color", str(cand.d(front))), ("lod", str(cand.d("candidate_id"))),
                                          ("tooltip", str(cand.attr("corridor_id"))), ("tooltip", str(cand.attr("corridor_type"))),
                                          ("tooltip", str(cand.m("score_a50")))] + cand.tooltips(),
                               style=[("size", "0.45"), ("mark-transparency", "200")])],
                   filters=(member(cand.d(ksel), True),),
                   axes=tuple(axis(cand.m("new_residents"), "cols", "New residents within 10 minutes (modeled)") +
                              axis(cand.m("new_jobs"), "rows", "New jobs within 10 minutes (modeled)"))))  # fmt: skip

    pp = Source("pair_partners.csv", "Pick two sites",
                captions={"first_site_corridor": "First site", "first_site": "First site ID", "union_score": "With its best partner",
                          "naive_union_score": "With the next-best single site", "best_partner_corridor": "Best partner",
                          "naive_partner_corridor": "Next-best single site"})  # fmt: skip
    psel = pp.calc("Selected brand", f"{BRAND} = [Parameters].[P Brand]", "boolean")
    first = pp.calc("First site (label)", '[first_site_corridor] + " (" + [first_site] + ")"')
    pmeas = [pp.m("union_score"), pp.m("naive_union_score")]
    pp.palette("color", "[:Measure Names]", {str(pmeas[0]): INK, str(pmeas[1]): "#a6a6a6"})
    S.append(Sheet("Pairs", "Pair score: black with its best partner, gray with the next-best site (modeled)", pp,
                   rows=str(pp.d(first)), cols=pp.values,
                   panes=[pane("Circle", [("color", pp.names), ("tooltip", str(pp.attr("best_partner_corridor"))),
                                          ("tooltip", str(pp.attr("naive_partner_corridor")))] + pp.tooltips(), style=[("size", "1.0")])],
                   filters=(member(pp.d(psel), True, context=True), top(pp.d(first), 12, "SUM([first_score])"), mn_filter(pp, pmeas)),
                   sorts=(computed(pp.d(first), pp.m("first_score")), mn_sort(pp, pmeas)),
                   axes=tuple(axis(pp.values, "cols", "Pair score (union of new reach, modeled)"))))  # fmt: skip

    # Chapter 6: verify ------------------------------------------------------------------
    sr = Source("strategy_robust.csv", "Per-strategy counts", captions={"corridor_id": "Corridor", "runs_2020": "2020 residents",
                                                                        "runs_modeled": "Modeled residents"},
                fmt={"runs_2020": "n0", "runs_modeled": "n0"})  # fmt: skip
    ssel = sr.calc("Selected brand and reading", f"{BRAND} = [Parameters].[P Brand] AND {READING} = [Parameters].[P Jobs]", "boolean")
    wgt = sr.calc("Weighting", 'IF [alpha] = 1 THEN "Residents only" ELSEIF [alpha] = 0.75 THEN "Mostly residents" '
                               'ELSEIF [alpha] = 0.5 THEN "Even" ELSEIF [alpha] = 0.25 THEN "Mostly jobs" ELSE "Jobs only" END')  # fmt: skip
    smeas = [sr.m("runs_2020"), sr.m("runs_modeled")]
    S.append(Sheet("Per strategy", "Top-three runs of 18 per weighting (D69 post hoc; robust needs 13 under both)", sr,
                   rows=str(sr.d("corridor_id")), cols=f"({sr.d(wgt)} / {sr.names})",
                   panes=[pane("Square", [("color", sr.values), ("text", sr.values)] + sr.tooltips(), style=[("mark-labels-show", "true")])],
                   filters=(member(sr.d(ssel), True, context=True), top(sr.d("corridor_id"), 12, "SUM([runs_2020]) + SUM([runs_modeled])"),
                            mn_filter(sr, smeas)),
                   sorts=(manual(sr.d(wgt), ["Residents only", "Mostly residents", "Even", "Mostly jobs", "Jobs only"]),
                          computed(sr.d("corridor_id"), sr.m("runs_2020")), mn_sort(sr, smeas))))  # fmt: skip

    jb = Source("job_blocks.csv", "Job blocks", strings=("geoid20", "floor_area_is_lower_bound"),
                captions={"jobs_per_1000sqft": "Jobs per 1,000 sq ft", "jobs": "Jobs (LODES)", "nonres_sqft": "Non-residential sq ft",
                          "plausibility": "Plausibility (D73)", "neighborhood": "Neighborhood", "geoid20": "Block"},
                fmt={"jobs_per_1000sqft": "n#,##0.0", "jobs": n0, "nonres_sqft": n0})  # fmt: skip
    block = jb.calc("Block", '[neighborhood] + " " + RIGHT([geoid20], 4)')
    line10 = jb.calc("Threshold (10 per 1,000 sq ft)", "10", "integer", "measure", "quantitative")
    jb.palette("color", jb.d("plausibility").inst, {"likely administrative geocoding": DUNKIN, "plausible density": DARK,
                                                    "floor area unknown": FAINT})  # fmt: skip
    S.append(Sheet("Job blocks", "Flagged job blocks: jobs per 1,000 sq ft of floor area (observed, D73)", jb,
                   rows=str(jb.d(block)), cols=str(jb.m("jobs_per_1000sqft")),
                   panes=[pane("Bar", [("color", str(jb.d("plausibility"))), ("text", str(jb.m("jobs"))), ("tooltip", str(jb.m("nonres_sqft"))),
                                       ("tooltip", str(jb.attr("floor_area_is_lower_bound"))), ("lod", str(jb.m(line10, "min")))] + jb.tooltips(),
                               style=[("mark-labels-show", "true")],
                               refline=refline(str(jb.m("jobs_per_1000sqft")), jb.m(line10, "min"), "Likely administrative above 10"))],
                   sorts=(computed(jb.d(block), jb.m("jobs_per_1000sqft")),),
                   axes=tuple(axis(jb.m("jobs_per_1000sqft"), "cols", "Jobs per 1,000 sq ft (observed; bars labeled with jobs)"))))  # fmt: skip

    sources = [dec, rr, wf, cov, acc, eq, det, sv, ms, ss, gr, cand, pp, sr, jb]

    # Dashboards ----------------------------------------------------------------------------
    def p(param):
        return Z("param", param=param)

    D = [
        Dash("1 Decide", Z("vert", kids=(
            *headline("Where should each brand scout first?",
                      "No corridor is robust for either brand under any job reading: none is in the top three in 63 of 90 runs under "
                      "each resident baseline. Main picks (D73): Dunkin' Warren Avenue and Starbucks Camden Street, both on zoning "
                      "hold (zoned multifamily residential). Fix the strategy first (residents or office workers), then check zoning."),
            Z("horz", size=44, kids=(p(P_JOBS), Z("blank"), Z("blank"))),
            Z("horz", size=330, kids=(Z("sheet", name="Decision map"), Z("sheet", name="Robustness"))),
            Z("sheet", name="Decision cards"), footer())), ["Decision map", "Robustness", "Decision cards"]),
        Dash("2 Compare", Z("vert", kids=(
            *headline("Who has the shorter walk?",
                      "Dunkin' already owns the short walk: 52.3% of residents live within 10 minutes of a Dunkin' street entrance, "
                      "22.4% for Starbucks (modeled, 2020 residents). 181,946 of the 202,106-resident lead comes from Dunkin' having "
                      "more stores. Orange: Dunkin'. Green: Starbucks. Purple: both."),
            Z("horz", size=44, kids=(p(P_WHO), p(P_VENUE), p(P_MIN))),
            Z("horz", kids=(Z("vert", size=640, kids=(Z("sheet", name="Outlets", size=200), Z("sheet", name="Coverage", size=170),
                                                      Z("sheet", name="Equal footprint"))),
                            Z("sheet", name="Neighborhoods"))),
            footer())), ["Outlets", "Coverage", "Neighborhoods", "Equal footprint"]),
        Dash("3 Commute", Z("vert", kids=(
            *headline("Coffee on the way: who can stop on the walk to the T?",
                      "For each resident walking to rapid transit, the extra seconds a stop at the nearest store adds to the trip "
                      "(modeled on the same walking graph for both brands). Orange: Dunkin'. Green: Starbucks. Detour runs cover "
                      "2020 residents and jobs only."),
            Z("horz", size=44, kids=(p(P_WHO), p(P_VENUE), Z("blank"))),
            Z("horz", kids=(Z("sheet", name="Detour"), text(
                ("How to read it\n", {"bold": "true", "fontsize": "11", "fontcolor": INK}),
                ("Each line is one brand. A point is the share of people walking to a rapid-transit entrance who could stop at "
                 "that brand on the way, if they accept the extra seconds on the axis. The walk uses OpenStreetMap paths, a "
                 "crossing penalty at major roads and the same origins for both brands. Hover a point for the people counted "
                 "and the run it comes from.", {"fontsize": "10", "fontcolor": MUTED}), size=360))),
            footer())), ["Detour"]),
        Dash("4 Predict", Z("vert", kids=(
            *headline("What do the models carry, and what could a site sell?",
                      "Each model must beat its baseline in at least 80% of 4,000 paired bootstrap resamples (D70), else it is tied "
                      "and used only as context. Sales are projected ranges under stated assumptions, not revenue: Starbucks in USD a "
                      "year, Dunkin' as an index, in separate panels."),
            Z("horz", kids=(Z("sheet", name="Survival"), Z("sheet", name="Model margins"))),
            Z("horz", kids=(Z("sheet", name="Sales Starbucks"), Z("sheet", name="Sales Dunkin"))),
            footer())), ["Survival", "Model margins", "Sales Starbucks", "Sales Dunkin"]),
        Dash("5 Expand", Z("vert", kids=(
            *headline("Which site adds the most, and which corridors grow?",
                      "Every candidate site's new reach: residents and jobs newly within a 10-minute walk (modeled). The frontier "
                      "sites (black) are the ones no other site beats on both. Growth to 2030 comes from the Article 80 pipeline "
                      "(projected)."),
            Z("horz", size=44, kids=(p(P_BRAND), Z("blank"), Z("blank"))),
            Z("horz", kids=(Z("sheet", name="Pareto"), Z("vert", kids=(Z("sheet", name="Pairs"), Z("sheet", name="Growth"))))),
            footer())), ["Pareto", "Pairs", "Growth"]),
        Dash("6 Verify", Z("vert", kids=(
            *headline("Can we trust this? What would change the answer?",
                      "Choosing a strategy first does not rescue the ranking (post hoc, D69). Of the 23 job blocks that dominate a "
                      "site's 10-minute jobs, 7 hold more than 10 jobs per 1,000 sq ft of floor area, the mark of a payroll recorded "
                      "at one address; the main reading sets aside only those 7 (D73). Orange: likely administrative. Dark: plausible. "
                      "Light: floor area unknown."),
            Z("horz", size=44, kids=(p(P_BRAND), p(P_JOBS), Z("blank"))),
            Z("horz", kids=(Z("sheet", name="Per strategy"), Z("sheet", name="Job blocks"))),
            footer())), ["Per strategy", "Job blocks"]),
    ]
    st = story("Boston's Morning Coffee Run", TITLE, [
        ("1 Decide: no corridor is robust; two picks on zoning hold", "1 Decide"),
        ("2 Compare: Dunkin' owns the short walk", "2 Compare"),
        ("3 Commute: coffee on the way to the T", "3 Commute"),
        ("4 Predict: model margins and sales ranges", "4 Predict"),
        ("5 Expand: which sites add the most", "5 Expand"),
        ("6 Verify: what would change the answer", "6 Verify"),
    ])  # fmt: skip
    return sources, S, D, st


MANIFEST = ["_.fcp.AccessibleZoneTabOrder.true...AccessibleZoneTabOrder", "_.fcp.AnimationOnByDefault.true...AnimationOnByDefault",
            "AutoCreateAndUpdateDSDPhoneLayouts", "MapboxVectorStylesAndLayers", "_.fcp.MarkAnimation.true...MarkAnimation",
            "_.fcp.ObjectModelEncapsulateLegacy.true...ObjectModelEncapsulateLegacy", "_.fcp.ObjectModelTableType.true...ObjectModelTableType",
            "_.fcp.SchemaViewerObjectModel.true...SchemaViewerObjectModel", "SheetIdentifierTracking", "SortTagCleanup",
            "WindowsPersistSimpleIdentifiers", "WorksheetBackgroundTransparency", "ZoneFriendlyName"]  # fmt: skip


def workbook(active: str | None = None, show_sheets: bool = False) -> str:
    """The workbook XML. `active` names the sheet it opens on (the story by default)."""
    sources, sheets, dashes, st = build()
    params = X("datasource", {"hasconnection": "false", "inline": "true", "name": "Parameters", "version": "18.1"},
               [X("aliases", {"enabled": "yes"})] + [p.column() for p in PARAMS.values()])
    story_name = st.attrs["name"]
    active = active or story_name
    wins = [X("window", {"class": "dashboard", "maximized": "true" if active == story_name else None, "name": story_name},
              [X("viewpoints"), X("active", {"id": "-1"}), X("simple-id", {"uuid": guid("swin:" + story_name)})])]
    wins += [d.window(active == d.name) for d in dashes] + [s.window(not show_sheets, active == s.name) for s in sheets]
    wb = X("workbook", {"original-version": "18.1", "source-build": BUILD, "source-platform": "win", "version": "18.1",
                        "xmlns:user": "http://www.tableausoftware.com/xml/user"}, [
        X("document-format-change-manifest", kids=[X(m) for m in MANIFEST]),
        X("preferences", kids=[X("preference", {"name": "ui.encoding.shelf.height", "value": "24"}),
                               X("preference", {"name": "ui.shelf.height", "value": "26"})]),
        X("datasources", kids=[params] + [s.xml() for s in sources]),
        X("mapsources", kids=[X("mapsource", {"name": "Tableau"})]),
        X("worksheets", kids=[s.xml() for s in sheets]),
        X("dashboards", kids=[d.xml() for d in dashes] + [st]),
        X("windows", {"source-height": "30"}, wins)])  # fmt: skip
    return "<?xml version='1.0' encoding='utf-8' ?>\n\n" + wb.render() + "\n"


def package(path: Path, active: str | None = None, show_sheets: bool = False) -> Path:
    """The packaged workbook: the .twb at the root and the CSVs under Data/public_data/."""
    sources = build()[0]
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{path.stem}.twb", workbook(active, show_sheets))
        for s in sources:
            z.write(DATA / s.file, f"Data/public_data/{s.file}")
    return path


def write() -> dict:
    out = package(OUT / f"{NAME}.twbx")
    sources, sheets, dashes, _ = build()
    return {"workbook": str(out.relative_to(ROOT)), "sheets": len(sheets), "dashboards": len(dashes), "story_points": 6,
            "data_files": sorted(s.file for s in sources)}  # fmt: skip
