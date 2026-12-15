"""Claim packets and the mechanical gate every packet passes before a verifier agent sees it.

A ClaimPacket is what a research agent hands in. It maps onto one row of the project's evidence table (the ingest
script stays the only way into the database: packets that pass are written as an ingest batch, never straight in).

The gate (verify_packet) checks only what a machine can check, and refuses rather than guesses:
  G1 capture exists, its payload hash still matches, and its tier is allowed for evidence (no search pages)
  G2 the quote is in the captured text (exact / normalised pass; fuzzy goes to the verifier flagged; not found fails)
  G3 every reported number is in the quote, or the packet carries a formula whose inputs are all in the quote and
     whose result reproduces the reported number
  G4 units parse; low <= value <= high; as_of is a date not in the future
  G5 independence: if the packet says it relays another source, the relayed original is named (relays never count as
     independent confirmation of their original)
  G6 rendered-only: a quote found only in a browser-rendered DOM is flagged so the verifier looks for the underlying
     XHR/JSON/PDF (better evidence)
Grades are NOT assigned here. A grade is the verifier's judgement on the source and the claim; the gate only stops
packets that are mechanically wrong.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import operator
import re
from datetime import date
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, model_validator

from .capture import Store
from .extract import extract
from .locate import find_quote, norm, value_in_quote, written_values

SourceType = Literal[
    "statute",
    "regulation",
    "government",
    "court",
    "company filing",
    "company release",
    "earnings call",
    "patent",
    "job posting",
    "procurement notice",
    "customs/trade data",
    "academic",
    "think tank",
    "industry analyst",
    "news",
    "trade press",
    "social/forum",
    "interview",
    "other",
]


UNIT_FACTORS = {3, 4, 7, 12, 24, 52, 100, 365, 1000, 1e4, 1e6, 1e8, 1e9, 1e12}  # the only constants a formula may use (1e4/1e8: 万/亿)


class Formula(BaseModel):
    """A derived value: arithmetic over named inputs, each of which must appear in the quote."""

    expr: str = Field(
        description="Arithmetic over named inputs, e.g. 'a * b / 100'. + - * / and parentheses; each constant a single unit factor from UNIT_FACTORS."
    )
    inputs: dict[str, float] = Field(description="Each input's value; every input must appear in the quote and in expr.")
    round_to: int | None = Field(default=None, description="decimals the reported value is rounded to; None = exact")
    rationale: str

    @model_validator(mode="after")
    def _finite(self):
        if any(math.isnan(v) or math.isinf(v) for v in self.inputs.values()):
            raise ValueError("formula inputs must be finite")
        return self


AS_OF = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")


class ClaimPacket(BaseModel):
    """One claim as a researcher hands it in: the value, its source capture, the quote and where it was found."""

    packet_id: str
    target_parameter: str  # parameter id the claim bears on (from params / gap list)
    quantity: str  # what is measured, in words
    value: float | None = Field(default=None, allow_inf_nan=False)
    low: float | None = Field(default=None, allow_inf_nan=False)
    high: float | None = Field(default=None, allow_inf_nan=False)
    unit: str
    scale: Literal["none", "percent->fraction", "fraction->percent", "as-written", "thousands", "millions", "billions"] = "none"
    number_format: Literal["en", "eu"] = "en"  # en: 1,234.5 (also 1 234 and Indian 1,23,456); eu: 1.234,5
    formula: Formula | None = None  # required when a value is computed, not read
    as_of: str  # date the quantity refers to: YYYY, YYYY-MM or YYYY-MM-DD
    capture_id: str
    quote: str  # verbatim, original language
    quote_en: str = ""  # translation, if not English (never used for matching)
    locator_hint: str = ""  # page / section the agent read
    source_type: SourceType
    provenance: Literal["official", "independent", "third-party commercial", "unclear or leaked", "vendor"]
    relays: str = ""  # if the source reports someone else's number: who (e.g. "TrendForce via Reuters")
    direction: Literal["narrows", "widens", "shifts", "confirms", "unclear"] = "unclear"
    query_id: str = ""  # ledger query that found it (provenance of the search, not the claim)
    extractor: str  # agent id

    @model_validator(mode="after")
    def _bounds(self):
        if self.low is not None and self.high is not None and self.low > self.high:
            raise ValueError("low > high")
        if self.value is not None:
            if self.low is not None and self.value < self.low or self.high is not None and self.value > self.high:
                raise ValueError("value outside [low, high]")
        if self.value is None and self.low is None and self.high is None:
            raise ValueError("a claim packet must report at least one number")
        m = AS_OF.match(self.as_of)
        if not m:
            raise ValueError("as_of must be YYYY, YYYY-MM or YYYY-MM-DD")
        y, mo, d = int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1)
        date(y, mo, d)  # raises on 2025-99-99
        if not 1950 <= y <= 2100:
            raise ValueError("as_of year implausible")
        return self


def packet_sha(raw: dict) -> str:
    """Hash of the packet as filed (canonical JSON, gate-added fields excluded). Gate results and verdicts are keyed by
    it, so a packet edited after gating is a different packet and must be gated again."""
    body = {k: v for k, v in raw.items() if k not in ("resolved_from", "packet_sha")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}


def safe_eval(expr: str, env: dict[str, float]) -> float:
    """Evaluate arithmetic over named inputs.
    - A constant may only be a direct operand of * or / (a unit factor); never of + or -, never combined with another
      constant, and no powers (else 'a*0+0.37', 'a/a' or 'a/1e9 + 24 + 7 + 3 + 3' could manufacture numbers).
    - Every input is used, and the result is genuinely sensitive to each: elasticity |d ln out / d ln x| >= 0.01
      (a 0.1 threshold would refuse real sums such as 3兆2,000億円)."""
    tree = ast.parse(expr, mode="eval")
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    if set(env) - used:
        raise ValueError(f"inputs not used in the expression: {sorted(set(env) - used)}")
    if used - set(env):
        raise ValueError(f"unknown names: {sorted(used - set(env))}")

    def is_const(n):
        return isinstance(n, ast.Constant) or (isinstance(n, ast.UnaryOp) and isinstance(n.operand, ast.Constant))

    for n in ast.walk(tree):
        if isinstance(n, ast.BinOp):
            if isinstance(n.op, ast.Pow):
                raise ValueError("powers are not allowed")
            if isinstance(n.op, (ast.Add, ast.Sub)) and (is_const(n.left) or is_const(n.right)):
                raise ValueError("a constant may only multiply or divide (a unit factor), never be added or subtracted")
            if is_const(n.left) and is_const(n.right):
                raise ValueError("two constants combined: write the single factor")

    def ev(n, e):
        if isinstance(n, ast.Expression):
            return ev(n.body, e)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            if n.value not in UNIT_FACTORS:
                raise ValueError(f"constant {n.value} is not a unit factor {sorted(UNIT_FACTORS)}")
            return n.value
        if isinstance(n, ast.Name):
            return e[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left, e), ev(n.right, e))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand, e)
        raise ValueError(f"disallowed expression element: {ast.dump(n)[:60]}")

    out = float(ev(tree, env))
    for k, x in env.items():
        if x == 0:
            continue
        h = 1e-4
        up = float(ev(tree, dict(env, **{k: x * (1 + h)})))
        if out == 0:
            if up == 0:
                raise ValueError(f"the result does not depend on input {k}")
            continue
        elasticity = abs((up - out) / out) / h
        if elasticity < 0.01:
            raise ValueError(f"the result barely depends on input {k} (elasticity {elasticity:.3g} < 0.01)")
    return out


def check_numbers(p: ClaimPacket) -> tuple[list[str], float | None]:
    """G3 on the packet alone (shared by the gate and lint): each reported number is written in the quote under the
    declared scale, or is the formula's output at the declared precision. Formula inputs must each be a DISTINCT
    written number in the quote (a=b=40 cannot both match one 40)."""
    reported = [x for x in (p.value, p.low, p.high) if x is not None]
    out, g3 = None, []
    if p.formula:
        f = p.formula
        cands = written_values(p.quote, "none", p.number_format)
        pool = [x for x, _ in cands]
        for name, v in f.inputs.items():
            hit = next((i for i, x in enumerate(pool) if math.isclose(x, v, rel_tol=1e-9, abs_tol=1e-12)), None)
            if hit is None:
                g3.append(f"formula input {name}={v:g} is not a (distinct) number written in the quote")
            else:
                pool.pop(hit)
        try:
            out = safe_eval(f.expr, f.inputs)
        except Exception as exc:  # noqa: BLE001
            g3.append(f"formula rejected ({exc})")
    for r in reported:
        if out is not None and p.formula is not None and _rounds_to(out, r, p.formula.round_to):
            continue
        if value_in_quote(p.quote, [r], p.scale, p.number_format).status != "missing":
            continue
        g3.append(f"{r:g} is neither written in the quote (scale {p.scale}) nor the formula's output" + (f" ({out:g})" if out is not None else ""))
    if p.formula and out is not None and not any(_rounds_to(out, r, p.formula.round_to) for r in reported):
        g3.append(f"formula gives {out:g}, which is none of the reported numbers {reported}")
    return g3, out


def _rounds_to(out: float, reported: float, round_to: int | None) -> bool:
    """The reported number is the formula output exactly, or rounded to the decimals the packet declares (precision is
    never inferred from repr(), which would give every integer +-0.5)."""
    if round_to is None:
        return math.isclose(out, reported, rel_tol=1e-9, abs_tol=1e-12)
    return math.isclose(round(out, round_to), reported, rel_tol=1e-12, abs_tol=10 ** (-round_to - 3))


def ledger_checks(p: ClaimPacket, records: list[dict]) -> str:
    """Pre-registration enforced at the gate: the target must be a planned parameter, the query must be a
    logged query, and the capture must have been logged as captured (or seen, for corpus sources)."""
    plan = next((r for r in records if r["type"] == "plan"), None)
    if plan is None:
        return "fail: no plan registered in this campaign"
    planned = {x.strip() for x in str(plan.get("parameter", "")).replace(";", ",").split(",") if x.strip()}
    if planned and p.target_parameter not in planned:
        return f"fail: target {p.target_parameter} is not a planned parameter {sorted(planned)}"
    qids = {r["query_id"] for r in records if r["type"] == "query"}
    if p.query_id and p.query_id not in qids:
        return f"fail: query_id {p.query_id} is not in the ledger"
    if not p.query_id:
        return "fail: packet has no query_id (every packet must come from a logged query)"
    logged = {(r.get("query_id"), r.get("capture_id")) for r in records if r["type"] == "result" and r["disposition"] in ("captured", "seen")}
    if (p.query_id, p.capture_id) not in logged:
        return f"fail: capture {p.capture_id} was never logged as a result of query {p.query_id}"
    q = next(r for r in records if r["type"] == "query" and r["query_id"] == p.query_id)
    return "pass" if q.get("planned") else "pass (found by an unplanned query)"


class GateResult(BaseModel):
    """The mechanical gate's verdict on one packet: pass/fail per check, the quote's locator and flags."""

    packet_id: str
    passed: bool
    checks: dict[str, str]
    quote_locator: str = ""
    quote_status: str = ""
    flags: list[str] = []


def verify_packet(p: ClaimPacket, store: Store, today: date | None = None) -> GateResult:
    """Run the mechanical gate (G1 onwards) on one packet against the capture store."""
    checks, flags = {}, []
    today = today or date.today()
    # G1
    if not store.has(p.capture_id):
        return GateResult(packet_id=p.packet_id, passed=False, checks={"G1": "fail: capture not in store"})
    cap = store.load(p.capture_id)
    problem = store.verify_problem(cap)
    if problem:
        return GateResult(packet_id=p.packet_id, passed=False, checks={"G1": f"fail: {problem}"})
    if cap.http_status and cap.http_status >= 400:
        return GateResult(packet_id=p.packet_id, passed=False, checks={"G1": f"fail: capture is an HTTP {cap.http_status} page"})
    checks["G1"] = f"pass ({cap.tier}, {cap.payload_kind})"
    if cap.tier == "unblock":
        flags.append("captured through a commercial unblocker: check the site's terms before citing")
    if cap.tier in ("manual",):
        flags.append("MANUAL capture: the URL is claimed, not fetched; no grade A unless the verifier matches it to an independently fetched copy")
    # G2
    doc = extract(store.payload(cap), cap.content_type, cap.final_url)
    for w in doc.warnings:
        flags.append("extract: " + w)
    if any("bot-challenge" in w or w.startswith("tiny payload") for w in doc.warnings):
        return GateResult(packet_id=p.packet_id, passed=False, checks={**checks, "G1": "fail: the capture is a block page or stub"}, flags=flags)
    if any(w.startswith("incomplete") for w in doc.warnings):
        checks["G1"] += "; WARNING incomplete payload: a quote may be found but text after the cut is missing - re-capture"
    qm = find_quote(doc, p.quote, number_format=p.number_format)
    checks["G2"] = {
        "exact": "pass",
        "normalised": "pass (normalised)",
        "fuzzy": f"pass (fuzzy, {qm.similarity:.0f}% similar; only spelling-level differences: {qm.note or 'none'})",
    }.get(qm.status, f"fail: quote {qm.status}" + (f" ({qm.note})" if qm.note else ""))
    if qm.status == "fuzzy":
        flags.append("FUZZY quote: wording differs from the source (numbers do not); grade at most B unless the researcher re-files the exact wording")
    if qm.elided:
        flags.append("ELIDED quote: the verifier must read the omitted text" + (f" ({qm.note})" if qm.note else ""))
    if qm.parts:
        flags.append(
            f"fragments on different pages ({', '.join(x[0] for x in qm.parts)}): the verifier must read "
            "every page and check the fragments describe the same entity, period and unit"
        )
    if qm.status in ("exact", "normalised", "fuzzy") and len(p.quote) < 20:
        flags.append("SHORT quote: the verifier must find the table or passage it comes from and its headers")
    if urlsplit(cap.final_url).netloc and urlsplit(cap.final_url).netloc != urlsplit(cap.url).netloc:
        flags.append(f"REDIRECTED to another host: {cap.final_url} (cite the final URL)")
    if cap.tier == "import":
        flags.append("IMPORTED WARC: origin not verified by evkit; treat like a manual capture")
    # G3
    g3, _ = check_numbers(p)
    checks["G3"] = (
        "fail: " + "; ".join(g3) if g3 else ("pass (formula over quoted inputs)" if p.formula else "pass" if p.scale == "none" else f"pass (scale {p.scale})")
    )
    # G4
    y = int(p.as_of[:4])
    checks["G4"] = "pass"
    if y > today.year:
        flags.append(f"as_of {p.as_of} is in the future: a forecast or scenario, not a measurement")
    # G4b the year the packet says the number refers to should appear near the quote (relays often restate old figures)
    years_q = set(re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", p.quote + " " + p.quote_en))
    if years_q and p.as_of[:4] not in years_q:
        flags.append(f"as_of {p.as_of[:4]} not among the years in the quote {sorted(years_q)}: check which year the number is for")
    if re.search(r"\bproxy\b|\bstand-in\b|\bapproximat(?:es|ion of)\b", p.quantity, re.I):
        flags.append("the extractor calls this a proxy: the verifier must map it explicitly or reject")
    # G5: a relayed original must be named in the document near the quote (a free-text relay name would let two invented
    # names make one article two 'independent' sources)
    if p.relays and qm.status in ("exact", "normalised", "fuzzy"):
        seg = next((x for x in doc.segments if x.locator == qm.locator), None)
        near = None
        if qm.parts:  # fragments on several pages: the name may sit near any of them (offsets in norm(text))
            near = " ".join(norm(s.text)[max(0, a - 400) : b + 400] for loc, a, b in qm.parts for s in doc.segments if s.locator == loc)
        elif seg is not None:
            near = norm(seg.text)[max(0, qm.start - 400) : qm.end + 400] if qm.status != "exact" else norm(seg.text[max(0, qm.start - 400) : qm.end + 400])
        if near is not None:
            names = [
                w
                for w in re.findall(
                    r"[a-z\u00c0-\u024f]{3,}|[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]{2,}", norm(p.relays.split(" via ")[0].split(" citing ")[-1])
                )
                if w not in ("the", "and", "report", "data", "according", "survey", "analysts")
            ]
            if names and not any(w in near for w in names):
                checks["G5"] = f"fail: the relayed source '{p.relays}' is not named within 400 characters of the quote"
    if "G5" in checks:
        pass
    elif p.relays and p.provenance == "official":
        checks["G5"] = "fail: a relayed number cannot carry the relaying source's 'official' provenance"
    else:
        checks["G5"] = "pass" + (f" (relay of {p.relays}: not independent of it)" if p.relays else "")
    # G6
    if cap.payload_kind == "rendered-dom" and qm.status in ("exact", "normalised", "fuzzy"):
        flags.append("quote located in a browser-rendered DOM: prefer the underlying XHR/JSON/PDF if one carries it")
    passed = all(not v.startswith("fail") for v in checks.values())
    return GateResult(packet_id=p.packet_id, passed=passed, checks=checks, quote_locator=qm.locator, quote_status=qm.status, flags=flags)
