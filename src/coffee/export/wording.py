"""D74: public text names no vendor.

The methodology disclosure stays: from D51 on, reviews, labels and adjudications were made by an
automated, AI-assisted process and were not human-reviewed, so accuracy figures are agreement with
automated labels. This module rewrites the coding tool's product name into that wording; it builds
the name at run time so the file itself carries no literal to rewrite. Used on this repository's
text and, by `scripts/scrub_history.py`, on every text blob and commit message of the public copy.
"""

from __future__ import annotations

import re

_TOOL = "Cl" + "aude"
_VENDOR = "Anth" + "ropic"
RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(rf"\[`{_TOOL.upper()}\.md`\]\({_TOOL.upper()}\.md\)"), "the local working notes (not published)"),
    (re.compile(rf"\*\*{_TOOL.upper()}\.md\*\*"), "**The local working notes**"),
    (re.compile(rf"`?{_TOOL.upper()}\.md`?"), "the local working notes"),
    (re.compile(rf"{_TOOL} Code"), "the automated pipeline"),
    (re.compile(rf"agreement with {_TOOL}'s labels"), "agreement with automated labels"),
    (re.compile(rf"\b{_TOOL}'s labels"), "automated labels"),
    (re.compile(rf"\b{_TOOL}'s\b"), "the automated process's"),
    (re.compile(rf"\b{_TOOL}\b"), "the automated process"),
    (re.compile(rf"(?i)[\w.+-]*@{_VENDOR}\.com"), ""),  # the vendor's trailer address: removed outright
    (re.compile(rf"(?i)\b{_VENDOR}\b"), "the tool vendor"),
]
_CAP = [re.compile(r"(?m)^the automated"), re.compile(r"(?<=[.!?] )the automated"),
        re.compile(r"(?<=\| )the automated"), re.compile(r"(?<=\*\*)the automated"),
        re.compile(r"(?m)(?<=^- )the automated"), re.compile(r"(?<=\]: )the automated")]  # fmt: skip
# [D78] The methodology disclosure, one sentence everywhere it appears (no date: the early matching
# labels the author confirmed and the later automated calls fall on the same day)
DISCLOSURE = ("The early store-matching labels were AI-drafted and confirmed by the author; every later review, label and call"
              " was made by an automated, AI-assisted process and was not human-reviewed, so accuracy figures are agreement with automated labels.")

TRAILER = re.compile(r"(?im)^[ \t]*co-authored-by:.*(?:\r?\n|$)")
GENERATOR = re.compile(r"(?im)^.*generated with.*(?:\r?\n|$)")


def neutral(text: str) -> str:
    """The text with the tool's product and vendor names replaced (sentence starts capitalized)."""
    for pat, rep in RULES:
        text = pat.sub(rep, text)
    for pat in _CAP:
        text = pat.sub("The automated", text)
    return text


def mentions(text: str) -> int:
    """How many times the product or vendor name appears (case-insensitive)."""
    return len(re.findall(rf"(?i)\b(?:{_TOOL}|{_VENDOR})\b", text))


def clean_message(msg: str) -> str:
    """A commit message without co-author trailers or generator lines, in neutral wording."""
    msg = GENERATOR.sub("", TRAILER.sub("", msg))
    return neutral(msg).rstrip() + "\n"
