"""[D75] The Tableau workbook: the plan's 10 views in 6 chapters (D12), built from public_data/.

Writes tableau/boston_coffee_run.twbx: the workbook plus its data as packed Hyper extracts built from
public_data/ (D81: Tableau Public opens and saves only extract-based workbooks), so it opens in Tableau
Desktop or the free Tableau Public app with no other files. The XML follows the format Tableau
Desktop 2026.3 writes, checked against the sample workbooks that ship with it. Every number comes
from public_data/; observed, modeled and projected labels travel in titles and tooltips, and the
footer carries the author and the methodology disclosure (D74).
"""

from __future__ import annotations

import hashlib
import os
import re
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from coffee.export.wording import DISCLOSURE

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "public_data"
OUT = ROOT / "tableau"
NAME = "boston_coffee_run"
AUTHOR = "Advait Kulkarni"
TITLE = "Boston's Morning Coffee Run: Dunkin' vs Starbucks"
BUILD = "2026.3.0 (20263.26.1214.1327)"
DW, DH = 1280, 800  # dashboard size, px
SW, SH = 1300, 960  # story size, px

# Palette: plan Phase 6 hues on a plain white page (the user asked for light only)
DUNKIN, STARBUCKS, BOTH, NEITHER, UNKNOWN = "#d9731f", "#0b6236", "#7048c8", "#9a9a9a", "#d9d9d9"
INK, MUTED, FAINT, DARK = "#191919", "#666666", "#c8c8c8", "#3a3a3a"
STATUS = {"kept": DARK, "tied": "#b8860b", "dropped": FAINT}

FOOTER = (f"By {AUTHOR}, an independent case study that neither chain commissioned. Counts are observed, walk times "
          f"modeled and sales projected as ranges. {DISCLOSURE} Data: public_data/, credits in ATTRIBUTION.md "
          "(OpenStreetMap data under the ODbL).")
# [D79] Low, middle and high, defined once where they first appear
RANGE_NOTE = "Low, middle and high are the 10th, 50th and 90th percentiles of 10,000 simulations."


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


READINGS = {  # data value -> plain label (D77, D79); the first is the default (D73)
    "likely administrative set aside": "Default: likely payroll addresses left out",
    "all blocks": "All jobs counted",
    "flagged blocks set aside": "Every flagged block left out",
    "likely administrative set aside (6 per 1,000 sq ft)": "Stricter payroll test (6 jobs per 1,000 sq ft)",
}
MAIN_LABEL = READINGS["likely administrative set aside"]
# [D77, D79] plain words in public views: label values and source names instead of codes
PLAIN_LABEL = {
    "modeled (post hoc, per strategy, D69)": "modeled (check within one weighting)",
    "observed (flag: D69 rule; plausibility: D73 rule)": "observed (flagged when one block holds most of a site's nearby jobs, "
                                                        "plausibility from floor space)",
    "modeled walk times; weights observed (pop_now modeled)": "modeled walk times, observed counts (current residents modeled)",
    "modeled (agreement with automated labels where labeled)": "modeled (agreement with automated labels where labeled)",
}  # fmt: skip
TESTS = {"F1, frozen test pairs": "F1 on the matching test pairs", "MAE per block (lower is better)": "Error per block (lower is better)",
         "leave-town-out Spearman": "Rank correlation, towns held out", "C-index": "C-index (ranking of closures)",
         "temporal AUC": "AUC on later openings", "refits with ARI at least 0.6": "Refits that keep the same groups"}  # fmt: skip
SOURCE_NAMES = {"N01": "Boston food inspections", "N03": "Boston property assessments", "N06": "Starbucks 10-K",
                "S01": "Boston food licenses", "S02": "Overture places", "S05": "MassGIS address points",
                "S09": "Boston neighborhoods", "S10": "2020 census", "S11": "OpenStreetMap", "S12": "Boston parcels",
                "S13": "Boston zoning", "S17": "LODES jobs", "S19": "American Community Survey",
                "S23": "MBTA timetables", "S27": "MPO pedestrian counts", "S31": "Article 80 projects"}  # fmt: skip


def plain_sources(text: str) -> str:
    return re.sub(r"\b([NS]\d{2})\b", lambda m: SOURCE_NAMES.get(m.group(1), "another source"), str(text))
P_BRAND = Param("P Brand", "Brand", ["Dunkin'", "Starbucks"])
P_WHO = Param("P Who", "Count", ["2020 residents", "Current residents (modeled)", "Jobs"])
P_VENUE = Param("P Venue", "Stores", ["Street stores only", "Street stores plus counters in other businesses"])
P_MIN = Param("P Minutes", "Minutes", ["5", "10", "15"], "10")
P_JOBS = Param("P Jobs", "Job data", list(READINGS.values()))
PARAMS = {p.key: p for p in (P_BRAND, P_WHO, P_VENUE, P_MIN, P_JOBS)}

BRAND = 'IF LOWER([brand]) = "dunkin" THEN "Dunkin\'" ELSE "Starbucks" END'
WHO = ('CASE [weight] WHEN "pop" THEN "2020 residents" WHEN "pop_now" THEN "Current residents (modeled)" '
       'WHEN "jobs" THEN "Jobs" END')  # fmt: skip
VENUE = ('IF [venue_set] = "primary_set" THEN "Street stores only" '
         'ELSE "Street stores plus counters in other businesses" END')  # fmt: skip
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
        self.strings = set(strings)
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
        self.conn = "hyper." + uid("hy:" + file)  # [D81] a packed extract, not a live text file
        self.obj = f"{file}_{hashlib.sha256(file.encode()).hexdigest()[:32].upper()}"
        self.captions, self.fmt, self.dims, self.geo = dict(captions or {}), fmt or {}, set(dims), geo or {}
        if "metric_id" in self.types:  # [D79] tooltips name the field in words
            self.captions.setdefault("metric_id", "Metric ID")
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
        """[spec, D77] the provenance every metric's tooltip carries, in plain words: what kind of number
        it is, its metric ID and its sources with their dates (names, not codes)."""
        df = pd.read_csv(DATA / self.file)
        out = []
        if "label" in self.types:
            k = self.calc("Measured as", "CASE [label] " + " ".join(
                f'WHEN "{v}" THEN "{PLAIN_LABEL.get(v, v)}"' for v in sorted(df["label"].dropna().unique())) + " END")
            out.append(("lod", str(self.d(k))))
        if "metric_id" in self.types:
            out.append(("tooltip", str(self.attr("metric_id"))))
        if "source_dates" in self.types:
            k = self.calc("Sources and dates", "CASE [source_dates] " + " ".join(
                f'WHEN "{v}" THEN "{plain_sources(v)}"' for v in sorted(df["source_dates"].dropna().unique())) + " END")
            out.append(("lod", str(self.d(k))))
        return out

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

    @property
    def hyper(self) -> str:
        return f"Data/Extracts/{self.stem}.hyper"

    def relation(self, tag: str) -> X:
        return X(tag, {"connection": self.conn, "name": "Extract", "table": "[Extract].[Extract]", "type": "table"})

    def metadata(self) -> X:
        """[D81] Column metadata in the form Tableau writes for an extract (sample: World Indicators)."""
        remote = {"string": "129", "integer": "20", "real": "5"}
        df = pd.read_csv(DATA / self.file, dtype={c: str for c in self.strings})
        return X("metadata-records", kids=[X("metadata-record", {"class": "column"}, [
            X("remote-name", text=c), X("remote-type", text=remote[self.types[c]]), X("local-name", text=f"[{c}]"),
            X("parent-name", text="[Extract]"), X("remote-alias", text=c), X("ordinal", text=str(i)),
            X("local-type", text=self.types[c]), X("aggregation", text="Count" if self.types[c] == "string" else "Sum"),
            X("contains-null", text="true" if df[c].isna().any() else "false"),
            X("_.fcp.ObjectModelEncapsulateLegacy.true...object-id", text=f"[{self.obj}]")])
            for i, c in enumerate(self.order)])  # fmt: skip

    def xml(self) -> X:
        conn = X("connection", {"class": "federated"}, [
            X("named-connections", kids=[X("named-connection", {"caption": self.stem, "name": self.conn}, [
                X("connection", {"authentication": "auth-none", "author-locale": "en_US", "class": "hyper",
                                 "dbname": self.hyper, "default-settings": "yes", "port": "", "sslmode": "",
                                 "username": "tableau_internal_user"})])]),
            self.relation("_.fcp.ObjectModelEncapsulateLegacy.false...relation"),
            self.relation("_.fcp.ObjectModelEncapsulateLegacy.true...relation"), self.metadata()])  # fmt: skip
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


def refline(axis_col: str, value: Ref, label: str | None) -> X:
    """A constant line; ``label`` None draws it unlabeled (the title names it)."""
    return X("reference-line", {"axis-column": axis_col, "enable-instant-analytics": "false", "formula": "min",
                                "id": "refline0", "label": label, "label-type": "custom" if label else "none",
                                "scope": "per-table", "value-column": str(value), "z-order": "1"})  # fmt: skip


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
    widths: tuple = ()  # (field, px): row-header widths, so labels are not cut off
    row_labels: bool = True  # show the field names above the row headers

    def xml(self) -> X:
        style = X("style")
        if self.axes:
            style.add(X("style-rule", {"element": "axis"}, list(self.axes)))
        for element in ("cell", "label"):
            fs = [X("format", {"attr": "text-format", "field": f, "value": v}) for e, f, v in self.formats if e == element]
            if fs:
                style.add(X("style-rule", {"element": element}, fs))
        if self.hide_headers or self.widths:
            style.add(X("style-rule", {"element": "header"},
                        [X("format", {"attr": "display", "field": str(f), "value": "false"}) for f in self.hide_headers]
                        + [X("format", {"attr": "width", "field": str(f), "value": str(px)}) for f, px in self.widths]))
        style.add(X("style-rule", {"element": "table"}, [X("format", {"attr": "show-null-value-warning", "value": "false"})]))
        style.add(X("style-rule", {"element": "worksheet"}, [X("format", {"attr": "display-field-labels", "scope": "cols", "value": "false"})]
                    + ([] if self.row_labels else [X("format", {"attr": "display-field-labels", "scope": "rows", "value": "false"})])))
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
    kind: str  # vert | horz | sheet | text | param | legend | blank
    size: int | None = None  # px along the parent's direction; None shares what is left
    kids: tuple = ()
    name: str | None = None
    text: X | None = None
    param: Param | None = None
    margin: int = 4
    field: str | None = None  # legend: the color field of sheet `name`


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
    if z.kind == "legend":  # [D79] a color legend, as Tableau's sample workbooks write it
        return X("zone", a | {"friendly-name": "Color Legend", "leg-item-layout": "horz", "name": z.name,
                              "pane-specification-id": "0", "param": z.field, "show-title": "false", "type-v2": "color"}, [style])  # fmt: skip
    return X("zone", a | {"type-v2": "empty"})


def text(*parts, size=None, margin=4) -> Z:
    return Z("text", size=size, text=runs(*parts), margin=margin)


def legend(sheet: str, field, size=None) -> Z:
    return Z("legend", size=size, name=sheet, field=str(field))


def headline(title: str, sub: str) -> list[Z]:
    return [text((title, {"bold": "true", "fontsize": "18", "fontcolor": INK}), size=40, margin=6),
            text((sub, {"fontsize": "10", "fontcolor": MUTED}), size=48, margin=6)]


def footer() -> Z:
    return text((FOOTER, {"fontsize": "8", "fontcolor": MUTED}), size=50, margin=6)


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


def money(v: float) -> str:
    return f"${v / 1e6:.1f}M"


def pick_vs_sales() -> str:
    """[D77, D79] Why a pick is not the best-selling site; the sales figures themselves are in the tables.
    The walk limits are the sales model's own: a new site wins people within 15 minutes, rivals compete up to 20."""
    d = pd.read_csv(DATA / "decision_corridors.csv")
    out = ["Picks are ranked by people newly within a 10-minute walk, not by sales. Sales count purchases by people "
           "within 15 minutes of a new site, who can also choose rival stores up to 20 minutes away."]
    for brand, shown in (("Dunkin", "Dunkin'"), ("Starbucks", "Starbucks")):
        b = d[d["brand"] == brand]
        main = b[b["main_reading"].astype(str) == "True"]
        best = b[b["best_sales_main"].astype(str) == "True"]
        if not len(main) or not len(best):
            continue
        m, s = main.iloc[0], best.iloc[0]
        if pd.notna(m.get("cannibalized_share_d73")) and m["cannibalized_share_d73"] >= 0.05:
            out.append(f"{m['cannibalized_share_d73']:.0%} of the {shown} pick's projected sales come from existing "
                       f"{shown} stores.")
        sj, mj = s["new_jobs_10min_d73"], m["new_jobs_10min_d73"]
        if sj > mj:  # census job data count every job, not only office jobs
            more = "far more" if sj >= 2 * mj else "more"
            out.append(f"The top {shown} seller, {s['site_label']}, has {more} jobs nearby than the pick (about "
                       f"{round(sj, -3):,.0f} against {max(round(mj, -3), 1000):,.0f}).")
    return " ".join(out)


def sales_caveat() -> str:
    return ("These sales figures compare sites with one another; they are not revenue forecasts. The model assumes both "
            "brands are equally liked and stores have no size limit, so it overrates sites where the brand has no store "
            "and coffee shops are few.")


def _share(file: str, brand: str, **where) -> float:
    df = pd.read_csv(DATA / file)
    for k, v in where.items():
        df = df[df[k] == v]
    return float(df.loc[df["brand"].str.lower() == brand, "share"].iloc[0])


def compare_text() -> tuple[str, str]:
    """[D79] The Compare title and subtitle, from the extracts (2020 residents, street stores, 10 minutes)."""
    dk = _share("coverage_curves.csv", "dunkin", minutes=10, weight="pop", venue_set="primary_set")
    sb = _share("coverage_curves.csv", "starbucks", minutes=10, weight="pop", venue_set="primary_set")
    eq = pd.read_csv(DATA / "equal_footprint.csv")
    eq = eq[(eq["border"] == "none") & (eq["weight"] == "pop") & (eq["venue_set"] == "primary_set")].set_index("part")["value"]
    ratio = dk / sb
    title = ("More than twice as many residents live near a Dunkin'" if ratio > 2 else
             "More residents live near a Dunkin' than a Starbucks")  # fmt: skip
    return title, (f"{dk:.0%} of residents live within a 10-minute walk of a Dunkin' street entrance, {sb:.0%} of a "
                   f"Starbucks (2020 residents). About {eq['extra_stores'] / eq['lead']:.0%} of Dunkin's lead comes from "
                   "having more stores.")


def commute_text() -> tuple[str, str]:
    dk = _share("signature_detour.csv", "dunkin", budget_s=120, weight="pop", venue_set="primary_set")
    sb = _share("signature_detour.csv", "starbucks", budget_s=120, weight="pop", venue_set="primary_set")
    title = "Dunkin' is on the way to the T far more often" if dk >= 2 * sb else "Coffee on the walk to the T"
    return title, (f"With 2 extra minutes, {dk:.0%} of residents walking to rapid transit could stop at a Dunkin' on the "
                   f"way, against {sb:.0%} for Starbucks. The walk uses the same paths and starting points for both brands.")


def decide_sub() -> str:
    d = pd.read_csv(DATA / "decision_corridors.csv")
    main = d[d["main_reading"].astype(str) == "True"].set_index("brand")
    street = {b: re.sub(r" #\d+$", "", main.loc[b, "corridor_id"]) for b in ("Dunkin", "Starbucks")}
    if not all("multifamily" in str(main.loc[b, "field_zoning"]).lower() for b in street):
        raise ValueError("the Decide subtitle says both default picks are zoned multifamily residential; the data disagree")
    return ("No corridor makes the top three in 63 of 90 runs under both resident counts, and targeting residents or "
            "workers first does not change that. Test one site per brand, starting with zoning: the default picks, "
            f"{street['Dunkin']} (Dunkin') and {street['Starbucks']} (Starbucks), are both zoned multifamily residential.")


TITLES = {"Decide": "No corridor ranks consistently: two sites to test",
          "Predict": "Model checks and projected sales by site",
          "Expand": "Where a new store reaches the most new people",
          "Verify": "What changes the picks"}  # [D79] the other two titles are computed from the data


def chapter_titles() -> list[tuple[str, str, str]]:
    """[D80] (chapter, title, screenshot) for each dashboard, shared with the project page."""
    return [("Decide", TITLES["Decide"], "1_decide.png"), ("Compare", compare_text()[0], "2_compare.png"),
            ("Commute", commute_text()[0], "3_commute.png"), ("Predict", TITLES["Predict"], "4_predict.png"),
            ("Expand", TITLES["Expand"], "5_expand.png"), ("Verify", TITLES["Verify"], "6_verify.png")]  # fmt: skip


def verify_sub() -> str:
    jb = pd.read_csv(DATA / "job_blocks.csv")
    n_admin = int((jb["plausibility"] == "likely administrative geocoding").sum())
    return ("Within any single residents-or-workers weighting, no corridor ranks consistently with the default job data. "
            f"Census job data sometimes place an employer's jobs at one payroll address. {n_admin} of the {len(jb)} blocks "
            "that hold most of some site's nearby jobs have over 10 jobs per 1,000 sq ft of floor space, so the default "
            f"job data leave those {n_admin} out.")


# ---------------------------------------------------------------- the workbook
def build() -> tuple[list[Source], list[Sheet], list[Dash], X]:
    REFS.clear()
    S: list[Sheet] = []
    n0 = 'n#,##0'
    reading_is = f"{READING} = [Parameters].[P Jobs]"

    # Chapter 1: decide ------------------------------------------------------------------
    dec = Source("decision_corridors.csv", "Site summary", strings=("main_reading", "best_sales_main"),
                 captions={"site_label": "Site", "map_no": "Map", "field_zoning": "Zoning (desk check)",
                           "new_residents_10min_modeled": "New residents", "new_jobs_10min_d73": "New jobs",
                           "survival_5y_modeled": "5-year survival", "net_sales_p10_d73": "Sales low",
                           "net_sales_p50_d73": "Sales middle", "net_sales_p90_d73": "Sales high",
                           "lon": "Longitude", "lat": "Latitude"},
                 fmt={"new_residents_10min_modeled": n0, "new_jobs_10min_d73": n0, "survival_5y_modeled": "p0%",
                      "net_sales_p10_d73": n0, "net_sales_p50_d73": n0, "net_sales_p90_d73": n0},
                 dims=("map_no",), geo={"lon": "[Geographical].[Longitude]", "lat": "[Geographical].[Latitude]"})  # fmt: skip
    b = dec.calc("Brand", BRAND)
    roles = ["Pick", "Pick if all jobs counted", "Runner-up", "Top projected sales", "Ruled out: zoning"]
    role = dec.calc("Role", 'IF [main_reading] = "True" THEN "Pick" ELSEIF [role] = "base-setting pick" '
                            'THEN "Pick if all jobs counted" ELSEIF CONTAINS([role], "closest") THEN "Runner-up" '
                            'ELSEIF [best_sales_main] = "True" THEN "Top projected sales" ELSE "Ruled out: zoning" END')  # fmt: skip
    dec.palette("color", dec.d(b).inst, {"Dunkin'": DUNKIN, "Starbucks": STARBUCKS})
    S.append(Sheet("Decision map", "Sites in the tables below, by map number (modeled)", dec,
                   rows=str(dec.m("lat", "avg")), cols=str(dec.m("lon", "avg")), is_map=True,
                   panes=[pane("Circle", [("color", str(dec.d(b))), ("lod", str(dec.d("site_label"))), ("text", str(dec.o("map_no"))),
                                         ("lod", str(dec.d(role))), ("tooltip", str(dec.attr("field_zoning")))] + dec.tooltips(),
                               style=[("mark-labels-show", "true"), ("mark-labels-cull", "false"), ("size", "2.0")])]))  # fmt: skip
    reach = [dec.m("new_residents_10min_modeled"), dec.m("new_jobs_10min_d73"), dec.m("survival_5y_modeled")]
    usd = 'c"$"#,##0.0"M"'
    sb_sales = [dec.m(dec.calc(f"Sales {w} ($M)", f"[net_sales_{q}_d73] / 1000000", "real", "measure", "quantitative", usd))
                for w, q in (("low", "p10"), ("middle", "p50"), ("high", "p90"))]  # fmt: skip
    # [D79] one table per brand, so each shows its own sales unit ($M for Starbucks, index for Dunkin')
    for brand, title, meas in (
            ("Dunkin", "Dunkin': new people within 10 minutes and survival (modeled), sales index (projected, average store = 100)",
             reach + [dec.m("net_sales_p10_d73"), dec.m("net_sales_p50_d73"), dec.m("net_sales_p90_d73")]),
            ("Starbucks", "Starbucks: new people within 10 minutes and survival (modeled), sales in $M a year (projected)",
             reach + sb_sales)):  # fmt: skip
        S.append(Sheet(f"Sites {brand}", title, dec,
                       rows=f"({dec.d(role)} / {dec.o('map_no')} / {dec.d('site_label')})", cols=dec.names,
                       panes=[pane("Text", [("text", dec.values)] + dec.tooltips())],
                       filters=(member(dec.d("brand"), brand), mn_filter(dec, meas)),
                       sorts=(mn_sort(dec, meas), manual(dec.d(role), roles)),
                       widths=((dec.d(role), 190), (dec.o("map_no"), 40), (dec.d("site_label"), 300))))  # fmt: skip

    rr = Source("robust_readings.csv", "Top-three counts by job data",
                captions={"corridor_id": "Corridor", "runs_2020": "2020 residents", "runs_modeled": "Now (modeled)"})
    rb = rr.calc("Brand", BRAND)
    sel = rr.calc("Selected job data", reading_is, "boolean")
    rdf = pd.read_csv(DATA / "robust_readings.csv").assign(b=lambda x: x[["runs_2020", "runs_modeled"]].max(axis=1))
    cut = rdf.groupby(["jobs", "brand"])["b"].apply(lambda v: int(v.nlargest(3).min())).to_dict()
    top5 = rr.calc("Among the top three", "CASE [jobs] + \"|\" + [brand] " + " ".join(
        f'WHEN "{j}|{b}" THEN MAX([runs_2020], [runs_modeled]) >= {c}' for (j, b), c in sorted(cut.items())) + " END", "boolean")  # fmt: skip
    bar = rr.calc("Needed (63 of 90)", "63", "integer", "measure", "quantitative")
    rmeas = [rr.m("runs_2020"), rr.m("runs_modeled")]
    rr.palette("color", "[:Measure Names]", {str(rmeas[0]): DARK, str(rmeas[1]): "#a6a6a6"})
    S.append(Sheet("Robustness", "Top-three finishes in 90 runs for the leading corridors (modeled, 63 needed)", rr,
                   rows=f"({rr.d(rb)} / {rr.d('corridor_id')})", cols=rr.values,
                   panes=[pane("Circle", [("color", rr.names), ("lod", str(rr.m(bar, "min")))] + rr.tooltips(), style=[("size", "1.2")],
                               refline=refline(rr.values, rr.m(bar, "min"), "Needed: 63"))],
                   filters=(member(rr.d(sel), True), member(rr.d(top5), True), mn_filter(rr, rmeas)),
                   sorts=(computed(rr.d("corridor_id"), rr.m("runs_2020")),),
                   axes=tuple(axis(rr.values, "cols", "", 0, 90)),
                   widths=((rr.d(rb), 76), (rr.d("corridor_id"), 190)), row_labels=False))  # fmt: skip

    # Chapter 2: compare -----------------------------------------------------------------
    wf = Source("outlet_waterfall.csv", "Outlet waterfall", captions={"step": "Step", "dunkin": "Dunkin'", "starbucks": "Starbucks"})
    wd, ws = wf.m("dunkin"), wf.m("starbucks")
    wdf = pd.read_csv(DATA / "outlet_waterfall.csv")
    steps = wdf["step"].tolist()
    short = ["License records", "Minus Logan Airport counters", "Minus closed-access sites", "Minus unplaced or mobile",
             "Minus closed or disputed", "Minus sites on the city line", "Minus counters in other businesses", "Street stores counted"]
    stp = wf.calc("Step (short)", "CASE [step] " + " ".join(f'WHEN "{a}" THEN "{b}"' for a, b in zip(steps, short, strict=True)) + " END")
    n_lic, n_street = (int(wdf.iloc[i][["dunkin", "starbucks"]].sum()) for i in (0, -1))
    S.append(Sheet("Outlets", f"How {n_lic} license records became {n_street} street stores (observed)", wf,
                   rows=str(wf.d(stp)), cols=f"({wd} + {ws})",
                   panes=[pane("Bar"),
                          pane("Bar", [("text", str(wd))] + wf.tooltips(), pid="1", axis=("x", str(wd)),
                               style=[("mark-color", DUNKIN), ("mark-labels-show", "true")]),
                          pane("Bar", [("text", str(ws))] + wf.tooltips(), pid="2", axis=("x", str(ws)),
                               style=[("mark-color", STARBUCKS), ("mark-labels-show", "true")])],
                   sorts=(manual(wf.d(stp), short),),
                   axes=tuple(axis(wd, "cols", "Dunkin' stores", 0, 120) + axis(ws, "cols", "Starbucks stores", 0, 120)),
                   widths=((wf.d(stp), 215),), row_labels=False))  # fmt: skip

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
                   axes=tuple(axis(cov.m("share"), "rows", "Share", 0, 1) + axis(cov.c("minutes"), "cols", "Walk time (minutes)"))))  # fmt: skip

    acc = Source("access_by_neighborhood.csv", "Access by neighborhood", captions={"neighborhood": "Neighborhood"})
    asel = acc.calc("Matches the settings", f"STR([minutes]) = [Parameters].[P Minutes] AND ({WHO}) = [Parameters].[P Who] "
                                            "AND [total] >= 1", "boolean")  # fmt: skip  (rows under one person are rounding slivers)
    hood = acc.calc("Neighborhood (plain)", 'IF STARTSWITH([neighborhood], "(outside") THEN "Outside the named neighborhoods" '
                                           'ELSE [neighborhood] END')  # fmt: skip
    # [D79] gray is "near neither brand"; light gray is "unknown" (no weight known): two legend entries
    parts = [("Dunkin' only", "dunkin_only", DUNKIN), ("Both", "both", BOTH), ("Starbucks only", "starbucks_only", STARBUCKS),
             ("Near neither", "neither", NEITHER), ("Unknown", "unknown", UNKNOWN)]
    shares = [acc.u(acc.calc(cap, f"SUM([{col}]) / SUM([total])", "real", "measure", "quantitative", "p0%")) for cap, col, _ in parts]
    acc.palette("color", "[:Measure Names]", {str(r): c for r, (_, _, c) in zip(shares, parts, strict=True)})
    S.append(Sheet("Neighborhoods", "Share of each neighborhood within the walk (modeled)", acc,
                   rows=str(acc.d(hood)), cols=acc.values,
                   panes=[pane("Bar", [("color", acc.names)] + acc.tooltips(), style=[("size", "0.75")])],
                   filters=(member(acc.d(asel), True), mn_filter(acc, shares)),
                   sorts=(computed(acc.d(hood), shares[3], "ASC"), mn_sort(acc, shares[::-1])),
                   axes=tuple(axis(acc.values, "cols", "Share of the neighborhood", 0, 1)) +
                        (X("format", {"attr": "text-format", "class": "0", "field": acc.values, "scope": "cols", "value": "p0%"}),),
                   widths=((acc.d(hood), 220),), row_labels=False))  # fmt: skip

    eq = Source("equal_footprint.csv", "Equal footprint", captions={"value": "People (modeled)", "denominator": "City total"},
                fmt={"value": n0, "denominator": n0})  # fmt: skip
    epart = eq.calc("Part", "CASE [part] WHEN \"lead\" THEN \"Dunkin' lead\" WHEN \"extra_stores\" THEN \"From extra stores\" "
                            "ELSE \"From placement\" END")  # fmt: skip
    esel = eq.calc("Matches the settings", f'[border] = "none" AND ({WHO}) = [Parameters].[P Who] AND ({VENUE}) = [Parameters].[P Venue]', "boolean")
    lims = sorted(pd.read_csv(DATA / "equal_footprint.csv")["limitation"].dropna().unique())
    ecmp = eq.calc("Comparison", "CASE [limitation] " + " ".join(
        f'WHEN "{v}" THEN "Dunkin\' cut to {v.rsplit("= ", 1)[-1]} stores, as many as Starbucks"' for v in lims) + " END")  # fmt: skip
    eq.palette("color", eq.d(epart).inst, {"Dunkin' lead": DARK, "From extra stores": DUNKIN, "From placement": BOTH})
    S.append(Sheet("Equal footprint", "Most of Dunkin's lead comes from having more stores (modeled)", eq,
                   rows=str(eq.d(epart)), cols=str(eq.m("value")),
                   panes=[pane("Bar", [("color", str(eq.d(epart))), ("text", str(eq.m("value"))), ("lod", str(eq.d(ecmp))),
                                       ("tooltip", str(eq.m("denominator", "min")))] + eq.tooltips(),
                               style=[("mark-labels-show", "true")])],
                   filters=(member(eq.d(esel), True),), sorts=(manual(eq.d(epart), ["Dunkin' lead", "From extra stores", "From placement"]),),
                   axes=tuple(axis(eq.m("value"), "cols", "Residents or jobs within 10 minutes")), row_labels=False))  # fmt: skip

    # Chapter 3: commute -----------------------------------------------------------------
    det = Source("signature_detour.csv", "Coffee on the way",
                 captions={"budget_s": "Extra seconds allowed", "share": "Share who can stop", "numerator": "People who can stop",
                           "denominator": "People walking to the T"},
                 fmt={"share": "p0%", "numerator": n0, "denominator": n0})  # fmt: skip
    db = det.calc("Brand", BRAND)
    dsel = det.calc("Matches the settings", f"({WHO}) = [Parameters].[P Who] AND ({VENUE}) = [Parameters].[P Venue]", "boolean")
    det.palette("color", det.d(db).inst, {"Dunkin'": DUNKIN, "Starbucks": STARBUCKS})
    S.append(Sheet("Detour", "Share who can stop for coffee on the walk to the T, by extra seconds (modeled)", det,
                   rows=str(det.m("share")), cols=str(det.c("budget_s")),
                   panes=[pane("Line", [("color", str(det.d(db))), ("text", str(det.m("share"))), ("tooltip", str(det.m("numerator"))),
                                        ("tooltip", str(det.m("denominator")))] + det.tooltips(),
                               style=[("mark-labels-show", "true"), ("mark-markers-mode", "all"), ("size", "1.4")])],
                   filters=(member(det.d(dsel), True),),
                   axes=tuple(axis(det.m("share"), "rows", "Share who can stop", 0, 0.6) + axis(det.c("budget_s"), "cols", "Extra seconds allowed", 0, 320))))  # fmt: skip

    # Chapter 4: predict -----------------------------------------------------------------
    sv = Source("survival_curves.csv", "Survival curves", captions={"years": "Years open", "survival": "Still open", "stores": "Stores"},
                fmt={"survival": "p0%"})  # fmt: skip
    scat = sv.calc("Category", 'CASE [category] WHEN "Dunkin" THEN "Dunkin\'" WHEN "Starbucks" THEN "Starbucks" ELSE "Other coffee-first" END')
    sv.palette("color", sv.d(scat).inst, {"Dunkin'": DUNKIN, "Starbucks": STARBUCKS, "Other coffee-first": NEITHER})
    S.append(Sheet("Survival", "Stores still open, by years since opening (observed, Kaplan-Meier)", sv,
                   rows=str(sv.m("survival")), cols=str(sv.c("years")),
                   panes=[pane("Line", [("color", str(sv.d(scat))), ("text", str(sv.d(scat))), ("tooltip", str(sv.m("stores")))] + sv.tooltips(),
                               style=[("line-interpolation", "step"), ("mark-labels-show", "true"), ("mark-labels-mode", "line-ends"),
                                      ("mark-labels-line-first", "false"), ("size", "1.2")])],
                   axes=tuple(axis(sv.m("survival"), "rows", "Still open", 0, 1) + axis(sv.c("years"), "cols", "Years since opening"))))  # fmt: skip

    ms = Source("model_status.csv", "Model checks", captions={"beats_share": "Resamples where the model wins",
                                                               "model_value": "Model score", "baseline_value": "Baseline score"},
                fmt={"beats_share": "p0%"})  # fmt: skip
    keep = ms.calc("Needed to keep", "0.8", "real", "measure", "quantitative")
    mtest = ms.calc("Test", "CASE [measure] " + " ".join(f'WHEN "{a}" THEN "{c}"' for a, c in TESTS.items()) + " ELSE [measure] END")
    short_model = {"Store matching: logistic vs name + 75 m rule": "Store matching vs address rule",
                   "Population vs baseline A": "Population vs simple split",
                   "Foot traffic vs log-linear model": "Foot traffic vs log-linear",
                   "Survival: Cox vs Kaplan-Meier": "Survival: Cox vs Kaplan-Meier",
                   "Survival: forest vs Cox": "Survival: forest vs Cox",
                   "Suitability, Dunkin' vs jobs + residents": "Suitability, Dunkin'",
                   "Suitability, Starbucks vs jobs + residents": "Suitability, Starbucks",
                   "Corridor types: refit stability (no baseline)": "Corridor types: refit stability"}  # fmt: skip
    mod = ms.calc("Model and baseline", "CASE [model] " + " ".join(f'WHEN "{a}" THEN "{c}"' for a, c in short_model.items()) + " ELSE [model] END")
    stat = ms.calc("Status", 'CASE [status] WHEN "kept" THEN "Kept" WHEN "tied" THEN "Tied: context only" ELSE "Dropped" END')
    ms.palette("color", ms.d(stat).inst, {"Kept": STATUS["kept"], "Tied: context only": STATUS["tied"], "Dropped": STATUS["dropped"]})
    models = pd.read_csv(DATA / "model_status.csv")["model"].map(lambda m: short_model.get(m, m)).tolist()
    S.append(Sheet("Model margins", "How often each model beats its baseline in 4,000 resamples (kept at 80% or more)", ms,
                   rows=f"({ms.d(mod)} / {ms.d(stat)})", cols=str(ms.m("beats_share")),
                   panes=[pane("Bar", [("color", str(ms.d(stat))), ("lod", str(ms.d(mtest))), ("tooltip", str(ms.m("model_value"))),
                                       ("tooltip", str(ms.m("baseline_value"))), ("lod", str(ms.m(keep, "min")))] + ms.tooltips(),
                               refline=refline(str(ms.m("beats_share")), ms.m(keep, "min"), None))],
                   sorts=(manual(ms.d(mod), models),),
                   axes=tuple(axis(ms.m("beats_share"), "cols", "Share of resamples won", 0, 1)),
                   widths=((ms.d(mod), 200), (ms.d(stat), 120))))  # fmt: skip

    ss = Source("sales_set_aside.csv", "Projected sales",
                captions={"p10_d73": "Sales low", "p50_d73": "Sales middle", "p90_d73": "Sales high", "rank_d73": "Rank (default job data)",
                          "site_label": "Site", "cannibalized_share_d73": "Share drawn from the brand's own stores"},
                fmt={"cannibalized_share_d73": "p0%"})  # fmt: skip
    rng = ss.calc("Low to high range", "[p90_d73] - [p10_d73]", "real", "measure", "quantitative")
    avg = ss.calc("Average existing street store", 'IF [brand] = "Starbucks" THEN 2405465 ELSE 100 END', "real", "measure", "quantitative")
    sdf = pd.read_csv(DATA / "sales_set_aside.csv")
    for brand, label, title, fmt, line in (
            ("Starbucks", "$ a year", "Starbucks, top 12 sites: projected yearly sales, low to high", 'c"$"#,##0.0,,"M"', "Average store: $2.41M"),
            ("Dunkin", "index", "Dunkin', top 12 sites: projected sales index, low to high", n0, "Average store: 100")):  # fmt: skip
        lo, mid = ss.m("p10_d73", "min"), ss.m("p50_d73")
        top12 = sdf[(sdf["brand"] == brand) & (sdf["rank_d73"] <= 12)]
        S.append(Sheet(f"Sales {brand}", title, ss,
                       rows=str(ss.d("site_label")), cols=f"({lo} + {mid})",
                       panes=[pane("Automatic"),
                              pane("GanttBar", [("size", str(ss.m(rng))), ("lod", str(ss.m(avg, "min")))] + ss.tooltips(), pid="1", axis=("x", str(lo)),
                                   style=[("size", "0.55"), ("mark-color", DUNKIN if brand == "Dunkin" else STARBUCKS), ("mark-transparency", "110")],
                                   refline=refline(str(lo), ss.m(avg, "min"), line)),
                              pane("Circle", [("tooltip", str(ss.m("p90_d73"))), ("tooltip", str(ss.m("rank_d73", "min"))),
                                              ("tooltip", str(ss.m("cannibalized_share_d73")))] + ss.tooltips(), pid="2",
                                   axis=("x", str(mid)), style=[("mark-color", DUNKIN if brand == "Dunkin" else STARBUCKS), ("size", "0.9")])],
                       filters=(member(ss.d("brand"), brand), in_range(ss.c("rank_d73"), 1, 12)),
                       sorts=(computed(ss.d("site_label"), ss.m("rank_d73", "min"), "ASC"),),
                       axes=tuple(axis(lo, "cols", f"Projected net new sales ({label})", 0, nice(max(top12["p90_d73"].max(), 2405465 if brand == "Starbucks" else 100))) +
                                  axis(mid, "cols", hide=True, fold=True)),
                       formats=(("cell", str(lo), fmt), ("cell", str(mid), fmt), ("label", str(mid), fmt)),
                       widths=((ss.d("site_label"), 230),)))  # fmt: skip

    gr = Source("growth_corridors.csv", "Growth to 2030", captions={"corridor_id": "Corridor", "growth_p10": "Growth low",
                                                                    "growth_p50": "Growth middle", "growth_p90": "Growth high"},
                fmt={"growth_p10": n0, "growth_p50": n0, "growth_p90": n0})  # fmt: skip
    gsel = gr.calc("Selected brand and job data", f"{BRAND} = [Parameters].[P Brand] AND {reading_is}", "boolean")
    grng = gr.calc("Low to high range", "[growth_p90] - [growth_p10]", "real", "measure", "quantitative")
    gcase = gr.calc("Effect of growth on rank", 'CASE [case] WHEN "strengthens" THEN "Rank improves" WHEN "weakens" THEN "Rank falls" '
                                                'ELSE "Rank holds" END')  # fmt: skip
    glo, gmid = gr.m("growth_p10", "min"), gr.m("growth_p50")
    S.append(Sheet("Growth", "Residents the 10 most consistent corridors could add by 2030 (projected)", gr,
                   rows=str(gr.d("corridor_id")), cols=f"({glo} + {gmid})",
                   panes=[pane("Automatic"),
                          pane("GanttBar", [("size", str(gr.m(grng)))] + gr.tooltips(), pid="1", axis=("x", str(glo)),
                               style=[("size", "0.55"), ("mark-color", DARK), ("mark-transparency", "90")]),
                          pane("Circle", [("tooltip", str(gr.m("growth_p90"))), ("lod", str(gr.d(gcase)))] + gr.tooltips(),
                               pid="2", axis=("x", str(gmid)), style=[("mark-color", DARK), ("size", "0.9")])],
                   filters=(member(gr.d(gsel), True),), sorts=(computed(gr.d("corridor_id"), gmid),),
                   axes=tuple(axis(glo, "cols", "Residents added by 2030", 0,
                                   nice(pd.read_csv(DATA / "growth_corridors.csv")["growth_p90"].max())) + axis(gmid, "cols", hide=True, fold=True)),
                   widths=((gr.d("corridor_id"), 200),)))  # fmt: skip

    # Chapter 5: expand ------------------------------------------------------------------
    cand = Source("candidates.csv", "Candidates", strings=("pareto", "pareto_all", "pareto_d73", "pareto_d73_6", "pareto_set_aside"),
                  captions={"new_residents": "New residents (10 min)", "corridor_type": "Corridor type", "site_label": "Site",
                            "score_a50": "Score: average % of city residents and jobs newly within 10 minutes"},
                  fmt={"new_residents": n0, "score_a50": "n#,##0.00"})  # fmt: skip
    ksel = cand.calc("Selected brand", f"{BRAND} = [Parameters].[P Brand]", "boolean")
    pick = {MAIN_LABEL: "d73", READINGS["all blocks"]: "all", READINGS["flagged blocks set aside"]: "set_aside"}
    kjobs = cand.calc("New jobs (10 min)", "CASE [Parameters].[P Jobs] " + " ".join(
        f'WHEN "{lab}" THEN [{"new_jobs" if t == "all" else "new_jobs_" + t}]' for lab, t in pick.items()) + " ELSE [new_jobs_d73_6] END",
        "real", "measure", "quantitative", n0)  # fmt: skip
    front = cand.calc("Beaten on both?", "IF (CASE [Parameters].[P Jobs] " + " ".join(
        f'WHEN "{lab}" THEN [pareto_{t}]' for lab, t in pick.items()) + ' ELSE [pareto_d73_6] END) = "True" '
        'THEN "Unbeaten site" ELSE "Other sites" END')  # fmt: skip
    cand.palette("color", cand.d(front).inst, {"Unbeaten site": INK, "Other sites": FAINT})
    S.append(Sheet("Pareto", "Every possible site: new residents and new jobs within 10 minutes (modeled)", cand,
                   rows=str(cand.m(kjobs)), cols=str(cand.m("new_residents")),
                   panes=[pane("Circle", [("color", str(cand.d(front))), ("lod", str(cand.d("site_label"))),
                                          ("tooltip", str(cand.attr("corridor_type"))), ("tooltip", str(cand.m("score_a50")))] + cand.tooltips(),
                               style=[("size", "0.45"), ("mark-transparency", "200")])],
                   filters=(member(cand.d(ksel), True),),
                   axes=tuple(axis(cand.m("new_residents"), "cols", "New residents within 10 minutes") +
                              axis(cand.m(kjobs), "rows", "New jobs within 10 minutes"))))  # fmt: skip

    # [D79] the pair score is a share, not a head count: the average of the % of city residents and
    # the % of city jobs that the two sites bring newly within 10 minutes (extracts.partners)
    pp = Source("pair_partners.csv", "Pick two sites",
                captions={"first_site_label": "First site", "union_score": "Best partner",
                          "naive_union_score": "Next-best site", "best_partner_label": "Best partner (name)",
                          "naive_partner_label": "Next-best site (name)"},
                fmt={"union_score": "n#,##0.00", "naive_union_score": "n#,##0.00"})  # fmt: skip
    psel = pp.calc("Selected brand and job data", f"{BRAND} = [Parameters].[P Brand] AND {reading_is}", "boolean")
    pmeas = [pp.m("union_score"), pp.m("naive_union_score")]
    pp.palette("color", "[:Measure Names]", {str(pmeas[0]): INK, str(pmeas[1]): "#a6a6a6"})
    S.append(Sheet("Pairs", "What a second site adds (modeled)", pp,
                   rows=str(pp.d("first_site_label")), cols=pp.values,
                   panes=[pane("Circle", [("color", pp.names), ("tooltip", str(pp.attr("best_partner_label"))),
                                          ("tooltip", str(pp.attr("naive_partner_label")))] + pp.tooltips(), style=[("size", "1.0")])],
                   filters=(member(pp.d(psel), True, context=True), top(pp.d("first_site_label"), 10, "SUM([first_score])"), mn_filter(pp, pmeas)),
                   sorts=(computed(pp.d("first_site_label"), pp.m("first_score")), mn_sort(pp, pmeas)),
                   axes=tuple(axis(pp.values, "cols", "Score: average % of city residents and jobs newly within 10 minutes")),
                   widths=((pp.d("first_site_label"), 230),)))  # fmt: skip

    # Chapter 6: verify ------------------------------------------------------------------
    sr = Source("strategy_robust.csv", "Counts within one weighting", captions={"corridor_id": "Corridor", "runs_2020": "2020 residents",
                                                                                "runs_modeled": "Now (modeled)"},
                fmt={"runs_2020": "n0", "runs_modeled": "n0"})  # fmt: skip
    ssel = sr.calc("Selected brand and job data", f"{BRAND} = [Parameters].[P Brand] AND {reading_is}", "boolean")
    wgt = sr.calc("Weighting", 'IF [alpha] = 1 THEN "Residents only" ELSEIF [alpha] = 0.75 THEN "Mostly residents" '
                               'ELSEIF [alpha] = 0.5 THEN "Even" ELSEIF [alpha] = 0.25 THEN "Mostly jobs" ELSE "Jobs only" END')  # fmt: skip
    smeas = [sr.m("runs_2020"), sr.m("runs_modeled")]
    S.append(Sheet("Per strategy", "Top-three finishes in 18 runs per weighting (modeled, 13 needed under both resident counts)", sr,
                   rows=str(sr.d("corridor_id")), cols=f"({sr.d(wgt)} / {sr.names})",
                   panes=[pane("Square", [("color", sr.values), ("text", sr.values)] + sr.tooltips(), style=[("mark-labels-show", "true")])],
                   filters=(member(sr.d(ssel), True, context=True), top(sr.d("corridor_id"), 12, "SUM([runs_2020]) + SUM([runs_modeled])"),
                            mn_filter(sr, smeas)),
                   sorts=(manual(sr.d(wgt), ["Residents only", "Mostly residents", "Even", "Mostly jobs", "Jobs only"]),
                          computed(sr.d("corridor_id"), sr.m("runs_2020")), mn_sort(sr, smeas)),
                   widths=((sr.d("corridor_id"), 150),)))  # fmt: skip

    jb = Source("job_blocks.csv", "Job blocks", strings=("geoid20", "floor_area_is_lower_bound"),
                captions={"jobs_per_1000sqft": "Jobs per 1,000 sq ft", "jobs": "Jobs", "nonres_sqft": "Non-residential floor space (sq ft)",
                          "neighborhood": "Neighborhood"},
                fmt={"jobs_per_1000sqft": "n#,##0.0", "jobs": 'c#,##0" jobs"', "nonres_sqft": n0})  # fmt: skip
    block = jb.calc("Block", '[neighborhood] + " block " + RIGHT([geoid20], 4)')
    pl = jb.calc("Floor space check", 'CASE [plausibility] WHEN "likely administrative geocoding" THEN "Likely payroll" '
                                      'WHEN "plausible density" THEN "Plausible" ELSE "No floor data" END')  # fmt: skip
    fmin = jb.calc("Floor space is a minimum", 'IF [floor_area_is_lower_bound] = "True" THEN "Yes" ELSE "No" END')
    line10 = jb.calc("Payroll-address test (10 per 1,000 sq ft)", "10", "integer", "measure", "quantitative")
    jb.palette("color", jb.d(pl).inst, {"Likely payroll": DUNKIN, "Plausible": DARK, "No floor data": FAINT})
    n_blocks = len(pd.read_csv(DATA / "job_blocks.csv"))
    S.append(Sheet("Job blocks", f"{n_blocks} flagged job blocks: jobs per 1,000 sq ft of floor space (observed)", jb,
                   rows=str(jb.d(block)), cols=str(jb.m("jobs_per_1000sqft")),
                   panes=[pane("Bar", [("color", str(jb.d(pl))), ("text", str(jb.m("jobs"))), ("tooltip", str(jb.m("nonres_sqft"))),
                                       ("lod", str(jb.d(fmin))), ("lod", str(jb.m(line10, "min")))] + jb.tooltips(),
                               style=[("mark-labels-show", "true")],
                               refline=refline(str(jb.m("jobs_per_1000sqft")), jb.m(line10, "min"), None))],
                   sorts=(computed(jb.d(block), jb.m("jobs_per_1000sqft")),),
                   axes=tuple(axis(jb.m("jobs_per_1000sqft"), "cols", "Jobs per 1,000 sq ft (line at 10: likely payroll address)")),
                   widths=((jb.d(block), 190),)))  # fmt: skip

    sources = [dec, rr, wf, cov, acc, eq, det, sv, ms, ss, gr, cand, pp, sr, jb]

    # Dashboards ----------------------------------------------------------------------------
    def p(param):
        return Z("param", param=param)

    muted = {"fontsize": "9", "fontcolor": MUTED}
    cmp_title, cmp_sub = compare_text()
    com_title, com_sub = commute_text()
    D = [
        Dash("1 Decide", Z("vert", kids=(
            *headline(TITLES["Decide"], decide_sub()),
            Z("horz", size=36, kids=(Z("param", size=400, param=P_JOBS), legend("Decision map", dec.d(b), size=300),
                                     legend("Robustness", rr.names, size=300), Z("blank"))),
            Z("horz", kids=(Z("sheet", name="Decision map"), Z("sheet", name="Robustness"))),
            Z("sheet", name="Sites Dunkin", size=150),
            Z("sheet", name="Sites Starbucks", size=150),
            text((pick_vs_sales(), muted), size=46, margin=6),
            footer())), ["Decision map", "Robustness", "Sites Dunkin", "Sites Starbucks"]),
        Dash("2 Compare", Z("vert", kids=(
            *headline(cmp_title, cmp_sub),
            Z("horz", size=44, kids=(p(P_WHO), p(P_VENUE), p(P_MIN))),
            Z("horz", kids=(Z("vert", size=640, kids=(Z("sheet", name="Outlets", size=200), Z("sheet", name="Coverage", size=230),
                                                      Z("sheet", name="Equal footprint"))),
                            Z("vert", kids=(legend("Neighborhoods", acc.names, size=34), Z("sheet", name="Neighborhoods"))))),
            footer())), ["Outlets", "Coverage", "Neighborhoods", "Equal footprint"]),
        Dash("3 Commute", Z("vert", kids=(
            *headline(com_title, com_sub),
            Z("horz", size=44, kids=(p(P_WHO), p(P_VENUE), legend("Detour", det.d(db), size=300), Z("blank"))),
            Z("sheet", name="Detour"),
            footer())), ["Detour"]),
        Dash("4 Predict", Z("vert", kids=(
            *headline(TITLES["Predict"],
                      "A model is kept only if it beats a simple baseline in at least 80% of 4,000 resamples, else it is tied and "
                      "shown for context only. Sales use the default job data: Starbucks in dollars a year, Dunkin' as an index "
                      f"(average store = 100). {RANGE_NOTE}"),
            Z("horz", kids=(Z("sheet", name="Survival"), Z("sheet", name="Model margins"))),
            Z("horz", kids=(Z("sheet", name="Sales Starbucks"), Z("sheet", name="Sales Dunkin"))),
            text((sales_caveat(), muted), size=36, margin=6),
            footer())), ["Survival", "Model margins", "Sales Starbucks", "Sales Dunkin"]),
        Dash("5 Expand", Z("vert", kids=(
            *headline(TITLES["Expand"],
                      "Each dot is a possible site: new residents against new jobs within a 10-minute walk. An unbeaten site is "
                      "one that no other site beats on both. Jobs, pairs and growth follow the job data control. Growth to 2030 comes from the city's large-project development pipeline "
                      "(projected)."),
            Z("horz", size=44, kids=(p(P_BRAND), p(P_JOBS), legend("Pareto", cand.d(front), size=420))),
            Z("horz", kids=(Z("sheet", name="Pareto"), Z("vert", kids=(legend("Pairs", pp.names, size=28), Z("sheet", name="Pairs", size=262),
                                                                       Z("sheet", name="Growth"))))),
            footer())), ["Pareto", "Pairs", "Growth"]),
        Dash("6 Verify", Z("vert", kids=(
            *headline(TITLES["Verify"], verify_sub()),
            Z("horz", size=44, kids=(p(P_BRAND), p(P_JOBS), legend("Job blocks", jb.d(pl), size=520))),
            Z("horz", kids=(Z("sheet", name="Per strategy"), Z("sheet", name="Job blocks"))),
            footer())), ["Per strategy", "Job blocks"]),
    ]
    st = story("Boston's Morning Coffee Run", TITLE, [
        ("1 Decide: two sites to test", "1 Decide"),
        ("2 Compare: more residents live near a Dunkin'", "2 Compare"),
        ("3 Commute: coffee on the way to the T", "3 Commute"),
        ("4 Predict: model checks and projected sales", "4 Predict"),
        ("5 Expand: where a new store adds the most", "5 Expand"),
        ("6 Verify: what changes the picks", "6 Verify"),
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


def _hyper_api():
    """The Hyper API, pointed at the conda-forge binaries (they sit in Library/bin, not in the package)."""
    lib = Path(sys.prefix) / "Library" / "bin"
    if "HYPER_API_PATH" not in os.environ and (lib / "tableauhyperapi.dll").exists():
        os.environ["HYPER_API_PATH"] = str(lib)
    import tableauhyperapi

    return tableauhyperapi


def write_extract(src: Source, path: Path, hyper_path: Path | None = None) -> int:
    """[D81] One data source as a Hyper extract: table Extract.Extract, the CSV's columns and types.
    A missing value stays NULL, never zero."""
    h = _hyper_api()
    sql = {"string": h.SqlType.text(), "integer": h.SqlType.big_int(), "real": h.SqlType.double()}
    df = pd.read_csv(DATA / src.file, dtype={c: str for c in src.strings})
    table = h.TableDefinition(h.TableName("Extract", "Extract"),
                              [h.TableDefinition.Column(c, sql[src.types[c]], h.NULLABLE) for c in src.order])  # fmt: skip
    conv = {"string": str, "integer": int, "real": float}
    rows = [[None if pd.isna(v) else conv[src.types[c]](v) for c, v in zip(src.order, r, strict=True)]
            for r in df[src.order].itertuples(index=False, name=None)]  # fmt: skip
    params = {"log_config": ""}
    with (h.HyperProcess(h.Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters=params,
                         hyper_path=str(hyper_path) if hyper_path else None) as hp,
          h.Connection(hp.endpoint, str(path), h.CreateMode.CREATE_AND_REPLACE) as con):  # fmt: skip
        con.catalog.create_schema("Extract")
        con.catalog.create_table(table)
        with h.Inserter(con, table) as ins:
            ins.add_rows(rows)
            ins.execute()
    return len(rows)


def package(path: Path, active: str | None = None, show_sheets: bool = False) -> Path:
    """The packaged workbook: the .twb at the root and one Hyper extract per data source under
    Data/Extracts/ [D81]."""
    sources = build()[0]
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{path.stem}.twb", workbook(active, show_sheets))
        for s in sources:
            out = Path(tmp) / f"{s.stem}.hyper"
            write_extract(s, out)
            z.write(out, s.hyper)
    return path


def write() -> dict:
    out = package(OUT / f"{NAME}.twbx")
    sources, sheets, dashes, _ = build()
    return {"workbook": str(out.relative_to(ROOT)), "sheets": len(sheets), "dashboards": len(dashes), "story_points": 6,
            "extracts": sorted(s.hyper for s in sources)}  # fmt: skip
