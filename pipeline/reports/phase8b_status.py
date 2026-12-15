"""PHASE8B_STATUS.md (phase 8b, item 6.5), generated from the run registry, the canonical run's files (or the evidence database)
and the phase's records.

Every numbered item of docs/prompts/TOY_MODEL_PHASE8B_Q8.md with its status (docs/phase8b/items.yaml); the headline (6.3): phase 8's
tables for the S. 4281 pair with the all-chips stock beside the frontier-usable outcome, the five certification scenarios x the BIS
response (the canonical run's cert_headline8b.csv, model.p8bout) and the robustness verdicts; the chain of effects from phase 8's
canonical run (6.1); the value of information by counsel question (6.4: (a) the conditional EVPPI of the parameters tagged with each
question, from validation/results/worth_learning.csv; (b) how far the headline moves between the question's readings, the canonical
run's counsel_spread8b.csv); the research targets (docs/phase8b/research_targets.csv); the open items; the questions for the owner (the
blocks' docs/phase8b/questions/*.yaml, merged into docs/phase8b/questions.yaml by this script).

A section whose files the canonical run lacks (p8bheadline, p8bcounsel) says it waits for them (WAITS).

Usage: python -m pipeline.reports.phase8b_status
"""

from __future__ import annotations

import fnmatch
import json
import re

import pandas as pd
import yaml

from .phase7_status import ROOT
from .phase8_status import ALL_CHIPS
from .phase8_status import headline as headline8
from .stamp import provenance

PHASE8B = ROOT / "docs" / "phase8b"
QS = (8, 16, 28)
CERTS = ("C-A", "C-B-fast", "C-B-slow", "C-B-partial", "C-none")
BOUNDING = ("C-B-fast", "C-A")
RESPONSES = ("unspecified", "R-direct", "R-component", "R-slow", "R-modify")
COUNSEL = [f"Q{i}" for i in range(1, 13)]
WAITS = "Waits for phase 8b's canonical run (model.run steps p8bheadline and p8bcounsel: `{}` in the run folder)."


# --- the canonical run ---------------------------------------------------------------------------------------------------------


def canonical() -> str:
    """The current canonical run: the database's view where the database is here, else the run registry's last canonical role."""
    db = ROOT / "evidence" / "match.duckdb"
    if db.exists():
        import duckdb

        con = duckdb.connect(str(db), read_only=True)
        try:
            run = con.execute("SELECT run_id FROM canonical_run").df().run_id.tolist()
        finally:
            con.close()
        if run:
            return run[0]
    R = pd.read_csv(ROOT / "evidence" / "tables" / "run_roles.csv", dtype=str, keep_default_na=False)
    return R[R.role == "canonical"].run_id.iloc[-1]


def is_phase8b(run: str) -> bool:
    """True when the run has phase 8b's certification tables."""
    return (ROOT / "runs" / run / "cert_headline8b.csv").exists()


def grid_and_robustness(run: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """headline_grid6 and the robustness verdicts (all draws) of the run, from its own files."""
    d = ROOT / "runs" / run
    H = pd.read_csv(d / "headline_grid6.csv") if (d / "headline_grid6.csv").exists() else pd.DataFrame()
    R = pd.read_csv(d / "ROBUSTNESS.csv") if (d / "ROBUSTNESS.csv").exists() else pd.DataFrame()
    if len(R):
        R = (
            R[R.condition == "all draws"]
            .groupby("claim")
            .agg(verdict=("verdict", "first"), min_share=("share", "min"), specs=("spec", "nunique"))
            .reset_index()
        )
    return H, R


# --- 6.3 ---------------------------------------------------------------------------------------------------------------------------


def _cell(r) -> str:
    return f"{r.p50:.1f} ({r.p05:.1f} to {r.p95:.1f})"


def cert_tables(C: pd.DataFrame, combos: pd.DataFrame) -> list[str]:
    """The S. 4281 pair across the certification scenarios and the BIS response (cert_headline8b.csv), lead slice."""
    status = {(r.cert, r.response): r.reported for r in combos.itertuples()}
    out = [
        "",
        "### The certification scenarios and the BIS response (6.3)",
        "",
        "The S. 4281 pair at the lead slice (p central, SMIC defect-limited), no reallocation (every policy: the run's "
        "cert_headline8b.csv), months of relative delay, median (5th to 95th percentile). Each certification scenario is reported "
        "side by side, never drawn; C-B-fast and C-A, the bounding pair (model_handoff.md section 1), are marked **(b)**. A BIS "
        'response is shown only with the scenarios it is coherent with: "as unspecified" where the response has no (c)(3) rules '
        "to act on (C-A, C-none: the numbers are the unspecified column's), \"incoherent\" where it contradicts the scenario's "
        "definition (left out; docs/phase8b/readings/SVC.md). R-slow and R-modify leave the reach as drawn: they are the timing "
        "and modification of C-B-slow and C-B-partial, so their rows equal the unspecified ones.",
    ]
    labels = [
        ("relative_installed", "installed compute (frontier-usable stock)"),
        (ALL_CHIPS, "installed compute, all-chips stock"),
        ("relative_used_trend", "compute in use (share rising)"),
        ("relative_used_flat", "compute in use (share flat)"),
    ]
    for s, label in labels:
        g0 = C[(C.series == s) & (C.policy == "none") & (C.q_since_cut == 16)]
        if g0.empty:
            continue
        out += ["", f"**16 quarters, {label}**", "", "| Regime | Certification | " + " | ".join(RESPONSES) + " |", "|---|---|" + "---|" * len(RESPONSES)]
        for regime in ("hold", "fold"):
            for c in CERTS:
                cells = []
                for r in RESPONSES:
                    x = g0[(g0.regime == regime) & (g0.cert == c) & (g0.response == r)]
                    cells.append(_cell(x.iloc[0]) if len(x) else {"as unspecified": "as unspecified", "left out": "incoherent"}.get(status.get((c, r), ""), ""))
                out.append(f"| {regime} | {c}{' **(b)**' if c in BOUNDING else ''} | " + " | ".join(cells) + " |")
    out += [
        "",
        "**By quarter, unspecified response: installed compute, frontier-usable / all chips** (median)",
        "",
        "| Regime | Certification | " + " | ".join(f"{q} q" for q in QS) + " |",
        "|---|---|" + "---|" * len(QS),
    ]
    u = C[(C.response == "unspecified") & (C.policy == "none")]
    for regime in ("hold", "fold"):
        for c in CERTS:
            cells = []
            for q in QS:
                a, b = (u[(u.regime == regime) & (u.cert == c) & (u.series == s) & (u.q_since_cut == q)] for s in ("relative_installed", ALL_CHIPS))
                cells.append((f"{a.iloc[0].p50:.1f}" if len(a) else "") + " / " + (f"{b.iloc[0].p50:.1f}" if len(b) else ""))
            out.append(f"| {regime} | {c}{' **(b)**' if c in BOUNDING else ''} | " + " | ".join(cells) + " |")
    return out


def headline_section(run: str) -> list[str]:
    """The status's headline section for the canonical run."""
    out = ["", f"## Headline (6.3; canonical run `{run}`)"]
    if not is_phase8b(run):
        return out + ["", WAITS.format("cert_headline8b.csv") + f" The current canonical run, `{run}`, predates them."]
    H, rb = grid_and_robustness(run)
    if "cert" in H.columns:  # phase 8's tables at the default certification scenario (every scenario: below)
        own = H.cert.iloc[0]
        H = H[H.cert == own]
        out += [
            "",
            f"Phase 8's tables at the default certification scenario ({own}, for every ally; a reporting convenience, not a "
            "likelihood); every scenario side by side below.",
        ]
    out += headline8(H, rb, run)[2:]
    d = ROOT / "runs" / run
    out += cert_tables(pd.read_csv(d / "cert_headline8b.csv"), pd.read_csv(d / "cert_headline8b_combinations.csv"))
    if len(rb):
        cs = cert_robustness(run)
        if cs:
            out += cs
    return out


def cert_robustness(run: str) -> list[str]:
    """The headline size claims at 16 quarters, the smallest share of draws under each certification specification (D195)."""
    R = pd.read_csv(ROOT / "runs" / run / "ROBUSTNESS.csv")
    R = R[(R.condition == "all draws") & R.spec.str.startswith("cert_") & R.claim.str.contains(r"at 16q, M(?:-fold)?, TCf?$", regex=True)]
    if R.empty:
        return []
    w = R.groupby(["claim", "spec"]).share.min().unstack()
    out = [
        "",
        "**Robustness under each certification specification** (the share of draws in which the claim holds; the default is "
        "C-B-fast; the verdicts above already require every specification):",
        "",
        "| Claim | " + " | ".join(w.columns) + " |",
        "|---|" + "---|" * len(w.columns),
    ]
    out += [f"| {c} | " + " | ".join(f"{v:.2f}" for v in w.loc[c]) + " |" for c in w.index]
    return out


# --- 6.1 ---------------------------------------------------------------------------------------------------------------------------


def chain_section() -> list[str]:
    """The status's chain-of-effects section."""
    R = pd.read_csv(ROOT / "evidence" / "tables" / "runs.csv", dtype=str, keep_default_na=False)
    R = R[R.role == "phase 8b chain of effects"]
    head = ["", "## The chain of effects from phase 8's canonical run (6.1)", ""]
    if not len(R):
        return head + [
            'No phase 8b chain run is registered yet (model.run --steps p8bchain, registered with the role "phase 8b chain of '
            'effects"; its document: python -m pipeline.reports.chain_effects --phase 8b).'
        ]
    run = R.run_id.iloc[-1]
    C = pd.read_csv(ROOT / "runs" / run / "chain8b.csv")
    steps = list(dict.fromkeys(C.step))
    lv = C[(C.part == "level") & (C.q_since_cut == 16) & (C.series == "relative_installed")]
    out = head[:-1] + [
        f"Run `{run}`: one step per change of phase 8b on the same 1,000 draws (lead slice). The 16-quarter median of the "
        "relative delay on installed compute after each step, months (every paired change, and where the chain starts and "
        "ends: docs/phase8b/CHAIN_OF_EFFECTS.md):",
        "",
        "| Pair | " + " | ".join(steps) + " |",
        "|---|" + "---|" * len(steps),
    ]
    for (a, r_), x in lv.groupby(["allied", "retaliation"], sort=False):
        x = x.set_index("step")
        out.append(f"| {a}, {r_} | " + " | ".join(f"{x.loc[st, 'p50']:.2f}" if st in x.index else "" for st in steps) + " |")
    return out


# --- 6.4 ---------------------------------------------------------------------------------------------------------------------------


def _strip_parens(text: str) -> str:
    while True:
        new = re.sub(r"\([^()]*\)", "", text)
        if new == text:
            return text
        text = new


def counsel_tags(text: str) -> list[str]:
    """The counsel questions a derivation's `counsel_q:` note names (Q1-Q12; none for "none (...)"): the first sentence after the tag,
    with the parenthesised explanations taken out."""
    m = re.search(r"counsel_q:\s*(.*)", text, re.S)
    if not m:
        return []
    first = re.split(r"\.(?:\s|$)", _strip_parens(m.group(1)), maxsplit=1)[0]
    return sorted(set(re.findall(r"\bQ(?:1[0-2]|[1-9])\b", first)), key=lambda q: int(q[1:]))


def tagged() -> pd.DataFrame:
    """(question, param, from): the parameters tagged with each counsel question in the derivations' notes, and those named in
    docs/phase8b/COUNSEL_MAP.csv (exact names of parameter rows; a wildcard there is expanded over the rows)."""
    D = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False)
    rows = [dict(question=q, param=r.param_id, source="derivation") for r in D.itertuples() for q in counsel_tags(r.reason)]
    rows += [dict(question="none", param=r.param_id, source="derivation") for r in D.itertuples() if re.search(r"counsel_q:\s*none", r.reason)]
    names = set(D.param_id)
    M = pd.read_csv(PHASE8B / "COUNSEL_MAP.csv", dtype=str, keep_default_na=False)
    for r in M.itertuples():
        for tok in re.findall(r"[A-Za-z][\w]*(?:\.[\w*]+)+", r.parameter_or_switch):
            hits = sorted(fnmatch.filter(names, tok)) if "*" in tok else [tok] if tok in names else []
            rows += [dict(question=r.counsel_q, param=h, source="COUNSEL_MAP.csv") for h in hits]
    T = pd.DataFrame(rows)
    return T.groupby(["question", "param"], as_index=False).agg(source=("source", lambda s: " + ".join(sorted(set(s)))))


def voi_by_counsel() -> tuple[pd.DataFrame, str]:
    """6.4 (a): per counsel question, the value of information (worth_learning.csv's voi_score: conditional EVPPI as phase 8 set it
    up) of its tagged parameters: how many are ranked, the sum, the largest. And the run the ranking was computed on."""
    w = ROOT / "validation" / "results" / "worth_learning.csv"
    W = pd.read_csv(w) if w.exists() else pd.DataFrame(columns=["param", "voi_score", "rank_voi"])
    W = W.set_index("param")
    T = tagged()
    rows = []
    for q in COUNSEL + ["none"]:
        ps = T[T.question == q].param.tolist()
        ranked = [p for p in ps if p in W.index]
        top = max(ranked, key=lambda p: W.loc[p, "voi_score"]) if ranked else ""
        rows.append(
            dict(
                question=q,
                tagged=len(ps),
                ranked=len(ranked),
                voi_sum=float(W.loc[ranked, "voi_score"].sum()) if ranked else 0.0,
                largest=top,
                largest_voi=float(W.loc[top, "voi_score"]) if top else 0.0,
                largest_rank=int(W.loc[top, "rank_voi"]) if top else 0,
                unranked=", ".join(p for p in ps if p not in ranked),
            )
        )
    src = ""
    rf = ROOT / "validation" / "results" / "voi_run.txt"
    if rf.exists():
        src = rf.read_text().strip()
    return pd.DataFrame(rows), src


def _base(text: str) -> str:
    """A question's base setting as words: "default", or e.g. "cert_scenario NL C-A, JP C-B-fast, rest C-B-fast"."""
    if text == "default":
        return text
    d = json.loads(text)
    return "; ".join(f"{k} " + (", ".join(f"{a} {v}" for a, v in x.items()) if isinstance(x, dict) else str(x)) for k, x in d.items())


def voi_section(run: str) -> list[str]:
    """The status's value-of-information-by-counsel-question section."""
    V, src = voi_by_counsel()
    out = [
        "",
        "## Value of information by counsel question (6.4)",
        "",
        "**(a) The value of information of the parameters tagged with each question** (conditional EVPPI as phase 8 set it up: "
        "`voi_score` in validation/results/worth_learning.csv" + (f", {src}" if src else "") + "; the tags: `counsel_q:` in "
        "evidence/tables/derivations.csv and docs/phase8b/COUNSEL_MAP.csv). A parameter not in the ranking is new in phase 8b (the "
        "ranking predates it), read by no scenario at the default, or fixed; its value waits for the ranking on phase 8b's canonical "
        "run (pipeline.validation.voi).",
        "",
        "| Question | Tagged | Ranked | Sum of voi_score | Largest (rank) | Not ranked |",
        "|---|---|---|---|---|---|",
    ]
    for r in V.itertuples():
        top = f"`{r.largest}` {r.largest_voi:.4f} ({r.largest_rank})" if r.largest else ""
        out.append(f"| {r.question} | {r.tagged} | {r.ranked} | {r.voi_sum:.4f} | {top} | {r.unranked} |")
    out += ["", "**(b) How far the headline moves between each question's readings: which counsel questions are worth paying for first**", ""]
    f = ROOT / "runs" / run / "counsel_spread8b.csv"
    if not f.exists():
        return out + [WAITS.format("counsel_spread8b.csv")]
    S = pd.read_csv(f)
    out += [
        "Each reading is a model setting (docs/phase8b/counsel_readings.yaml: a switch, or the tagged parameters held at the end of "
        "their range the reading points to), run on the canonical run's draws at the lead slice. The spread is the difference "
        "between the readings' medians of the S. 4281 pair's relative delay on installed compute (months); the paired spread is the "
        "median over the draws of each draw's largest less smallest value. Ranked by the larger of the two regimes' spreads at 16 "
        "quarters. A question's base is the setting its parameters are read under (default: C-B-fast for every ally).",
        "",
        "| Rank | Question | Base | Hold: spread 8 / 16 / 28 q | Fold: spread 8 / 16 / 28 q | Paired spread, 16 q (hold / fold) | Readings (low -> high, 16 q, hold) |",
        "|---|---|---|---|---|---|---|",
    ]
    for q, g in S.groupby("question", sort=False):
        at = {(r.regime, r.q_since_cut): r for r in g.itertuples()}
        cell = " / ".join
        hold3, fold3 = (cell(f"{at[reg, k].spread:.2f}" if (reg, k) in at else "" for k in QS) for reg in ("hold", "fold"))
        h, fo = g[(g.regime == "hold") & (g.q_since_cut == 16)], g[(g.regime == "fold") & (g.q_since_cut == 16)]
        rd = f"{h.low_reading.iloc[0]} ({h.median_low.iloc[0]:.1f}) -> {h.high_reading.iloc[0]} ({h.median_high.iloc[0]:.1f})" if len(h) else ""
        if len(h) and not h.moves_a_setting.iloc[0]:
            rd = "its readings move no setting in the model"
        out.append(
            f"| {g['rank'].iloc[0]} | {q} | {_base(g.base.iloc[0])} | {hold3} | {fold3} | "
            f"{(f'{h.paired_spread_p50.iloc[0]:.2f}' if len(h) else '')} / {(f'{fo.paired_spread_p50.iloc[0]:.2f}' if len(fo) else '')} | {rd} |"
        )
    return out


# --- the rest ------------------------------------------------------------------------------------------------------------------


def research_targets() -> list[str]:
    """The status's research-targets section."""
    T = pd.read_csv(PHASE8B / "research_targets.csv", dtype=str, keep_default_na=False)
    out = [
        "",
        "## Research targets",
        "",
        f"{len(T)} grade-D placeholders to measure (docs/phase8b/research_targets.csv):",
        "",
        "| Target | Parameter | Now | What to measure |",
        "|---|---|---|---|",
    ]
    return out + [f"| {r.target_id} | `{r.parameter}` | {r.current} | {' '.join(r.what_to_measure.split())} |" for r in T.itertuples()]


def merge_questions() -> list[dict]:
    """docs/phase8b/questions/*.yaml (each block's) merged into docs/phase8b/questions.yaml, each with its block."""
    qs = []
    for f in sorted((PHASE8B / "questions").glob("*.yaml")):
        for x in yaml.safe_load(f.read_text()) or []:
            qs.append(dict(block=f.stem, **x))
    head = (
        "# Questions for Quinn from phase 8b: genuine judgement calls the phase 8b prompt does not settle. Generated by\n"
        "# pipeline.reports.phase8b_status from each block's file under docs/phase8b/questions/ (the source); PHASE8B_STATUS.md lists them.\n"
    )
    (PHASE8B / "questions.yaml").write_text(head + yaml.safe_dump({"questions": qs}, sort_keys=False, width=140, allow_unicode=True))
    return qs


def main() -> None:
    """Write PHASE8B_STATUS.md."""
    items = yaml.safe_load((PHASE8B / "items.yaml").read_text())["items"]
    qs = merge_questions()
    run = canonical()
    lines = [
        "# Phase 8b status",
        "",
        f"Generated by `python -m pipeline.reports.phase8b_status` ({provenance()}). The work asked for in "
        "`docs/prompts/TOY_MODEL_PHASE8B_Q8.md` (adopting Q8, the close read of S. 4281); the readings taken where the prompt needed "
        "one are in `docs/phase8b/readings/`.",
        "",
        "## Every numbered item",
        "",
        "| Item | What was asked | Status | Where, or why not |",
        "|---|---|---|---|",
    ]
    lines += [f"| {it['id']} | {it['title']} | {it['status']} | {' '.join(str(it.get('note', '')).split())} |" for it in items]
    lines += headline_section(run)
    lines += chain_section()
    lines += voi_section(run)
    lines += research_targets()
    oi = PHASE8B / "open_items.yaml"
    if oi.exists():
        lines += ["", "## Open items", ""] + [f"- **{x['title']}** {' '.join(x['text'].split())}" for x in yaml.safe_load(oi.read_text())["items"]]
    open_q = [x for x in qs if x.get("status", "open") != "closed"]
    lines += ["", "## Questions for Quinn", ""]
    lines += [f"{i}. **{x['title']}** {' '.join(x['text'].split())} (block {x['block']})" for i, x in enumerate(open_q, 1)] or ["None."]
    closed = [x for x in qs if x.get("status") == "closed"]
    if closed:
        lines += ["", "**Decided during the phase** (asked by a block, settled by the lead; the answer is the record):", ""]
        lines += [f"- **{x['title']}** {' '.join(str(x.get('answer', '')).split())} (block {x['block']})" for x in closed]
    (ROOT / "PHASE8B_STATUS.md").write_text("\n".join(lines) + "\n")
    print(
        f"PHASE8B_STATUS.md: {len(items)} items, {len(open_q)} open questions ({len(closed)} closed); canonical run {run}"
        f"{'' if is_phase8b(run) else ' (not phase 8b: its sections wait)'}"
    )


if __name__ == "__main__":
    main()
