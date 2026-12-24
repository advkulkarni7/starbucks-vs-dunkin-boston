"""Phase 2 task 2: normalize names and addresses, and parse license names into fields.

Every function is pure and keeps no state, so each rule can be tested on the real strings that
motivated it. Raw strings are never modified; callers store the parse beside them.

Parse fields for a license name:
    store_number, gate, terminal, terminal_area, security_side, format_hint, host, operator,
    location_label, franchisee (restricted: never committed [D42]), unclassified, rules.
An operator (Sodexo, Hudson) is never a host [D43]. At Logan, security side comes only from an
explicit word in the name, never from a gate code (review 2).
A label the rules cannot place goes to ``unclassified`` for review; nothing is guessed.
"""

from __future__ import annotations

import re
import unicodedata

APOSTROPHES = "'’‘`´"
STREET_TYPES = {
    "st": "st", "street": "st", "av": "ave", "ave": "ave", "avenue": "ave", "rd": "rd",
    "road": "rd", "blvd": "blvd", "boulevard": "blvd", "pkwy": "pkwy", "pky": "pkwy",
    "parkway": "pkwy", "sq": "sq", "square": "sq", "ter": "ter", "terrace": "ter", "hwy": "hwy",
    "highway": "hwy", "dr": "dr", "drive": "dr", "ln": "ln", "lane": "ln", "ct": "ct",
    "court": "ct", "wy": "way", "way": "way", "pl": "pl", "place": "pl", "plz": "plz",
    "plaza": "plz", "row": "row", "wharf": "wharf", "whf": "wharf",
}  # fmt: skip
# [D50] directional prefixes and suffixes are spelled out: E Broadway = East Broadway
DIRECTIONS = {"e": "east", "w": "west", "n": "north", "s": "south",
              "east": "east", "west": "west", "north": "north", "south": "south"}  # fmt: skip
WORD_MAP = {
    "trmnl": "terminal",
    "term": "terminal",
    "wm": "william",
    "pk": "park",
    "amer": "american",
}
CORPORATE = {"inc", "llc", "corp", "corporation", "ltd", "group", "ent", "enterprises", "co"}
FORMAT_WORDS = {
    "kiosk": "kiosk",
    "bike": "bike",
    "cart": "cart",
    "truck": "truck",
    "express": "express",
}
TERMINAL_AREAS = ("baggage claim", "food court", "departure", "arrival", "satellite", "pier")
SECURITY = {"presecurity": "pre-security", "landside": "pre-security",
            "ticketing": "pre-security", "baggage claim": "pre-security",
            "postsecurity": "post-security", "airside": "post-security"}  # fmt: skip
AIRLINE = re.compile(r"\b\w+ airlines?\b")
BRAND_RE = {
    "Dunkin": re.compile(r"\bdunkin(?:\s+donuts?)?\b"),
    "Starbucks": re.compile(r"\bstarbucks(?:\s+coffee(?:\s+(?:co|company))?)?\b"),
}
BRAND_FRAGMENTS = {"donut", "donuts", "coffee", "coffee co", "co", "dunkin", "starbucks"}


def ascii_fold(text: str | None) -> str:
    """NFKD-fold to ASCII (Caffè → Caffe); None becomes ''."""
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", text)
    return decomposed.encode("ascii", "ignore").decode("ascii")


def norm_text(text: str | None) -> str:
    """Lowercase ASCII words: apostrophes dropped, & → and, @ → at, other punctuation → space."""
    s = ascii_fold(text).lower()
    for ch in APOSTROPHES:
        s = s.replace(ch, "")
    s = re.sub(r"dunkin(?=donut)", "dunkin ", s)  # DUNKIN'DONUTS
    s = s.replace("&", " and ").replace("@", " at ").replace("+", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _join_letters(tokens: list[str]) -> list[str]:
    """Join runs of single letters: V F W → vfw (but keep a lone middle initial)."""
    out: list[str] = []
    run: list[str] = []
    for tok in [*tokens, ""]:
        if len(tok) == 1 and tok.isalpha():
            run.append(tok)
            continue
        if len(run) >= 2:
            out.append("".join(run))
        else:
            out.extend(run)
        run = []
        if tok:
            out.append(tok)
    return out


def norm_zip(zip_code: str | None) -> str | None:
    """Five-digit ZIP as a string (leading zero kept); None if absent or malformed."""
    digits = re.sub(r"\D", "", zip_code or "")
    if len(digits) in (4, 8):  # a leading zero lost by a numeric read
        digits = "0" + digits
    return digits[:5] if len(digits) >= 5 else None


def norm_address(address: str | None, zip_code: str | None = None) -> dict:
    """Split an address into house number, street core, street type and ZIP, plus two keys.

    address_key_norm = house number + street core + street type (when given) + ZIP, so Dorchester
    St and Dorchester Ave never merge (review 2). street_key = house number + street core: a
    blocking key for candidate pairs only, never evidence of a match on its own.

    [D50] A directional prefix is spelled out (E Broadway = East Broadway) unless a street type
    follows it, where it is the street's own name (North St, E St). The first street type after
    the name ends the street: the words after it are a venue, store or unit and are dropped
    (63-65 Court St Steaming Kettle = 63-65 Court St), except a directional suffix, which stays
    part of the name (Charles St S = Charles South St).
    """
    tokens = [WORD_MAP.get(t, t) for t in norm_text(address).split()]
    house = house_end = None
    number = re.compile(r"\d+[a-z]?")
    if tokens and number.fullmatch(tokens[0]):
        house = tokens.pop(0)
        if len(tokens) >= 2 and number.fullmatch(tokens[0]):  # a range such as 1100-1102
            house_end = tokens.pop(0)
    if len(tokens) >= 2 and tokens[0] in DIRECTIONS and tokens[1] not in STREET_TYPES:
        tokens[0] = DIRECTIONS[tokens[0]]
    tokens = _join_letters(tokens)
    street_type = None
    for i in range(1, len(tokens)):
        if tokens[i] in STREET_TYPES:
            street_type = STREET_TYPES[tokens[i]]
            rest, tokens = tokens[i + 1 :], tokens[:i]
            if rest and rest[0] in DIRECTIONS:
                tokens.append(DIRECTIONS[rest[0]])
            break
    core = " ".join(tokens)
    base = " ".join(x for x in (house, core) if x)
    zip5 = norm_zip(zip_code)
    key = " ".join(x for x in (house, core, street_type) if x)
    if key and zip5:
        key = f"{key}|{zip5}"
    return {"house_number": house, "house_number_end": house_end, "street_core": core or None,
            "street_type": street_type, "zip5": zip5, "street_key": base or None,
            "address_key_norm": key or None}  # fmt: skip


def address_key(address: str | None, zip_code: str | None = None) -> str | None:
    return norm_address(address, zip_code)["address_key_norm"]


# ---------------------------------------------------------------------------------------------
# License names
# ---------------------------------------------------------------------------------------------

GATE_RANGE = re.compile(r"\b([a-e])\s?(\d{1,2})\s*(?:-|thru)\s*([a-e])?\s?(\d{1,2})\b")
GATE_NUM = re.compile(r"\bgate\s*([a-e])\s*(\d{1,2})\b|\b([a-e])(\d{1,2})\b")
GATE_LETTER = re.compile(r"\bgate\s*([a-e])\b")
TERMINAL = re.compile(r"\bterminal\s+([a-e])\b")


def _pieces(raw: str) -> list[tuple[str, str]]:
    """Split a raw name, in reading order, into (connector, text) pieces.

    Connectors: start, paren, at (@ or " at "), slash, hyphen. Parentheses stay where they
    appear, so "Renaissance Hotel (Starbucks)" puts the host before the brand.
    """
    s = ascii_fold(raw).lower()
    s = re.sub(r"\bpre\s*-\s*security\b", "presecurity", s)
    s = re.sub(r"\bpost\s*-\s*security\b", "postsecurity", s)
    s = GATE_RANGE.sub(lambda m: f"{m.group(1)}{m.group(2)} thru {m.group(3) or ''}{m.group(4)}", s)
    pieces: list[tuple[str, str]] = []
    for segment in re.split(r"(\([^)]*\))", s):
        if segment.startswith("("):
            if segment.strip("() "):
                pieces.append(("paren", segment.strip("()")))
            continue
        for i, part_at in enumerate(re.split(r"@|\s+at\s+", segment)):
            for k, part_slash in enumerate(part_at.split("/")):
                for j, part in enumerate(re.split(r"\s*-\s*", part_slash)):
                    if not part.strip():
                        continue
                    if not pieces:
                        conn = "start"
                    elif j > 0:
                        conn = "hyphen"
                    elif k > 0:
                        conn = "slash"
                    elif i > 0:
                        conn = "at"
                    else:
                        conn = "start"
                    pieces.append((conn, part))
    return pieces


def _gate(text: str) -> str | None:
    m = GATE_RANGE.search(text)
    if m:
        a, n1, b, n2 = m.groups()
        return f"{a.upper()}{n1}-{(b or a).upper()}{n2}"
    m = GATE_NUM.search(text)
    if m:
        letter, num = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        return f"{letter.upper()}{num}"
    m = GATE_LETTER.search(text)
    return m.group(1).upper() if m else None


def parse_license_name(
    raw: str | None,
    brand: str,
    *,
    is_logan: bool = False,
    address: str | None = None,
    city: str | None = None,
    operators: tuple[str, ...] = (),
) -> dict:
    """Parse a license business name for one brand. Returns the parse fields and rule names.

    operators: normalized operator patterns (config/brand_aliases.json), never hosts [D43].
    """
    out: dict = {
        "store_number": None, "gate": None, "terminal": None, "terminal_area": None,
        "security_side": None, "format_hint": None, "host": None, "operator": None,
        "location_label": None, "franchisee": None, "unclassified": [], "rules": [],
    }  # fmt: skip
    raw = raw or ""
    brand_re = BRAND_RE[brand]
    addr_tokens = set(norm_text(address).split()) | set(norm_text(city).split())
    addr_tokens |= {WORD_MAP.get(t, t) for t in addr_tokens}

    m = re.search(r"#\s*(\d+)|\bstore\s+(\d+)\b", ascii_fold(raw), flags=re.I)
    if m:
        out["store_number"] = m.group(1) or m.group(2)
        out["rules"].append("store_number")
    raw_wo_num = re.sub(r"#\s*\d+|\(\s*store\s+\d+\s*\)", " ", raw, flags=re.I)

    labels: list[tuple[str, str, str]] = []  # (position, connector, normalized text)
    seen_brand = False
    for conn, text in _pieces(raw_wo_num):
        norm = " ".join(WORD_MAP.get(t, t) for t in norm_text(text).split())
        if not norm:
            continue
        bm = brand_re.search(norm)
        if bm and not seen_brand:
            seen_brand = True
            prefix, suffix = norm[: bm.start()].strip(), norm[bm.end() :].strip()
            if prefix:
                labels.append(("before", conn if conn != "start" else "prefix", prefix))
            if suffix:
                labels.append(("after", "suffix", suffix))
            continue
        labels.append(("after" if seen_brand else "before", conn, norm))

    for position, conn, text in labels:
        _classify(out, position, conn, text, is_logan, addr_tokens, operators)
    if is_logan:
        tm = TERMINAL.search(" ".join(WORD_MAP.get(t, t) for t in norm_text(address).split()))
        if tm and not out["terminal"]:
            out["terminal"] = tm.group(1).upper()
            out["rules"].append("terminal_from_address")
    return out


def _classify(
    out: dict, position: str, conn: str, text: str, is_logan: bool, addr: set, operators=()
) -> None:
    tokens = text.split()
    rules = out["rules"]
    if text in BRAND_FRAGMENTS:
        rules.append("brand_fragment")
        return
    rest = text
    for op in operators:  # an operator is never a host [D43]
        if re.search(rf"\b{re.escape(op)}\b", rest):
            out["operator"] = op
            rules.append("operator")
            rest = re.sub(rf"\b{re.escape(op)}\b", " ", rest)
    rest = re.sub(r"\s+", " ", rest).strip()
    if not rest:
        return
    tokens = rest.split()
    # Logan: gates, terminals, security side and terminal areas can share one label.
    if is_logan:
        for word, side in SECURITY.items():
            if word in TERMINAL_AREAS:  # set with its terminal area below
                continue
            if re.search(rf"\b{word}\b", rest):
                out["security_side"] = side
                rules.append(f"security:{word}")
                rest = re.sub(rf"\b{word}\b", " ", rest)
        tm = TERMINAL.search(rest)
        if tm:
            out["terminal"] = tm.group(1).upper()
            rules.append("terminal")
            rest = TERMINAL.sub(" ", rest)
        gate = _gate(rest)
        if gate:
            out["gate"] = gate
            rules.append("gate")
            rest = GATE_RANGE.sub(" ", rest)
            rest = re.sub(r"\bgate\s*[a-e]?\s*\d{0,2}\b|\b[a-e]\d{1,2}\b", " ", rest)
        airline = AIRLINE.search(rest)
        if airline:  # an airline label is a terminal area, not a host [D43]
            out["terminal_area"] = airline.group(0)
            rules.append("terminal_area:airline")
            rest = AIRLINE.sub(" ", rest)
        for area in TERMINAL_AREAS:
            if re.search(rf"\b{area}\b", rest):
                out["terminal_area"] = area
                rules.append("terminal_area")
                if area in SECURITY:  # baggage claim is explicitly pre-security
                    out["security_side"] = SECURITY[area]
                    rules.append(f"security:{area}")
                rest = re.sub(rf"\b{area}\b", " ", rest)
        rest = re.sub(r"\s+", " ", rest).strip()
        if not rest:
            return
        tokens = rest.split()
    for tok in tokens:
        if tok in FORMAT_WORDS and len(tokens) == 1:
            out["format_hint"] = FORMAT_WORDS[tok]
            rules.append("format")
            return
    if tokens and tokens[-1] in FORMAT_WORDS:
        out["format_hint"] = FORMAT_WORDS[tokens[-1]]
        rules.append("format")
        tokens = tokens[:-1]
        rest = " ".join(tokens)
        if not rest:
            return
    street_words = set(STREET_TYPES)
    is_location = all(t in addr or t in street_words or t.isdigit() for t in tokens)
    if is_location and (position == "after" or conn == "at"):
        out["location_label"] = rest
        rules.append("location_matches_address")
        return
    if position == "after" and (tokens[-1] in CORPORATE or "donuts" in tokens or "donut" in tokens):
        out["franchisee"] = rest
        rules.append("franchisee_suffix")
        return
    if position == "before" or conn == "at":
        out["host"] = rest
        rules.append(f"host_{conn}")
        return
    out["unclassified"].append(rest)
    rules.append("unclassified")


def mark_repeated_franchisees(parses: list[dict], addresses: list[str], brands: list[str]) -> None:
    """An unclassified label repeated at two or more addresses of one brand is a franchisee."""
    seen: dict[tuple[str, str], set[str]] = {}
    for p, addr, brand in zip(parses, addresses, brands, strict=True):
        for label in p["unclassified"]:
            seen.setdefault((brand, label), set()).add(address_key(addr) or "")
    repeated = {k for k, v in seen.items() if len(v) >= 2}
    for p, brand in zip(parses, brands, strict=True):
        keep = []
        for label in p["unclassified"]:
            if (brand, label) in repeated:
                p["franchisee"] = label
                p["rules"].append("franchisee_repeated")
            else:
                keep.append(label)
        p["unclassified"] = keep
        if not keep and "unclassified" in p["rules"]:
            p["rules"] = [r for r in p["rules"] if r != "unclassified"]


def mask_franchisee(raw: str, franchisee: str | None) -> str:
    """Replace a franchisee label in a raw name with [franchisee] for committed reports."""
    if not franchisee:
        return raw
    words = franchisee.split()
    pattern = r"[\W_]*".join(re.escape(w) for w in words)
    return re.sub(rf"(?i)\b{pattern}\b\.?", "[franchisee]", raw)  # the rest stays as written


ENTITY_DBA = re.compile(r"(?i)^.*?\b(?:d\s*/\s*b\s*/\s*a|dba)\b\.?\s*")
ENTITY = re.compile(
    r"(?i)(?:\b[\w&'.-]+\s+){0,4}[\w&'.-]+\s*,?\s+(?:l\.?l\.?c|inc|corp|corporation|ltd)\b\.?"
)


def mask_entities(text: str) -> str:
    """[D42] Mask a legal entity named in a place name: "X Retail LLC dba Dunkin" and similar.

    Overture and OSM names sometimes carry the operating company. Anything before "dba", and
    any run of words ending in LLC, Inc, Corp or Ltd, becomes [franchisee].
    """
    if not text:
        return text
    out = ENTITY_DBA.sub("[franchisee] dba ", text)
    return ENTITY.sub("[franchisee]", out)
