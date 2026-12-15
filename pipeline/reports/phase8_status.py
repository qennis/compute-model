"""PHASE8_STATUS.md (phase 8, item 4.6), generated from the evidence database, the run registry and the phase's records.

Every numbered item of docs/prompts/TOY_MODEL_PHASE8.md with its status (docs/phase8/items.yaml); the census rule's major moves (a
one-line note each: docs/phase8/census_major_moves.csv); the headline of the new canonical run with the all-chips stock (stock_all)
beside the frontier-usable outcome in every table, and the robustness verdicts (4.3); the judgement share before (phase 7's last
commit) and now, by method, by grade and weighted by value of information (4.4); the chain of effects from phase 7's canonical run
(4.2); the reallocation question (4.5, docs/phase8/REALLOCATION.md); the open items; the questions for the owner
(docs/phase8/questions.yaml).

Usage: python -m pipeline.reports.phase8_status
"""

from __future__ import annotations

import duckdb
import pandas as pd
import yaml

from .phase7_status import ROOT, SLICES, _git_csv
from .stamp import provenance

PHASE8 = ROOT / "docs" / "phase8"
BEFORE = "d2b2f27"  # phase 7's last commit: the derivations phase 7's canonical run (p6-2c20f5afd7eb) was made from
SERIES = [("relative_installed", "installed compute (frontier-usable stock)"), ("relative_used_trend", "compute in use (trend)")]
ALL_CHIPS = "relative_installed_all"  # the all-chips stock (stock_all) on the same draws, reported beside the frontier-usable one (Q13)


def judgement_share() -> pd.DataFrame:
    """Derivations by method and by grade, before (BEFORE) and now; and the share of the value of information resting on each method."""
    from pipeline.derivations.grades import grade_of

    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False, usecols=["evidence_id", "grade"])
    eg = dict(zip(E.evidence_id, E.grade))
    rows = []
    now = (
        pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False),
        pd.read_csv(ROOT / "evidence" / "tables" / "parameter_rows.csv", dtype=str, keep_default_na=False),
    )
    for when, (der, meta) in (
        ("before (phase 7)", (_git_csv(BEFORE, "evidence/tables/derivations.csv"), _git_csv(BEFORE, "evidence/tables/parameter_rows.csv"))),
        ("now", now),
    ):
        notes = dict(zip(meta.param_id, meta.note))
        der = der.assign(grade=[grade_of(r.method, r.evidence_ids, eg, notes.get(r.param_id, "")) for r in der.itertuples()])
        for by in ("method", "grade"):
            for v, k in der[by].value_counts().items():
                rows.append(dict(when=when, by=by, value=v, rows=int(k), share=k / len(der)))
    w = ROOT / "validation" / "results" / "worth_learning.csv"
    W = pd.read_csv(w) if w.exists() else pd.DataFrame()
    if "voi_score" in W.columns:
        method = dict(zip(now[0].param_id, now[0].method))
        W["method"] = [method.get(p, "") for p in W.param]
        tot = W.voi_score.sum()
        for m, v in W.groupby("method").voi_score.sum().items():
            rows.append(dict(when="now", by="share of the value of information", value=m, rows=int((W.method == m).sum()), share=v / tot if tot else 0.0))
    return pd.DataFrame(rows)


def headline(H: pd.DataFrame, rb: pd.DataFrame, run: str) -> list[str]:
    """4.3: phase 7's headline tables (fade + hold and fade + fold, by reallocation policy, every slice; installed then in use;
    5-95% bands) with the all-chips stock beside the frontier-usable one wherever installed compute is shown; then the robustness
    verdicts."""
    from .phase7_status import headline as h7

    f = lambda r: f"{r.p50:.1f} ({r.p05:.1f} to {r.p95:.1f})"
    has_all = ALL_CHIPS in set(H.series)
    lines = h7(H[H.series != ALL_CHIPS], rb, run)
    if not has_all:
        return lines + ["", f"**The all-chips stock** (`{ALL_CHIPS}`) is not in this run's outputs."]
    H = H[H.regime.isin(["hold", "fold"])]
    pairs = H[["regime", "policy", "allied", "retaliation"]].drop_duplicates()
    pairs = pairs[~pairs.allied.str.contains("NLsolo|JPsolo|allies|noJP|noNL|imposed|p4|reimp|chips|conc", regex=True)]
    out = list(lines)
    beside = [
        "",
        "**Installed compute beside the all-chips stock (Q13: the frontier-usable stock is the headline; the all-chips stock, "
        "`stock_all`, on the same draws)**, lead slice (p central, SMIC defect-limited):",
        "",
        "| Regime | Policy | 8 q, frontier-usable | 8 q, all chips | 16 q, frontier-usable | 16 q, all chips | 28 q, frontier-usable | 28 q, all chips |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for pr in pairs.itertuples():
        sel = (H.p == "central") & (H.smic_op == "defect") & (H.allied == pr.allied) & (H.retaliation == pr.retaliation)
        fu, al = (H[sel & (H.series == s)].set_index("q_since_cut") for s in ("relative_installed", ALL_CHIPS))
        cells = [x for q in (8, 16, 28) for x in (f(fu.loc[q]) if q in fu.index else "", f(al.loc[q]) if q in al.index else "")]
        beside.append(f"| {pr.regime} | {pr.policy} | " + " | ".join(cells) + " |")
    beside += [
        "",
        "**Every slice, 16 quarters: installed compute, frontier-usable / all chips**",
        "",
        "| Regime | Policy | " + " | ".join(f"p {p}, {op}" for p, op in SLICES) + " |",
        "|---|---|" + "---|" * len(SLICES),
    ]
    for pr in pairs.itertuples():
        g = H[(H.q_since_cut == 16) & (H.allied == pr.allied) & (H.retaliation == pr.retaliation)]
        cells = []
        for p, op in SLICES:
            a, b = (g[(g.series == s) & (g.p == p) & (g.smic_op == op)] for s in ("relative_installed", ALL_CHIPS))
            cells.append((f"{a.iloc[0].p50:.1f}" if len(a) else "") + " / " + (f"{b.iloc[0].p50:.1f}" if len(b) else ""))
        beside.append(f"| {pr.regime} | {pr.policy} | " + " | ".join(cells) + " |")
    i = next((k for k, ln in enumerate(out) if ln.startswith("**Robustness**")), len(out))
    return out[:i] + beside + [""] + out[i:]


def chain_section() -> list[str]:
    """4.2: the 16-quarter median after each step of the latest registered phase 8 chain (every paired change:
    docs/phase8/CHAIN_OF_EFFECTS.md)."""
    R = pd.read_csv(ROOT / "evidence" / "tables" / "runs.csv", dtype=str, keep_default_na=False)
    R = R[R.role == "phase 8 chain of effects"]
    if not len(R):
        return ["", "## The chain of effects from phase 7's canonical run (4.2)", "", "No phase 8 chain run is registered yet."]
    run = R.run_id.iloc[-1]
    C = pd.read_csv(ROOT / "runs" / run / "chain8.csv")
    steps = list(dict.fromkeys(C.step))
    lv = C[(C.part == "level") & (C.q_since_cut == 16)]
    out = [
        "",
        f"## The chain of effects from phase 7's canonical run (4.2; run `{run}`)",
        "",
        "One step for the census rule, one for the range-rule reconciliation, one per answer that changes values or structure, on the "
        "same 1,000 draws (lead slice). The 16-quarter median of the relative delay after each step, months (every paired change, and "
        "where the chain starts and ends: docs/phase8/CHAIN_OF_EFFECTS.md):",
        "",
    ]
    for s, label in SERIES:
        g = lv[lv.series == s]
        out += [f"**{label.capitalize()}**", "", "| Pair | " + " | ".join(steps) + " |", "|---|" + "---|" * len(steps)]
        for (a, r_), x in g.groupby(["allied", "retaliation"], sort=False):
            x = x.set_index("step")
            out.append(f"| {a}, {r_} | " + " | ".join(f"{x.loc[st, 'p50']:.2f}" if st in x.index else "" for st in steps) + " |")
        out.append("")
    return out


def main() -> None:
    """Write PHASE8_STATUS.md."""
    items = yaml.safe_load((PHASE8 / "items.yaml").read_text())["items"]
    qf = PHASE8 / "questions.yaml"
    qs = (yaml.safe_load(qf.read_text()) or {}).get("questions") or [] if qf.exists() else []
    con = duckdb.connect(str(ROOT / "evidence" / "match.duckdb"), read_only=True)
    q = lambda sql, *a: con.execute(sql, list(a)).df()
    run = q("SELECT run_id FROM canonical_run").run_id.tolist()
    H = q("SELECT * FROM headline_grid6 WHERE run_id = ?", run[0]) if run else pd.DataFrame()
    rb = (
        q(
            """SELECT claim, any_value(verdict) AS verdict, min(share) AS min_share, count(DISTINCT spec) AS specs FROM robustness
              WHERE run_id = ? AND condition = 'all draws' GROUP BY claim""",
            run[0],
        )
        if run
        else pd.DataFrame()
    )
    con.close()
    pct = lambda x: f"{100 * x:.1f}%"
    lines = [
        "# Phase 8 status",
        "",
        f"Generated by `python -m pipeline.reports.phase8_status` ({provenance()}). The work asked for in "
        "`docs/prompts/TOY_MODEL_PHASE8.md` (resolving phase 7's 100 questions); the readings taken where an answer needed one are "
        "in `docs/phase8/READINGS.md`.",
        "",
        "## Every numbered item",
        "",
        "| Item | What was asked | Status | Where, or why not |",
        "|---|---|---|---|",
    ]
    lines += [f"| {it['id']} | {it['title']} | {it['status']} | {' '.join(str(it.get('note', '')).split())} |" for it in items]
    mm = PHASE8 / "census_major_moves.csv"
    if mm.exists():
        M = pd.read_csv(mm, dtype=str, keep_default_na=False)
        lines += ["", "## Major census errors that moved a central by more than 25% (section 1, point 5)", ""]
        lines += [f"- `{r.param}` ({r.evidence_id}): {r.before} -> {r.after} (central moved {r.central_move_pct}%)." for r in M.itertuples()]
    if len(H):
        lines += headline(H, rb, run[0])
    J = judgement_share()
    lines += ["", "## Judgement share, before and after (4.4)", "", "| When | By | Value | Rows | Share |", "|---|---|---|---|---|"]
    lines += [f"| {r.when} | {r.by} | {r.value} | {r.rows} | {pct(r.share)} |" for r in J.itertuples()]
    lines += chain_section()
    rea = PHASE8 / "REALLOCATION.md"
    lines += [
        "",
        "## The reallocation question (4.5)",
        "",
        (
            "The evidence behind each reallocation channel and its grade, the reallocation block's conditional value of information, and "
            "the list for a research brief are in `docs/phase8/REALLOCATION.md` (generated). The policy stays a reported slice, not a "
            "probability."
        )
        if rea.exists()
        else "docs/phase8/REALLOCATION.md has not been generated.",
    ]
    oi = PHASE8 / "open_items.yaml"
    if oi.exists():
        lines += ["", "## Open items", ""] + [f"- **{x['title']}** {' '.join(x['text'].split())}" for x in yaml.safe_load(oi.read_text())["items"]]
    lines += ["", "## Questions for Quinn", ""]
    lines += [f"{i}. **{x['title']}** {' '.join(x['text'].split())}" for i, x in enumerate(qs, 1)] or ["None."]
    (ROOT / "PHASE8_STATUS.md").write_text("\n".join(lines) + "\n")
    print(f"PHASE8_STATUS.md: {len(items)} items, {len(qs)} questions")


if __name__ == "__main__":
    main()
