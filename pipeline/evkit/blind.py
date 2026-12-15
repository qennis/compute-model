"""Blind view for the verifier: packets without the current range or the filer's direction.

An ALLOW-list of fields (a packet's `direction`, formula rationale and anything else not listed is dropped); every
free-text field redacted for range words ("below the 0.65 low end") and for the current values in several formats; the
output goes to a separate directory (<campaign>/verify/) holding only what the verifier needs, away from the unblinded
packets and the ledger's plan. The current values are required.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from .claims import packet_sha

ALLOW = (
    "target_parameter",
    "quantity",
    "value",
    "low",
    "high",
    "unit",
    "scale",
    "number_format",
    "formula",
    "as_of",
    "capture_id",
    "quote",
    "quote_en",
    "locator_hint",
    "source_type",
    "provenance",
    "relays",
)
FREE_TEXT = ("quantity", "quote_en", "locator_hint", "relays", "unit")
RANGE_WORDS = re.compile(
    r"[^.;]*\b(low end|high end|lower bound|upper bound|central (?:value|estimate)|the central|"
    r"current (?:range|value|estimate)|the range|narrows?|widens?|below the|above the|inside the|"
    r"outside the|cur(?:rent)?[ _-]?(?:low|high|mid))\b[^.;]*[.;]?",
    re.I,
)


def _formats(v: float) -> list[str]:
    out = {format(v, "g"), f"{v:.2f}", f"{v:.1f}", f"{v:.0f}", f"{v:.3f}"}
    if 0 < abs(v) < 1:
        out |= {format(v, "g").lstrip("0"), f"{v:.2f}".lstrip("0")}  # .65
    if 0 < abs(v) <= 1:
        p = v * 100
        out |= {f"{p:g}%", f"{p:.0f}%", f"{p:.1f}%", f"{p:g} percent", f"{p:g} per cent", f"{p:.1f} percent"}
    return sorted((x for x in out if x not in ("0", "1", "-0", "0.0", "1.0")), key=len, reverse=True)


def redact(text: str, values: list[float]) -> str:
    """The text with range wording and every listed value (in its usual written forms) replaced by [redacted]."""
    t = RANGE_WORDS.sub(" [redacted: range reference] ", text)
    for v in values:
        for f in _formats(v):
            t = re.sub(rf"(?<![\d.]){re.escape(f)}(?![\d])", "[redacted]", t)
    return re.sub(r"\s+", " ", t).strip()


def blind_packet(p: dict, current_values: list[float]) -> dict:
    """packet_id is replaced by the packet hash (ids like 'P-narrows-low-0.65' leak the range);
    formula inputs are renamed x1..xn; free text, including the unit, is redacted."""
    h = packet_sha(p)
    out: dict[str, Any] = {"packet_id": h, "packet_sha": h}
    out.update({k: p[k] for k in ALLOW if k in p})
    for k in FREE_TEXT:
        if isinstance(out.get(k), str):
            out[k] = redact(out[k], current_values)
    if isinstance(out.get("formula"), dict):
        f = out["formula"]
        names = list((f.get("inputs") or {}).keys())
        ren = {n: f"x{i + 1}" for i, n in enumerate(names)}
        expr = f.get("expr", "")
        for n in sorted(names, key=len, reverse=True):
            expr = re.sub(rf"\b{re.escape(n)}\b", ren[n], expr)
        out["formula"] = {"expr": expr, "inputs": {ren[n]: v for n, v in f["inputs"].items()}, "round_to": f.get("round_to")}  # rationale dropped
    return out


TRIPLE = re.compile(r"-?\d[\d.,]*\s*\|\s*-?\d[\d.,]*\s*\|\s*-?\d[\d.,]*")
# "a-b", "a to b", "a–b", "a—b" (D-HC-23): two numbers joined by a dash or "to", neither part of a longer number or date
# Either number may carry a unit suffix (%, x, ×: "50%-80%", "60 % to 90 %", "1.2x-1.8x"), and
# "between a and b" is a range too; labelled values ("low 0.6, central 0.85, high 0.97") are removed as values (D-HC-26).
_NUM, _SUF = r"-?\d[\d.,]*", r"(?:\s?%|x(?![A-Za-z])|×)?"
PAIR = re.compile(rf"(?<![\w.,\-–—~])({_NUM}){_SUF}\s*(?:-|–|—|~|\bto\b)\s*({_NUM}){_SUF}(?![\w,]|\.\d|\s*[-–—~]\s*\d)")
BETWEEN = re.compile(rf"\bbetween\s+({_NUM}){_SUF}\s+and\s+({_NUM}){_SUF}(?![\w,]|\.\d)", re.I)
LABELLED = re.compile(rf"\b(low|central|high|mode|median|min(?:imum)?|max(?:imum)?)(\s*[:=]?\s*)(?<![\w.]){_NUM}{_SUF}(?![\w]|\.\d)", re.I)
# Also "a/b/c" (three or more numbers; a lone "a/b" is a fraction and kept), a bracketed list of two or three
# numbers ("[0.6, 0.97]", "(0.6, 0.85, 0.97)"), bounds written in words or signs ("at least 0.6", "at most 0.97", "no more than",
# "≥ 0.6", "<= 0.97") and percentile labels ("p5 0.6 p95 0.97") are removed too.
_N1 = r"-?\d+(?:\.\d+)?"  # one number, no thousands separator (commas split a list)
SLASHES = re.compile(rf"(?<![\w.,/]){_N1}{_SUF}(?:\s*/\s*{_N1}{_SUF}){{2,}}(?![\w/]|\.\d)")
BRACKET = re.compile(rf"[\[(]\s*{_N1}{_SUF}(?:\s*[,;]\s*{_N1}{_SUF}){{1,2}}\s*[\])]")
BOUND = re.compile(rf"(\b(?:at\s+least|at\s+most|no\s+(?:more|less|fewer)\s+than)\s+|[≥≤]\s*|[<>]=\s*)(?<![\w.]){_NUM}{_SUF}(?![\w]|\.\d)", re.I)
PCTL = re.compile(rf"\b([pP]\d{{1,2}})(\s*[:=]?\s*)(?<![\w.]){_NUM}{_SUF}(?![\w]|\.\d)")


def _pair(m: re.Match) -> str:
    """A range of numbers redacted; a span of years (2019-2025) or a date's part (2025-12) kept."""
    a, b = (x.rstrip(".,") for x in m.groups())
    year = lambda x: re.fullmatch(r"(19|20)\d\d", x) is not None  # noqa: E731
    if year(a) and (year(b) or re.fullmatch(r"\d\d", b) is not None):
        return m.group(0)
    return "[redacted range]" + m.group(0)[len(m.group(0).rstrip(".,")) :]


def redact_card(text: str, values: list[float]) -> str:
    """A definition card as the verifier may read it: every "low | central | high" triple (the card's own range and its
    neighbours'), every "a-b", "a to b" or "a–b" range of numbers (D-HC-23), with a unit suffix or as "between a and b", and
    labelled low / central / high values (D-HC-26), range references and the target's current values removed (a verifier must
    not read ranges in the cards)."""
    t = TRIPLE.sub("[redacted range]", text)
    t = SLASHES.sub("[redacted range]", t)
    t = BRACKET.sub("[redacted range]", t)
    t = BOUND.sub(lambda m: f"{m.group(1)}[redacted]", t)
    t = PCTL.sub(lambda m: f"{m.group(1)}{m.group(2) or ' '}[redacted]", t)
    t = PAIR.sub(_pair, t)
    t = BETWEEN.sub(_pair, t)
    t = LABELLED.sub(lambda m: f"{m.group(1)}{m.group(2) or ' '}[redacted]", t)
    t = RANGE_WORDS.sub(" [redacted: range reference] ", t)
    for v in values:
        for f in _formats(v):
            t = re.sub(rf"(?<![\d.]){re.escape(f)}(?![\d])", "[redacted]", t)
    return t


def write_cards(campaign: Path, cards_dir: Path, current: dict[str, list[float]]) -> tuple[list[str], list[str]]:
    """Redacted copies of the cards of the campaign's parameters in <campaign>/verify/cards/ (the verifier reads these, never
    docs/evkit/cards/). Returns (the parameters copied, the parameters with no card). A target with no card is not an error (a
    campaign may run without one), but it is reported: one stderr line per target."""
    params = sorted({json.loads(x).get("target_parameter", "") for x in (Path(campaign) / "packets.jsonl").read_text().splitlines() if x.strip()} - {""})
    out = Path(campaign) / "verify" / "cards"
    out.mkdir(parents=True, exist_ok=True)
    done, missing = [], []
    for p in params:
        c = Path(cards_dir) / f"{p}.md"
        if c.exists():
            (out / c.name).write_text(redact_card(c.read_text(), current.get(p, [])))
            done.append(p)
        else:
            missing.append(p)
            print(f"evkit blind: no definition card for {p} in {cards_dir}: the verifier gets none", file=sys.stderr)
    return done, missing


def write_blind(campaign: Path, current: dict[str, list[float]]) -> Path:
    """Write the campaign's packets with the current parameter values redacted, for a blind verifier; return the file."""
    if not current:
        raise ValueError("current parameter values are required to redact them (pass --params-dir)")
    campaign = Path(campaign)
    vdir = campaign / "verify"
    vdir.mkdir(exist_ok=True)
    with open(vdir / "packets_blind.jsonl", "w") as f:
        for line in (campaign / "packets.jsonl").read_text().splitlines():
            if line.strip():
                p = json.loads(line)
                f.write(json.dumps(blind_packet(p, current.get(p.get("target_parameter"), [])), ensure_ascii=False) + "\n")
    logged: dict[str, bool] = {}  # packet hash -> the gate result the LEDGER recorded (last one wins)
    if (campaign / "ledger.jsonl").exists():
        for x in (campaign / "ledger.jsonl").read_text().splitlines():
            r = json.loads(x) if x.strip() else {}
            if r.get("type") == "packet" and r.get("packet_sha"):
                logged[r["packet_sha"]] = bool(r.get("gate_passed"))
    if (campaign / "gates.jsonl").exists():
        # the verifier's copy of the gate results carries the packet hash as id (ids can leak the range)
        latest: dict[str, dict] = {}
        for line in (campaign / "gates.jsonl").read_text().splitlines():
            if line.strip():
                g = json.loads(line)
                if g.get("packet_sha") in logged and bool(g.get("passed")) == logged[g["packet_sha"]]:
                    latest[g["packet_sha"]] = g  # only gatings the ledger recorded, as recorded
        with open(vdir / "gates.jsonl", "w") as f:
            for h, g in latest.items():
                g["packet_id"] = h
                f.write(json.dumps(g, ensure_ascii=False) + "\n")
    return vdir
