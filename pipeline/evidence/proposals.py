"""The proposals table: every parameter change the research handoffs (research/Q1-Q7) propose, with its evidence, the
structural change it needs, and whether phase 7 adopted, rejected or deferred it.

The proposals are transcribed per block in evidence/proposals/<block>.yaml (schema in evidence/proposals/README.md). This module
- `claims`: writes evidence/proposals/<block>_claims.csv, one claim per proposal with numbers: the handoff's proposed low / central /
  high as an evidence row of its own (id = the proposal id, e.g. Q3-P01), graded as the handoff grades it, its basis as the
  derivation and the claims it cites as depends_on. These files are ingested once with pipeline.evidence.ingest (--no-fetch: the
  source is the handoff itself, a file of this repository), after which a parameter adopts a proposal through the derivation
  `adopt_claim` on that row;
- `build`: writes evidence/tables/proposals.csv: one row per proposal, with the parameter's values in the phase-6 canonical run
  (the reference of the chain of effects) and now, what the range rule alone would have allowed, and its status;
  and lists each block's adopted rows, with the rows of its own phase-7 params file, in configs/phase7_changes.yaml (the chain of
  effects, model.p7out);
- `check` (and tests/test_evidence.py): every proposal is well formed; the evidence it cites exists; a proposal with numbers is
  ingested and its derivation computes its values; an adopted proposal is the parameter's live derivation and gives its values.

Statuses: proposed (not yet acted on), adopted, rejected, deferred; a rejected or deferred proposal gives its reason, and so does an
adopted one whose values differ from the handoff's (e.g. the handoff's own alternative was taken). Decision 10 adopted the
handoffs of Q3-Q7; the range rule (CONVENTIONS.md, section 2) would by itself have allowed a narrowed range or a moved central only
on A/B evidence: the column range_rule_alone records, for each proposal, which it would have allowed (docs/phase7/READINGS.md, A.1).

Usage: python -m pipeline.evidence.proposals claims | build | check
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
SPECS = ROOT / "evidence" / "proposals"
TABLE = ROOT / "evidence" / "tables" / "proposals.csv"
CHANGES = ROOT / "configs" / "phase7_changes.yaml"
REFERENCE = ROOT / "runs" / "p6-c87fc8013f24" / "params_used.csv"
BLOCKS = ("Q1", "Q2", "Q3", "Q4", "Q6", "Q5", "Q7")
KINDS = ("existing", "new", "keep", "structural")
STATUSES = ("proposed", "adopted", "rejected", "deferred")
TEMPLATE = [
    "claim_id",
    "quantity",
    "item",
    "value",
    "low",
    "high",
    "unit",
    "uncertainty_type",
    "as_of",
    "source_title",
    "url",
    "date",
    "page_or_figure",
    "quote",
    "quote_en",
    "source_type",
    "provenance",
    "grade",
    "derivation",
    "depends_on",
    "verifier_status",
    "verifier_notes",
    "supersedes",
    "notes",
]
COLUMNS = [
    "proposal_id",
    "block",
    "handoff_file",
    "handoff_section",
    "param",
    "kind",
    "unit",
    "p6_low",
    "p6_central",
    "p6_high",
    "proposed_low",
    "proposed_central",
    "proposed_high",
    "alternative_low",
    "alternative_central",
    "alternative_high",
    "alternative_note",
    "distribution",
    "grade",
    "method",
    "basis",
    "evidence_ids",
    "structural_change",
    "range_rule_alone",
    "status",
    "status_reason",
    "adopted_low",
    "adopted_central",
    "adopted_high",
    "derivation_function",
    "notes",
]
HANDOFFS = {
    "Q1": "research/Q1/SUMMARY.md",
    "Q2": "research/Q2/model_handoff.md",
    "Q3": "research/Q3/model_handoff.md",
    "Q4": "research/Q4/model_handoff.md",
    "Q6": "research/Q4/Q6/model_handoff.md",
    "Q5": "research/Q5/model_handoff.md",
    "Q7": "research/Q7/model_handoff.md",
}
ADOPT = "pipeline.derivations.methods:adopt_claim"


def specs() -> list[dict[str, Any]]:
    """Every proposal of every block's YAML, with its block."""
    out = []
    for b in BLOCKS:
        f = SPECS / f"{b}.yaml"
        if not f.exists():
            continue
        doc = yaml.safe_load(f.read_text()) or {}
        for p in doc.get("proposals") or []:
            out.append(
                dict(p, block=b, handoff_file=doc.get("handoff", HANDOFFS[b]), handoff_date=str(doc.get("handoff_date", "")), author=doc.get("author", ""))
            )
    return out


def numeric(p: dict[str, Any]) -> bool:
    """A proposal of values (an existing or new row with numbers), as opposed to a keep or structural row: only these become
    evidence rows. (A keep row may repeat its unchanged values; they are not a proposal.)"""
    return p.get("kind") in ("existing", "new") and bool(p.get("proposed"))


def _fmt(x: Any) -> str:
    return "" if x is None or x == "" else f"{float(x):g}"


def _triple(v: Any) -> tuple[str, str, str]:
    return ("", "", "") if not v else tuple(_fmt(x) for x in v)  # type: ignore[return-value]


def letter_grade(g: Any, claim_grades: list[str]) -> str:
    """One letter for the evidence row: the weakest the handoff states (per end, or in words such as 'B (direction) / C (size)');
    where it states none, the weakest of the cited claims, and C at best (a proposal is a derivation from them)."""
    if isinstance(g, dict):
        letters = [x for v in g.values() for x in re.findall(r"\b([A-D])\b", str(v))]
    else:
        letters = re.findall(r"\b([A-D])\b", str(g or ""))
    if letters:
        return max(letters)
    known = [x for x in claim_grades if x in "ABCD" and x]
    return max([*known, "C"]) if known else "D"


def claims_rows(block: str, evidence: pd.DataFrame) -> list[dict[str, str]]:
    """Claims-template rows for one block's numeric proposals."""
    eg = dict(zip(evidence.evidence_id, evidence.grade))
    rows = []
    for p in (x for x in specs() if x["block"] == block):
        if not numeric(p):
            continue
        lo, c, hi = _triple(p["proposed"])
        cited = [i for i in p.get("claims") or [] if i in eg]
        rows.append(
            dict(
                claim_id=p["id"],
                quantity=p["param"],
                item=f"proposed values for the model parameter {p['param']} ({block} handoff, {p.get('section', '')})",
                value=c,
                low=lo,
                high=hi,
                unit=p.get("unit", ""),
                uncertainty_type="proposed range (low | central | high)" if lo or hi else "proposed value",
                as_of=p["handoff_date"],
                source_title=f"{p['handoff_file']}, section {p.get('section', '')}",
                url="",
                date=p["handoff_date"],
                page_or_figure=str(p.get("section", "")),
                quote="",
                quote_en="",
                source_type="research handoff (derived)",
                provenance="",
                grade=letter_grade(p.get("grade"), [eg[i] for i in cited]),
                derivation=" ".join(str(p.get("basis", "")).split()),
                depends_on=";".join(cited),
                verifier_status="unverified",
                verifier_notes="Transcribed by phase 7 from the handoff (evidence/proposals); its values are checked against the spec by "
                "pipeline.evidence.proposals and the row against the handoff by the census of load-bearing evidence (C.1).",
                supersedes="",
                notes=" ".join(
                    x
                    for x in (
                        f"Handoff grade as stated: {p.get('grade')}." if p.get("grade") else "",
                        f"Method: {p.get('method')}." if p.get("method") else "",
                        f"Distribution: {p.get('distribution')}." if p.get("distribution") not in (None, "", "range") else "",
                        str(p.get("notes") or ""),
                    )
                    if x
                ),
            )
        )
    return rows


def write_claims() -> None:
    """Write each block's proposals not yet ingested as a claims CSV under evidence/proposals/."""
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False, usecols=["evidence_id", "grade"])
    have = set(E.evidence_id)
    for b in BLOCKS:
        rows = [r for r in claims_rows(b, E) if r["claim_id"] not in have]  # rows already ingested are never rewritten
        if not rows:
            continue
        with open(SPECS / f"{b}_claims.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=TEMPLATE)
            w.writeheader()
            w.writerows(rows)
        print(
            f"{b}: {len(rows)} claims -> evidence/proposals/{b}_claims.csv (ingest: python -m pipeline.evidence.ingest "
            f"evidence/proposals/{b}_claims.csv --collection {b} --extractor 'phase 7 (transcribed from the {b} handoff)' --no-fetch)"
        )


def range_rule_alone(p: dict[str, Any], ref: tuple[str, str, str] | None, placeholder: bool) -> str:
    """What the range rule by itself would have allowed (CONVENTIONS.md section 2), without decision 10."""
    if not numeric(p):
        return "no values proposed"
    if ref is None:
        return "allowed: a new row"
    lo, c, hi = (float(x) if x else None for x in _triple(p["proposed"]))
    rlo, rc, rhi = (float(x) if x else None for x in ref)
    rlo, rhi = (rc if rlo is None else rlo), (rc if rhi is None else rhi)
    lo, hi = (c if lo is None else lo), (c if hi is None else hi)
    widen = (
        (lo is None or rlo is None or lo <= rlo + 1e-12)
        and (hi is None or rhi is None or hi >= rhi - 1e-12)
        and (c is None or rc is None or abs(c - rc) < 1e-12)
    )
    if widen:
        return "allowed: widens or keeps the range, central unchanged"
    g = p.get("grade")
    letters = [x for v in (g.values() if isinstance(g, dict) else [g]) for x in re.findall(r"\b([A-D])\b", str(v or ""))]
    if letters and max(letters) in "AB":
        return "allowed: narrows or moves the central on A/B evidence"
    refused = ""
    if p.get("rule_branch"):
        label, refused = replacement_branch(p)
        if label:
            return label
    return (
        (refused + "; " if refused else "")
        + ("placeholder replaced (no evidence behind the old values); " if placeholder else "")
        + "narrows or moves the central on C/D evidence: the range rule alone would have kept the widen-only union (adopted under decision 10)"
    )


def replacement_branch(p: dict[str, Any]) -> tuple[str, str]:
    """(label, '') when a proposal replaces a row eligible at the anchor under CONVENTIONS.md section 2 (b) (D-RS-RULE-03, -03b,
    -03f), else ('', why not). The proposal states `rule_branch` "b" and `prereg_sha`, whose registration in the evkit plan registry
    (optional `registry`) must be after the adoption commit and name the parameter, and `sources` [{id, low, central, high,
    optional keys}], whose grade (self-authored ids as D) and source id are read from evidence.csv and testimony, incentive class
    and source key from testimony_sources.csv (a testimony-like source not listed there is refused), a news / trade-press row's
    document-or-testimony from its quantity basis (quantity_basis.csv, R2-02d). (c) is never granted here:
    only apply_rederive, through the elicited_pool / elicited_slice derivations, which recompute the pool, grants it. No proposal
    before the anchor states a branch, so the column range_rule_alone is unchanged for them."""
    from pipeline.derivations import elicitation as E
    from pipeline.derivations.grades import eligible_incumbent
    from pipeline.evkit.ledger import registry_lookup

    br = p["rule_branch"]
    if br == "c":
        return "", "(c) refused: granted only through an elicited_pool / elicited_slice derivation, which recomputes the pool"
    if br != "b":
        return "", f"unknown range-rule branch {br!r}"
    reg = registry_lookup(str(p.get("prereg_sha") or ""), p.get("registry")) if p.get("prereg_sha") else None
    if reg is None or not E.after_anchor(reg["t"]):
        return "", f"({br}) refused: no pre-registration in the plan registry after the adoption commit"
    if p["param"] not in {x.strip() for x in str(reg.get("parameter", "")).replace(";", ",").split(",")}:
        return "", f"({br}) refused: the registered plan does not name {p['param']}"
    e = eligible_incumbent(p["param"])
    if not e.eligible_b:
        return "", f"({br}) refused: {p['param']} is not eligible at the anchor (path {e.path})"
    sa = set(pd.read_csv(ROOT / "evidence" / "tables" / "self_authored.csv", dtype=str, keep_default_na=False).evidence_id)
    ev = (
        pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
        .drop_duplicates("evidence_id", keep="last")
        .set_index("evidence_id")
    )
    register = E.read_testimony()
    basis = E.read_quantity_basis()
    srcs = []
    for x in p.get("sources") or []:
        if x["id"] not in ev.index:
            return "", f"(b) refused: {x['id']} is not an evidence row"
        r = ev.loc[x["id"]]
        srcs.append(
            E.b_source(
                x["id"],
                "D" if x["id"] in sa else r["grade"],
                float(x["low"]),
                float(x["central"]),
                float(x["high"]),
                r["source_id"] or x["id"],
                r["source_type"],
                r["source_title"],
                list(x.get("keys") or []),
                register,
                basis,
            )
        )
    why = E.b_problems(srcs)
    return (E.LABEL_B, "") if not why else ("", "(b) refused: " + "; ".join(why))


def build() -> pd.DataFrame:
    """The proposals table: each proposal against the reference values, the current values and the range rule."""
    from model.core import load_params

    ref = pd.read_csv(REFERENCE, dtype=str, keep_default_na=False).set_index("param")
    now = load_params(ROOT / "params")
    der = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    rows_meta = pd.read_csv(ROOT / "evidence" / "tables" / "parameter_rows.csv", dtype=str, keep_default_na=False).set_index("param_id")
    V = ["value_low", "value_central", "value_high"]
    out = []
    for p in specs():
        name = p["param"]
        r6 = tuple(ref.loc[name, V]) if name in ref.index else None
        placeholder = name in rows_meta.index and rows_meta.loc[name, "placeholder"] == "y"
        status = p.get("status", "proposed")
        adopted = tuple(now.loc[name, V]) if status == "adopted" and name in now.index else ("", "", "")
        d = der.loc[name] if name in der.index else None
        out.append(
            dict(
                proposal_id=p["id"],
                block=p["block"],
                handoff_file=p["handoff_file"],
                handoff_section=p.get("section", ""),
                param=name,
                kind=p.get("kind", ""),
                unit=p.get("unit", ""),
                p6_low=r6[0] if r6 else "",
                p6_central=r6[1] if r6 else "",
                p6_high=r6[2] if r6 else "",
                **dict(zip(("proposed_low", "proposed_central", "proposed_high"), _triple(p.get("proposed")))),
                **dict(zip(("alternative_low", "alternative_central", "alternative_high"), _triple(p.get("alternative")))),
                alternative_note=p.get("alternative_note") or "",
                distribution=p.get("distribution") or "",
                grade=json.dumps(p["grade"]) if isinstance(p.get("grade"), dict) else str(p.get("grade") or ""),
                method=p.get("method") or "",
                basis=" ".join(str(p.get("basis") or "").split()),
                evidence_ids=";".join(([p["id"]] if numeric(p) else []) + list(p.get("claims") or [])),
                structural_change=p.get("structure") or "",
                range_rule_alone=range_rule_alone(p, r6, placeholder),
                status=status,
                status_reason=" ".join(str(p.get("reason") or "").split()),
                adopted_low=adopted[0],
                adopted_central=adopted[1],
                adopted_high=adopted[2],
                derivation_function=(d.function.split(":")[-1] if d is not None and status == "adopted" else ""),
                notes=" ".join(str(p.get("notes") or "").split()),
            )
        )
    P = pd.DataFrame(out, columns=COLUMNS)
    P.to_csv(TABLE, index=False, quoting=csv.QUOTE_NONNUMERIC)
    # the chain of effects: each block's adopted rows, the rows an adoption added besides its parameter (`rows`: e.g. a sensitivity
    # row read under a variant), and the rows of the block's own phase-7 params file that no proposal names (block phase7_<block> in
    # parameter_rows.csv, e.g. Q3's idle.warehoused.share); the decisions' and fixes' lists in the same file are kept as they are
    doc = yaml.safe_load(CHANGES.read_text()) or {}
    changes = {k: v for k, v in (doc.get("changes") or {}).items() if k not in BLOCKS}
    for b in BLOCKS:
        own = set(rows_meta["name"][(rows_meta["block"] == f"phase7_{b.lower()}") & (rows_meta["context"] == "main")])
        rows = sorted(
            {p["param"] for p in specs() if p["block"] == b and p.get("status") == "adopted" and numeric(p)}
            | {r for p in specs() if p["block"] == b and p.get("status") == "adopted" for r in p.get("rows") or []}
            | own
        )
        if rows:
            changes[b] = rows
    text = CHANGES.read_text()
    head = text[: text.index("changes:")] if "changes:" in text else text
    CHANGES.write_text(head + yaml.safe_dump({"changes": changes}, sort_keys=False, width=160))
    print(f"{len(P)} proposals -> {TABLE.relative_to(ROOT)}: " + ", ".join(f"{k} {v}" for k, v in P.status.value_counts().items()))
    return P


def check() -> list[str]:
    """Problems with the proposals (empty when every check passes)."""
    from pipeline.derivations.methods import Context, call

    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    have = set(E.evidence_id)
    ctx = Context(evidence={r.evidence_id: dict(fields=json.loads(r.legacy_fields), grade=r.grade) for r in E.itertuples()})
    own = Context(evidence=ctx.evidence, follow_supersession=False)
    der = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    # a proposal a later evidence row supersedes (the census-correction rule, e.g. Q8's verdicts on Q5's legal ceiling) is read
    # through its successor, which the derivation then cites in its place
    from pipeline.evidence.inforce import read_in_force, steps

    step = steps(E)  # the in-force rule shared with grading (D-RS-STG-02b 2): a split is a declared set
    problems, seen = [], set()
    for p in specs():
        pid = p.get("id", "?")
        if pid in seen:
            problems.append(f"{pid}: duplicate id")
        seen.add(pid)
        extra = [r for r in p.get("rows") or [] if r not in der.index]
        if extra:
            problems.append(f"{pid}: rows names parameters with no derivation: {extra}")
        if not str(pid).startswith(p["block"] + "-P"):
            problems.append(f"{pid}: id does not start with {p['block']}-P")
        for k in ("section", "param", "kind", "basis"):
            if not p.get(k):
                problems.append(f"{pid}: no {k}")
        if p.get("kind") not in KINDS:
            problems.append(f"{pid}: kind {p.get('kind')!r} not in {KINDS}")
        if p.get("status", "proposed") not in STATUSES:
            problems.append(f"{pid}: status {p.get('status')!r} not in {STATUSES}")
        if p.get("status") in ("rejected", "deferred") and not p.get("reason"):
            problems.append(f"{pid}: {p['status']} without a reason")
        missing = [i for i in p.get("claims") or [] if i not in have]
        if missing:
            problems.append(f"{pid}: cites evidence ids not in evidence.csv: {missing}")
        for key in ("proposed", "alternative", "current"):
            v = p.get(key)
            ok = v is None or (isinstance(v, list) and len(v) == 3 and (v[1] is not None or (v[0] is not None and v[2] is not None)))
            if not ok:
                problems.append(f"{pid}: {key} must be [low, central, high] (a central, or both ends)")
        if not numeric(p):
            continue
        if pid not in have:
            problems.append(f"{pid}: its claim is not ingested (python -m pipeline.evidence.proposals claims, then ingest)")
            continue
        want = _triple(p["proposed"])
        got = call(ADOPT, own, [pid], "{}")  # the transcription row itself, not its successor (D-RS-MDSWEEP-01b)
        if tuple(got) != want:
            problems.append(f"{pid}: its derivation gives {got}, the spec says {want}")
        if p.get("status") == "adopted":
            d = der.loc[p["param"]] if p["param"] in der.index else None
            read = d.evidence_ids.split(";") if d is not None else []
            if d is None or not read_in_force(pid, read, step):  # a chain of corrections, every branch
                problems.append(f"{pid}: adopted, but {p['param']}'s derivation does not read it")
            elif d.function == ADOPT and tuple(call(ADOPT, ctx, d.evidence_ids.split(";")[:1], d.args)) != want and not p.get("reason"):
                problems.append(f"{pid}: adopted with values other than the handoff's, without a reason")
    return problems


def main() -> None:
    """Write the proposals' claims files, build the proposals table, or check the proposals."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["claims", "build", "check"])
    a = ap.parse_args()
    if a.cmd == "claims":
        write_claims()
    elif a.cmd == "build":
        build()
    else:
        problems = check()
        print(f"{len(specs())} proposals; {len(problems)} problem(s)")
        for x in problems:
            print("  " + x)
        sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
