"""The gap list, ranked by value of information for the analysis plan's decisions, generated from the evidence database.

Writes docs/GAP_LIST.md and docs/gap_list.csv.

1. Parameters: every learnable parameter with a value of information above the noise floor (pipeline.validation.voi: the mean, over
   the plan's decisions, of its EVPPI as a share of the decision's EVPI; for a member of china_soften, with the group's common
   factor held fixed), ranked, with what supports it now (method, evidence rows, grade) and its variance share beside it. A row is a
   gap when no evidence row supports it, or its grade is D or none, or the row calls itself a placeholder. The sampler's copula
   machinery and the event draws are not learnable and are not ranked (section 4). A row the canonical run's config draws but does
   not read, or draws at another row's quantile, scores zero and is kept in the csv with why (column not_scored), not ranked.
2. Decisions: each decision's EVPI and the parameters that would settle it.
3. Areas: the group value of information of the model's main blocks (interactions within a block count), against the Sobol
   total-order indices of the canonical run, with where the two disagree and why.
4. Structural: the sampler's factors and correlations, and each copula group's signal attributed to its members.
5. Evidence: sources without an archived copy, quotes the re-check could not find, the audit's major errors.
6. Structure: open modelling questions (not ranked).

Usage: python -m pipeline.reports.gap_list [--grid-run ID [--pending]] [--out PATH]

Grid mode (D-RS-DOCS-01): with --grid-run, or when the canonical run is a grid run, the stamp names the grid run (pending canonical
until it is registered), section 3's Sobol cross-check says it is not computed for a grid run, and section 6 adds one row per
validation/restructure/docs/OPEN_ITEMS.csv item (pipeline.reports.grid_docs). --out writes the document there and gap_list.csv beside it.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import yaml

from .stamp import provenance

ROOT = Path(__file__).resolve().parents[2]
ALL = "all (mean of claims and policy)"  # pipeline.validation.voi: the compound decisions' mean, the ranking's measure
STRUCTURAL = [
    (
        "Rest of the fleet: scanner uptime fade not node-scaled",
        "Whether the rest's uptime loss should scale with node; it decides whether the rest's cost is about 60% or much lower.",
        "phase-6 draft, question 1 (archive/recovered_scratchpad/43544470-ca20-4d43-a359-2d5b210f8d7c/p6status.md)",
    ),
    (
        "Process tools keep node_x",
        "Yield curves (Q2) cover scanners only; etch, TSV, bonders and other HBM tools still use the node_x rule.",
        "phase-6 draft, question 2",
    ),
    (
        "Q1's centrals as modes or medians",
        "R2's independent triangular draws raised the headline by about 2.7 months at 16q; the reading of Q1's centrals decides it.",
        "phase-6 draft, question 3",
    ),
    (
        "Bonder donor reach under decision 7",
        "B21's donor reach for bonders (0 | 0.1 | 0.3) makes bonders bind in 53% of draws under full priority.",
        "phase-6 draft, question 4",
    ),
    ("Fold against hold under late certification", "The fold now sits slightly above hold (+0.1 months at 16q) after decision 9.", "phase-6 draft, question 5"),
    (
        "SMIC etch diversion in place",
        "The SMIC backtest cannot test the etch channel without a row for stockpiled US tools moved between lines.",
        "phase-6 draft, question 6",
    ),
    (
        "fleet.logic.ai_hbm_share narrower than the grade-C rule",
        "Built at 0.3 | 0.45 | 0.65; the rule gives about 0.2 | 0.45 | 0.7; all of R1's headline effect runs through it.",
        "phase-6 draft, question 7",
    ),
    (
        "Uniform draws put medians at range midpoints",
        "Where a central sits off the midpoint (e.g. the AI share of advanced-fab litho), the ensemble's median differs from the central.",
        "validation/results/reconciliation.csv",
    ),
    (
        "Phase-4 robustness specifications cut from 47 to 29",
        "30 earlier variants are absent from the robustness set without a logged reason.",
        "analysis_plan/deviations.yaml, D110",
    ),
    (
        "West magnet response rows behind the v2 states' zero median",
        "The v2 states' West months (lane B1) have median 0 mostly because partial depths meet the West block's slack: S4_policed q16 mean 0.45 / median 0 as run; redesign off 0.82 / 0.17; all response rows off 1.50 / 0.70; every key at depth 1 2.68 / 2.25. The rows behind it are weak: west.dy_magnet.design_out C (west.nd_magnet.design_out copied from it, C), west.<j>.outbid ungraded (judgement, none), west.dy_magnet.china_share D.",
        "analysis_plan/decisions.yaml D-RS-B1-08; validation/restructure/CHECK_b1.csv (checker)",
    ),
    (
        "v2 state inputs with no West input",
        "Unmapped v2 blocks (antimony, Ann. 57, industrial diamond, US/JP/TW graphite and Ann. 58, US magnets_defence, US Dy/Tb for US magnet makers, JP yttrium, KR magnets), several deep (S4_policed US graphite 0.685, magnets_defence 0.807, JP yttrium 0.823, KR magnets 0.488): every B1 West cell is a lower bound.",
        "analysis_plan/decisions.yaml D-RS-B1-01, D-RS-B1-08; validation/results/restructure_b1/b1_blocks_info.csv",
    ),
]


NEAREST = ROOT / "docs" / "phase7" / "nearest_evidence.csv"  # param, nearest_evidence_ids, why_not_enough (for judgements without evidence)


def judgements_top40(P) -> list[str]:
    """The 40 learnable parameters set by judgement with the largest value of information, each with its nearest
    evidence and why that evidence does not suffice to compute the values: from the derivation (its evidence ids and reason) or,
    where the derivation names no evidence, from docs/phase7/nearest_evidence.csv."""
    import pandas as pd

    J = P[P.method == "judgement"].head(40)
    near = pd.read_csv(NEAREST, dtype=str, keep_default_na=False).set_index("param") if NEAREST.exists() else pd.DataFrame()
    out = [
        "",
        "### The 40 judgements with the largest value of information: their nearest evidence, and why it does not suffice",
        "",
        f"The {len(J)} learnable parameters set by judgement with the largest value of information ({int((P.head(40).method == 'judgement').sum())} "
        f"of the 40 largest overall are judgements; {int((P.method == 'judgement').sum())} judgements are above noise in all), each with the "
        "evidence nearest to it and why that evidence does not give its values (TOY_MODEL_PHASE7.md B.4).",
        "",
        "| Rank | Parameter | Value of information | Nearest evidence | Why it does not suffice |",
        "|---|---|---|---|---|",
    ]
    missing = []
    for r in J.itertuples():
        ev, why = r.evidence_ids, " ".join(str(getattr(r, "reason", "")).split())
        if not ev and r.param in near.index:
            ev, why = near.loc[r.param, "nearest_evidence_ids"], near.loc[r.param, "why_not_enough"]
        if not ev:
            missing.append(r.param)
        out.append(f"| {int(r.rank_voi)} | `{r.param}` | {100 * r.voi_score:.1f}% | {ev.replace(';', ', ') or '**none named**'} | {why[:400]} |")
    if missing:
        out += ["", f"**{len(missing)} of them name no evidence yet:** " + ", ".join(f"`{m}`" for m in missing) + "."]
    return out


def run_config(run: list[str]) -> dict:
    """The canonical run's own config (runs/<id>/config.yaml), else the current configs/toy.yaml."""
    p = ROOT / "runs" / run[0] / "config.yaml" if run else None
    return yaml.safe_load(open(p if p is not None and p.exists() else ROOT / "configs" / "toy.yaml"))


def not_scored(cfg: dict, params) -> list[str]:
    """Per row of `params`, why it is not ranked: unread under the config (pipeline.reports.unread.unread_rows), or
    scored with the anchor it is drawn with (tied_to; D228); "" for a ranked row."""
    from .unread import tied_to, tied_why, unread_rows

    params = list(params)
    from model.core import unread_label  # D-RS-AL-01b: "not read by compute or months" for a row that sets a reported line only

    why = {k: f"{unread_label(v)}: {v}" for k, v in unread_rows(cfg, params).items()}
    why.update({k: tied_why(a) for k, a in tied_to(cfg, params).items() if k not in why})
    return [why.get(p, "") for p in params]


def main(argv: list[str] | None = None, grid=None) -> None:
    """Write docs/GAP_LIST.md and docs/gap_list.csv (in grid mode, from a grid run with the p6 run's value of information)."""
    import argparse
    from . import grid_docs

    ap = argparse.ArgumentParser(description="write docs/GAP_LIST.md and docs/gap_list.csv")
    ap.add_argument("--grid-run")
    ap.add_argument("--pending", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if grid is None and grid_docs.is_grid(a.grid_run):
        grid = grid_docs.load(a.grid_run, a.pending)
    out = Path(a.out) if a.out else ROOT / "docs" / "GAP_LIST.md"
    out_csv = out.with_name("gap_list.csv") if a.out else ROOT / "docs" / "gap_list.csv"
    voi_run = grid_docs.voi_run() if grid is not None else None
    # D-RS-DOCS-01a: in grid mode each of sections 1-4 opens with this banner
    ban = ["", f"*Pre-restructure: computed on the p6 run {voi_run}, not recomputed for the grid run {grid.run_id}.*", ""] if grid is not None else [""]
    con = duckdb.connect(str(ROOT / "evidence" / "match.duckdb"), read_only=True)
    q = lambda sql: con.execute(sql).df()
    P = q("""SELECT w.* EXCLUDE (grade, method, traceable, kind), p.grade, p.unit_text, p.description, p.copula_group,
                    d.method, d.evidence_ids, d.traceable, d.reason
             FROM worth_learning w JOIN parameters p ON p.param_id = w.param AND p.context = 'main' JOIN derivations d ON d.param_id = w.param
             ORDER BY w.voi_score DESC""")
    run = [grid.run_id] if grid is not None else q("SELECT run_id FROM canonical_run").run_id.tolist()
    # a row the run's config does not read, or draws at an anchor's quantile, scores zero and stays in the csv marked
    P["not_scored"] = not_scored(run_config(run), P.param)
    P.loc[P.not_scored != "", "voi_score"] = 0.0
    P = P[(P.voi_score > 0) | (P.not_scored != "")].sort_values("voi_score", ascending=False, kind="stable").reset_index(drop=True)
    placeholder = P.description.str.contains("placeholder", case=False, na=False)
    P["gap"] = ((~P.traceable.astype(bool)) | P.grade.isin(["D", "none", ""]) | placeholder) & (P.not_scored == "")
    P["why_gap"] = [
        "; ".join(x for x, c in (("no evidence row", not t), (f"grade {g or 'none'}", g in ("D", "none", "")), ("placeholder", ph)) if c)
        for t, g, ph in zip(P.traceable.astype(bool), P.grade, placeholder)
    ]
    D = q("SELECT * FROM voi_decisions")
    if "share_ranked" in D:  # the ranking's own per-decision values (a china_soften member's, with its factor held fixed)
        D["share_of_evpi"], D["above_noise"] = D.share_ranked, D.above_noise_ranked.astype(bool)
    G = q('SELECT "group", members, decision, model, share_of_evpi, floor_share FROM voi_groups')
    S = q("SELECT * FROM voi_structural")
    arch = q("SELECT access_status, count(*) AS n FROM archive GROUP BY access_status ORDER BY n DESC, access_status")
    qc = q("SELECT status, count(*) AS n FROM quote_checks GROUP BY status ORDER BY n DESC, status")
    major = q("SELECT audit_id, evidence_id, stratum, finding FROM audit_verdicts WHERE verdict = 'major error'")
    unver = q("SELECT audit_id, evidence_id, stratum FROM audit_verdicts WHERE verdict = 'unverifiable'")
    views = set(q("SELECT table_name FROM information_schema.tables WHERE table_type = 'VIEW'").table_name)
    sob = (
        con.execute("SELECT output, param, S1, ST, ST_conf FROM p6_sobol WHERE run_id = ?", run).df() if run and "p6_sobol" in views and grid is None else None
    )
    W = q("SELECT param, rank_voi, block FROM worth_learning")
    con.close()
    common = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))["stochastic"].get("common") or {}
    P["copula_group"] = P.copula_group.fillna("")
    out.parent.mkdir(parents=True, exist_ok=True)
    P.to_csv(out_csv, index=False)
    marked, P = P[P.not_scored != ""], P[P.not_scored == ""]
    gaps = P[P.gap]
    pct = lambda x: f"{100 * x:.1f}%"
    lines = (
        [
            "# Gap list",
            "",
            (
                f"Generated by `python -m pipeline.reports.gap_list` from the evidence database and the grid run's own files {grid.stamp}. Do not "
                f"edit by hand. Sections 1-4 (value of information, variance shares, block values) are the evidence database's own, computed "
                f"on the p6 run {voi_run} before the restructure and not recomputed for the grid run; section 6 adds the freeze's open "
                "items."
                if grid is not None
                else f"Generated by `python -m pipeline.reports.gap_list` from the evidence database ({provenance()}). Do not edit by hand."
            ),
            "",
            "## 1. Learnable parameters, ranked by value of information for the plan's decisions",
        ]
        + ban
        + [
            "A parameter's value of information is the share of the expected loss that learning it would remove from the analysis plan's "
            "decisions, as a share of what learning everything would remove (EVPPI / EVPI): the claim assertions taken together (each size "
            "claim at 16 quarters for the reported pairs and thresholds, a false assertion costing nine times a missed one) and the policy "
            "choice (S. 4281 or no bill), each counted above its permutation noise floor, averaged (`analysis_plan/analysis_plan.yaml`, "
            "decisions). A member of the copula group china_soften (the Chinese response rows, drawn together through one common factor) is "
            "ranked on its value with the group's common factor held fixed: what learning it would add once the factor's draw is known "
            "(conditional EVPPI, phase 8, Q96; `measure` in `docs/gap_list.csv`); the factor's own value is in section 4. The variance share (the first-order index the "
            "reorganisation called EVPPI) is beside it; the indices overlap (under the copula each member of a group picks up the "
            "group's common factor), so they do not sum to 1 and none is a share of a whole (FIX-059). Only learnable quantities are ranked: the sampler's copula factors and correlations and "
            "the event draws are not facts about the world (section 4).",
            "",
            f"{len(P)} learnable parameters have a value of information above noise; {len(gaps)} of them are gaps (no evidence row, grade D or "
            "none, or a placeholder)."
            + (
                f" {len(marked)} rows the run's config draws but does not read, or draws at another row's quantile, score zero and are "
                "marked in `docs/gap_list.csv` (column not_scored), not ranked."
                if len(marked)
                else ""
            )
            + " The top 40 gaps (all of them in `docs/gap_list.csv`):",
            "",
            "| Rank | Parameter | Value of information | Variance share | Grade | Method | Why a gap | Block | Copula group |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
    )
    for r in gaps.head(40).itertuples():
        lines.append(
            f"| {int(r.rank_voi)} | `{r.param}` | {pct(r.voi_score)} | {pct(r.variance_share) if r.variance_share == r.variance_share else ''} | "
            f"{r.grade or 'none'} | {r.method} | {r.why_gap} | {r.block} | {r.copula_group} |"
        )
    lines += judgements_top40(P)
    lines += (
        [
            "",
            "## 2. Decisions",
        ]
        + ban
        + [
            "The ranking takes the decisions together: the claim assertions as one compound decision (their losses add) and the "
            "policy choice as another (months, summed over the pairs); a parameter's value of information is the mean of its shares of the "
            "two. The single decisions:",
            "",
            "| Decision | EVPI | The three learnable parameters that would settle most of it (EVPPI / EVPI) |",
            "|---|---|---|",
        ]
    )
    for dname, g in D[(D.kind == "learnable") & D.above_noise].groupby("decision", sort=False):
        top = g.sort_values("share_of_evpi", ascending=False).head(3)
        lines.append(f"| {dname} | {g.evpi.iloc[0]:.3g} | " + "; ".join(f"`{x.param}` {pct(x.share_of_evpi)}" for x in top.itertuples()) + " |")
    lines += (
        [
            "",
            "## 3. Areas: the main blocks, and the Sobol cross-check",
        ]
        + ban
        + [
            "Each block's parameters together, as the mean share of the two compound decisions' EVPI they would remove: additive splines, "
            "and gradient boosting as a check on interactions inside the block, each beside its noise floor (the same estimator with the "
            "block's rows permuted together, their joint distribution kept and their link to the outcome broken):",
            "",
            "| Block | Members | Additive | Its floor | Boosting | Its floor |",
            "|---|---|---|---|---|---|",
        ]
    )
    B = G[G.group.str.startswith("block: ") & (G.decision == ALL)]
    BW = B.pivot_table(index=["group", "members"], columns="model", values=["share_of_evpi", "floor_share"]).reset_index()
    BW.columns = ["group", "members"] + [f"{a}_{b}" for a, b in BW.columns[2:]]
    BW = BW.sort_values("share_of_evpi_additive", ascending=False)
    for r in BW.itertuples():
        lines.append(
            f"| {r.group[7:]} | {int(r.members)} | {pct(r.share_of_evpi_additive)} | {pct(r.floor_share_additive)} | "
            f"{pct(r.share_of_evpi_boosting)} | {pct(r.floor_share_boosting)} |"
        )
    # what the boosting check says, block by block: its value above its own floor, against the additive value
    BW["excess"] = BW.share_of_evpi_boosting - BW.floor_share_boosting
    beyond = [
        f"{r.group[7:]} ({pct(r.excess)} above its floor, against {pct(r.share_of_evpi_additive)} additive)"
        for r in BW.itertuples()
        if r.excess > r.share_of_evpi_additive
    ]
    noise = [r.group[7:] for r in BW.itertuples() if r.excess <= 0]
    lines += [
        "",
        "The additive values, well above their floors, rank the blocks. Boosting can also catch interactions inside a block; "
        + (
            ("its value above its own floor exceeds the additive value for " + "; ".join(beyond) + ", which points to interactions inside those blocks")
            if beyond
            else "nowhere does its value above its own floor exceed the additive value"
        )
        + ("; for " + ", ".join(noise) + " it does not clear its floor (noise at 1,000 draws)" if noise else "")
        + ". The Sobol indices below are the evidence on interactions across blocks.",
    ]
    if sob is not None and len(sob):
        head = sob.output.iloc[0]
        s = sob[(sob.output == head) & sob.ST.notna()].copy()  # rows the screen lists as no factors have no index
        s["block"] = s.param.map(dict(zip(W.param, W.block))).fillna("(not learnable)")
        rank = dict(zip(W.param, W.rank_voi))
        sb = s.groupby("block").ST.sum().sort_values(ascending=False)
        lines += [
            "",
            f"**Sobol total-order indices** (`runs/{run[0]}/p6_sobol.csv`, *{head}*; {s.param.nunique()} parameters varied uniformly over "
            "their ranges, the rest at their centrals, the outcome averaged over 8, 16 and 24 quarters). First-order indices sum to "
            f"{s.S1.sum():.2f}, total-order to {s.ST.sum():.2f}: most of the variance comes from interactions. Summed by block:",
            "",
            "| Block | Sum of total-order indices | Rank by Sobol | Rank by value of information |",
            "|---|---|---|---|",
        ]
        vrank = {g[7:]: i + 1 for i, g in enumerate(BW.group)}  # by the additive value
        for i, (b, v) in enumerate(sb.items()):
            lines.append(f"| {b} | {v:.2f} | {i + 1} | {vrank.get(b, '')} |")
        lines += [
            "",
            "The ten parameters with the largest total-order index, and their rank by value of information:",
            "",
            "| Parameter | First order | Total order (95% interval) | Value-of-information rank |",
            "|---|---|---|---|",
        ]
        for r in s.sort_values("ST", ascending=False).head(10).itertuples():
            lines.append(f"| `{r.param}` | {r.S1:.3f} | {r.ST:.3f} (±{r.ST_conf:.3f}) | {rank.get(r.param, 'not learnable or below noise')} |")
        lines += [
            "",
            "Where the two disagree, the reasons are the measures' own: the Sobol step varies a few dozen parameters uniformly with the "
            "rest held at their centrals, and averages the outcome over three dates; the value of information uses the full joint ensemble "
            "(PERT and triangular draws, the copulas) at 16 quarters, and counts a parameter only as far as it would change a decision: a "
            "parameter that moves the delay a lot where every decision is already settled (far above or below a claim's threshold) "
            "matters to Sobol and little here; and a single parameter's EVPPI sees only its own first-order effect, while a total-order "
            "index includes its interactions (the block values above count those within a block).",
        ]
    if grid is not None:
        lines += grid_docs.gap_list_sobol(grid)
    lines += (
        [
            "",
            "## 4. Structural: the sampler's own machinery (not learnable)",
        ]
        + ban
        + [
            "Each copula group's factor and correlation are not facts about the world; what they carry is the common movement of the group's "
            "members. Their own value of information, and the group's members' value together, shared out in proportion to the members' own:",
            "",
            "| Copula group | Factor | Correlation | Shared component (held fixed in the ranking) | Members together (attributed) | Largest member shares |",
            "|---|---|---|---|---|---|",
        ]
    )
    for g in common:
        sg = S[S.copula_group == g]
        f = sg[sg.role == "factor"].voi_score.sum()
        c = sg[sg.role == "corr"].voi_score.sum()
        m = sg[sg.role == "member"].sort_values("attributed_group_score", ascending=False)
        sh = sg[sg.role.str.startswith("shared component")].voi_score
        lines.append(
            f"| {g} | {pct(f)} | {pct(c)} | {pct(sh.sum()) if len(sh) else 'not held fixed'} | {pct(m.attributed_group_score.sum())} | "
            + "; ".join(f"`{x.row}` {pct(x.attributed_group_score)}" for x in m.head(3).itertuples())
            + " |"
        )
    lines += ["", "## 5. Evidence", "", "Archived copies of the cited web sources, by status:", "", "| Status | Sources |", "|---|---|"]
    lines += [f"| {r.access_status} | {int(r.n)} |" for r in arch.itertuples()]
    lines += ["", "Quote re-check against the archived text:", "", "| Status | Quotes |", "|---|---|"] + [
        f"| {r.status} | {int(r.n)} |" for r in qc.itertuples()
    ]
    lines += ["", "Major errors found by the independent audit (validation/audit/verdicts.csv; corrected by superseding rows in phase 7, decision 8):", ""]
    lines += [f"- {r.audit_id}, `{r.evidence_id}` (stratum {r.stratum}): {' '.join(str(r.finding).split())[:400]}" for r in major.itertuples()]
    lines += [
        "",
        f"Rows the audit could not verify ({len(unver)}): " + ", ".join(f"`{e}`" for e in unver.evidence_id) + ".",
        "",
        "## 6. Structure (open questions; not ranked)",
        "",
        "| Question | What it decides | Status |",
        "|---|---|---|",
    ]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in STRUCTURAL]
    if grid is not None:
        lines += [f"| {a} | {b} | {c} |" for a, b, c in grid_docs.gap_list_rows(grid)]
    out.write_text("\n".join(lines) + "\n")
    print(f"{len(P)} learnable parameters above noise, {len(gaps)} gaps -> {out}, {out_csv}")


if __name__ == "__main__":
    main()
