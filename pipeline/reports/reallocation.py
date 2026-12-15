"""The reallocation question (docs/prompts/TOY_MODEL_PHASE8.md section 4.5), generated from the evidence database.

Writes docs/phase8/REALLOCATION.md and docs/phase8/reallocation_channels.csv.

Reallocation (China moving tools, parts, consumables, service and product mix from the rest of its fleet to the AI fabs) decides the
headline: the policy is a reported slice (none, mix, floor, full priority), never drawn as a probability. The report gives:

1. the headline by policy (the canonical run's lead slice), so the stake is on the page;
2. every reallocation channel (the parameters of the model's reallocation block, pipeline.validation.voi.BLOCKS: realloc.*, the idle
   pools and the fleet split the reallocation reads) with the evidence that sets its range now: each evidence id, what it says, its
   grade, and whether a later row supersedes it; the parameter's grade and method; its value of information (the ranking measure);
3. the value of information of the reallocation block as a group, and of the channels alone, with china_soften's common factor held
   fixed (EVPPI(block, shared component) - EVPPI(shared component)) beside the unconditional group value, each with its
   noise floor; per compound decision and per decision;
4. what would most narrow China's likely reallocation policy, as input to a research brief: the list's text is kept in
   docs/phase8/reallocation_brief_inputs.yaml (edit there); each item gets, from the database, the value of information of the
   parameters it would narrow, their grades, and the open questions (evidence/tables/open_questions.csv) it answers.

Usage: python -m pipeline.reports.reallocation
"""

from __future__ import annotations

import fnmatch
from pathlib import Path

import duckdb
import pandas as pd
import yaml

from pipeline.validation.voi import CHANNELS, block_of

from .stamp import provenance

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "phase8"
INPUTS = OUT / "reallocation_brief_inputs.yaml"
BLOCK = "reallocation"
ALL = "all (mean of claims and policy)"
SHOWN = 4  # evidence rows described per parameter; the rest are listed by id
CHANNEL_OF = [  # pattern -> the channel a parameter belongs to (first match wins)
    ("realloc.intensity", "policy"),
    ("realloc.rest_floor", "policy"),
    ("realloc.mix.*", "mix (the AI fabs' other products make way)"),
    ("realloc.parts.*", "parts (harvested from the rest's running tools)"),
    ("realloc.consumables.*", "consumables (priority allocation)"),
    ("realloc.tools.*", "whole tools (moved and requalified)"),
    ("realloc.service.*", "service (servicers redirected)"),
    ("idle.*", "donor pools: idle tools"),
    ("fleet.rest.headroom", "donor pools: the rest's spare capacity"),
    ("fleet.*", "the AI subfleet (fleet split, inflow, qualification)"),
]
POLICIES = [
    ("M", "none"),
    ("M-mix", "mix: the AI fabs' other products make way"),
    ("M-floor", "floor: full priority down to a floor on the rest's output"),
    ("M-full", "full priority"),
]


def channel_of(name: str) -> str:
    """The reallocation channel a parameter name belongs to ("other" when none)."""
    return next((c for pat, c in CHANNEL_OF if fnmatch.fnmatchcase(name, pat)), "other")


def says(r) -> str:
    """What an evidence row says, in a line: its quantity, its values and the start of its quote (or note)."""
    g = lambda k: "" if r[k] is None or r[k] != r[k] else str(r[k])  # r is a row (pandas Series): read fields by key
    what = " ".join((g("quantity") or g("item")).split())
    quote = g("quote_en") if g("quote_en").strip().lower().rstrip(".") not in ("", "same", "(english original)") else g("quote")
    text = " ".join((quote or g("notes")).split())
    out = f"{what}: {g('value_text')}" if g("value_text") else what
    if text:
        out += f" ({text[:150]}{'...' if len(text) > 150 else ''})"
    return out.replace("|", "/")


def pct(x: float) -> str:
    """A share as a percentage with one decimal."""
    return f"{100 * x:.1f}%"


def load(con) -> dict:
    """The tables the reallocation report reads from the evidence database."""
    q = lambda sql, *a: con.execute(sql, list(a)).df()
    run = q("SELECT run_id FROM canonical_run").run_id.iloc[0]
    W = q("SELECT * FROM worth_learning")
    P = q("""SELECT p.name AS param, p.grade, p.description, p.distribution, d.method, d.evidence_ids, d.value_low, d.value_central, d.value_high, d.reason
             FROM parameters p JOIN derivations d ON d.param_id = p.name WHERE p.context = 'main'""")
    E = q("""SELECT evidence_id, grade, item, quantity, value_text, quote_en, quote, notes, json_extract_string(legacy_fields, '$.supersedes') AS supersedes
             FROM evidence""")
    G = q("SELECT * FROM voi_groups WHERE model = 'additive'")
    tables = set(q("SELECT table_name FROM information_schema.tables").table_name)
    GC = q("SELECT * FROM voi_groups_conditional") if "voi_groups_conditional" in tables else pd.DataFrame()
    if "given" in GC:  # one row per held factor (china_soften, west_adjust; D201); this report is china_soften's
        GC = GC[GC.given == "the factor of china_soften"]
    SC = q("SELECT * FROM voi_conditional WHERE role = 'shared component'") if "voi_conditional" in tables else pd.DataFrame()
    H = q(
        """SELECT allied, retaliation, p05, p50, p95 FROM headline_summary
             WHERE run_id = ? AND slice = 'p-central_op-defect' AND series = 'relative_installed' AND q_since_cut = 16""",
        run,
    )
    OQ = q("SELECT question_id, question, params FROM open_questions")
    EVPI = dict(q("SELECT DISTINCT decision, evpi FROM voi_decisions").itertuples(index=False, name=None))
    return dict(run=run, W=W, P=P, E=E, G=G, GC=GC, SC=SC, H=H, OQ=OQ, EVPI=EVPI)


def channels_table(d: dict) -> pd.DataFrame:
    """The reallocation block's parameters with their channel, value of information and rank."""
    P, W = d["P"], d["W"].set_index("param")
    T = P[P.param.map(block_of) == BLOCK].copy()
    T["channel"] = T.param.map(channel_of)
    T["voi_score"] = T.param.map(W.voi_score).fillna(0.0)
    T["rank_voi"] = T.param.map(W.rank_voi)
    order = {c: i for i, (_, c) in enumerate(CHANNEL_OF)}
    return T.assign(o=T.channel.map(order)).sort_values(["o", "voi_score"], ascending=[True, False]).drop(columns="o").reset_index(drop=True)


def evidence_lines(ids: str, E: pd.DataFrame) -> list[str]:
    """Each cited evidence id with its grade, what it says, and the row superseding it if there is one."""
    by_id = E.set_index("evidence_id")
    later = E[E.supersedes.fillna("") != ""].set_index("supersedes").evidence_id
    out = []
    ids_ = [x.strip() for x in str(ids).split(";") if x.strip()]
    for i in ids_[:SHOWN]:
        if i not in by_id.index:
            out.append(f"`{i}` (not in the evidence table)")
            continue
        r = by_id.loc[i]
        sup = f"; superseded by `{later[i]}`" if i in later.index else ""
        out.append(f"`{i}` (grade {r.grade or 'none'}{sup}): {says(r)}")
    if len(ids_) > SHOWN:
        out.append(f"and {len(ids_) - SHOWN} more: " + ", ".join(f"`{i}`" for i in ids_[SHOWN:]))
    return out


def group_rows(d: dict) -> list[str]:
    """Table rows of the block's and the channels' grouped value of information."""
    G, GC = d["G"], d["GC"]
    rows = []
    for name, label in ((f"block: {BLOCK}", "the reallocation block (realloc.*, idle.*, fleet.*)"), (CHANNELS, "the channels alone (realloc.*)")):
        g, c = G[G.group == name], (GC[GC.group == name] if len(GC) else GC)
        if g.empty:
            continue
        val = lambda T, dec, col: float(T[T.decision == dec][col].iloc[0]) if len(T) and (T.decision == dec).any() else float("nan")
        for dec, lab in ((ALL, "mean of the two (the ranking's measure)"), ("claims", "claim assertions"), ("policy", "policy choice")):
            rows.append(
                f"| {label} | {int(g.members.iloc[0])} | {lab} | {pct(val(g, dec, 'share_of_evpi'))} | {pct(val(g, dec, 'floor_share'))} | "
                f"{pct(val(c, dec, 'share_of_evpi'))} | {pct(val(c, dec, 'floor_share'))} |"
            )
    return rows


def per_decision(d: dict) -> list[str]:
    """Table rows of the block's value of information per decision."""
    G, GC = d["G"], d["GC"]
    name = f"block: {BLOCK}"
    g = G[(G.group == name) & ~G.decision.isin([ALL, "claims", "policy"])].set_index("decision")
    c = GC[(GC.group == name)].set_index("decision") if len(GC) else pd.DataFrame()
    out = []
    for dec, r in g.iterrows():
        cs = c.loc[dec, "share_of_evpi"] if dec in c.index else float("nan")
        cf = c.loc[dec, "floor_share"] if dec in c.index else float("nan")
        out.append(f"| {dec} | {d['EVPI'].get(dec, float('nan')):.3g} | {pct(r.share_of_evpi)} | {pct(r.floor_share)} | {pct(cs)} | {pct(cf)} |")
    return out


def brief(d: dict, T: pd.DataFrame) -> list[str]:
    """The research brief for the reallocation parameters: evidence, grade and open questions per parameter."""
    spec = yaml.safe_load(INPUTS.read_text())
    W = d["W"].set_index("param")
    grade = T.set_index("param").grade
    OQ = d["OQ"].set_index("question_id")
    known = set(d["P"].param)
    out = [" ".join(spec["intro"].split()), ""]
    for i, it in enumerate(spec["items"], 1):
        ps = [p for pat in it["params"] for p in sorted(known) if fnmatch.fnmatchcase(p, pat)]
        missing = [pat for pat in it["params"] if not any(fnmatch.fnmatchcase(p, pat) for p in known)]
        if missing:
            raise SystemExit(f"{INPUTS.name}, item {it['id']}: no parameter matches {missing}")
        bad = [q for q in it.get("open_questions", []) if q not in OQ.index]
        if bad:
            raise SystemExit(f"{INPUTS.name}, item {it['id']}: unknown open questions {bad}")
        top = sorted(((float(W.voi_score.get(p, 0.0)), p) for p in ps), reverse=True)
        grades = pd.Series([grade.get(p, "") or "none" for p in ps]).value_counts()
        out += [
            f"### {i}. {it['title']}",
            "",
            " ".join(it["question"].split()),
            "",
            f"- **Why it matters:** {' '.join(it['why'].split())}",
            f"- **Parameters it would narrow** ({len(ps)}; grades "
            + ", ".join(f"{k} {v}" for k, v in grades.items())
            + "): "
            + ", ".join(f"`{p}` ({pct(v)})" for v, p in top[:8])
            + (" ..." if len(top) > 8 else "")
            + " (value of information, the ranking's measure, in brackets).",
        ]
        if it.get("open_questions"):
            out.append("- **Open questions it answers:** " + "; ".join(f"{q} ({' '.join(OQ.loc[q, 'question'].split())[:200]})" for q in it["open_questions"]))
        if it.get("where_to_look"):
            out.append(f"- **Where to look:** {' '.join(it['where_to_look'].split())}")
        out.append("")
    return out


def main() -> None:
    """Write the reallocation report and its tables under docs/phase8/."""
    con = duckdb.connect(str(ROOT / "evidence" / "match.duckdb"), read_only=True)
    d = load(con)
    con.close()
    T = channels_table(d)
    OUT.mkdir(parents=True, exist_ok=True)
    T.drop(columns=["reason", "description"]).to_csv(OUT / "reallocation_channels.csv", index=False)
    H = d["H"]
    lines = [
        "# The reallocation question",
        "",
        f"Generated by `python -m pipeline.reports.reallocation` from the evidence database (canonical run {d['run']}; {provenance()}). "
        "Do not edit by hand: the research-brief list's text is in `docs/phase8/reallocation_brief_inputs.yaml`.",
        "",
        "## 1. Why it decides the result",
        "",
        "Relative delay in installed compute at 16 quarters (months; fade, China holding its retaliation; p central, defect-limited SMIC), "
        "by how China reallocates its fleet. The policy is a reported slice, not drawn as a probability (TOY_MODEL_PHASE8.md 4.5).",
        "",
        "| Reallocation policy | Median | 5th to 95th percentile |",
        "|---|---|---|",
    ]
    for a, lab in POLICIES:
        h = H[(H.allied == a) & (H.retaliation == "TC")]
        if len(h):
            lines.append(f"| {lab} (`{a}`) | {h.p50.iloc[0]:.1f} | {h.p05.iloc[0]:.1f} to {h.p95.iloc[0]:.1f} |")
    # 2. the channels
    gcount = T.grade.replace("", "none").value_counts()
    mcount = T.method.value_counts()
    no_ev = T[T.evidence_ids.fillna("") == ""]
    lines += [
        "",
        "## 2. The channels and the evidence that sets each range",
        "",
        f"{len(T)} parameters: the model's reallocation block (`realloc.*`, the idle pools and the fleet split the reallocation reads). "
        "Grades: "
        + ", ".join(f"{k} {int(v)}" for k, v in gcount.items())
        + "; methods: "
        + ", ".join(f"{k} {int(v)}" for k, v in mcount.items())
        + f"; {len(no_ev)} cite no evidence row ("
        + ", ".join(f"`{p}`" for p in no_ev.param)
        + "). "
        "A channel's reach, lag, ramp and ceiling act only under a policy other than none; of the analysis plan's decisions, those on full "
        "priority (`M-full`) are the ones that read them (section 3, per decision).",
        "",
    ]
    for ch, g in T.groupby("channel", sort=False):
        lines += [
            f"### {ch}",
            "",
            "| Parameter | Low / central / high | Grade | Method | Value of information (rank) | Evidence that sets the range |",
            "|---|---|---|---|---|---|",
        ]
        for r in g.itertuples():
            ev = evidence_lines(r.evidence_ids, d["E"])
            evs = "<br>".join(ev) if ev else "**none**: " + " ".join(str(r.reason).split())[:200].replace("|", "/")
            rank = f" ({int(r.rank_voi)})" if r.rank_voi == r.rank_voi else ""
            lines.append(
                f"| `{r.param}` | {r.value_low} / {r.value_central} / {r.value_high} | {r.grade or 'none'} | {r.method} | {pct(r.voi_score)}{rank} | {evs} |"
            )
        lines.append("")
    # 3. value of information
    sc = d["SC"]
    shared = (
        (
            f" The shared component itself (china_soften's factor and correlation, structural, not learnable) is worth "
            f"{pct(float(sc[sc.decision == 'claims'].share_of_evpi.iloc[0]))} of the claims' EVPI and {pct(float(sc[sc.decision == 'policy'].share_of_evpi.iloc[0]))} "
            "of the policy choice's."
        )
        if len(sc)
        else ""
    )
    lines += [
        "## 3. Value of information of the reallocation block",
        "",
        "The block's parameters learned together, as the share of the plan's decisions' EVPI they would remove (additive splines, cross-fitted; "
        "the floor is the same estimator with the block's rows permuted together). Unconditional, and with china_soften's common factor held "
        "fixed (Q96: the value of learning the block once the copula's shared component is known, EVPPI(block, shared component) - "
        "EVPPI(shared component), capped at what the shared component leaves)." + shared,
        "",
        "| Group | Members | Decision | Unconditional | Its floor | Factor held fixed | Its floor |",
        "|---|---|---|---|---|---|---|",
    ]
    lines += group_rows(d)
    G = d["G"]
    g = G[(G.group == f"block: {BLOCK}") & ~G.decision.isin([ALL, "claims", "policy"])]
    if len(g):
        top_d = g.loc[(g.share_of_evpi * g.decision.map(d["EVPI"]).fillna(0)).idxmax()]
        lines += [
            "",
            f"Most of the block's value is in one decision: *{top_d.decision}* ({pct(top_d.share_of_evpi)} of its EVPI unconditionally). "
            "Each decision's pair fixes the reallocation policy (none under `M` and `M-fold`, full priority under `M-full`), so these "
            "values are those of the block's parameters given a policy, not of the choice of policy, which is a reported slice "
            "(section 1) and has no value of information of its own here. A value with the factor held fixed above the unconditional "
            "one means the block matters more once the Chinese response's common movement is known (the two act on the same outcome).",
        ]
    lines += [
        "",
        "Per decision (the reallocation block; EVPI in the decision's units: expected loss for a claim, months for the policy choice):",
        "",
        "| Decision | EVPI | Unconditional | Its floor | Factor held fixed | Its floor |",
        "|---|---|---|---|---|---|",
    ]
    lines += per_decision(d)
    top = T.sort_values("voi_score", ascending=False).head(10)
    lines += [
        "",
        "The block's parameters with the largest value of information on their own (the ranking's measure):",
        "",
        "| Parameter | Channel | Value of information | Rank | Grade |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| `{r.param}` | {r.channel} | {pct(r.voi_score)} | {int(r.rank_voi) if r.rank_voi == r.rank_voi else ''} | {r.grade or 'none'} |"
        for r in top.itertuples()
    ]
    lines += ["", "## 4. What would most narrow China's likely reallocation policy (input to a research brief)", ""]
    lines += brief(d, T)
    (OUT / "REALLOCATION.md").write_text("\n".join(lines) + "\n")
    print(f"{len(T)} reallocation parameters -> docs/phase8/REALLOCATION.md, docs/phase8/reallocation_channels.csv")


if __name__ == "__main__":
    main()
