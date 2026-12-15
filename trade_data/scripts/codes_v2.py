"""Code families for the v2 customs pull (corpus agent TR, 2026-10-26).

Two sources, both in the repository:
- docs/data_requests/gacc_pull_2026-10-26.csv, column 3 (the HS families Quinn pulls from GACC by hand from 2025-01);
- every code already used in trade_data/HS_MAPPING.md (the v1 pull lists in pull.py, plus 3707.10 and Mexico's steel lines).

A family is an HS4 or HS6 prefix; every national line under it is pulled. `side` says which mirror is informative:
"import" (China imports it: partners' exports to China/HK mirror it), "export" (China exports it: partners' imports from
China/HK mirror it). China-as-reporter is pulled in both flows for every family.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
GACC_CSV = PROJECT / "docs" / "data_requests" / "gacc_pull_2026-10-26.csv"
HS_MAPPING = PROJECT / "trade_data" / "HS_MAPPING.md"

# v1 lists (trade_data/scripts/pull.py, HS_MAPPING.md sections A, B, C), copied so this module needs no import side effects
V1_A = ["8486", "841410", "848180", "902610", "903289", "850440", "854370", "854320",
        "6909", "6903", "6914", "702000", "401693", "370790", "370710"]
V1_B = ["850421", "850422", "850423", "850431", "850432", "850433", "850434", "850440",
        "853710", "853720", "850760", "722511", "722519", "722611"]
V1_C = ["850511", "280530", "284690", "811292", "811299", "8534", "853224", "847330",
        "847150", "847180", "853669", "841459", "841370"]


@dataclass
class Family:
    prefix: str
    label: str
    sides: set[str] = field(default_factory=set)
    origins: list[str] = field(default_factory=list)   # "gacc#13", "hs_mapping:A", ...


def parse_gacc_codes(cell: str) -> list[str]:
    """Codes in one GACC 'hs_code_family' cell. Ranges like 850421-850434 expand over the HS6 subheadings that exist
    (8504.21-23, .31-34); a 4-digit heading followed by its 6-digit list in parentheses yields the 6-digit codes."""
    cell = cell.strip()
    out: list[str] = []
    for a, b in re.findall(r"\b(\d{6})\s*-\s*(\d{6})\b", cell):
        known = sorted(c for c in KNOWN_HS6 if a <= c <= b)
        out += known or [a, b]
        cell = re.sub(rf"{a}\s*-\s*{b}", " ", cell)
    six = re.findall(r"\b(\d{6})\b", cell)
    if six:
        out += six
    elif not out:
        out += re.findall(r"\b(\d{4})\b", cell)
    seen: list[str] = []
    for c in out:
        if c not in seen:
            seen.append(c)
    return seen


# HS2022 subheadings a range can expand over (the GACC row "850421-850434 (all transformer lines)")
KNOWN_HS6 = {"850421", "850422", "850423", "850431", "850432", "850433", "850434"}


def gacc_rows(path: Path = GACC_CSV) -> list[dict]:
    with path.open(newline="") as fh:
        rows = list(csv.reader(fh))
    head, body = rows[0], rows[1:]
    return [dict(zip(head, r)) for r in body]


def families() -> dict[str, Family]:
    fam: dict[str, Family] = {}

    def add(code, label, side, origin):
        f = fam.setdefault(code, Family(code, label))
        f.sides.add(side)
        if origin not in f.origins:
            f.origins.append(origin)

    for r in gacc_rows():
        side = "import" if r["direction"].strip().lower().startswith("imp") else "export"
        for c in parse_gacc_codes(r["hs_code_family (pull every 8-digit line under it)"]):
            add(c, r["what"], side, f"gacc#{r['no']}")
    for c in V1_A:
        add(c, "HS_MAPPING A (fab tools, parts, consumables)", "import", "hs_mapping:A")
    for c in V1_B:
        add(c, "HS_MAPPING B (grid equipment)", "export", "hs_mapping:B")
    for c in V1_C:
        add(c, "HS_MAPPING C (minerals, components)", "export", "hs_mapping:C")
    return fam


def minimal_prefixes(codes) -> list[str]:
    """Drop every code covered by a shorter code in the set (8486 covers 848620)."""
    cs = sorted(set(codes), key=lambda c: (len(c), c))
    keep: list[str] = []
    for c in cs:
        if not any(c.startswith(k) for k in keep):
            keep.append(c)
    return sorted(keep)


def family_of(hs_code: str, fams: dict[str, Family]) -> str | None:
    """The most specific family prefix a national line belongs to."""
    best = None
    for p in fams:
        if hs_code.startswith(p) and (best is None or len(p) > len(best)):
            best = p
    return best


def side_prefixes(side: str) -> list[str]:
    return minimal_prefixes(c for c, f in families().items() if side in f.sides)


def hs_mapping_dotted_codes(path: Path = HS_MAPPING) -> set[str]:
    """Every dotted HS6 code mentioned in HS_MAPPING.md (e.g. 8486.20 -> 848620)."""
    return {a + b for a, b in re.findall(r"\b(\d{4})\.(\d{2})\b", path.read_text())}
