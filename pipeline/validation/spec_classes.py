"""Every robustness specification classified as live, superseded on evidence or superseded on judgement (D-HC-11, point 2).

Mechanical: the classes come from analysis_plan/deviations.yaml and the specs' own comments in configs/toy.yaml `variants`,
by the rules below, never claim by claim. The table (validation/robustness/spec_classes.csv) is read by model.verdicts for the
live-set column, which is information beside the full-set verdict, never the gate.

Rules, in order, for each spec of the plan's robustness_rule.specs (default is the default model: live):
1. Superseded: a deviation calls the spec a rule a new default replaced. The text read is the spec's own clause in the deviation's
   `change` or `flag_or_variant`: the parenthesis right after its name, then (if the parenthesis says neither 1 nor 2) the sentence
   that names it; it must say "replaced", "rule before", "old rule" or "<phase n / Qn>'s rule". Failing that, the spec's own comment
   in configs/toy.yaml `variants` (the comment on its line, or a comment line above it naming it as "<spec>:") says "rule before",
   "old rule", "undone" or "<phase n / Qn>'s rule".
2. Not superseded after all: a deviation naming the spec says, in the spec's clause, that the default did not change ("default,
   unchanged", "not a default", "the default and the rule before"), or the deviation that made the variant (the first naming it in
   flag_or_variant) says so anywhere in its change or flag_or_variant: the spec is an alternative beside an unchanged default
   (nl_joint_sensitivity, stock_in_china, stock_idc_high, hbm_backend_uncut). This wins over rule 1.
3. On evidence or on judgement: the deviation that records the replacement (the one whose clause matched in rule 1; for a comment
   match, the first deviation naming the spec in flag_or_variant, i.e. the one that made the variant, else the first naming it) is
   read whole (phase, change, reason, decided_by). It is on evidence when it cites a research handoff or its findings ("handoff", a
   handoff question Q<n>, an evidence row id, a grade A-D), a FIX-log entry (FIX-<n>) or a hill-climb decision on evidence (D-HC-<n>),
   and was not settled by an advocate/skeptic debate (results_seen_first: debate). Otherwise (a phase's own choice, a debate, a decision of
   method such as the owner's decision 6, or no deviation at all) it is on judgement, and the spec stays in the live set.
Every other spec is live. Only superseded on evidence leaves the live set.

Usage: python -m pipeline.validation.spec_classes [--write]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "analysis_plan" / "analysis_plan.yaml"
DEVIATIONS = ROOT / "analysis_plan" / "deviations.yaml"
CONFIG = ROOT / "configs" / "toy.yaml"
OUT = ROOT / "validation" / "robustness" / "spec_classes.csv"

CLASSES = ("live", "superseded on evidence", "superseded on judgement")
_RULE = r"(?:phase \d+b?|Q\d+)'s (?:old )?rule\b"
SUPERSEDED_DEV = re.compile(r"\breplaced\b|\brule before\b|\bold rule\b|" + _RULE)
SUPERSEDED_CFG = re.compile(r"\brule before\b|\bold rule\b|\bundone\b|" + _RULE)
UNCHANGED = re.compile(r"default, unchanged|not a default|the default and the rule before")
EVIDENCE = re.compile(r"\bhandoff\b|\bQ\d+\b|\bFIX-\d+\b|\bD-HC-\d+\b|\b[A-Z]{1,4}\d*-[A-Z]?\d{2,3}\b|\bgrade [A-D]\b")
COLUMNS = ["spec", "class", "deviation", "source", "quote", "basis", "reason"]
# Specs a deviation took out of the set because its rule became the default: earlier runs carry them, so they stay classified (live,
# as they were in those runs) for those runs' verdicts to be read; no current run has them.
RETIRED = {"surge": "D253", "pullforward": "D253", "cert_CBslow": "D253"}
# Specs taken out of the set because they change nothing under the default (hbm_n2 under front_end_split split): earlier runs carry
# them, so they stay classified as they were (D126) for those runs' verdicts to be read.
NO_OP = {"hbm_n2": ("D126", "FX11 (AR11 #5)")}


def _name(spec: str) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z0-9_])" + re.escape(spec) + r"(?![A-Za-z0-9_])")


def _paren(rest: str) -> str | None:
    """The parenthesis at the start of `rest` (after an optional backtick and spaces), balanced."""
    p = re.match(r"`?\s*\(", rest)
    if not p:
        return None
    depth, i = 0, p.end() - 1
    for j, ch in enumerate(rest[i:], start=i):
        depth += ch == "("
        depth -= ch == ")"
        if depth == 0:
            return rest[i : j + 1]
    return None


def _strip_parens(text: str) -> str:
    while True:
        new = re.sub(r"\([^()]*\)", "", text)
        if new == text:
            return text
        text = new


def reading(text: str, spec: str) -> tuple[str, str] | None:
    """('unchanged' | 'superseded', the clause read) for the spec in a deviation's text, else None. The spec's own parenthesis
    (right after its name) is read first; then the sentence naming it, whole for 'unchanged' and with every parenthesis taken out
    for 'superseded' (so a list's other items' notes do not count for it)."""
    m = _name(spec).search(text)
    if not m:
        return None
    own = _paren(text[m.end() :])
    if own and UNCHANGED.search(own):
        return "unchanged", f"{spec} {own}"
    if own and SUPERSEDED_DEV.search(own):
        return "superseded", f"{spec} {own}"
    start = text.rfind(". ", 0, m.start())
    start = 0 if start < 0 else start + 2
    end = text.find(". ", m.end())
    sentence = text[start : end + 1 if end >= 0 else len(text)].strip()
    if UNCHANGED.search(sentence):
        return "unchanged", sentence
    if SUPERSEDED_DEV.search(_strip_parens(sentence)):
        return "superseded", sentence
    return None


def config_comments(spec: str, lines: list[str]) -> list[str]:
    """The spec's own comments in configs/toy.yaml `variants`: the comment on its line, and comment lines above it naming it."""
    top = next(i for i, ln in enumerate(lines) if ln.startswith("variants:"))
    out = []
    for i in range(top, len(lines)):
        if re.match(r"\s+" + re.escape(spec) + r":", lines[i]):
            if "#" in lines[i]:
                out.append(lines[i].split("#", 1)[1].strip())
            j = i - 1
            while j > top and lines[j].strip().startswith("#"):
                c = lines[j].strip().lstrip("# ")
                m = re.search(re.escape(spec) + r":\s*(.*)", c)
                if m:
                    out.append(m.group(1))
                j -= 1
            break
    return out


def _dev_text(d: dict) -> str:
    return " ".join(str(d.get(k) or "") for k in ("phase", "change", "reason", "decided_by"))


def classify(plan: dict | None = None, devs: list[dict] | None = None, config_lines: list[str] | None = None) -> pd.DataFrame:
    """Classify each robustness spec (live, superseded on evidence or on judgement) from the plan, the deviations and the config comments."""
    retired = RETIRED if plan is None else {}  # the real plan's retired specs; a plan passed in (tests) has none
    no_op = NO_OP if plan is None else {}
    plan = plan if plan is not None else yaml.safe_load(PLAN.read_text())
    devs = devs if devs is not None else yaml.safe_load(DEVIATIONS.read_text())["deviations"]
    lines = config_lines if config_lines is not None else CONFIG.read_text().splitlines()
    rows = []
    for spec in plan["robustness_rule"]["specs"]:
        if spec == "default":
            rows.append(dict(spec=spec, **{"class": "live"}, deviation="", source="", quote="", basis="", reason="the default model"))
            continue
        naming = [d for d in devs if any(_name(spec).search(str(d.get(k) or "")) for k in ("change", "flag_or_variant"))]
        hit = unchanged = None
        for d in naming:
            for k in ("change", "flag_or_variant"):
                r = reading(str(d.get(k) or ""), spec)
                if r and r[0] == "unchanged" and not unchanged:
                    unchanged = (d, k, r[1])
                if r and r[0] == "superseded" and not hit:
                    hit = (d, k, r[1])
        own = [d for d in naming if _name(spec).search(str(d.get("flag_or_variant") or ""))]
        if own and not unchanged:  # the deviation that made the variant says the default did not change
            m = UNCHANGED.search(f"{own[0].get('change') or ''} {own[0].get('flag_or_variant') or ''}")
            if m:
                txt = f"{own[0].get('change') or ''} {own[0].get('flag_or_variant') or ''}"
                unchanged = (own[0], "change and flag_or_variant", txt[max(0, m.start() - 60) : m.end() + 60].strip())
        if not hit:
            for c in config_comments(spec, lines):
                if SUPERSEDED_CFG.search(c):
                    first = own or naming
                    hit = (first[0] if first else None, "configs/toy.yaml variants comment", c)
                    break
        if unchanged:
            d, k, c = unchanged
            rows.append(
                dict(
                    spec=spec,
                    **{"class": "live"},
                    deviation=d["id"],
                    source=f"{d['id']} {k}",
                    quote=c,
                    basis="",
                    reason="a sensitivity beside an unchanged default (rule 2)",
                )
            )
        elif hit:
            d, k, c = hit
            source = f"{d['id']} {k}" if k in ("change", "flag_or_variant") else k
            text = _dev_text(d) if d else ""
            ev = EVIDENCE.search(text) if d and str(d.get("results_seen_first", "")) != "debate" else None
            marks = ", ".join(dict.fromkeys(m.group(0) for m in EVIDENCE.finditer(text))) if ev else ""
            cls = "superseded on evidence" if ev else "superseded on judgement"
            why = (
                f"replaced on evidence: {d['id']} cites {ev.group(0)}"
                if ev
                else f"replaced on judgement: {d['id']} cites no handoff, FIX entry, D-HC decision or evidence row"
                + (" (settled by a debate)" if d and str(d.get("results_seen_first")) == "debate" else "")
                if d
                else "replaced on judgement: no deviation records the replacement"
            )
            rows.append(dict(spec=spec, **{"class": cls}, deviation=d["id"] if d else "", source=source, quote=c, basis=marks, reason=why + " (rules 1 and 3)"))
        else:
            rows.append(
                dict(
                    spec=spec,
                    **{"class": "live"},
                    deviation=naming[0]["id"] if naming else "",
                    source="",
                    quote="",
                    basis="",
                    reason="no deviation or comment calls it a replaced rule",
                )
            )
    for spec, dev in retired.items():
        if spec not in plan["robustness_rule"]["specs"]:
            rows.append(
                dict(
                    spec=spec,
                    **{"class": "live"},
                    deviation=dev,
                    source="",
                    quote="",
                    basis="",
                    reason=f"retired from the set: its rule is the default since {dev}; kept for earlier runs that carry it",
                )
            )
    for spec, (dev, by) in no_op.items():
        if spec not in plan["robustness_rule"]["specs"]:
            rows.append(
                dict(
                    spec=spec,
                    **{"class": "live"},
                    deviation=dev,
                    source="",
                    quote="",
                    basis="",
                    reason=f"retired from the set by {by}: it changes nothing under the default; kept for earlier runs that carry it",
                )
            )
    return pd.DataFrame(rows, columns=COLUMNS)


def load(path: Path = OUT) -> pd.DataFrame:
    """The spec classes table."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def main(argv: list[str] | None = None) -> None:
    """Command line: print the spec classes (and write them with --write)."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help=f"write {OUT.relative_to(ROOT)}")
    a = ap.parse_args(argv)
    t = classify()
    print(t["class"].value_counts().to_string())
    if a.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        t.to_csv(OUT, index=False)
        print("written", OUT.relative_to(ROOT))
    elif not OUT.exists() or not load().equals(t.astype(str)):
        print(f"{OUT.relative_to(ROOT)} is out of date: python -m pipeline.validation.spec_classes --write")
        sys.exit(1)


if __name__ == "__main__":
    main()
