"""PHASE7_STATUS.md (item G.4), generated from the evidence database, the run registry and the phase's records.

Every numbered item of docs/history/TOY_MODEL_PHASE7.md with its status and where it is (docs/phase7/items.yaml); the judgement
share before and after (by method, by grade, and weighted by value of information), against the phase-6 canonical run's derivations;
the census and audit error rates; the replication on a second platform and from a fresh checkout; the backup bundle; the Wayback and
Save Page Now outcome; the headline and the chain of effects of the new canonical run; the questions for the owner
(docs/phase7/questions.yaml).

Usage: python -m pipeline.reports.phase7_status
"""

from __future__ import annotations

import json
import subprocess
from io import StringIO
from pathlib import Path

import duckdb
import pandas as pd
import yaml

from .stamp import provenance

ROOT = Path(__file__).resolve().parents[2]
PHASE7 = ROOT / "docs" / "phase7"
BEFORE = "5e58f41"  # the last commit of the reorganisation: the derivations the phase-6 canonical run's parameters came from


def _git_csv(commit: str, path: str) -> pd.DataFrame:
    """A CSV file as it was at `commit`."""
    out = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, text=True).stdout
    return pd.read_csv(StringIO(out), dtype=str, keep_default_na=False)


def judgement_share() -> pd.DataFrame:
    """Derivations by method and by grade, before (5e58f41) and now; and the share of the value of information resting on judgement."""
    from pipeline.derivations.grades import grade_of

    rows = []
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False, usecols=["evidence_id", "grade"])
    eg = dict(zip(E.evidence_id, E.grade))
    for when, der, meta in (
        ("before (phase 6)", _git_csv(BEFORE, "evidence/tables/derivations.csv"), _git_csv(BEFORE, "evidence/tables/parameter_rows.csv")),
        (
            "now",
            pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False),
            pd.read_csv(ROOT / "evidence" / "tables" / "parameter_rows.csv", dtype=str, keep_default_na=False),
        ),
    ):
        notes = dict(zip(meta.param_id, meta.note))
        der["grade"] = [grade_of(r.method, r.evidence_ids, eg, notes.get(r.param_id, "")) for r in der.itertuples()]
        n = len(der)
        for m, k in der.method.value_counts().items():
            rows.append(dict(when=when, by="method", value=m, rows=int(k), share=k / n))
        for g, k in der.grade.value_counts().items():
            rows.append(dict(when=when, by="grade", value=g, rows=int(k), share=k / n))
    w = ROOT / "validation" / "results" / "worth_learning.csv"
    W = pd.read_csv(w) if w.exists() else pd.DataFrame()
    if "voi_score" in W.columns:  # the decision measure; absent before the first run that computes it
        der = pd.read_csv(ROOT / "evidence" / "tables" / "derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
        W["method"] = [der.method.get(p, "") for p in W.param]
        tot = W.voi_score.sum()
        for m, v in W.groupby("method").voi_score.sum().items():
            rows.append(dict(when="now", by="share of the value of information", value=m, rows=int((W.method == m).sum()), share=v / tot if tot else 0.0))
    return pd.DataFrame(rows)


SERIES = [("relative_installed", "installed compute"), ("relative_used_trend", "compute in use (trend)")]
SERIES_ALL = [("relative_installed_all", "installed compute, all chips (stock_all, beside the frontier-usable stock)")]
SLICES = [("central", "defect"), ("low", "defect"), ("high", "defect"), ("central", "litho"), ("low", "litho"), ("high", "litho")]


def headline(H: pd.DataFrame, rb: pd.DataFrame, run: str) -> list[str]:
    """G.2: fade + hold and fade + fold, by reallocation policy, at p low/central/high under both SMIC operating-point readings; p
    central and defect-limited first; installed compute, then in use; 5-95% bands; the robustness verdicts with the restored
    variants."""
    f = lambda r: f"{r.p50:.1f} ({r.p05:.1f} to {r.p95:.1f})"
    H = H[H.regime.isin(["hold", "fold"])]
    # the all-chips stock (stock_all) beside the frontier-usable headline, where the run reports it
    series = SERIES[:1] + [x for x in SERIES_ALL if (H.series == x[0]).any()] + SERIES[1:]
    pairs = H[["regime", "policy", "allied", "retaliation"]].drop_duplicates()
    pairs = pairs[~pairs.allied.str.contains("NLsolo|JPsolo|allies|noJP|noNL|imposed|p4|reimp|chips|conc", regex=True)]
    lines = [
        "",
        f"## Headline (canonical run `{run}`)",
        "",
        "The relative delay: how many months later China reaches the AI compute it would have had without the bill, less the "
        "West's own delay (months; positive: the bill sets China back more than the West). Fade with China holding its "
        "retaliation (hold) or with the Netherlands and the US folding (fold), by how China reallocates tools (policy). Median "
        "(5th to 95th percentile) over the draws.",
    ]
    for s, label in series:
        lines += [
            "",
            f"**Lead slice (p central, SMIC defect-limited): {label}**",
            "",
            "| Regime | Policy | 8 quarters | 16 quarters | 28 quarters |",
            "|---|---|---|---|---|",
        ]
        for pr in pairs.itertuples():
            g = H[(H.series == s) & (H.p == "central") & (H.smic_op == "defect") & (H.allied == pr.allied) & (H.retaliation == pr.retaliation)].set_index(
                "q_since_cut"
            )
            if len(g):
                lines.append(f"| {pr.regime} | {pr.policy} | " + " | ".join(f(g.loc[q]) if q in g.index else "" for q in (8, 16, 28)) + " |")
    for s, label in series:
        lines += [
            "",
            f"**Every slice, 16 quarters: {label}**",
            "",
            "| Regime | Policy | " + " | ".join(f"p {p}, {op}" for p, op in SLICES) + " |",
            "|---|---|" + "---|" * len(SLICES),
        ]
        for pr in pairs.itertuples():
            g = H[(H.series == s) & (H.q_since_cut == 16) & (H.allied == pr.allied) & (H.retaliation == pr.retaliation)]
            cells = [f(g[(g.p == p) & (g.smic_op == op)].iloc[0]) if len(g[(g.p == p) & (g.smic_op == op)]) else "" for p, op in SLICES]
            lines.append(f"| {pr.regime} | {pr.policy} | " + " | ".join(cells) + " |")
    if len(rb):
        size = rb.claim.str.extract(r"^relative delay \((?P<measure>\w+)\) > (?P<months>\d+) months at (?P<q>\d+)q, (?P<allied>[^,]+), (?P<retaliation>\S+)$")
        size = pd.concat([size, rb[["verdict", "min_share", "specs"]]], axis=1).dropna(subset=["months"])
        size = size[size.allied.isin(set(pairs.allied)) & (size.q == "16")].astype({"months": int})
        lines += [
            "",
            f"**Robustness** (the analysis plan's rule: a claim holds in at least 90% of draws under every one of the "
            f"{int(rb.specs.max())} specifications, the restored variants among them, and every bottleneck rule). Size claims at 16 "
            "quarters for the pairs above: the verdict, and the smallest share of draws in which the claim holds:",
            "",
            "| Measure | Pair | Over 1 month | Over 3 | Over 6 | Over 12 |",
            "|---|---|---|---|---|---|",
        ]
        for (m, a, r_), g in size.groupby(["measure", "allied", "retaliation"], sort=False):
            g = g.set_index("months")
            lines.append(
                f"| {m} | {a}, {r_} | "
                + " | ".join(f"{g.loc[x, 'verdict']} ({g.loc[x, 'min_share']:.2f})" if x in g.index else "" for x in (1, 3, 6, 12))
                + " |"
            )
    return lines


def chain_section() -> list[str]:
    """G.3: the 16-quarter median after each step of the latest registered chain of effects (docs/phase7/CHAIN_OF_EFFECTS.md has
    every paired change)."""
    R = pd.read_csv(ROOT / "evidence" / "tables" / "runs.csv", dtype=str, keep_default_na=False)
    R = R[R.role == "phase 7 chain of effects"]
    if not len(R):
        return []
    run = R.run_id.iloc[-1]
    C = pd.read_csv(ROOT / "runs" / run / "chain7.csv")
    steps = list(dict.fromkeys(C.step))
    lv = C[(C.part == "level") & (C.q_since_cut == 16)]
    out = [
        "",
        f"## The chain of effects from the phase-6 canonical run (G.3; run `{run}`)",
        "",
        "Each research block, decision and fix as one step on the same 1,000 draws (lead slice), adopted before its effect was run. The "
        "16-quarter median of the relative delay after each step, months (every paired change: docs/phase7/CHAIN_OF_EFFECTS.md):",
        "",
    ]
    for s, label in (("relative_installed", "installed compute"), ("relative_used_trend", "compute in use (trend)")):
        g = lv[lv.series == s]
        out += [f"**{label.capitalize()}**", "", "| Pair | " + " | ".join(steps) + " |", "|---|" + "---|" * len(steps)]
        for (a, r_), x in g.groupby(["allied", "retaliation"], sort=False):
            x = x.set_index("step")
            out.append(f"| {a}, {r_} | " + " | ".join(f"{x.loc[st, 'p50']:.2f}" if st in x.index else "" for st in steps) + " |")
        out.append("")
    return out


def _fields(d: dict) -> list[str]:
    """A record's fields as bullets, in the record's order (nested records indented), so that every field it holds is shown."""
    out = []
    for k, v in d.items():
        label = k.replace("_", " ")
        if isinstance(v, dict):
            out += [f"- **{label}:**"] + ["  " + x for x in _fields(v)]
        elif isinstance(v, list):
            items = [" ".join(str(x).split()) for x in v]
            out.append(f"- **{label}:** " + (" " if all(x.endswith(".") for x in items) else "; ").join(items))
        else:
            out.append(f"- **{label}:** {' '.join(str(v).split())}")
    return out


def replication_section(r: dict) -> list[str]:
    """E.1 and E.2 from docs/phase7/replication.json: the reduced-draw replications as a table, then each step's record."""
    one = lambda s: " ".join(str(s).split())
    lines = [
        "",
        "## Replication (E.1, E.2)",
        "",
        f"{one(r['what'])} Canonical run `{r['canonical_run']}`; the replications made at "
        f"commit {r['commit'][:7]} with **{r['draws']} draws**. Tolerance: {one(r['tolerance'])}",
        "",
        "| Replication | Platform | Draws | Same draws: 5th, 50th, 95th percentiles within 0.05 months | Largest per-draw difference "
        "(months) | Canonical percentiles within the 95% Monte Carlo interval | Text columns equal | Report |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for x in r["replications"]:
        lines.append(
            f"| `{x['run_id']}` ({x['made_in'].split(':')[0]}) | {one(x['platform'])} | {x['draws']} | "
            f"{x['same_draws_percentiles_within_0.05_months']} | {x['largest_per_draw_difference_months']:.3g} | "
            f"{x['canonical_percentiles_within_95pct_monte_carlo_interval']} ({x['share_within_monte_carlo_interval']:.1%}) | "
            f"{x['text_columns_equal_on_the_same_draws']} | `{x['report']}` |"
        )
    lines += ["", f"**Verdict:** {one(r['verdict'])}"]
    for key, title in (("fresh_checkout", "From a fresh checkout (E.2)"), ("second_platform", "On a second platform (E.1)")):
        if key in r:
            lines += ["", f"### {title}", ""] + _fields(r[key])
    shown = {"what", "commit", "canonical_run", "draws", "tolerance", "replications", "verdict", "fresh_checkout", "second_platform"}
    rest = {k: v for k, v in r.items() if k not in shown}
    if rest:
        lines += ["", "### Other records", ""] + _fields(rest)
    return lines + ["", "Every field above is from `docs/phase7/replication.json`."]


def main() -> None:
    """Write PHASE7_STATUS.md."""
    items = yaml.safe_load((PHASE7 / "items.yaml").read_text())["items"]
    qs = yaml.safe_load((PHASE7 / "questions.yaml").read_text())["questions"] if (PHASE7 / "questions.yaml").exists() else []
    con = duckdb.connect(str(ROOT / "evidence" / "match.duckdb"), read_only=True)
    q = lambda sql: con.execute(sql).df()
    run = q("SELECT run_id FROM canonical_run").run_id.tolist()
    H = con.execute("SELECT * FROM headline_grid6 WHERE run_id = ?", run).df() if run else pd.DataFrame()
    have = set(q("SELECT table_name FROM information_schema.tables").table_name)
    audits = {name: q(f"SELECT * FROM {name}") for name in ("census_results", "audit_phase7_results", "audit_results") if name in have}
    rb = (
        con.execute(
            """SELECT claim, any_value(verdict) AS verdict, min(share) AS min_share, count(DISTINCT spec) AS specs FROM robustness
                        WHERE run_id = ? AND condition = 'all draws' GROUP BY claim""",
            run,
        ).df()
        if run
        else pd.DataFrame()
    )
    con.close()
    J = judgement_share()
    pct = lambda x: f"{100 * x:.1f}%"
    lines = [
        "# Phase 7 status",
        "",
        f"Generated by `python -m pipeline.reports.phase7_status` ({provenance()}). The work asked for in "
        "`docs/history/TOY_MODEL_PHASE7.md`; the readings taken where it left a choice are in `docs/phase7/READINGS.md`.",
        "",
        "## Every numbered item",
        "",
        "| Item | What was asked | Status | Where, or why not |",
        "|---|---|---|---|",
    ]
    for it in items:
        lines.append(f"| {it['id']} | {it['title']} | {it['status']} | {' '.join(str(it.get('note', '')).split())} |")
    lines += ["", "## Judgement share, before and after", "", "| When | By | Value | Rows | Share |", "|---|---|---|---|---|"]
    for r in J.itertuples():
        lines.append(f"| {r.when} | {r.by} | {r.value} | {r.rows} | {pct(r.share)} |")
    if len(H):
        lines += headline(H, rb, run[0])
    for name, title in (
        ("census_results", "Census of load-bearing evidence (C.1)"),
        ("audit_phase7_results", "Fresh stratified audit of the rest (C.2)"),
        ("audit_results", "The first audit (the reorganisation), for comparison with C.2"),
    ):
        if name in audits:
            lines += ["", f"## {title}", "", audits[name].to_markdown(index=False, floatfmt=".3f")]
    lines += chain_section()
    info = PHASE7 / "replication.json"
    if info.exists():
        lines += replication_section(json.loads(info.read_text()))
    bk = PHASE7 / "backup.json"
    if bk.exists():
        b = json.loads(bk.read_text())
        lines += [
            "",
            "## The raw backup bundle (decision 5)",
            "",
            f"`make backup` bundles the raw payloads (raw/sources, raw/trade) into one tarball with a SHA-256 manifest; `make restore` "
            f"extracts it and verifies every file. The current bundle: {b['files']:,} files, {b['bytes'] / 1e9:.2f} GB compressed, tarball "
            f"SHA-256 `{b['sha256']}`, made {b['created']} at commit {b['git_commit'][:7]}. {b.get('where', '')} {b.get('restore', '')}",
        ]
    w = next((it for it in items if it["id"] == "Decision 4"), None)
    if w:
        lines += ["", "## The Wayback Machine and Save Page Now (decision 4)", "", " ".join(str(w.get("note", "")).split())]
    lines += ["", "## Questions for Quinn", ""] + [f"{i}. **{x['title']}** {' '.join(x['text'].split())}" for i, x in enumerate(qs, 1)]
    (ROOT / "PHASE7_STATUS.md").write_text("\n".join(lines) + "\n")
    print(f"PHASE7_STATUS.md: {len(items)} items, {len(qs)} questions")


if __name__ == "__main__":
    main()
