"""The decision brief: one page a decision-maker can act on, beside the model card (D-HC-11, D-HC-12).

Writes docs/DECISION_BRIEF.md. The prose is fixed here; every number is read from a file:

- the canonical run's folder (runs/<run>): headline_grid6.csv (the headline at the lead slice, by regime, reallocation policy and
  certification scenario), cert_headline8b.csv (BIS's response), ROBUSTNESS_VERDICTS.csv and ROBUSTNESS_FLOORS.csv (model.verdicts;
  computed from the run's ROBUSTNESS.csv and config.yaml where the run lacks them), depth_decisions.csv and depth_flip.csv (step
  hcdepth, when present), params_used.csv;
- validation/results: worth_learning.csv, voi_decisions.csv, elicitation_targets.csv, open_questions_by_voi.csv, history_matching.csv,
  prior_predictive.csv, reconciliation.csv, import_backtest_verdicts.csv; validation/audit/results.csv; the SMIC backtest's
  runs/<smic>/smic_backtest6_scores.csv;
- the current tables: params/*.csv (a range changed since the run), evidence/tables/parameter_grades.csv, docs/gap_list.csv;
- the current configs/toy.yaml: rows its defaults draw but do not read (pipeline.reports.unread; D-HC-23), marked in the
  value-of-information list and not counted in it.

The header's provenance is the committed code's hash; a tree with uncommitted model, config, parameter or pipeline changes is marked
in the header as not a release brief, and `--release` refuses it (D-HC-23).

Run: MATCH_RUN_ID, else the last canonical run in evidence/tables/run_roles.csv (a grid run, or --grid-run ID [--pending], is written by
pipeline.reports.grid_docs from the grid's own files, D-RS-DOCS-01). SMIC backtest: MATCH_SMIC_ID, else the pipeline's
backtest made at the canonical run's commit (evidence/tables/runs.csv), else the latest.

Usage: python -m pipeline.reports.decision_brief
"""

from __future__ import annotations

import fnmatch
import os
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Protocol

import numpy as np
import pandas as pd
import yaml

from model import mcerror as MC
from model import verdicts as V

from . import history_idle as HI
from . import verdicts_md
from .stamp import changed_note, git_sha, provenance
from .unread import tied_to, tied_why, unread_rows
from model.core import PARTLY_READ, unread_label  # D-RS-AL-01b: a row that sets a reported line only

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "DECISION_BRIEF.md"
LEAD = dict(p="central", smic_op="defect")  # the lead slice: set-up loss probability p central, SMIC defect-limited
SERIES = "relative_installed"
QUARTERS = (16, 28)
# (label, regime, policy, allied, retaliation): the four headline pairs (US holds or folds; China does not reallocate or reallocates at
# full priority), as the model card and verdicts_md name them
PAIRS = (
    ("US holds, no reallocation", "hold", "none", "M", "TC"),
    ("US folds, no reallocation", "fold", "none", "M-fold", "TCf"),
    ("US holds, AI first within each fab", "hold", "mix", "M-mix", "TC"),  # D257: the mix row's verdicts
    ("US folds, AI first within each fab", "fold", "mix", "M-mix-fold", "TCf"),
    ("US holds, full-priority reallocation", "hold", "full", "M-full", "TC"),
    ("US folds, full-priority reallocation", "fold", "full", "M-full-fold", "TCf"),
)
CERT_TEXT = {  # configs/toy.yaml model.cert_scenario: which limb of S. 4281 sec. 3(c)(2) is filed for each allied supplier country
    "C-B-fast": "limb (B) filed: the (c)(3) rules imposed on the allies' items, on the fast timeline",
    "C-B-slow": "limb (B) filed: the (c)(3) rules imposed on the allies' items, on S. 4281's own timing (the text gives them no date)",
    "C-B-partial": "limb (B), then an (e)(1) modification down to the ally's own level",
    # C-A as D-HC-02 defines it in the model, not "the allies comply" (FIX-073)
    "C-A": "limb (A) filed on the broad reading of 'same practical effect': each ally is certified while keeping its present "
    "case-by-case licensing with no policy of denial, so most of its flow continues, and the US imposes nothing (D-HC-02)",
    "C-none": "nothing filed: no allied layer",
}
SPEC_TEXT = {  # configs/toy.yaml variants, in plain words: what would have to be true
    "cert_none": "no ally files a certification (no allied layer)",
    "cert_CA": "the allies are certified under limb (A) while keeping their case-by-case licensing, with no denial policy (D-HC-02)",
    "cert_CA_mirror": "limb (A) on the narrow reading: the allies themselves adopt licensing with a policy of denial (the certified "
    "mirror rows; C-A's rule before D-HC-02)",
    "cert_CBpartial": "limb (B), then an (e)(1) modification down to the ally's level",
    "cert_CBslow": "limb (B) on the slow timeline",
    "cert_CBfast": "limb (B) with the (c)(3) rules due with the certification (SA 6691's timing; the default before D-HC-49)",
    "no_stockpile": "China does not buy ahead of the bill: no order surge before the cut and no run-off of buying already ahead",
    "no_surge": "no order surge between the bill's passage and the US rules",
    "no_pullforward": "none of today's import pace is buying ahead that would run off anyway",
    "surge_parts_tool": "parts and consumables are bought ahead at the tools' multiple (the rule before D-HC-49)",
    "surge_window_cut": "the buying-ahead window is its own drawn row, not the enactment-to-rule interval (the rule before D-HC-49)",
    "surge_window_group": "China keeps buying ahead until each tool group is itself cut, with no limit on the window",
    "resist_companion": "Japanese ArF photoresist is not reached by the bill (the rule before D-HC-49)",
    "resist_facility": "only covered facilities lose Japanese resist and the rest of China's fleet can pass its resist to them",
    "vehicle_sa6691": "the bill is enacted as the NDAA text (SA 6691 sec. 6040): allied rules due with the certification, direct jurisdiction",
    "vehicle_sa6691_ca": "the NDAA text, with the allies certified under its limb (A) (licensing with a presumption of denial)",
    "vehicle_sa6691_none": "the NDAA text, with no allied certification filed",
    "nda_rest_scope": "the NDAA text, with servicing lost at its covered facilities only (the AI fabs in full, the rest of the fleet at "
    "its covered share; D258)",
    "setup_loss_exponent": "a scanner set-up event's yield loss counted as an exponent rather than a compounding share (the rule before)",
    "mechanisms_all": "the four expert-review mechanisms together: an order surge before the cut, imports bought ahead, idle tools, local service staff",
    "idle_tools": "China has idle tools: spare capacity at its AI fabs and a free donor pool elsewhere",
    "idle_one_pool": "idle tools as one pool (the rule before phase 7)",
    "surge": "Chinese orders surge between the bill's passage and the cut",
    "pullforward": "part of today's import pace is buying ahead and runs off anyway",
    "service_local": "the tool makers' locally hired staff keep servicing after a lag",
    "power_stock": "China's data-centre power follows chip demand with a build lag (not a fixed margin)",
    "growth_per_tool": "HBM growth counted per tool on top of fleet growth (the rule before FIX-050)",
    "growth_constant": "China's baseline growth constant over time",
    "west_no_perf_growth": "the West's compute measured as power alone (no growth in compute per watt)",
    "nonfab_merged": "China's non-fab compute (licensed, smuggled, rented) as one stream",
    "rented_rule_none": "no rule on compute Chinese firms rent abroad",
    "rasa_enacted": "the Remote Access Security Act is law and its rule in force in both arms (what MATCH adds to it)",
    "rasa_bill": "the Remote Access Security Act passes with the bill and its rule is issued",
    "measures_all": "the bill passes with RASA, the Chip Security Act and AI OVERWATCH",
    "ndaa_all_measures": "the bill is enacted as the NDAA text (SA 6691) with its own measures and RASA",
    "mem_basis_output": "imported HBM counted in quarters of the HBM-limited output (the rule before FIX-083)",
    "stock_in_china": "China's chip stock counted in China only (no compute rented abroad)",
    "service_reach_broad": "the servicing ban bites broadly: Q5's rule, with no reach factor scaling it down",
    "spec_v1": "the phase-1 model structure",
    "fleet_whole": "China's fleet as one (no AI subfleet, the rule before phase 4), so a reallocation policy has nothing to move",
    "phase3": "phase 3's rules: the fleet as one, a single service fade, uniform licensed imports, no foreign-vintage fix",
}
PARAM_TEXT = {  # plain meanings of parameters likely to lead the value-of-information ranking; others: the row's description
    "hbm.backend_headroom": "how much HBM China's tightest packaging step can supply at the start, in AI accelerators' worth, against the "
    "accelerators SMIC's AI lines can make (block HB; FIX-072, AR6 L3)",
    "retal.TC.depth": "how deep China's retaliation cuts the West's inputs (rare earths, minor metals) if the truce collapses",
    "retal.TC.depth.metals": "how deep a truce collapse cuts China's gallium and germanium (block TS: the minor metals' own row)",
    "retal.TC.depth.ree": "how deep a truce collapse cuts China's rare earths and magnets (block TS: their own row)",
    "etch.headroom": "how much spare etch capacity China's AI fabs have over their lithography capacity",
    "hbm.growth_q": "how fast China's high-bandwidth-memory (HBM) capacity grows each quarter",
    "ally.leakage.decay_q": "how fast allied tool and service supply to China runs off once allied controls apply",
    "conv.fu.N_Z0_quarters.T2k": "China's starting stock of frontier-usable AI compute (large clusters, incl. rented abroad)",
    "west.nd_magnet.china_share": "how much of the West's data-centre cooling depends on Chinese rare-earth magnets",
    "west.nd_magnet.exposure": "how much of the West's data-centre cooling uses rare-earth (NdFeB) magnet motors at all (block MG: the "
    "unmeasured factor of the Chinese-magnet share)",
    "west.dy_magnet.exposure": "how much of the West's data-centre cooling uses dysprosium-grade (high-temperature) magnet motors at all "
    "(block DY: the unmeasured factor of the Chinese Dy-magnet share)",
    "hbm_thin.wheel_blade.dom_share_end": "the share of the grinding wheels and dicing blades China's HBM packaging lines use that is "
    "made in China by the end of its substitution ramp (hill-climb FX4; AR3 V8)",
    "hbm_thin.wheel_blade.cover_months": "how many months of grinding wheels and dicing blades China's HBM packaging lines hold in stock "
    "(block CS: their own row, in place of a multiplier on the common parts cover)",
    "west.nd_magnet.supply_own": "how much rare-earth (NdFeB) magnet supply capacity, from every origin, the West's buyers can draw on "
    "beyond what they use (block SO: its own ratio, no longer the common supply slack)",
    "west.src_flex_lag_q": "how long the West takes to replace power from a source cut off by Chinese inputs",
    "fleet.etch.ai_fab_share": "the share of China's etch and deposition tools at its AI-relevant fabs",
    "ally.leakage.decay": "how fast allied supply runs off",
    "litho.light_src.delta_q": "how fast China substitutes scanner light sources domestically",
    "etch.A_ramp_q": "how fast China ramps domestic etch tools",
    # rows whose own note leads with a block label
    "west.gallium.design_out": "the share of the West's gallium shortfall (after rerouting and new supply) that redesign removes, as in "
    "gallium-nitride power stages moved to silicon",
    "west.faraday.alpha": "the share of lost Chinese Faraday-rotator material (terbium garnet) the West replaces from other suppliers",
    "service.etch.cover": "the share of the etch fleet that Chinese and third-party servicers can keep running without the OEM, at the cut",
}
SETTLE = {  # for parameters set by bounding: the evidence the decision record names
    "retal.TC.depth": "the sustained, all-destination depth of a cut: the 2025-26 record of the export licences China granted (D-HC-12)",
    "retal.TC.depth.ree": "the sustained, all-destination depth of the rare-earth controls: the 2025-26 record of the licences China "
    "granted for Dy, Tb, Y and magnets (D-HC-12; block TS)",
    "ally.leakage.decay_q": "the shape of past run-offs: the one clean denial episode on the record (the Dutch measure on NXT:2000i and "
    "later) ran off as a step after a grandfather window; D-HC-13 replaces the exponential with that window",
}


@dataclass
class Sources:
    """Everything the brief reads from one run and the evidence tables."""

    run: str
    run_dir: Path
    cfg: dict
    grid: pd.DataFrame
    cert8b: pd.DataFrame | None
    verdicts: pd.DataFrame
    floors: pd.DataFrame
    depth_decisions: pd.DataFrame | None
    depth_flip: pd.DataFrame | None
    params_used: pd.DataFrame
    params_now: pd.DataFrame
    worth: pd.DataFrame
    voi_decisions: pd.DataFrame | None
    targets: pd.DataFrame | None
    questions: pd.DataFrame | None
    gap: pd.DataFrame | None
    smic_id: str | None
    smic: pd.DataFrame | None
    hm: pd.DataFrame
    pp: pd.DataFrame
    rc: pd.DataFrame
    ib: pd.DataFrame | None
    audit: pd.DataFrame
    grades: pd.DataFrame
    calibrated: pd.DataFrame | None = None
    cfg_now: dict | None = None  # the current configs/toy.yaml (its defaults may have changed since the run)
    shares: pd.DataFrame | None = None  # the run's ROBUSTNESS.csv (every claim's share by spec): the shares' Monte Carlo error (FIX-054)
    draws: pd.DataFrame | None = None  # the lead slice's per-draw relative delays at QUARTERS (outputs/draws.parquet; FIX-054)
    spec_medians: pd.DataFrame | None = None  # each robustness spec's median at 16 q (outputs/robustness_draws.parquet; FIX-058)
    classes: pd.DataFrame | None = None  # validation/robustness/spec_classes.csv (live / superseded on evidence)


def _csv(path: Path, **kw) -> pd.DataFrame | None:
    return pd.read_csv(path, **kw) if path.exists() else None


def canonical_run() -> str:
    """The run id the brief is built from: MATCH_RUN_ID, else the latest canonical run in run_roles.csv."""
    return os.environ.get("MATCH_RUN_ID") or pd.read_csv(ROOT / "evidence" / "tables" / "run_roles.csv").query("role == 'canonical'").run_id.iloc[-1]


def smic_run(run: str) -> str | None:
    """The SMIC backtest beside the canonical run: MATCH_SMIC_ID; else the pipeline's backtest at the run's commit; else the latest."""
    if os.environ.get("MATCH_SMIC_ID"):
        return os.environ["MATCH_SMIC_ID"]
    runs = pd.read_csv(ROOT / "evidence" / "tables" / "runs.csv", dtype=str, keep_default_na=False)
    bt = runs[runs.role.str.startswith("backtest") & runs.run_id.map(lambda r: (ROOT / "runs" / r / "smic_backtest6_scores.csv").exists())]
    sha = runs.loc[runs.run_id == run, "git_sha"]
    same = bt[bt.git_sha == sha.iloc[0]] if len(sha) else bt.iloc[:0]
    return (same if len(same) else bt).run_id.iloc[-1] if len(bt) else None


def load(run: str | None = None) -> Sources:
    """Read a run's files and the evidence tables into Sources (the canonical run by default)."""
    run = run or canonical_run()
    d = ROOT / "runs" / run
    res = ROOT / "validation" / "results"
    cfg = yaml.safe_load((d / "config.yaml").read_text())
    v, f = verdicts_md.rebind_tables(*V.from_run(d), _csv(d / "ROBUSTNESS.csv"))  # one rounding for every share
    now = pd.concat([pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted((ROOT / "params").glob("*.csv"))], ignore_index=True)
    sid = smic_run(run)
    return Sources(
        run=run,
        run_dir=d,
        cfg=cfg,
        grid=pd.read_csv(d / "headline_grid6.csv"),
        cert8b=_csv(d / "cert_headline8b.csv"),
        verdicts=v,
        floors=f,
        depth_decisions=_csv(d / "depth_decisions.csv"),
        depth_flip=_csv(d / "depth_flip.csv"),
        params_used=pd.read_csv(d / "params_used.csv", dtype=str, keep_default_na=False),
        params_now=now,
        worth=pd.read_csv(res / "worth_learning.csv"),
        voi_decisions=_csv(res / "voi_decisions.csv"),
        targets=_csv(res / "elicitation_targets.csv"),
        questions=_csv(res / "open_questions_by_voi.csv"),
        gap=_csv(ROOT / "docs" / "gap_list.csv"),
        smic_id=sid,
        smic=_csv(ROOT / "runs" / sid / "smic_backtest6_scores.csv") if sid else None,
        hm=pd.read_csv(res / "history_matching.csv"),
        pp=pd.read_csv(res / "prior_predictive.csv"),
        rc=pd.read_csv(res / "reconciliation.csv"),
        ib=_csv(res / "import_backtest_verdicts.csv"),
        audit=pd.read_csv(ROOT / "validation" / "audit" / "results.csv"),
        grades=pd.read_csv(ROOT / "evidence" / "tables" / "parameter_grades.csv", dtype=str, keep_default_na=False),
        calibrated=_csv(res / "headline_calibrated.csv"),
        cfg_now=yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text()),
        shares=_csv(d / "ROBUSTNESS.csv"),
        draws=lead_draws(d),
        spec_medians=spec_medians(d, mode=(cfg.get("model") or {}).get("bottleneck_mode", "min")),
        classes=_csv(ROOT / "validation" / "robustness" / "spec_classes.csv", dtype=str, keep_default_na=False),
    )


def lead_draws(run_dir: Path) -> pd.DataFrame | None:
    """The lead slice's per-draw relative delays (installed) at QUARTERS from the run's outputs/draws.parquet, where it is here (the
    parquet files are local: gitignored, rebuilt by the run)."""
    f = run_dir / "outputs" / "draws.parquet"
    if not f.exists():
        return None
    x = pd.read_parquet(
        f,
        columns=["slice", "draw", "allied", "retaliation", "series", "q_since_cut", "value"],
        filters=[("series", "in", [SERIES, "d_china"]), ("q_since_cut", "in", list(QUARTERS))],
    )
    return x[x.slice == f"p-{LEAD['p']}_op-{LEAD['smic_op']}"]


GROWTH_ROW = "conv.chip_growth_q"


def growth_dependence(run_dir: Path, allied: str = "M", retaliation: str = "TC", q: int = 16) -> dict | None:
    """How the compute share and the months move with China's own chip growth on the run's draws (the lead slice): the medians
    of each by thirds of the drawn `conv.chip_growth_q` (slow, middle, fast) and each one's Spearman correlation with it. The share is
    not a conversion through the growth rows, but a faster-growing China loses a larger share for the same cut; None where the run's
    per-draw outputs or drawn parameters are not here."""
    f, g = run_dir / "outputs" / "draws.parquet", run_dir / "outputs" / "draw_parameters.parquet"
    if not f.exists() or not g.exists():
        return None
    sl = f"p-{LEAD['p']}_op-{LEAD['smic_op']}"
    x = pd.read_parquet(
        f,
        columns=["slice", "draw", "allied", "retaliation", "series", "q_since_cut", "value"],
        filters=[("series", "in", ["relative_compute_pct", SERIES]), ("q_since_cut", "==", q), ("allied", "==", allied), ("retaliation", "==", retaliation)],
    )
    x = x[x.slice == sl].pivot_table(index="draw", columns="series", values="value")
    try:
        gp = pd.read_parquet(g, columns=["draw", "slice", GROWTH_ROW])
    except Exception:  # a run whose drawn parameters lack the row
        return None
    gp = gp[gp.slice == sl].set_index("draw")[GROWTH_ROW]
    if not {"relative_compute_pct", SERIES} <= set(x.columns):
        return None
    d = x.join(gp, how="inner").dropna()
    if len(d) < 30:
        return None
    third = pd.qcut(d[GROWTH_ROW].rank(method="first"), 3, labels=False)
    med = d.groupby(third)[["relative_compute_pct", SERIES]].median()
    rho = d[["relative_compute_pct", SERIES, GROWTH_ROW]].rank().corr()[GROWTH_ROW]
    return dict(
        share=tuple(float(v) for v in med["relative_compute_pct"]),
        months=tuple(float(v) for v in med[SERIES]),
        rho_share=float(rho["relative_compute_pct"]),
        rho_months=float(rho[SERIES]),
        n=len(d),
    )


def growth_clause(gd: dict | None) -> str:
    """The measure's tie to the growth rows in words: '' where the run lacks the draws."""
    if gd is None:
        return ""
    lo, hi = gd["share"][0], gd["share"][-1]
    way = "rises" if hi > lo else "falls"
    return (
        f"on this run its median {way} from about {f1(lo)}% to {f1(hi)}% across the slowest to the fastest third of China's drawn "
        f"chip growth (`{GROWTH_ROW}`), while the months' median moves from {f1(gd['months'][0])} to {f1(gd['months'][-1])}"
    )


def spec_medians(run_dir: Path, q: int = 16, mode: str = "min") -> pd.DataFrame | None:
    """Each robustness spec's median relative delay (installed) at q quarters for the headline pairs under the bottleneck rule `mode`
    (the run's default, under which the headline band is drawn: like with like), from the run's outputs/robustness_draws.parquet where
    it is here (FIX-058). Columns: spec, allied, retaliation, median."""
    f = run_dir / "outputs" / "robustness_draws.parquet"
    if not f.exists():
        return None
    names = HI._names(HI._stamp(f))
    cols = [c for c in (f"{a}|{r}|installed|{q}" for _, _, _, a, r in PAIRS) if c in names]
    if not cols:
        return None
    rows = HI.robustness_rows(f, cols, mode=mode)  # read once a process (history_idle)
    if rows is None:
        return None
    d = rows.drop(columns="draw")
    m = d.groupby("spec")[cols].median()
    out = m.reset_index().melt(id_vars="spec", var_name="col", value_name="median")
    parts = out.col.str.split("|", expand=True)
    return out.assign(allied=parts[0], retaliation=parts[1])[["spec", "allied", "retaliation", "median"]]


def paired_change(run_dir: Path, spec: str, mode: str, base: str = "default", q: int = 16, allied: str = "M", retaliation: str = "TC") -> dict | None:
    """A robustness spec against `base` on the same draws (FIX-073) (relative delay, installed, the pair allied/retaliation: by default
    US holds, no reallocation; q quarters, bottleneck rule `mode`), from the run's outputs/robustness_draws.parquet: {base, spec
    (medians), change (the median of the per-draw differences, spec minus base), n (draws paired; FIX-075), base_over_1, spec_over_1
    (the shares of draws over 1 month)}; None where the draws are not here or do not pair."""
    a = HI.spec_draws(run_dir, base, mode, allied=allied, retaliation=retaliation, qs=(q,))
    b = HI.spec_draws(run_dir, spec, mode, allied=allied, retaliation=retaliation, qs=(q,))
    if a is None or b is None or len(a[q]) != len(b[q]):
        return None
    d = b[q] - a[q]
    return dict(
        base=float(np.median(a[q])),
        spec=float(np.median(b[q])),
        change=float(np.median(d)),
        n=len(a[q]),
        base_over_1=float((a[q] > 1).mean()),
        spec_over_1=float((b[q] > 1).mean()),
        # where the median change is ~0 because most draws do not move, the mean change, the 5th percentiles and the
        # share of draws moved by more than a tenth of a month say what the median hides
        mean_change=float(d.mean()),
        base_p05=float(np.quantile(a[q], 0.05)),
        spec_p05=float(np.quantile(b[q], 0.05)),
        moved=float((np.abs(d) > 0.1).mean()),
    )


def spec_mean(run_dir: Path, spec: str, mode: str, allied: str = "M-full", retaliation: str = "TC", q: int = 16) -> dict | None:
    """A robustness spec's expected relative delay (the plan's decision statistic) with its Monte Carlo s.e., from the run's
    robustness draws: {mean, se, n, over_1}; None where the draws do not carry the pair."""
    x = HI.spec_draws(run_dir, spec, mode, allied=allied, retaliation=retaliation, qs=(q,))
    if x is None:
        return None
    m, se, n = MC.mean_se(x[q])
    return dict(mean=float(m), se=float(se), n=int(n), over_1=float((x[q] > 1).mean()))


CHOICE_SPECS = ("ally_leak_service", "ally_leak_all", "draws_uniform")  # the rules before D251 and D248, and uniform draws


def choice_reversals(s: Sources, allied: str, retaliation: str, q: int = 16) -> tuple[dict | None, list[tuple[str, dict, str]]]:
    """The pair's S. 4281 choice at the default (enact if the expected delay exceeds 0; too close to call within 2 MC s.e.)
    and the CHOICE_SPECS under which it reads differently, each (spec, its spec_mean, its choice), from the run's robustness draws."""
    mode = mode_of(s.cfg)
    base = spec_mean(s.run_dir, "default", mode, allied, retaliation, q)
    if base is None:
        return None, []
    base["choice"] = MC.call(base["mean"], base["se"], base["n"])
    out = []
    for sp in CHOICE_SPECS:
        r = spec_mean(s.run_dir, sp, mode, allied, retaliation, q)
        if r is not None and (ch := MC.call(r["mean"], r["se"], r["n"])) != base["choice"]:
            out.append((sp, r, ch))
    return base, out


def reversal_text(revs: list[tuple[str, dict, str]]) -> str:
    """'enact under `ally_leak_service` (+0.43, MC s.e. 0.09) and `draws_uniform` (+0.40, MC s.e. 0.14)'."""
    by: dict[str, list[str]] = {}
    for sp, r, ch in revs:
        by.setdefault(ch, []).append(f"`{sp}` ({r['mean']:+.2f}, MC s.e. {r['se']:.2f})")
    join = lambda xs: ", ".join(xs[:-1]) + " and " + xs[-1] if len(xs) > 1 else xs[0]  # noqa: E731
    return "; ".join(f"{ch} under {join(xs)}" for ch, xs in by.items())


def mode_of(cfg: dict) -> str:
    """The run's bottleneck mode ("min" when unset)."""
    return (cfg.get("model") or {}).get("bottleneck_mode", "min")


BILLS = {"S4281": ("S. 4281", "s4281"), "HR8170": ("H.R. 8170", "hr8170")}  # model.bill_text: (name, bill-status file stem)
COMPANION = {"S4281": "HR8170", "HR8170": "S4281"}
BILL_DIR = ROOT / "raw" / "bills"


def _date(iso: str) -> str:
    import datetime as dt

    d = dt.date.fromisoformat(iso[:10])
    return f"{d.day} {d:%B %Y}"


def bill_status(text: str, bill_dir: Path = BILL_DIR) -> dict | None:
    """A bill's name, introduction date and the date its committee ordered it reported amended, if any, from its bill-status
    record in raw/bills (BILLSTATUS-119<stem>.xml); None where the text has no record here (FIX-073)."""
    import xml.etree.ElementTree as ET

    if text not in BILLS:
        return None
    name, stem = BILLS[text]
    f = bill_dir / f"BILLSTATUS-119{stem}.xml"
    if not f.exists():
        return None
    r = ET.parse(f).getroot()
    intro = r.findtext(".//bill/introducedDate")
    reported = sorted(
        i.findtext("actionDate") or "" for i in r.iter("item") if (i.findtext("text") or "").startswith("Ordered to be Reported") and i.findtext("actionDate")
    )
    return dict(name=name, introduced=_date(intro) if intro else None, reported=_date(reported[0]) if reported else None)


def _quarter(start: str, k: int) -> str:
    y, q = (int(x) for x in start.split("Q"))
    n = y * 4 + q - 1 + k
    return f"{n // 4}Q{n % 4 + 1}"


def baseline_date(odd: Path = ROOT / "docs" / "ODD.md") -> str | None:
    """The date of the controls in force that the baseline holds fixed, as docs/ODD.md section 3 gives it."""
    m = re.search(r"controls in force on\s+(\d{1,2} \w+ \d{4})", odd.read_text()) if odd.exists() else None
    return m.group(1) if m else None


def bill_named(cfg: dict) -> str | None:
    """'S. 4281 as introduced on 13 April 2026': the text the run models (model.bill_text), from raw/bills (FIX-073)."""
    text = (cfg.get("model") or {}).get("bill_text")
    b = bill_status(text) if text else None
    return None if b is None else f"{b['name']} as introduced" + (f" on {b['introduced']}" if b["introduced"] else "")


def cut_window(cfg: dict, params_used: pd.DataFrame) -> tuple[str, int, int, int] | None:
    """(horizon start, low, central, high) of scenario.cut_start_q in the run's params_used.csv: quarters after the horizon's start,
    rounded to whole quarters as the model rounds them; None where either is missing."""
    start = (cfg.get("horizon") or {}).get("start")
    row = params_used[params_used.param == "scenario.cut_start_q"] if "param" in params_used.columns else params_used.iloc[:0]
    if start is None or not len(row):
        return None
    r = row.iloc[0]
    lo, c, hi = (int(round(float(r[k]))) for k in ("value_low", "value_central", "value_high"))
    return start, lo, c, hi


def window(cfg: dict, params_used: pd.DataFrame, k: int) -> str | None:
    """'2031Q1 to 2032Q2': the calendar of k quarters after the cut, over the cut's window (cut_window)."""
    w = cut_window(cfg, params_used)
    return None if w is None else f"{_quarter(w[0], w[1] + k)} to {_quarter(w[0], w[3] + k)}"


def modelled_text(cfg: dict, params_used: pd.DataFrame, lead: str = "**What is modelled.** ") -> str | None:
    """What is modelled (FIX-073): the bill text (model.bill_text) with its dates, the counterfactual (the controls in force, held
    fixed) and the cut's window with the calendar of QUARTERS (cut_window). Where the default filing is C-B-fast, the clause that
    the allied (c)(3) rules run at SA 6691's timing, S. 4281's own being C-B-slow's."""
    text = (cfg.get("model") or {}).get("bill_text")
    named = bill_named(cfg)
    other = bill_status(COMPANION.get(text, "")) if text else None
    w = cut_window(cfg, params_used)
    if named is None or w is None:
        return None
    start, lo, c, hi = w
    when = baseline_date()
    fast = "model" in cfg and (V.scenario_of(cfg, ["default"])["default"] or "C-B-fast") == "C-B-fast"
    return (
        lead
        + named
        + (f" (the House committee ordered its companion, {other['name']}, reported amended on {other['reported']})" if other and other.get("reported") else "")
        + (", with the allied (c)(3) rules at SA 6691's timing (C-B-fast; on S. 4281's own no-date timing, see C-B-slow)" if fast else "")
        + ", against no bill: the export controls in force"
        + (f" on {when} (the date `docs/ODD.md` section 3 gives)" if when else "")
        + ", held fixed. "
        f"The cuts begin between {_quarter(start, lo)} and {_quarter(start, hi)} ("
        + (
            f"each start quarter equally likely; nominal central {_quarter(start, c)}"
            if (cfg.get("model") or {}).get("cut_start_draw") == "uniform"
            else f"central {_quarter(start, c)}"
        )
        + "), so "
        + " and ".join(f"{k} quarters after them is {_quarter(start, lo + k)} to {_quarter(start, hi + k)}" for k in QUARTERS)
        + "."
    )


# ---- reading the run's tables --------------------------------------------------------------------------------------------------


def n_draws(cfg: dict) -> int:
    """The run's number of draws (its config's stochastic.draws)."""
    return int((cfg.get("stochastic") or {}).get("draws", 1000))


def not_read(s: Sources) -> dict[str, str]:
    """{row: why} for the rows the value of information may rank that the model does not read (D-HC-23): rows the
    current configs/toy.yaml draws but does not read (a default changed since the run, e.g. a row superseded by a split), and rows
    no decision output moved with in the run's own draws (worth_learning.csv moves_decisions False; FIX-047); and rows drawn at
    another row's quantile, scored with it (pipeline.reports.unread.tied_to; D228)."""
    return not_read_rows(s.cfg, s.cfg_now, set(s.params_used.param), set(s.params_now.param), s.worth)


def not_read_rows(cfg_run: dict, cfg_now: dict | None, params_run: set[str], params_now: set[str], worth: pd.DataFrame) -> dict[str, str]:
    """not_read's rule on explicit inputs (the model card uses it on the database's worth_learning table)."""
    out: dict[str, str] = {}
    if cfg_now is not None:
        now = unread_rows(cfg_now, params_now)
        then = unread_rows(cfg_run, params_run | set(now))
        for k, why in now.items():
            lead = "not read by the current default" if unread_label(why) == "unread" else f"{PARTLY_READ} under the current default"
            out[k] = f"{lead} ({why})" + ("" if k in then else "; this run predates the change and read it, so the next canonical run scores it zero")
    tied = tied_to(cfg_now, params_now) if cfg_now is not None else {}
    if "tied_to" in worth.columns:  # the ranking's own mark (pipeline.validation.voi; D228)
        tied.update({k: a for k, a in zip(worth.param, worth.tied_to.fillna("")) if a})
    for k, a in tied.items():
        out.setdefault(k, tied_why(a))
    if "moves_decisions" in worth.columns:
        for k in worth.loc[~worth.moves_decisions.astype(bool), "param"]:
            out.setdefault(k, "no decision output moves with it in the run's own draws")
    return out


class GridSource(Protocol):
    """What cell() and default_scenario() read: the run's headline grid and config (Sources, or the card's stand-in)."""

    grid: pd.DataFrame
    cfg: dict


def default_scenario(s: GridSource) -> str:
    """The run's default scenario label."""
    return V.scenario_of(s.cfg, ["default"])["default"] or "C-B-fast"


def scenarios(s: Sources) -> list[str]:
    """The certification scenarios the headline grid carries, the default first."""
    have = list(dict.fromkeys(s.grid.cert))
    d = default_scenario(s)
    return [d] + [c for c in ("C-B-slow", "C-B-partial", "C-A", "C-none") if c in have and c != d] + [c for c in have if c not in CERT_TEXT and c != d]


def cell(s: GridSource, allied: str, retaliation: str, q: int, cert: str | None = None, series: str = SERIES) -> pd.Series | None:
    """One row of headline_grid6.csv at the lead slice (the allied label without its ~scenario suffix; cert: the default if None)."""
    g = s.grid
    x = g[
        (g.p == LEAD["p"])
        & (g.smic_op == LEAD["smic_op"])
        & (g.series == series)
        & (g.retaliation == retaliation)
        & (g.q_since_cut == q)
        & (g.cert == (cert or default_scenario(s)))
        & (g.allied.str.split("~").str[0] == allied)
    ]
    return x.iloc[0] if len(x) else None


def floor(s: Sources, allied: str, retaliation: str, q: int) -> pd.Series | None:
    """The floor row for an allied case, retaliation case and quarter, or None."""
    f = s.floors
    x = f[(f.measure == s.cfg["robustness"].get("measure", "installed")) & (f.allied == allied) & (f.retaliation == retaliation) & (f.q_since_cut == q)]
    return x.iloc[0] if len(x) else None


def claim(s: Sources, months: float, q: int, allied: str, retaliation: str) -> pd.Series | None:
    """The verdict row of "relative delay > `months` months" at a quarter and case, or None."""
    name = f"relative delay ({s.cfg['robustness'].get('measure', 'installed')}) > {months:g} months at {q}q, {allied}, {retaliation}"
    x = s.verdicts[s.verdicts.claim == name]
    return x.iloc[0] if len(x) else None


def months(x: float) -> str:
    """ "1 month" / "N months"."""
    return f"{x:g} month" + ("" if x == 1 else "s")


def reading(f: pd.Series | None, name: str = "full") -> tuple[str, str]:
    """(kind, text) for a size cell in one set: robust over the floor; robustly false from the ceiling (both where both hold); else
    neither."""
    if f is None:
        return "missing", "not in the run"
    lo, hi = f.get(f"floor_{name}", np.nan), f.get(f"ceiling_{name}", np.nan)
    parts = ([f"robustly over {months(lo)}"] if lo == lo else []) + ([f"robustly not over {months(hi)}"] if hi == hi else [])
    kind = "robust" if lo == lo else ("robust false" if hi == hi else "neither")
    return kind, ", ".join(parts) or "neither"


def f1(x: float) -> str:
    """One decimal; a value that rounds to zero prints "0.0", never "-0.0" (negative zero reads as a slip)."""
    out = f"{x:.1f}"
    return "0.0" if out == "-0.0" else out


# ---- Monte Carlo error (FIX-054, D233) -------------------------------------------------------------------------------------------


def drawn_se(s: Sources, allied: str, retaliation: str, q: int) -> tuple[float, float, int] | None:
    """(mean, Monte Carlo s.e., n) of the pair's relative delay at q quarters, from the run's draws (None where they are not here)."""
    d = getattr(s, "draws", None)
    if d is None:
        return None
    x = d[(d.series == SERIES) & (d.allied == allied) & (d.retaliation == retaliation) & (d.q_since_cut == q)].value
    return MC.mean_se(x) if len(x) else None


def _size_claims(s: Sources) -> pd.DataFrame:
    """The size claims of the verdict table, parsed (measure, months, q, allied, retaliation)."""
    return size_claims(s.verdicts)


def size_claims(verdicts: pd.DataFrame) -> pd.DataFrame:
    """The size claims of a verdict table, parsed (measure, months, q, allied, retaliation)."""
    t = verdicts.claim.str.extract(V.SIZE).assign(claim=verdicts.claim)
    return t.dropna(subset=["months"]).astype({"months": float, "q": int})


def share_range(s: Sources, claim_name: str, name: str = "full") -> tuple[float, float, int] | None:
    """(smallest, largest share, n draws) of a claim over the specs and bottleneck rules of one verdict set (model.verdicts.sets:
    full or a certification scenario), from the run's ROBUSTNESS.csv."""
    return share_range_of(s.shares, s.cfg, claim_name, name, s.classes)


def share_range_of(
    shares: pd.DataFrame | None, cfg: dict, claim_name: str, name: str = "full", classes: pd.DataFrame | None = None
) -> tuple[float, float, int] | None:
    """share_range on the run's ROBUSTNESS.csv and config directly (FIX-062: the model card's floors table uses it); the live set
    needs the spec classes."""
    if shares is None:
        return None
    x = shares[(shares.claim == claim_name) & (shares.condition == "all draws")]
    if not len(x):
        return None
    specs = list(dict.fromkeys(shares.spec))
    members = V.sets(specs, V.scenario_of(cfg, specs), classes).get(name, specs)
    x = x[x.spec.isin(members)]
    return (float(x.share.min()), float(x.share.max()), int(x.n_draws.min())) if len(x) else None


def reading_mc(s: Sources, f: pd.Series | None, name: str = "full") -> str:
    """A note where a size cell's robust reading rests on a share within Monte Carlo error of its line (2 binomial s.e. at the line):
    the claim at the floor and the next threshold above it, against robust_share (their smallest share); the claim at the ceiling
    and the next threshold below it, against 1 - robust_share (their largest share). Empty where none is."""
    notes = reading_mc_notes(s.verdicts, s.shares, s.cfg, f, name, s.classes)
    return f" (*within Monte Carlo error*: {'; '.join(notes)})" if notes else ""


def reading_mc_notes(
    verdicts: pd.DataFrame, shares: pd.DataFrame | None, cfg: dict, f: pd.Series | None, name: str = "full", classes: pd.DataFrame | None = None
) -> list[str]:
    """reading_mc's notes on the run's tables directly (FIX-062: the model card's floors table applies the brief's check to every
    column, the live set's included)."""
    if f is None or shares is None:
        return []
    rs = cfg["robustness"]["robust_share"]
    t = size_claims(verdicts)
    t = t[(t.measure == f.measure) & (t.allied == f.allied) & (t.retaliation == f.retaliation) & (t.q == f.q_since_cut)].sort_values("months")
    ms = list(t.months)
    if not ms:
        return []
    lo, hi = f.get(f"floor_{name}", np.nan), f.get(f"ceiling_{name}", np.nan)
    up = [m for m in ms if m >= lo][:2] if lo == lo else ms[:1]
    down = [m for m in ms if m <= hi][-2:] if hi == hi else ms[-1:]
    notes = []
    for m, side in [(m, "robust") for m in up] + [(m, "robust false") for m in down]:
        r = share_range_of(shares, cfg, t[t.months == m].claim.iloc[0], name, classes)
        if r is None:
            continue
        v, line = (r[0], rs) if side == "robust" else (r[1], 1 - rs)
        if MC.share_close(v, line, r[2]):
            notes.append(f"'> {months(m)}' {'smallest' if side == 'robust' else 'largest'} share {v:.3f} against {pct(line)}")
    return list(dict.fromkeys(notes))


def share_mc(v: str, line: float, n: int) -> str:
    """'0.68' -> '0.68, within MC error of 70%' where the share is within 2 binomial s.e. (at the line) of the line."""
    try:
        x = float(v)
    except ValueError:
        return v
    return f"{v}, within MC error of {pct(line)}" if MC.share_close(x, line, n) else v


def policy_cell(s: Sources, row: pd.Series, stand_in: float | None) -> tuple[str, bool]:
    """(text, used the stand-in) for one policy cell of the depth table: the expected delay and the choice, or "too close to call"
    where the mean is within 2 Monte Carlo s.e. of the threshold. The s.e. is the run's own (depth_decisions.csv `se`, from FIX-054
    on; else the drawn setting's from draws.parquet); a held-depth cell of a run before FIX-054 takes the drawn setting's s.e. as a
    stand-in, marked."""
    m, c = float(row.expected_delay), float(row.threshold_months)
    se, n, used = row.get("se", np.nan), row.get("n_draws", np.nan), False
    if se != se and row.setting == "drawn":
        d = drawn_se(s, row.allied, row.retaliation, int(row.q_since_cut))
        se, n = (d[1], d[2]) if d is not None else (np.nan, np.nan)
    if se != se and stand_in is not None:
        se, used = stand_in, True
    n = int(n) if n == n else n_draws(s.cfg)
    if se != se:
        return f"{m:.2f} ({row.choice}; MC s.e. not available)", False
    ch = MC.call(m, se, n, c)
    return f"{m:.2f} ({ch}; MC s.e. {se:.2f}{'†' if used else ''})", used


def flip_text(s: Sources, r, stand_in: float | None) -> str:
    """The depth table's last cell: where the choice changes on the grid, and whether that crossing (or a margin on the grid, where
    the choice never changes) is within Monte Carlo error: a margin within 2 s.e. of 0 at a grid depth beside the crossing."""
    grid = [float(g) for g in str(r.grid).split()]
    margins = [float(x) for x in str(r.margins).split()]
    raw = getattr(r, "margins_se", None)
    ses = [float(x) for x in raw.split()] if isinstance(raw, str) and raw.strip() else []
    used = not ses
    if used:
        ses = [stand_in if stand_in is not None else np.nan] * len(margins)
    mark = "†" if used and stand_in is not None else ""
    if r.flip_depth == r.flip_depth:
        i = next(j for j in range(len(margins) - 1) if (margins[j] > 0) != (margins[j + 1] > 0))
        near = [j for j in (i, i + 1) if MC.close(margins[j], 0.0, ses[j])]
        txt = f"{r.flip_depth:.2f} ({r.choice_at_low} below, {r.choice_at_high} above)"
        if near:
            txt += (
                "; *within Monte Carlo error*: "
                + "; ".join(f"the mean at depth {grid[j]:g} ({margins[j]:+.2f}) is within 2 s.e. of 0 (s.e. {ses[j]:.2f}{mark})" for j in near)
                + ", so where the choice changes is not resolved at this run's draws"
            )
        return txt
    txt = f"none in {grid[0]:g}-{grid[-1]:g} ({r.choice_at_low} throughout)"
    near = [j for j in range(len(margins)) if MC.close(margins[j], 0.0, ses[j])]
    if near:
        txt += "; but *within Monte Carlo error* of 0 at depth " + ", ".join(f"{grid[j]:g} ({margins[j]:+.2f}, s.e. {ses[j]:.2f}{mark})" for j in near)
    return txt


def band(r: pd.Series | None) -> str:
    """ "p50 (p05 to p95)" of a row, or "n/a"."""
    return "n/a" if r is None else f"{f1(r.p50)} ({f1(r.p05)} to {f1(r.p95)})"


def band_mc(s: Sources, r: pd.Series | None, allied: str, retaliation: str = "TC", q: int = 16) -> str:
    """band() with the median's order-statistic 95% Monte Carlo interval from the run's draws, where they are here (FIX-072:
    every row of the answer table, as the idle rows and the card have it)."""
    if r is None:
        return "n/a"
    d = s.draws
    x = d[(d.series == SERIES) & (d.allied == allied) & (d.retaliation == retaliation) & (d.q_since_cut == q)].value if d is not None else []
    if not len(x):
        return band(r)
    lo, hi = MC.quantile_interval(x, 0.5)
    return f"{f1(r.p50)} [MC {f1(lo)}, {f1(hi)}] ({f1(r.p05)} to {f1(r.p95)})"


def pct(x: float) -> str:
    """A share as a whole percentage, the exact share rounded half up (0.445 -> 45%, 0.005 -> 1%): the one formatter for shares of
    draws in the brief and the card (FIX-062; f"{100 * x:.0f}" rounded 44.5 to 44 while the card's f"{x:.2f}" gave 0.45)."""
    x = float(x)
    if x != x:
        return "n/a"
    out = f"{(Decimal(repr(x)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP)}%"
    return ">99%" if out == "100%" and x < 1 else out  # "100%" only when every draw (999 of 1,000 is not all)


share2 = verdicts_md.share2


def _binding(text: str, n: int = 5) -> list[tuple[str, str]]:
    """'spec (0.40); spec (0.43)' -> [(spec, '0.40'), ...], the first n."""
    out = []
    for part in [p for p in str(text).split("; ") if p and p != "nan"][:n]:
        m = re.match(r"^(\S+) \(([\d.]+)\)$", part)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def range_of(t: pd.DataFrame, param: str) -> str | None:
    """A parameter's "low | central | high" from a table, or None."""
    x = t[t.param == param]
    return None if not len(x) else " | ".join(x.iloc[0][c] for c in ("value_low", "value_central", "value_high"))


# The gap list's description is the parameter row's note, which for some rows is the evidence behind the
# value, not what the parameter is (hbm_thin.wheel_blade.dom_share_end's began "Web search 2026-10-09 (secondary, unverified)...").
# Such a note is never shown as "What it is": the row's suffix gives a generic meaning instead (or none).
SOURCE_NOTE = re.compile(r"^(web search|search(ed)?|sources?|ledger|campaign|evidence|research|no aggregate|placeholder)\b", re.I)
SUFFIX_TEXT = {
    "dom_share_end": "the share of `{part}` made in China by the end of its substitution ramp",
    "dom_share0": "the share of `{part}` made in China when the substitution ramp starts",
    "cover_months": "how many months of `{part}` China holds in stock",
    "alpha": "the share of an import shortfall of `{part}` replaced by extra domestic supply",
    "delta_q": "how many quarters domestic supply of `{part}` takes to respond to a shortfall",
    "tau_D_rel": "a Chinese-made `{part}` tool's output as a share of a Western tool's",
    "A_rel_end": "China's own deliveries of `{part}` tools at the end of their ramp, as a multiple of the baseline imports",
}


def plain(s: Sources, param: str) -> str:
    """A parameter's plain-language description (PARAM_TEXT, else the gap list's, cleaned)."""
    if param in PARAM_TEXT:
        return PARAM_TEXT[param]
    if s.gap is not None and param in set(s.gap.param):
        d = str(s.gap.set_index("param").description.get(param, ""))
        d = re.sub(r"\[[^\]]*\]", "", d)
        # strip leading block labels ("Phase 4.", "Used only with model.west_hardware.", "model.service_fade subsystems.")
        d = re.sub(r"^(?:(?:Phase \S+?|Used (?:only )?with .+?|model\.\S+(?: \w+)*)\.\s+)+", "", d.strip())
        first = re.split(r"(?<=[a-z0-9)])\. ", d)[0].strip().rstrip(".")
        if first and not SOURCE_NOTE.match(first) and " " in first:
            return first[:160] + ("..." if len(first) > 160 else "")
    part, _, suffix = param.rpartition(".")
    return SUFFIX_TEXT[suffix].format(part=part) if part and suffix in SUFFIX_TEXT else ""


def question_for(s: Sources, param: str) -> pd.Series | None:
    """The open question with the highest value of information that names the parameter (exactly or by a pattern)."""
    if s.questions is None:
        return None
    for r in s.questions.itertuples():
        pats = [p.strip() for p in str(r.params).split(";") if p.strip()]
        if any(p == param or fnmatch.fnmatch(param, p) for p in pats):
            return pd.Series(r._asdict())
    return None


# ---- the sections ----------------------------------------------------------------------------------------------------------------


def calibrated_paragraph(s: Sources, rs: float) -> list[str]:
    """D-HC-16: the history-matching calibration's reading beside the prior (never in its place), and the claims within reach of the
    assertion level under either reading (validation/results/headline_calibrated.csv)."""
    c = s.calibrated
    if c is None or c.empty:
        return []
    c = c[
        (c.spec == "default")
        & (c.bottleneck_mode == "min")
        & (c.weighting == "registered")
        & (c.allied == "M")
        & (c.retaliation == "TC")
        & (c.q_since_cut == 16)
    ]
    get = lambda sec, stat, thr=None: c[(c.section == sec) & (c.statistic == stat) & ((c.threshold_months == thr) if thr is not None else True)]  # noqa: E731
    p50, p05, p95 = get("H1", "p50"), get("H1", "p05"), get("H1", "p95")
    if p50.empty:
        return []
    lead = str(p50.lead.iloc[0])
    out = [
        f"**Calibrated reading** (D-HC-16; shown beside the prior, which {'leads' if lead == 'prior' else 'no longer leads'}). Weighting "
        f"the draws by the one historical episode that constrains the model (YMTC under the 2022 cut, through China's common response "
        f"factor only; effective sample {p50.ess.iloc[0]:.0f} of {n_draws(s.cfg):,}) gives {f1(p50.calibrated.iloc[0])} months at 16 quarters "
        f"(5-95%: {f1(p05.calibrated.iloc[0])} to {f1(p95.calibrated.iloc[0])}), against {f1(p50.prior.iloc[0])} unweighted. " + promotion_text(),
        "",
    ]
    marginal = []
    for thr in (1.0, 3.0, 6.0, 12.0):
        r = get("claim", "share", thr)
        if r.empty:
            continue
        pr, ca = float(r.prior.iloc[0]), float(r.calibrated.iloc[0])
        # FIX-062: the 2 s.e. rule of FIX-054 (the prior share against the binomial s.e. at the line, the calibrated share against
        # its own s.e.), in place of a fixed 0.02
        ca_se = float(r.calibrated_se.iloc[0]) if "calibrated_se" in r.columns else float("nan")
        if min(pr, ca) < rs <= max(pr, ca) or MC.share_close(pr, rs, n_draws(s.cfg)) or MC.close(ca, rs, ca_se):
            said = lambda x: "asserted" if x >= rs else "not asserted"  # noqa: E731
            marginal.append(f"'> {thr:g} months' holds in {100 * pr:.1f}% of draws unweighted ({said(pr)}) and {100 * ca:.1f}% calibrated ({said(ca)})")
    if marginal:
        out += [
            f"**Marginal claims.** At 16 quarters (US holds, no reallocation) {'; '.join(marginal)}, against the plan's "
            f"{pct(rs)} assertion level. Treat these as marginal: a small change in the evidence would flip them.",
            "",
        ]
    return out


def unseen_text() -> str:
    """The data not yet seen (D-HC-16): the registered forecasts with the first resolution date (validation/forecasts.yaml), or a new
    logic or HBM episode (FIX-072)."""
    from .model_card import forecasts

    try:
        fc = forecasts()
    except (OSError, KeyError):
        return "a new logic or HBM episode"
    return (
        f"the {len(fc)} registered forecasts, the first resolving on {fc.resolution_date.iloc[0]}, or a new logic or HBM episode"
        if len(fc)
        else "a new logic or HBM episode"
    )


def promotion_text(results: Path = HI.RESULTS) -> str:
    """What the data not yet seen can do for the calibrated reading. The registered forecasts the calibration can score (those
    with a model ensemble, validation/results/calibration_promotion.csv) and whether any is informative about the calibrated factor
    (pipeline.validation.calibrated: |Spearman correlation| at the informative line); the rest have no ensemble the weights apply to.
    Where none is informative the promotion route is said to be weak: only a new logic or HBM episode could promote it."""
    from .model_card import forecasts

    pr = _csv(results / "calibration_promotion.csv")
    try:
        fc = forecasts()
    except (OSError, KeyError):
        fc = None
    head = "The calibration becomes the lead number only if it scores better on data not yet seen"
    if pr is None or fc is None or not len(fc) or not {"item", "informative", "spearman_with_factor"} <= set(pr.columns):
        return head + f" ({unseen_text()})."
    ids = list(fc.forecast_id)
    f = pr[pr.item.isin(ids)]
    inf = f[f.informative.astype(str) == "True"]
    rest = [i for i in ids if i not in set(f.item)]
    ep = pr[~pr.item.isin(ids + ["verdict"])]
    ep_inf = ep[ep.informative.astype(str) == "True"]
    first = ids[0]
    scored = ", ".join(f.item)
    rho = f.spearman_with_factor.astype(float)
    if len(inf) or len(ep_inf):
        return (
            head + f": of the {len(fc)} registered forecasts (the first resolving on {fc.resolution_date.iloc[0]}), "
            f"{len(inf)} of the {len(f)} the calibration can score are informative about its factor ("
            + ", ".join(inf.item)
            + ")"
            + (f" and {len(ep_inf)} scored episode observables are" if len(ep_inf) else "")
            + ", so their resolution can promote it under the registered rule (D214; `validation/results/calibration_promotion.csv`); "
            "so can a new logic or HBM episode."
        )
    return (
        head + ", and as registered that route is weak: of the "
        f"{len(fc)} registered forecasts, the {len(f)} the calibration can score ({scored}) are each uninformative about the calibrated "
        f"factor (Spearman correlation with it {rho.min():+.2f} to {rho.max():+.2f}), so their resolution cannot tell the calibrated "
        f"reading from the prior; the other {len(rest)}"
        + (f", the first to resolve ({first}, {fc.resolution_date.iloc[0]}) among them," if first in rest else "")
        + " have no model ensemble the calibration's weights can score (`validation/results/calibration_promotion.csv`). Only a new "
        "logic or HBM episode could promote it."
    )


MEASURE_TEXT = (
    ("relative_installed", "Installed compute (the plan's headline; leads)"),
    ("relative_used_trend", "Compute in use, China's use share rising"),
    ("relative_used_flat", "Compute in use, China's use share flat"),
)


def spec_class(s: Sources, spec: str) -> str:
    """The class of a robustness specification ("unclassified" when not listed)."""
    c = s.classes
    if c is None or spec not in set(c.spec):
        return "unclassified"
    return str(c.set_index("spec").loc[spec, "class"])


def sup(s: Sources, spec: str) -> str:
    """'; superseded on evidence' for a spec of that class (FIX-069: the binding lists name the class as the upper tail does);
    '; superseded by a fix (FIX-nnn)' where the class's reason cites a FIX entry (FIX-072: replaced for a defect, not because
    the world ruled it out)."""
    return f"; {V_label(s.classes, spec)}" if spec_class(s, spec) == "superseded on evidence" else ""


def V_label(classes: pd.DataFrame | None, spec: str) -> str:
    """The label of a spec superseded on evidence: 'superseded by a fix (FIX-nnn)' where its class's reason cites a FIX entry, else
    'superseded on evidence'."""
    return verdicts_md.superseded_label(classes, spec)


def pair_label(allied: str, retaliation: str) -> str:
    """The section 1 label of a headline pair ('US holds, no reallocation'), else the codes (FIX-072)."""
    return next((lbl for lbl, _, _, a, r in PAIRS if a == allied and r == retaliation), f"{allied}, {retaliation}")


# ---- the default scenario's live specifications (FIX-072): information beside the gate, which stays the full set -----------------


def live_default_specs(shares: pd.DataFrame, cfg: dict, classes: pd.DataFrame | None) -> list[str]:
    """The specifications in the default certification scenario (the cert_* conditions set aside) and in the live set (those
    superseded on evidence left out), as model.verdicts.sets defines both."""
    specs = list(dict.fromkeys(shares.spec))
    g = V.sets(specs, V.scenario_of(cfg, specs), classes)
    d = V.scenario_of(cfg, ["default"])["default"]
    live = set(g.get("live", specs))
    return [x for x in (g.get(d, specs) if d else specs) if x in live]


def live_default(shares: pd.DataFrame | None, cfg: dict, classes: pd.DataFrame | None, claim_name: str) -> dict | None:
    """A claim on the default scenario's live specifications: {reading, lo, hi, n, by_spec}, by_spec each spec's smallest share over
    the bottleneck rules, lowest first; the reading by the plan's rule (model.verdicts.rule; robust false where the largest share is
    at most 1 - robust_share). None where the run's shares lack the claim."""
    if shares is None:
        return None
    x = shares[(shares.claim == claim_name) & (shares.condition == "all draws")]
    x = x[x.spec.isin(live_default_specs(shares, cfg, classes))]
    if not len(x):
        return None
    rs, fs = cfg["robustness"]["robust_share"], cfg["robustness"]["fragile_share"]
    lo, hi = float(x.share.min()), float(x.share.max())
    v = str(V.rule(np.array([lo]), np.array([hi]), rs, fs)[0])
    v = "robust false" if bool(V.robust_false(np.array([hi]), rs)[0]) else v
    return dict(reading=v, lo=lo, hi=hi, n=int(x.n_draws.min()), by_spec=x.groupby("spec").share.min().sort_values(kind="stable"))


def claim_name(cfg: dict, m: float, q: int, allied: str, retaliation: str) -> str:
    """The verdict claim name of "relative delay > m months" at a quarter and case."""
    return f"relative delay ({cfg['robustness'].get('measure', 'installed')}) > {m:g} months at {q}q, {allied}, {retaliation}"


def not_robust_because(r: dict, rs: float, k: int = 3) -> list[tuple[str, float]]:
    """The specifications under which the claim holds in under robust_share of draws, lowest first (all of them)."""
    b = r["by_spec"]
    return list(b[b < rs].items())


def lower_first(label: str) -> str:
    """A label's first letter lower-cased, unless the second is a capital ('AI fabs first' stays; FIX-069 c)."""
    return label if len(label) > 1 and label[1].isupper() else label[:1].lower() + label[1:]


def idle_lines(s: Sources) -> list[str]:
    """The default's assumption of no idle or warehoused tools at China's AI fabs, stated plainly, with
    the idle_tools specification's standing in the gate and its own reading."""
    idle = bool((s.cfg.get("model") or {}).get("idle_tools", False))
    if idle or s.shares is None or "idle_tools" not in set(s.shares.spec):
        return []
    c = claim(s, 1, 16, "M", "TC")
    share = dict(_binding(c.binding_specs, 10**6)).get("idle_tools") if c is not None else None
    med = None
    if s.spec_medians is not None:
        x = s.spec_medians[(s.spec_medians.spec == "idle_tools") & (s.spec_medians.allied == "M") & (s.spec_medians.retaliation == "TC")]
        med = float(x["median"].iloc[0]) if len(x) else None
    cls = spec_class(s, "idle_tools")
    # the default bottleneck rule's share, consistent with the table and the median beside it
    dflt = next(
        (
            float(r["over_1"])
            for r in HI.idle_rows(s.run_dir, s.cfg, s.cfg["robustness"]["robust_share"])
            if r.get("spec") == "idle_tools" and "missing" not in r
        ),
        None,
    )
    h16 = cell(s, "M", "TC", 16)
    gross = "idle_pool" not in (s.cfg.get("model") or {})  # a run made before FIX-060 ran idle_tools on the gross pool (FIX-063)
    return [
        (
            "**Idle and warehoused tools.** The default assumes China's AI fabs hold no idle or warehoused tools beyond the model's "
            "own slack at t=0 (`model.idle_tools` false: no spare capacity at the AI fabs and no free donor pool elsewhere). This is "
            "an assumption, not a finding: campaign "
            "c4 recorded idle and stockpiled tools being moved to AI fabs (the move, not its size), and the size of such a pool is "
            "open. The variant "
            f"`idle_tools`, which gives the fabs such a pool, is a {cls} specification in the robustness gate"
            + (
                " and binds the headline claim: under it '> 1 month' at 16 quarters (US holds, no reallocation) holds in "
                + (
                    f"{pct(dflt)} of draws at the default bottleneck rule, as the table gives it ({pct(float(share))} at the least "
                    "favourable rule, which the gate reads)"
                    if dflt is not None
                    else f"{pct(float(share))} of draws"
                )
                + (
                    f" (under the {pct(s.cfg['robustness']['fragile_share'])} line, within Monte Carlo error of it)"
                    if MC.share_close(float(share), s.cfg["robustness"]["fragile_share"], n_draws(s.cfg))
                    else ""
                )
                if share is not None
                else ""
            )
            + (f", with a median of {f1(med)} months against the default's {f1(h16.p50)}" if med is not None and h16 is not None else "")
            + (f" (in run {s.run}, `idle_tools` is the superseded gross pool, which counts the model's own slack twice; FIX-060)" if gross else "")
            + ". Read the first row as conditional on no idle tools beyond that slack. Campaign c16 (D-HC-39) found every record "
            "pointing to a small idle pool (the fabs report running near or above capacity): the record makes a large parked pool "
            "unlikely, which leans towards net_ai rather than net (`idle_tools_net_ai` rather than `idle_tools`), but it measures "
            "neither. " + HI.IDLE_OPEN
        ),
        "",
    ]


def used_lines(s: Sources, rows) -> list[str]:
    """The plan's outcomes beside the headline (FIX-055) (analysis_plan.yaml outcomes_beside, H1 beside): relative delay on
    compute in use under the two readings of China's use share, beside installed compute, for the three responses; the share over
    3 months marked where it is within Monte Carlo error of the plan's assertion line."""
    rs, nd = s.cfg["robustness"]["robust_share"], n_draws(s.cfg)
    have = set(s.grid.series)
    if not {"relative_used_trend", "relative_used_flat"} <= have:
        return []
    out = [
        "**Installed compute and compute in use** (the plan reports both beside the headline; installed compute leads). If part of "
        "China's installed AI compute sits idle (demand, software or power limits), a cut removes compute China was not using; the "
        "compute-in-use readings show how much of the delay falls on compute in use. Median (5-95%) at 16 quarters, months, and the "
        "share of draws over 1 and 3 months:",
        "",
        "| Measure | " + " | ".join(lbl.split(" (")[0] for lbl, _ in rows) + " |",
        "|---|" + "---|" * len(rows),
    ]
    for ser, label in MEASURE_TEXT:
        cells = []
        for _, a in rows:
            c = cell(s, a, "TC", 16, series=ser)
            if c is None:
                cells.append("n/a")
                continue
            o3 = f"{pct(c.share_over_3)}" + (f" (within MC error of {pct(rs)})" if MC.share_close(float(c.share_over_3), rs, nd) else "")
            cells.append(f"{band(c)}; > 1: {pct(c.share_over_1)}, > 3: {o3}")
        out.append(f"| {label} | " + " | ".join(cells) + " |")
    o3s = [c.share_over_3 for c in (cell(s, "M", "TC", 16, series=ser) for ser, _ in MEASURE_TEXT) if c is not None]
    if len(o3s) == len(MEASURE_TEXT):
        out += [
            "",
            f"With no further reprioritisation, '> 3 months at 16 quarters' holds in {pct(o3s[0])} of draws on installed compute, "
            f"{pct(o3s[1])} on compute in use with the use share rising and {pct(o3s[2])} with it flat.",
        ]
    return out + [""]


def kept_lines(s: Sources, rows) -> list[str]:
    """The months are on China's own baseline growth path (FIX-057); beside them, the share of its no-cut compute China keeps
    at 16 quarters (exp(d_china), installed frontier-usable compute), where the run's draws carry it."""
    txt = (
        "**What the months measure.** A delay is the number of months by which China's installed compute trails its own no-cut "
        "path (the West's likewise), so the months depend on the growth rate of that path: the same loss of compute is more months "
        "on a slow path than on a fast one, and the months are not months of a US-China capability lead." + lag_basis_sentence(s)
    )
    ch, we, rel = (cell(s, "M", "TC", 16, series=x) for x in ("delay_china_installed", "delay_west_installed", SERIES))
    if ch is not None and we is not None and rel is not None:
        txt += (
            f" The relative delay is China's delay minus the West's delay from China's retaliation: at 16 quarters, US holds, no "
            f"reallocation, medians {f1(ch.p50)} and {f1(we.p50)} months (the relative delay's median, {f1(rel.p50)}, is the median of "
            "the per-draw difference, not the difference of the medians)."
        )
    d = s.draws[(s.draws.series == "d_china") & (s.draws.q_since_cut == 16)] if s.draws is not None else None
    if d is None or not len(d):
        return [
            txt + f" The share of China's no-cut compute the bill removes is not in run {s.run}'s outputs (model.p5out writes the "
            "per-draw log ratio, d_china, from the next canonical run on; FIX-057).",
            "",
        ]
    parts = []
    for lbl, a in rows:
        x = np.exp(d[(d.allied == a) & (d.retaliation == "TC")].value.to_numpy())
        if len(x):
            parts.append(f"{lower_first(lbl.split(' (')[0])}: keeps {np.median(x):.2f} ({np.quantile(x, 0.05):.2f} to {np.quantile(x, 0.95):.2f})")
    return [txt + " The share of its no-cut installed compute China keeps at 16 quarters, median (5-95%), if the US holds: " + "; ".join(parts) + ".", ""]


def live_default_lines(s: Sources) -> tuple[list[str], list[str], bool]:
    """Within the default certification scenario, on live specifications only (the cert_* conditions and the specifications
    superseded on evidence set aside), the reading of '> 1 month' and '> 3 months' for each headline cell and the specifications that
    keep each under the robust line, lowest first. Information beside the gate (the full set, unchanged; D-HC-11), as the live set
    is. Returns (lines, the specifications named, whether any binds a 16-quarter claim of US holds, no reallocation)."""
    if s.shares is None:
        return [], [], False
    rs, nd = s.cfg["robustness"]["robust_share"], n_draws(s.cfg)
    rows, named, blocks = [], [], False
    for label, _, _, a, r in PAIRS:
        for k in QUARTERS:
            cells = []
            for m in (1, 3):
                x = live_default(s.shares, s.cfg, s.classes, claim_name(s.cfg, m, k, a, r))
                if x is None:
                    cells.append("not in the run")
                    continue
                b = not_robust_because(x, rs)
                named += [sp for sp, _ in b[:3]]
                blocks |= bool(b) and k == 16 and a == "M" and r == "TC"
                lst = "; ".join(f"{sp} ({share_mc(share2(v), rs, nd)})" for sp, v in b[:3]) + (f"; and {len(b) - 3} more" if len(b) > 3 else "")
                cells.append(f"{x['reading']} (lowest {x['lo']:.3f})" + (f": {lst}" if b else ""))
            rows.append(f"| {label} | {k} | {cells[0]} | {cells[1]} |")
    d = default_scenario(s)
    out = [
        "",
        f'**The live set within {d}** (one name per set, AR8a M1: the model card\'s "live set (all scenarios)" keeps the '
        "certification scenarios). The table above is the gate's full set (unchanged). "
        "Setting aside the certification scenarios (conditions, read in section 1) and the specifications superseded on evidence "
        f"(`validation/robustness/spec_classes.csv`), each claim's reading on the rest, and the specifications under which it holds in "
        f"under {pct(rs)} of draws (the robust line), share of draws in brackets, lowest first (information, as the live set is; it "
        "does not change what the gate is):",
        "",
        "| Case | Quarters | '> 1 month' | '> 3 months' |",
        "|---|---|---|---|",
    ] + rows
    one, three = (live_default(s.shares, s.cfg, s.classes, claim_name(s.cfg, m, 16, "M", "TC")) for m in (1, 3))
    if one is not None and three is not None and one["reading"] != "robust":
        b1, b3 = not_robust_because(one, rs), not_robust_because(three, rs)
        out += [
            "",
            f"So, given the {d} filing and setting aside the specifications superseded on evidence, '> 1 month at 16 quarters' "
            f"(US holds, no reallocation) holds in at least {pct(one['lo'])} of draws under every specification, but in under "
            f"{pct(rs)} under "
            + "; ".join(f"`{sp}` ({share2(v)})" for sp, v in b1[:3])
            + "."
            + (f" '> 3 months' falls to {share2(three['lo'])} under `{b3[0][0]}`." if b3 else ""),
        ]
    return out, list(dict.fromkeys(named)), blocks


def upper_tail_lines(s: Sources) -> list[str]:
    """The specifications whose median at 16 quarters exceeds the default band's 95th percentile, for each headline
    pair: they never bind a '> X' claim, so the binding lists never show them (FIX-058)."""
    if s.spec_medians is None:
        return []
    m = s.spec_medians
    parts = []
    for label, _, _, a, r in PAIRS:
        c = cell(s, a, r, 16)
        if c is None:
            continue
        x = m[(m.allied == a) & (m.retaliation == r) & (m["median"] > c.p95) & (m.spec != "default")].sort_values("median", ascending=False)
        # FIX-062: the 95th percentile's own Monte Carlo interval (order statistics of the run's draws); a median inside it is above
        # the percentile only within Monte Carlo error
        d = (
            s.draws[(s.draws.series == SERIES) & (s.draws.allied == a) & (s.draws.retaliation == r) & (s.draws.q_since_cut == 16)].value
            if s.draws is not None
            else []
        )
        hi = MC.quantile_interval(d, 0.95)[1] if len(d) else float("nan")
        if len(x):
            parts.append(
                f"{label} (95th percentile {f1(c.p95)}"
                + (f", its MC 95% interval up to {f1(hi)}" if hi == hi else "")
                + "): "
                + "; ".join(
                    f"`{sp}` {f1(v)} ({spec_class(s, sp)}{', within MC error of the percentile' if v <= hi else ''})" for sp, v in zip(x.spec, x["median"])
                )
            )
    if not parts:
        return ["", "**The upper tail.** No specification's median at 16 quarters is above the default's 95th percentile for any headline case."]
    return [
        "",
        "**The upper tail.** The lists above name what lowers the delay. Specifications whose median at 16 quarters (under the "
        "default bottleneck rule, as the band) is above the default's 95th percentile, so the default band understates the delay if they hold "
        "(class from `validation/robustness/spec_classes.csv`): " + " | ".join(parts) + ".",
    ]


FLOOR_LABEL = "Priority to the AI fabs down to a floor for the rest of the fleet (floor)"
HOLD_TEXT = (
    '"US holds": China\'s retaliation (truce collapse) is sustained and the executive makes no concession; "US folds", '
    "below: in the draws where the executive concedes, implementation is softened and the retaliation eased from then on, "
    "with the allies' certification delayed"
)


def allied_spares_lines(s: Sources) -> list[str]:
    """The headline's largest single judgement (D251), the leak of spares under a denial, with the rule
    before (ally_leak_service) read from the run's robustness draws as a named condition; nothing for a run without that spec."""
    c = paired_change(s.run_dir, "ally_leak_service", mode_of(s.cfg))
    if c is None:
        return []
    part = pd.read_csv(ROOT / "params" / "scenario.csv").set_index("param").loc["scenario.cut_effectiveness.part", "value_central"]
    return [
        "**Allied spare parts.** The 16-quarter figure treats allied spare parts as leaking at the same share as US spare "
        f"parts (`scenario.cut_effectiveness.part`; central: {float(part):.0%} of the cut binds, so about {1 - float(part):.0%} of the "
        "denied flow still arrives, from mirror trade on spare parts, D-HC-55); with allied spares denied in full "
        f"after a 1.3-quarter window, the rule before (D251), the median is {f1(c['spec'])} months against {f1(c['base'])} (US holds, no "
        "reallocation; the same draws)."
        + spares_other_rows(s.run_dir, s.cfg)
        + " The leak of spares under a denial is "
        + spares_rank()
        + "; the rule was changed after its effect was measured, and the direction of the effect was known before the customs "
        "evidence was gathered.",
        "",
    ]


def spares_other_rows(run_dir: Path, cfg: dict) -> str:
    """D251's effect on the full-priority rows (the share over 1 month and the S. 4281 choice's expected delay), read from the
    run's robustness draws; the mix row is said not to be in them where it is not."""
    mode, out = mode_of(cfg), []
    for lbl, a, r in (
        ("US holds, full priority", "M-full", "TC"),
        ("US folds, full priority", "M-full-fold", "TCf"),
        ("US holds, AI first within each fab", "M-mix", "TC"),
    ):  # D257: the mix row where the draws carry it
        b, x = (spec_mean(run_dir, sp, mode, a, r) for sp in ("default", "ally_leak_service"))
        if b is None or x is None:
            continue
        cb, cx = MC.call(b["mean"], b["se"], b["n"]), MC.call(x["mean"], x["se"], x["n"])
        out.append(
            f"{lbl}: > 1 month in {pct(x['over_1'])} of draws against {pct(b['over_1'])}, expected delay {x['mean']:+.2f} "
            f"({cx}) against {b['mean']:+.2f} ({cb})"
        )
    if not out:
        return ""
    mix = HI.spec_draws(run_dir, "ally_leak_service", mode, allied="M-mix", retaliation="TC", qs=(16,))
    return (
        " Under the rule before, at 16 quarters: " + "; ".join(out) + ", so the S. 4281 choice under full priority turns on this "
        "rule (section 2)." + (" The mix row is not in the run's robustness draws, so the rule's effect on it is not measured." if mix is None else "")
    )


def spares_rank() -> str:
    """Where the leak row stands among the rows by the run's own sensitivity (variance_share.csv, as section 3 ranks them)."""
    w = width_parts()
    part = "scenario.cut_effectiveness.part"
    if w is None:
        return "a structural judgement the record does not measure"
    rows = [(p, x) for p, x, _ in w["rows"]]
    names = [p for p, _ in rows]
    if names and names[0] == part:
        return "the largest single judgement in this figure (it leads the run's first-order indices, section 3)"
    above = rows[: names.index(part)] if part in names else rows[:1]
    mine = dict(rows).get(part)
    return (
        "the largest of the spare-parts leak judgements in this figure (the rule swap; other live specifications, section 2, move "
        "the median more); among the rows, the run's own sensitivity ranks "
        + ", ".join(f"`{p}` ({pct(x)})" for p, x in above)
        + " above the leak row"
        + (f" ({pct(mine)}; first-order indices, section 3)" if mine is not None else " (first-order indices, section 3)")
    )


def coheadline_lines(s: Sources, rows: list[tuple[str, str]]) -> list[str]:
    """The relative change in installed compute beside the months (model.phase2.REL_COMPUTE, rows of
    headline_grid6.csv from runs that carry it) with the share of draws whose signs disagree, and the headline by the strength of
    China's domestic response (response_strength5.csv at the lead slice). Nothing for a run made before them."""
    out = []
    parts = []
    for label, a in rows:
        rc, m = cell(s, a, "TC", 16, series="relative_compute_pct"), cell(s, a, "TC", 16)
        if rc is None:
            continue
        dis = m.get("share_sign_disagree") if m is not None else None
        parts.append(
            f"{label.split(' (')[0].lower()}: {f1(rc.p50)}% ({f1(rc.p05)} to {f1(rc.p95)}%)"
            + (f", signs disagreeing in {pct(dis)} of draws" if dis is not None and dis == dis else "")
        )
    if parts:
        out += [
            "**The same answer in compute, not months.** The bill lowers China's installed compute relative to the West's by, at 16 "
            "quarters (median, 5-95%): " + "; ".join(parts) + ". Months convert each side's loss at its own baseline growth rate, "
            "which wide judgement rows set; this measure is not converted through them, though it still moves with China's own chip "
            "growth" + (f" ({growth_clause(gd)})" if (gd := growth_dependence(s.run_dir)) else "") + " (FE4-1).",
            "",
        ]
    f = s.run_dir / "slice_p-central_op-defect" / "response_strength5.csv"
    if f.exists():
        r = pd.read_csv(f)
        r = r[(r.q_since_cut == 16) & (r.regime == "hold")]
        cells = []
        for pol, lab in (("none", "no reprioritisation"), ("full", "full priority")):
            x = r[r.policy == pol]
            if len(x):
                cells.append(f"{lab}: " + ", ".join(f"{f1(v.p50)} months ({str(v.china_response).split(' (')[0]})" for v in x.itertuples()))
        if cells:
            out += [
                "**By the strength of China's domestic response** (the common factor of about a hundred response rows, its weakest, "
                "middle and strongest third of draws; no probability on the thirds): at 16 quarters, " + "; ".join(cells) + ".",
                "",
            ]
    return out


LONG_NOTE = (
    f"The 28-quarter figures carry the service fade, the no-slip baseline and the domestic-scanner judgement past the longest "
    f"history the model is tested on (YMTC, {HI.YMTC_STEP_2026Q1} quarters from the 2022 cut to 2026Q1): read them as scenario "
    "arithmetic, not forecasts (AR9b A5)."
)


def section1(s: Sources) -> list[str]:
    """Section 1 of the brief: the question and the answer."""
    rs = s.cfg["robustness"]["robust_share"]
    d = default_scenario(s)
    h16 = cell(s, "M", "TC", 16)
    out = [
        "## 1. The question and the answer",
        "",
        "**Question.** How much does S. 4281 (the MATCH Act), with the allied follow-on controls it requires, delay China's AI compute "
        "relative to the West's, after China's response and its retaliation on the West's inputs?",
        "",
    ]
    if h16 is not None:
        rows = [
            (HI.NONE_LABEL, "M"),  # FIX-063 (D-HC-36): the label states its idle-tools assumption
            ("AI fabs first within each fab (mix: direction recorded, speed and ceiling unmeasured)", "M-mix"),
            ("Full priority to the AI fabs across the fleet (full: its channels have no record)", "M-full"),
        ]
        floor_row = (FLOOR_LABEL, "M-floor")
        out += [
            "**Answer, by China's response** (no central case; which row applies is the largest open uncertainty, and the "
            "S. 4281 choice turns on it (D-HC-21), which the value-of-information ranking cannot score (section 3)). Campaign c4 recorded China putting AI work first inside its fabs and "
            "moving idle and stockpiled tools to its AI fabs with state backing; it found no record of tools or parts stripped from "
            f"running lines and no measured speed. If the US holds its controls ({HOLD_TEXT}) and the allies file "
            + (
                f"the strongest certification the bill allows ({d}: {CERT_TEXT.get(d, d)}; the model's default)"
                if d == "C-B-fast"
                else f"certification scenario {d} ({CERT_TEXT.get(d, d)}; the model's default)"
            )
            + ", the relative delay in installed compute is:",
            "",
            "| China's response | 16 quarters: median [MC 95%] (5-95%), months | share of draws > 1 month | > 3 months | 28 quarters |",
            "|---|---|---|---|---|",
        ]
        idle = HI.idle_rows(s.run_dir, s.cfg, s.cfg["robustness"]["robust_share"])
        for label, a in rows + ([floor_row] if cell(s, floor_row[1], "TC", 16) is not None else []):
            c16, c28 = cell(s, a, "TC", 16), cell(s, a, "TC", 28)
            if c16 is not None:
                out.append(f"| {label} | {band_mc(s, c16, a)} | {pct(c16.share_over_1)} | {pct(c16.share_over_3)} | {band(c28)} |")
            if a == "M":  # FIX-063 (D-HC-36): the two idle-tools specifications beside "none"
                out += [f"| {r['label']} | " + " | ".join(HI.idle_cells(r, s.cfg["robustness"]["robust_share"])) + " |" for r in idle]
        out += [
            "",
            HI.idle_note() + " The other rows' brackets are the same interval, from the run's draws: the run's own "
            "sampling error, not the uncertainty the band describes. " + LONG_NOTE,
        ]
        weaker = [(c, x) for c in scenarios(s) if c != d and (x := cell(s, "M", "TC", 16, c)) is not None]
        if weaker:
            out += [
                "",
                "With other filings the first row's median at 16 quarters is "
                + ", ".join(f"{f1(x.p50)} months ({c})" for c, x in weaker)
                + " (the scenario table below).",
            ]
        if grid := strength_grid(s):  # no blank line where the run carries no grid
            out += [""] + grid[:-1]
        out += [
            "",
            "The floor row (the rest of the fleet keeps a floor) is not between mix and full, because its budget caps every channel. "
            "Research that would decide between the rows: the mix channel's ceiling, lag and reach (realloc.consumables.ceiling, "
            "realloc.mix.reach, the lag rows), the idle share of the AI fabs' other lines (the idle rows), and any post-cut record of "
            "how fast AI-first allocation happened.",
            "",
        ]
        out += band_ends_lines(s)
        out += allied_spares_lines(s) + idle_lines(s) + used_lines(s, rows) + kept_lines(s, rows) + coheadline_lines(s, rows)
    out += calibrated_paragraph(s, rs)
    out += ["| Case | 16 quarters: median (5-95%), months | 28 quarters | Robustness at 16 q | at 28 q |", "|---|---|---|---|---|"]
    kinds = []
    for label, _, _, a, r in PAIRS:
        cells = []
        for k in QUARTERS:
            kind, txt = reading(floor(s, a, r, k))
            kinds.append(kind)
            c = claim(s, 1, k, a, r)
            if kind == "neither" and c is not None:
                txt += f" ('> 1 month' holds in {pct(c.min_share)} to {pct(c.max_share)} of draws across specifications)"
            cells.append(txt + reading_mc(s, floor(s, a, r, k)))
        out.append(f"| {label} | {band(cell(s, a, r, 16))} | {band(cell(s, a, r, 28))} | {cells[0]} | {cells[1]} |")
    n = len(kinds)
    out += [
        "",
        f'**Which results are robust.** A claim "the delay exceeds X months" is *robust* when it holds in at least {pct(rs)} of draws '
        f"under every one of the run's model specifications and bottleneck rules, and *robustly false* when it holds in at most "
        f"{pct(1 - rs)} under every one (the plan's rule, unchanged; D-HC-11). A reading marked *within Monte Carlo error* rests on a "
        f"share within two binomial standard errors (at the line, {n_draws(s.cfg):,} draws) of its line: the run's draws cannot tell "
        f"which side of the line it falls, so that floor or ceiling could move by one threshold (FIX-054). Of these {n} cells, {kinds.count('robust')} are robust, "
        f"{kinds.count('robust false')} robustly false and {kinds.count('neither')} neither. "
        + (
            "No size claim is robust for any headline case: some specification keeps even '> 1 month' below the bar (section 2). "
            if kinds.count("robust") == 0
            else ""
        )
        + "Read the medians as what the default model expects, not as robust findings."
        + (
            " The mix row, the direction the record shows, has no robustness verdict, S. 4281 decision line, depth slice or "
            "decomposition in this run: the plan registered the no-reprioritisation, full-priority and fold pairs, so every "
            "registered claim sits on rows the record does not show (AR9b M3)."
            if claim(s, 1, 16, "M-mix", "TC") is None
            else ""
        ),
        "",
    ]
    r4 = pair_diff(s.draws, ("M", "R4"), ("M", "TC"))
    if r4 is not None:  # the stress test the run carries
        out += [
            f"**Stress test.** A sustained broad cutoff of the West's Chinese inputs (R4, a stress test, not a scenario) gives "
            f"{f1(r4['a'])} months at 16 quarters (5-95%: {f1(r4['p05'])} to {f1(r4['p95'])}; per-draw change against the truce "
            f"collapse {r4['change']:+.1f}), US holds, no reprioritisation.",
            "",
        ]
    sc = scenarios(s)
    out += [
        "**By certification scenario** (which limb of sec. 3(c)(2) the allies file; reported side by side, never averaged). Median "
        "(5-95%) at 16 quarters; for the default scenario, then its robust reading:",
        "",
        "| Scenario | " + " | ".join(p[0] for p in PAIRS) + " |",
        "|---|" + "---|" * len(PAIRS),
    ]
    for c in sc:
        row = []
        for _, _, _, a, r in PAIRS:
            if c == d:
                _, txt = reading(floor(s, a, r, 16), c)
                row.append(f"{band(cell(s, a, r, 16, c))}; {txt}{reading_mc(s, floor(s, a, r, 16), c)}")
            else:
                row.append(band(cell(s, a, r, 16, c)))
        out.append(f"| {c}{' (default)' if c == d else ''} | " + " | ".join(row) + " |")
    mirror = paired_change(s.run_dir, "cert_CA_mirror", mode_of(s.cfg))  # limb (A) on its narrow reading (FIX-073)
    out += [
        "",
        "The scenarios: "
        + "; ".join(f"{c}: {CERT_TEXT[c]}" for c in sc if c in CERT_TEXT)
        + "."
        + (
            f" Limb (A) on its narrow reading, the allies adopting licensing with a policy of denial themselves (`cert_CA_mirror`, "
            f"{spec_class(s, 'cert_CA_mirror')} as C-A's rule before D-HC-02, not as a reading of the text), gives "
            f"{f1(mirror['spec'])} months in the first column, against {f1(mirror['base'])} for the default: the delay comes from "
            "the allied cut itself, whichever government imposes it."
            if mirror is not None
            else ""
        )
        + " The default scenario's reading "
        "covers every other specification. Another scenario's robust reading rests on its own specification alone (at the default "
        "structure and the lead slice, across the bottleneck rules), so it is not comparable with the default's and is not shown "
        "here: the model card's floors table gives it, by scenario (FIX-072, AR6 M5).",
        "",
    ]
    if s.cert8b is not None:
        b = s.cert8b
        b = b[(b.allied == "M") & (b.retaliation == "TC") & (b.series == SERIES) & (b.q_since_cut == 16) & (b.cert == d)].set_index("response")
        if {"R-component", "R-direct"} <= set(b.index):
            out += [
                f"**BIS's response after a (B) filing** moves the no-reprioritisation reference at 16 quarters from {f1(b.loc['R-component', 'p50'])} months "
                f"(the (c)(3) reach at the low end of its range) to {f1(b.loc['R-direct', 'p50'])} (the high end), against "
                f"{f1(b.loc['unspecified', 'p50']) if 'unspecified' in b.index else 'n/a'} with the reach unspecified.",
                "",
            ]
    return out


COVERED = (
    "covered facilities (sec. 3(g)(9)): advanced-node fabs of entities headquartered in China, and any fab owned by or "
    "affiliated with the sec. 5949(j)(3) entities (SMIC, YMTC, CXMT), Hua Hong, Huawei or a Chinese toolmaker"
)
# the rest-of-fleet cost applies the servicing and spares denials to every fab; the bill reaches covered facilities only
REST_REACH = (
    "This loss applies the servicing and spare-parts denials to every fab in the rest of the fleet, but the bill reaches them "
    "only at " + COVERED + " (secs. 3(c)(1)(B), 3(c)(3)(B)-(C); the countrywide controls reach new equipment, not servicing "
    "or spares), so it overstates the cost on the non-covered mature-node fabs by an amount not yet measured."
)


def rest_text(s: Sources) -> str:
    """The rest of China's fleet's loss at 16 quarters under each response (the run's rest_cost6.csv: US holds, the lead slice, the
    share of the rest of the fleet's output lost, median, and its value a year at the fab-gate value), with the reach caveat
    (REST_REACH)."""
    f = s.run_dir / "rest_cost6.csv"
    if not f.exists():
        return ""
    r = pd.read_csv(f)
    r = r[
        (r.regime == "hold")
        & (r.part == "total")
        & (r.q_since_cut == 16)
        & (r.p == LEAD["p"])
        & (r.smic_op == LEAD["smic_op"])
        & r.policy.isin(["none", "mix", "floor", "full"])
    ]
    if not len(r):
        return ""
    lo, hi = r.p50.min(), r.p50.max()
    # the dollar range at the fab-gate value's own low and high ends, where the run's file carries them (FIX-073)
    vr = (
        f"; ${r.usd_bn_yr_p50_low_value.min():.0f}bn to ${r.usd_bn_yr_p50_high_value.max():.0f}bn across that value's own range"
        if {"usd_bn_yr_p50_low_value", "usd_bn_yr_p50_high_value"} <= set(r.columns)
        else ""
    )
    # the reach caveat leads, so the dollar figure is not quoted without it
    return (
        " The bill still costs China's other fabs under every response, by an amount the model overstates. "
        + REST_REACH.replace("This loss applies", "The model applies", 1)
        + f" In the model, the rest of China's fleet loses {pct(lo)} to "
        f"{pct(hi)} of its output at 16 quarters (median, US holds; about ${r.usd_bn_yr_p50.min():.0f}bn to "
        f"${r.usd_bn_yr_p50.max():.0f}bn a year at its central fab-gate value{vr}; `rest_cost6.csv`), through the same service fade "
        "and parts mechanism (section 4). The model does not carry this loss's effect on the "
        "West's own supply of mature-node chips, nor on how deep China's retaliation goes, which it draws on its own (FIX-073, "
        "AR7 ML2)."
    )


def stockpile_text(s: Sources) -> str:
    """Stockpiling before the cut, which the bill names (sec. 3(c)(4)), as the run carries it (FIX-073): `surge` and
    `pullforward`'s paired median changes against the default at 16 quarters (US holds, no reallocation; the default bottleneck
    rule)."""
    su, pf = (paired_change(s.run_dir, k, mode_of(s.cfg)) for k in ("surge", "pullforward"))
    if su is None or pf is None:
        return ""
    return (
        " **Stockpiling before the cut**, which the bill itself names (sec. 3(c)(4)), is the `surge` specification (Chinese orders "
        f"surge between passage and the cut): it moves the no-reprioritisation reference by {su['change']:+.1f} months at 16 "
        f"quarters (the median of the per-draw changes; `pullforward`, buying ahead that runs off anyway, {pf['change']:+.1f}); "
        "both are in the gate."
    )


# The headline by lever (FIX-074), read only from validation/results/lever_decomposition.csv for the document's run (its
# arms: each of the US lever, the Dutch layer with KR and SG, and the Japanese layer on or off; its contrasts, per draw with paired
# bootstrap intervals). No figure is typed here.
LEVER_FILE = "lever_decomposition.csv"
LEVER_ARMS = ("default", "us_only", "us_nl", "us_jp")
LEVER_CONTRASTS = ("allied_layer", "nl_given_us", "jp_given_us", "nl_x_jp_given_us", "us_given_allies")


# The robustness specifications reported beside the headline, each an earlier default or a structural alternative, in plain
# words. One sentence each, from the run's own
# paired draws (paired_change); a spec the run does not carry prints nothing.
BESIDE_SPECS = {
    "drift_independent": "the 22 scanner drift rows and the 6 process-tool drift rows drawn each on its own (D246's copula runs per "
    "mechanism), the copula at correlation 0, in place of the copula at "
    "correlation 0.5 (D246; drawn independently was the rule from D124 until block MT)",
    "leak_goods": "one leakage row for whole tools and parts alike, in place of leakage by class",
    "esc_origin_lever": "the etch chucks on the lever of their ceramics' origin (Japan), in place of their tool vendor's",
    "tc_cells_shared": "finished LFP cells cut at the truce collapse's shared depth, in place of their own row",
    "west_supply_absolute": "non-Chinese supply capacity for the West's inputs growing at a fixed placeholder rate, in place of growing with the West's demand",
    "chip_growth_hbm_all": "China's chip growth applied to every chip made whichever chain binds, so the yield part adds logic dies "
    "with no HBM to pair them with when the HBM chain binds (the rule before block CGH; the default applies it "
    "to the logic chain's chips only)",
    "front_end_pooled": "CXMT's DRAM scanners counted in the logic chain's front end, with their share of the AI fabs' scanners fading "
    "on CXMT's gentler DRAM yield curve (the rule before block SPL; the default fades the logic chain's scanners on "
    "SMIC's N+2 curve alone)",
    "near_pooled": "CXMT's commodity-DRAM tools counted among the logic chain's near donors, so the mix channel and the idle pool move "
    "them onto logic lines (the rule before block TIDY; the default takes CXMT's share, fleet.logic.ai_hbm_share, out of "
    "the tools moved, while the service channel's donors keep the whole near pool, as servicers are not firm-specific)",
    "licensed_cap_fill": "the US cap on licensed chip exports binding only the fill state's stream, so a rationed stream can pass it, "
    "in place of the cap on every licensed export in both states (the rule before FX11)",
    # the compliant cards and the demand response
    "compliant_none": "no stream of licence-free export-compliant cards (RTX Pro 6000D and the like, below the export thresholds, so no "
    "licence and no measure reaches them), in place of the stream block CC added (the rule before block CC)",
    "compliant_stock0_none": "the starting stock without the compliant cards China bought in 2025-26, Epoch's data-centre stock as "
    "researched, in place of those cards in the stock (the rule before block DR)",
    "demand_response_off": "no demand-side response to the cut, in place of block DR's: `nonfab.response.lag_q` quarters after China's "
    "own chip shortfall, Beijing lifts its rationing of licensed purchases in a share of draws that rises with "
    "the shortfall, within the US cap, and smuggled additions rise with it, their joint extra never taking the "
    "stock above the baseline's (D268, D273; the rule before block DR)",
    "mem_value_constant": "one constant inference value (mem.alt_inference_value) for every chip with capacity-tier memory, whatever "
    "the tier's share of the chips (the rule before block MEMT; the default values such a chip at an HBM chip's "
    "rate up to the prefill share of the quarter's chips and at the decode value beyond it)",
    # the lag basis, the leased stock's bound and the licence lift
    "lag_basis_level": "a delay dating China's level on its no-cut path as it is, so a quarter in which that path itself falls (the "
    "remote-access rule taking part of the compute leased abroad in both arms) reads as months of delay around it, "
    "in place of carrying that quarter at the path's last rise (the rule before FX13)",
    "rent_fu_bound_one": "the leased part of China's frontier-usable starting stock bounded only at the whole stock, though its three "
    "rows are drawn apart, in place of at most the largest share Q4's record allows (`conv.fu.rent_share_max.<T>`; "
    "the rule before FX13)",
    "licensed_lift_quarterly": "Beijing's lift of licence rationing re-decided every quarter, so it can lift for one quarter and ration "
    "again, in place of a lift that, once taken, holds for the rest of the run (the rule before FX13)",
    # two alternatives beside an unchanged default
    "litho_uptime_floor": "China's whole Western scanner fleet, AI and non-AI lines alike, kept running, as far as their parts allow, at "
    "no less than 93.5% of the fleet for eight quarters after the cut (the lowest annual utilisation the record "
    "retains from 2023-26: SMIC 2025, its 2023-24 downturn lows left out as demand-driven), then left to the "
    "parts channels as in the default; the service fade is not floored. The record is fab- and company-level "
    "utilisation, mostly non-AI output (YMTC NAND; SMIC consolidated), so the floor mainly sustains non-AI "
    "output; its fabs ran on supply outside the modelled channels, so neither the scanners' own parts nor "
    "the rest's held output's wear on the other tools' parts draw on those channels (the AI side's still does; D-RS-FLT-03)",
    "alt_tier_tsv": "the capacity-tier memory (HiBL) made on the HBM chain's back end (TSV, deposition, thinning, bonding, metrology), "
    "so a cut on those tools shrinks the tier with the HBM chain's binding step, in place of a tier no HBM-tool cut "
    "touches",
    # the West's outbidding
    "west_outbid_capped": "the West's outbidding of other buyers held back by the same recovery limit as new non-Chinese supply, so a "
    "data-centre buyer that can outbid regains a cut input only on the market's replacement clock (up to 60 "
    "quarters for magnets), in place of outbidding outside that limit for the components a data centre or "
    "its equipment maker buys (the rule before block OBC)",
    # the HBM back-end tool imports
    "hbm_import_flat": "China's Western imports of HBM back-end tools held flat at a multiple of lithography's import pace (about 4% "
    "of each fleet a quarter at the centrals), in place of tool additions that follow the HBM line's drawn capacity "
    "path (CXMT's build-out as SemiAnalysis's path gives it, about 0.16 a quarter compound, 21-29% of the end-2026 "
    "capacity a quarter over 2027-28; its end is the drawn growth break under growth_phase two, which no source "
    "states; D277), less what "
    "domestic tools supply (the rule before block HIP)",
    # the demand response's cap and the RF generators' domestic ramp
    "response_cap_step": "China's demand response (more licensed and smuggled chips after a shortfall) capped only at the stock's "
    "shortfall in the quarter its chips arrive, so once the older chips the cut withheld would have retired, "
    "the response's younger chips could leave the stock slightly above the no-cut baseline (by at most 0.002% "
    "of it in 12 of 1,000 toy draws), in place of a response that never takes the stock above the baseline in "
    "any quarter (the rule before FX16)",
    "rf_ramp_endpoints": "the domestic share of replacement RF generators for China's Western etch fleet on a ramp between two drawn "
    "end points, whose slope is never drawn (about 12 share points a year at the centrals, up to 50 at the "
    "corners), in place of a drawn pace, about 2.5 points a year at the central (0 | 0.025 | 0.08, a judgement set "
    "below the 2-4 points a year the all-market record shows over 2021-24 and the flat 2025; D278) (the rule before "
    "block RFP)",
    # the HBM back end's coupling to the logic scanners
    "hbm_beta_logic": "the throughput of China's HBM back-end tools (TSV etch, deposition, bonding, thinning, metrology, on the memory "
    "maker's and the packagers' lines) cut when SMIC-class immersion scanners are down, through the same coupling as "
    "the logic line's own etch and track tools, which no record supports for the HBM line, in place of HBM back-end "
    "capacity that does not read the logic scanners' shortfall (the rule before block HBC)",
    # the rented pool's run-off (D-HC-61, D281)
    "rented_runoff_none": "a remote-access rule removing the whole covered leased pool in the quarter it takes effect, in place of "
    "covered contracts that run off (a small on-demand share at once, the rest wound down over a drawn "
    "window or run to the end of their terms) (the rule before v3's rented run-off)",
    "west_perf_embodied": "the West's compute-per-watt gain carried only by each quarter's new hardware, not by the whole fleet (D250's "
    "rule, reverted by D252: a fall in the West's level removes no compute and a recovery is booked again as new "
    "hardware, so a dip and recovery reads as a negative West delay)",
    # the West's compute per watt, the scanner drift, and the allied leakage
    "west_perf_fleet": "the West's compute-per-watt gain applied to its whole installed fleet (the rule before D309; the default "
    "before block MT2 and from D252 to D309)",
    "drift_common": "the scanner drift rows scaled by one severity factor and kept inside about five times their centrals, in place of "
    "each row on its own range, coupled by a copula (the rule from block MT to block MT2)",
    "ally_leak_all": "one leakage row and delivery window for an allied lever's tools, parts and servicing alike (the rule before block MT2)",
    "ally_leak_class": "allied parts and servicing leaking for good at the US lever's class rows",
    "ally_leak_service": "allied parts denied in full after the 1.3-quarter delivery window (the rule before D251; the window is "
    "measured on 2023 Dutch scanner deliveries, not on parts)",
    "draws_uniform": "every range drawn uniform, in place of PERT with its mode at the stated central",
    "growth_slip": "China's node and yield roadmap slipping with its lithography shortfall",
}


def beside_changes(run_dir: Path, mode: str, specs=tuple(BESIDE_SPECS), qs=(16, 28)) -> dict[str, dict[int, dict]]:
    """{spec: {q: paired_change(...)}} for the specs the run's robustness draws carry (at both quarters)."""
    out: dict[str, dict[int, dict]] = {}
    for sp in specs:
        got = {q: paired_change(run_dir, sp, mode, q=q) for q in qs}
        kept = {q: v for q, v in got.items() if v is not None}
        if len(kept) == len(got):
            out[sp] = kept
    return out


def hidden_change(s: Sources, sp: str, c: dict) -> str:
    """Where the median of the per-draw changes rounds to 0.0 (most draws do not move, e.g. the West's delay is 0 in most
    draws), the mean change, the 5th percentiles and the share of draws moved by more than 0.1 month, and the full-priority expected
    delay where it moves; '' where the median change already shows the effect or nothing moves."""
    if abs(c["change"]) >= 0.05 or "mean_change" not in c:
        return ""
    parts = []
    if c["moved"] > 0:
        parts.append(f"mean change {round(c['mean_change'], 2) + 0.0:+.2f}, {pct(c['moved'])} of draws moved by more than 0.1 month")
    if abs(c["spec_p05"] - c["base_p05"]) >= 0.05:
        parts.append(f"5th percentile {f1(c['spec_p05'])} against {f1(c['base_p05'])}")
    b, x = (spec_mean(s.run_dir, k, mode_of(s.cfg)) for k in ("default", sp))
    if b is not None and x is not None and abs(x["mean"] - b["mean"]) >= 2 * max(b["se"], 0.01) and abs(x["mean"] - b["mean"]) >= 0.05:
        parts.append(f"full priority's expected delay {x['mean']:+.2f} against {b['mean']:+.2f}")
    return ("; the median change hides: " + "; ".join(parts)) if parts else ""


def beside_lines(s: Sources) -> list[str]:
    """One sentence per newly listed robustness spec (BESIDE_SPECS): its paired median change against the default at 16 and 28
    quarters (US holds, no reallocation; the run's bottleneck rule), as stockpile_text gives surge's."""
    ch = beside_changes(s.run_dir, mode_of(s.cfg))
    if not ch:
        return []
    n = next(iter(ch.values()))[16]["n"]
    out = [
        "**Alternatives reported beside the headline** (block MT; each a specification of the gate on the same draws: the median of "
        f"the per-draw changes against the default, US holds, no reprioritisation, {n:,} draws):",
        "",
    ]
    for sp, c in ch.items():
        extra = ""
        if sp == UNIFORM and (u := uniform_pair(s.run_dir, mode_of(s.cfg))):  # the full-priority row under it too
            extra = f" Under full-priority reallocation, {u[16]['change']:+.1f} at 16 and {u[28]['change']:+.1f} at 28: " + uniform_full_text(u) + "."
        out.append(
            f"- `{sp}` ({BESIDE_SPECS[sp]}): {c[16]['change']:+.1f} months at 16 quarters (median {f1(c[16]['spec'])} against "
            f"{f1(c[16]['base'])}" + hidden_change(s, sp, c[16]) + f"), {c[28]['change']:+.1f} at 28." + extra
        )
    return out


HELD_TEXT = {  # model.heldslices blocks (configs/toy.yaml held_slices), in plain words
    "etch_headroom": (
        "China's etch capacity over its lithography capacity at the start (`etch.headroom`) held",
        "below 1 etch binds and the first part of the scanner fade costs no chips; above 1 lithography binds; no line-level "
        "equipment list settles which (FE3-9)",
    ),
    "light_src_r_keep": (
        "The share of a scanner light source's refurbishment a cut leaves (`litho.light_src.r_keep`) held",
        "the high tail of the first row is scanners short of light-source refurbishment and resist as much as the fade "
        "(review AR13 F2); the row's range spans a cut that leaves almost none to one that leaves almost all",
    ),
    "cut_effectiveness_part": (
        "The share of the denied flow of US parts that a cut stops (`scenario.cut_effectiveness.part`) held",
        "the high tail's draws sit at the high end of this row (review AR13 F2)",
    ),
    "fade_floor": (
        "The long-run floor of an unserviced scanner's output (`svc.scanner_q1.floor`, under model.fade_floor row) held",
        "no source gives the floor's level; the headline takes the strongest assumption, no floor, so its output heads to zero (FE1-1; AR9b A4)",
    ),
}


def held_lines(run_dir: Path, q: int = 16) -> list[str]:
    """The held-row slices (model.heldslices, the run's held_slices.csv): per block, the median relative delay at q quarters at each
    held value beside the drawn result, US holds, no reprioritisation; slices, never averaged. Nothing where the run lacks the file."""
    f = run_dir / "held_slices.csv"
    if not f.exists():
        return []
    d = pd.read_csv(f)
    d = d[(d.allied == "M") & (d.retaliation == "TC") & (d.q_since_cut == q)]
    out = []
    for b, g in d.groupby("block", sort=False):
        what, why = HELD_TEXT.get(b, (f"`{g.param.iloc[0]}` held", ""))
        drawn = g[g.setting == "drawn"]
        cells = "; ".join(f"{r.value:g}: {f1(r.p50)} ({f1(r.p05)} to {f1(r.p95)})" for r in g[g.setting != "drawn"].itertuples())
        out.append(
            f"- {what} at each value, relative delay at {q} quarters, US holds, no reprioritisation, median (5-95%): {cells}"
            + (f"; as drawn {f1(drawn.p50.iloc[0])}" if len(drawn) else "")
            + (f". {why[0].upper() + why[1:]}." if why else ".")
            + " Slices, never averaged (`held_slices.csv`, step hcheld)."
        )
    return out


def lever_split(run: str, results: Path = HI.RESULTS) -> dict | None:
    """The document's run's lever split: {arm: median} for LEVER_ARMS, {contrast: (median, lo, hi)} for LEVER_CONTRASTS, and n (draws);
    None where the file is not here, does not name the run, or lacks an arm, contrast or column."""
    f = results / LEVER_FILE
    if not f.exists():
        return None
    d = pd.read_csv(f)
    need = {"run", "kind", "name", "median", "contrast_median", "contrast_median_lo", "contrast_median_hi", "n_draws"}
    if not need <= set(d.columns):
        return None
    d = d[d.run.astype(str) == run]
    a = d[d.kind == "arm"].drop_duplicates("name").set_index("name")
    c = d[d.kind == "contrast"].drop_duplicates("name").set_index("name")
    if not (set(LEVER_ARMS) <= set(a.index) and set(LEVER_CONTRASTS) <= set(c.index)):
        return None
    out: dict = {k: float(a.loc[k, "median"]) for k in LEVER_ARMS}
    out.update({k: tuple(float(c.loc[k, x]) for x in ("contrast_median", "contrast_median_lo", "contrast_median_hi")) for k in LEVER_CONTRASTS})
    out["n"] = int(d["n_draws"].iloc[0])
    return out


def lever_text(run: str, results: Path = HI.RESULTS, full: int | None = None, where: str = "the opening's figures") -> str:
    """FIX-074: the headline by lever (the US lever alone, each ally's layer added to it, both), and whether the two allies' layers
    overlap or reinforce (the interaction, both minus the sum of each added alone, as its own measured contrast with its interval);
    '' where the file does not name the run. FIX-075 (RP4): each ally's layer is said to be added to the US lever alone; medians of
    per-draw differences are said not to add, so no reader subtracts; `full` (the number of the run's robustness draws the opening's
    figures use; `where` names those figures) is named beside this file's first n."""
    k = lever_split(run, results)
    if k is None:
        return ""
    x, lo, hi = k["nl_x_jp_given_us"]
    nl, jp, both = k["nl_given_us"][0], k["jp_given_us"][0], k["allied_layer"][0]
    inter = f"the median of the per-draw interaction (both added together minus the sum of each added alone) is {x:+.1f} [{lo:+.1f}, {hi:+.1f}] months"
    joint = (
        "The two allies' layers overlap: "
        if hi < 0
        else "The two allies' layers reinforce each other: "
        if lo > 0
        else "Whether the two allies' layers overlap or reinforce each other is not resolved: "
    ) + inter
    draws = f"this run's first {k['n']:,} lead-slice draws, `validation/results/{LEVER_FILE}`" + (
        f"; {where} use all {full:,} of the run's robustness draws, so their medians differ slightly from these" if full else ""
    )
    return (
        f"**By lever** ({draws}; medians at 16 quarters, US holds, no reprioritisation): the US's own controls alone give "
        f"{f1(k['us_only'])} months, and all three levers {f1(k['default'])}. Added to the US lever alone, the Dutch layer (with the "
        f"Korean and Singaporean bonder levers, which follow it) adds {f1(nl)} months, the Japanese layer {f1(jp)} months and both "
        f"together {f1(both)} months; the US lever adds {f1(k['us_given_allies'][0])} once both are on. Each is the median of the "
        "per-draw differences, and such medians do not add, so the overlap is measured on its own. " + joint + " (FIX-074)."
    )


def mirror_caveat(classes: pd.DataFrame | None) -> str:
    """FIX-075 (RP4): the clause that `cert_CA_mirror` is superseded on evidence as C-A's mapping, read from
    validation/robustness/spec_classes.csv; '' where the spec is live or unclassified."""
    c = str(classes.set_index("spec").loc["cert_CA_mirror", "class"]) if classes is not None and "cert_CA_mirror" in set(classes.spec) else "unclassified"
    return f", {c} as C-A's rule before D-HC-02, not as a reading of the text" if c == "superseded on evidence" else ""


def held_text(s: Sources) -> str:
    """The rows the depth slices hold (the run's depth_slices.param and .with; D-HC-23), and the truce-collapse group
    rows that stay drawn on their own record."""
    dc = s.cfg.get("depth_slices") or {}
    held = [dc.get("param", "retal.TC.depth")] + list(dc.get("with") or [])
    split = (s.cfg.get("model") or {}).get("tc_depth", "shared") == "split"
    from model.core import _tc_groups  # the cells' own row under model.tc_cells own

    groups = _tc_groups(s.cfg) if split else {}
    drawn = [f"`{r}` ({', '.join(groups[r])})" for r in groups if r not in held]
    return (
        " and ".join(f"`{h}`" for h in held)
        + " held at each depth"
        + ("" if not drawn else " (" + "; ".join(drawn) + (" stays" if len(drawn) == 1 else " stay") + " drawn on its own record)")
    )


UNIFORM = "draws_uniform"


def uniform_pair(run_dir: Path, mode: str, allied: str = "M-full", retaliation: str = "TC") -> dict[int, dict]:
    """A pair's reading under `draws_uniform` (every range drawn uniform) against the default (PERT) on the same draws, at
    each of QUARTERS ({q: paired_change(...)}); {} where the run's robustness draws do not carry it."""
    got = {q: paired_change(run_dir, UNIFORM, mode, q=q, allied=allied, retaliation=retaliation) for q in QUARTERS}
    out = {q: v for q, v in got.items() if v is not None}
    return out if len(out) == len(got) else {}


def uniform_full_text(u: dict[int, dict]) -> str:
    """'the median is 0.2 at 16 quarters and 4.2 at 28 (against 0.0 and 0.1), with > 1 month in 36% and 68% of draws (against 28% and
    37%)': full priority under uniform draws."""
    qs = sorted(u)
    return (
        "the median is "
        + " and ".join(f"{f1(u[q]['spec'])} at {q} quarters" if i == 0 else f"{f1(u[q]['spec'])} at {q}" for i, q in enumerate(qs))
        + " (against "
        + " and ".join(f1(u[q]["base"]) for q in qs)
        + "), with > 1 month in "
        + " and ".join(pct(u[q]["spec_over_1"]) for q in qs)
        + " of draws (against "
        + " and ".join(pct(u[q]["base_over_1"]) for q in qs)
        + ")"
    )


def full_under_one(s: Sources, f: pd.Series) -> str:
    """The full-priority conclusion (the median under one month), with its check: where the median under `draws_uniform`
    reaches 1 month at a quarter, the statement is said to fail there and the uniform reading is given beside it."""
    if not f.p50 < 1:
        return ""
    u = uniform_pair(s.run_dir, mode_of(s.cfg))
    fails = [q for q in sorted(u) if u[q]["spec"] >= 1]
    if not fails:
        return (
            " With full-priority reallocation the median is under one month: whether China can and will reallocate decides whether "
            "the bill buys a delay in AI compute at all."
            + (f" (It holds with every range drawn uniform, `{UNIFORM}`, too: {uniform_full_text(u)}.)" if u else "")
        )
    return (
        " With full-priority reallocation the median is under one month under the default draws (PERT, each range's mode at its "
        f"central), but not with every range drawn uniform (`{UNIFORM}`): there {uniform_full_text(u)}, so at "
        + " and ".join(str(q) for q in fails)
        + " quarters whether full priority leaves the bill a delay depends on how the ranges "
        "are drawn. Whether China can and will reallocate still decides most of the bill's delay."
    )


def section2(s: Sources) -> list[str]:
    """Section 2 of the brief: what the answer turns on."""
    fs, rs, nd = s.cfg["robustness"]["fragile_share"], s.cfg["robustness"]["robust_share"], n_draws(s.cfg)
    out = [
        "## 2. What it turns on",
        "",
        f'For each headline cell, the specifications under which "the delay exceeds 1 month" holds in under {pct(fs)} of draws (share of '
        "draws in brackets, lowest first): what would have to be true for the claim to fail.",
        "",
        "TABLEHEAD",
    ]
    seen: list[str] = []
    rows, any_floor = [], False
    for label, _, _, a, r in PAIRS:
        for k in QUARTERS:
            c, f = claim(s, 1, k, a, r), floor(s, a, r, k)
            b = _binding(c.binding_specs) if c is not None else []
            more = int(c.n_binding) - len(b) if c is not None and c.n_binding == c.n_binding else 0
            fails = "; ".join(f"{sp} ({share_mc(v, fs, nd)}{sup(s, sp)})" for sp, v in b) + (f"; and {more} more" if more > 0 else "")
            if not b:
                low = _binding(f.binding_above, 1) if f is not None and f.floor_full != f.floor_full else []  # binds '> 1' itself
                fails = (
                    (
                        f"no specification below {pct(fs)}; lowest: "
                        + (f"{low[0][0]} ({low[0][1]}{sup(s, low[0][0])})" if low else share2(c.min_share))
                        + f" ('> 1 month' is {c.verdict})"
                    )
                    if c is not None
                    else "not in the run"
                )
            has = f is not None and f.floor_full == f.floor_full and f.next_threshold == f.next_threshold
            any_floor |= has
            nb = _binding(f.binding_above, 3) if f is not None and has else []
            nxt = f"> {f.next_threshold:g} months: " + "; ".join(f"{sp} ({share_mc(v, rs, nd)}{sup(s, sp)})" for sp, v in nb) if f is not None and has else ""
            seen += [sp for sp, _ in b + nb]
            rows.append((label, k, fails, nxt))
    i = out.index("TABLEHEAD")
    if any_floor:
        out[i : i + 1] = ["| Case | Quarters | '> 1 month' fails if | Above the robust floor: the next threshold, held back by |", "|---|---|---|---|"]
        out += [f"| {a} | {k} | {x} | {y} |" for a, k, x, y in rows]
    else:
        out[i : i + 1] = ["| Case | Quarters | '> 1 month' fails if |", "|---|---|---|"]
        out += [f"| {a} | {k} | {x} |" for a, k, x, _ in rows]
    live_out, live_named, live_blocks = live_default_lines(s)
    out += live_out
    seen += live_named
    tail = upper_tail_lines(s)
    out += tail
    seen += re.findall(r"`([^`]+)` [-\d.]+ \(", tail[-1]) if tail else []
    named = [sp for sp in dict.fromkeys(seen) if sp in SPEC_TEXT]
    if named:
        out += ["", "What the specifications mean: " + "; ".join(f"`{sp}`: {SPEC_TEXT[sp]}" for sp in named) + "."]
    certs = [sp for sp in dict.fromkeys(seen) if sp.startswith("cert_")]
    if certs:
        out += [
            "",
            f"**Certification conditions.** {len(certs)} of the binding specifications are certification scenarios ("
            + ", ".join(f"`{c}`" for c in certs)
            + "). Which limb the allies file is their governments' choice under the bill, not a fact "
            "the model can learn, so these are conditions to read in section 1's scenario table, not uncertainty to be resolved."
            + (
                f" Setting them aside does not make the 16-quarter claims robust: in the live set within {default_scenario(s)}, the "
                "specifications in the second table keep them under the robust line."
                if live_blocks
                else ""
            ),
        ]
    h, f = cell(s, "M", "TC", 16), cell(s, "M-full", "TC", 16)
    h28, f28 = cell(s, "M", "TC", 28), cell(s, "M-full", "TC", 28)
    if h is not None and f is not None:
        out += [
            "",
            f"**Full-priority reallocation.** If China moves tools to its AI fabs at full priority, the no-reprioritisation reference's median falls "
            f"from {f1(h.p50)} to {f1(f.p50)} months at 16 quarters"
            + (f" and from {f1(h28.p50)} to {f1(f28.p50)} at 28" if h28 is not None and f28 is not None else "")
            + f"; the delay exceeds one month in {pct(f.share_over_1)} of draws at 16 quarters"
            + (
                f" ({pct(als['over_1'])} under the allied-spares rule before D251, `ally_leak_service`)"
                if (als := spec_mean(s.run_dir, "ally_leak_service", mode_of(s.cfg))) is not None
                else ""
            )
            + f", against {pct(h.share_over_1)} without reallocation."
            + full_under_one(s, f)
            + rest_text(s),
        ]
    if st := stockpile_text(s).strip():
        out += ["", st]
    if bl := beside_lines(s):
        out += [""] + bl
    if hl := held_lines(s.run_dir):
        out += ["", "**Held-row slices** (block MT; the run's draws with one row held, beside the drawn result):", ""] + hl
    none = paired_change(s.run_dir, "cert_none", mode_of(s.cfg))
    if lv := lever_text(s.run, full=none["n"] if none else None):
        out += ["", lv]
    out += [
        "",
        "**The S. 4281 choice and the depth of China's retaliation (D-HC-12).** The plan's policy choice enacts S. 4281 if the expected "
        "relative delay at 16 quarters exceeds 0 months.",
    ]
    if s.depth_flip is not None and s.depth_decisions is not None and len(s.depth_flip):
        dd = s.depth_decisions[s.depth_decisions.decision == "policy"]
        sets = list(dict.fromkeys(dd.setting))
        out += [
            f"Expected relative delay at 16 quarters (months) with {held_text(s)}, beside the drawn result, and "
            "the depth at which the choice changes (step hcdepth):",
            "",
            "| Pair | " + " | ".join(sets) + " | Choice changes at depth |",
            "|---|" + "---|" * (len(sets) + 1),
        ]
        any_stand_in, close_cells, reversed_cells = False, [], []
        for r in s.depth_flip.itertuples():
            x = dd[(dd.allied == r.allied) & (dd.retaliation == r.retaliation) & (dd.q_since_cut == r.q_since_cut)].set_index("setting", drop=False)
            d = drawn_se(s, r.allied, r.retaliation, int(r.q_since_cut))
            stand_in = d[1] if d is not None else None
            vals = []
            _, revs = choice_reversals(s, r.allied, r.retaliation, int(r.q_since_cut))
            for st in sets:
                if st not in x.index:
                    vals.append("")
                    continue
                txt, used = policy_cell(s, x.loc[st], stand_in)
                any_stand_in |= used
                if "too close to call" in txt:
                    close_cells.append(f"{pair_label(r.allied, r.retaliation)} at {st}")
                if st == "drawn" and revs:  # the drawn choice is conditional on the allied-spares rule and the draws
                    txt = (
                        txt[:-1] + f"; **conditional**: {reversal_text(revs)}: too close to call across these rules, dependent on "
                        "the allied-spares rule and the sampling)"
                    )
                    reversed_cells.append(pair_label(r.allied, r.retaliation))
                vals.append(txt)
            fl = flip_text(s, r, stand_in)
            any_stand_in |= "†" in fl
            out.append(f"| {pair_label(r.allied, r.retaliation)} | " + " | ".join(vals) + f" | {fl} |")
        out += [
            "",
            f"**Monte Carlo error** (FIX-054; deviation D233). Each expected delay is a mean over the run's {n_draws(s.cfg):,} draws, "
            "with its Monte Carlo standard error (MC s.e.: the per-draw delays' standard deviation over the square root of the number "
            "of draws). Where the mean is within two standard errors of the 0-month threshold the run cannot tell its sign, and the cell "
            "reads *too close to call* in place of a choice: at this run's precision the bill and no bill are indifferent there, and more "
            "draws, not a different reading, would be needed to say which side it falls. The plan's rule (enact if the expected delay "
            "exceeds 0) is unchanged."
            + (f" Too close to call here: {'; '.join(close_cells)}." if close_cells else "")
            + (
                f" Marked *conditional* ({'; '.join(reversed_cells)}): the drawn choice is resolved at the default rules but reverses "
                "under the allied-spares rule before D251 (`ally_leak_service`; `ally_leak_all`, the rule before D248) or with every "
                "range drawn uniform (`draws_uniform`), each read from the run's robustness draws; the expected delay is under a month "
                "either way, so read the cell as too close to call between those rules, not as the model's verdict."
                if reversed_cells
                else ""
            )
            + (
                " † The held-depth columns of this run carry no standard error of their own (model.depthslices writes one from the next "
                "canonical run on); the drawn column's standard error for the same pair stands in for them."
                if any_stand_in
                else ""
            ),
        ]
    else:
        out += [
            "The choice at fixed depths and the depth at which it flips (step hcdepth: depth_decisions.csv, depth_flip.csv) are not in "
            f"run {s.run}; they come from the next canonical run."
        ]
    return out


def indifferent_note(s: Sources, pair: str) -> str:
    """For an EVPI line: where the pair's choice at current information (the drawn expected delay against 0) is within Monte Carlo
    error, say so (FIX-054). The EVPI itself is continuous in the mean at the threshold (max(E[Y], 0) changes by at most |E[Y]| when
    the sign does), so its value stands; only the choice it is measured against is not resolved."""
    a, _, r = pair.partition(", ")
    d = drawn_se(s, a.strip(), r.strip(), 16) if r else None
    if d is None or not MC.close(d[0], 0.0, d[1]):
        return ""
    return f" (the choice at current information is too close to call at {d[2]:,} draws: mean {d[0]:.2f}, MC s.e. {d[1]:.2f})"


def evpi_lines(s: Sources, skip: dict[str, str]) -> list[str]:
    """For the S. 4281 choice: per decision, the EVPI and the parameters whose share of it is above their noise floor
    (voi_decisions.csv above_noise_ranked; D-HC-23, AR R3). A decision whose EVPI is at or below its noise floor, or where two or
    more parameters each settle all of it (EVPPI = EVPI: the estimator cannot rank them at so small an EVPI), is reported as settled,
    with no shares. Rows the model does not read (`skip`) are not counted; one ranked above the listed rows is named after them."""
    if s.voi_decisions is None:
        return []
    D = s.voi_decisions[(s.voi_decisions.kind == "learnable") & s.voi_decisions.decision.str.startswith("enact")].copy()
    if not len(D):
        return []
    share, above = ("share_ranked", "above_noise_ranked") if "share_ranked" in D else ("share_of_evpi", "above_noise")
    out = [
        "",
        "For the S. 4281 choice itself: the value of perfect information (EVPI, months of expected delay) and the parameters whose "
        "share of it is above its noise floor (95% permutation floor; shares at or under the floor are not shown, "
        "`validation/results/voi_decisions.csv`):",
        "",
    ]
    for dname, g in D.groupby("decision", sort=False):
        m = re.search(r"\(([^)]*)\)$", dname)
        code = m.group(1) if m else dname
        a_, _, r_ = code.partition(", ")
        pair = pair_label(a_.strip(), r_.strip()) if r_ else code
        evpi, fl = float(g.evpi.iloc[0]), float(g.noise_floor_95.max())
        a = g[g[above].astype(bool)].sort_values(share, ascending=False)
        note = indifferent_note(s, code)
        if r_ and not note and getattr(s, "run_dir", None) is not None:  # a choice the default resolves but the allied-spares rule or uniform draws reverse
            base, revs = choice_reversals(s, a_.strip(), r_.strip())
            if base is not None and revs:
                note = (
                    f" (the choice at the defaults, {base['choice']} at {base['mean']:+.2f}, reverses: {reversal_text(revs)}; this "
                    "EVPI is measured within the default rules and does not see that)"
                )
        sat = a[a[share] >= 0.999]
        if evpi <= fl * (1 + 1e-9):
            out.append(
                f"- {pair}{note}: EVPI {evpi:.3g} months, at or below its noise floor ({fl:.3g}): the choice is settled; no parameter's "
                "share is distinguishable from noise."
            )
        elif len(sat) >= 2:
            out.append(
                f"- {pair}{note}: EVPI {evpi:.3g} months (noise floor {fl:.3g}); {len(sat)} parameters each remove all of it (EVPPI = "
                "EVPI), which at an EVPI this small says the estimator cannot rank them, not that each decides the choice: settled "
                "for practical purposes."
            )
        elif (dse := drawn_se(s, a_.strip(), r_.strip(), 16) if r_ else None) is not None and evpi < dse[1]:
            out.append(
                f"- {pair}{note}: EVPI {evpi:.3g} months, under the expected delay's own Monte Carlo s.e. ({dse[1]:.2f}): settled for "
                "practical purposes; the shares of so small an EVPI are not shown."
            )
        else:
            read = a[~a.param.isin(list(skip))]
            top = read.head(3)
            over = a[a.param.isin(list(skip)) & (a[share] >= (top[share].min() if len(top) else 0))]
            if not len(top):
                out.append(f"- {pair}{note}: EVPI {evpi:.3g} months; no parameter the model reads has a share above its noise floor.")
                continue
            out.append(
                f"- {pair}{note}: EVPI {evpi:.3g} months; "
                + ", ".join(f"`{x.param}` {pct(getattr(x, share))}" for x in top.itertuples())
                + "."
                + (
                    ""
                    if not len(over)
                    else " Also ranked above them, not counted: "
                    + "; ".join(f"`{x.param}` {pct(getattr(x, share))}, {skip[x.param]}" for x in over.itertuples())
                    + "."
                )
            )
    return out


def two_shares(r) -> str:
    """'0% | 33%': the size claims' and the S. 4281 choice's shares of a worth_learning row, where the file carries them."""
    c, p = getattr(r, "claims_share", np.nan), getattr(r, "policy_share", np.nan)
    return f"{pct(c) if c == c else 'n/a'} | {pct(p) if p == p else 'n/a'}"


def ordinal(n: int) -> str:
    """An integer as an English ordinal ("1st", "12th", "23rd")."""
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def blind_lines(s: Sources) -> list[str]:
    """The ranking is within each response row; what decides between the rows is not a parameter it can rank. The mix rows'
    ranks from worth_learning.csv. The elicitation is retired (D-HC-41), so no question is said to go to it."""
    w = s.worth
    rank = dict(zip(w.param, w.rank_voi)) if "rank_voi" in w.columns else {}
    mix = [
        f"`{p}` ranks {ordinal(int(rank[p]))} ({pct(float(w.set_index('param').loc[p, 'voi_score']))})"
        for p in ("realloc.mix.reach", "realloc.consumables.ceiling")
        if p in rank and rank[p] == rank[p]
    ]
    out = [
        "",
        "This ranking is within each response row: the plan's decisions read the rows they are set on, so a row that only decides "
        "between the responses scores little or nothing. What decides between the rows (the mix channel's ceiling, lag and reach; "
        "the idle share of the AI fabs' other lines) is not a parameter it can rank"
        + (": " + " and ".join(mix) if mix else "")
        + ". It is the research section 1 names; no elicitation is pending for any of it (retired 2026-10-26, D-HC-41), so these "
        "stay open and the rows stay side by side.",
    ]
    return out


# ---- what would settle a row, and what drives the band's width ------------------------------------------------------------------

SETTLE_MARK = re.compile(r"(?:What would settle it|What would settle this|What would settle|Would settle(?: it)?|Settle (?:it )?with)\s*[:,]?\s*", re.I)
ELICIT = re.compile(r"\b(?:the |an |expert )?elicitation(?:'s)?(?: package)?(?: \(T\d+\)| question T\d+)?(?: or | and )?", re.I)


_DERIVATIONS: dict[str, pd.DataFrame | None] = {}


def _derivations() -> pd.DataFrame | None:
    f = ROOT / "evidence" / "tables" / "derivations.csv"
    if "d" not in _DERIVATIONS:
        _DERIVATIONS["d"] = pd.read_csv(f, dtype=str, keep_default_na=False) if f.exists() else None
    return _DERIVATIONS["d"]


def settle_text(param: str, limit: int = 300) -> str | None:
    """What would settle a row, in its derivation's own words (evidence/tables/derivations.csv: the reason's "What would
    settle it: ..." sentence, the current reason before any earlier one; D-HC-41 asks each re-derived judgement to state it), with any
    mention of the retired elicitation taken out; None where the reason states none."""
    d = _derivations()
    if d is None or "param_id" not in d.columns:
        return None
    x = d.loc[d.param_id == param, "reason"]
    if not len(x):
        return None
    for part in (x.iloc[0].split(" [")[0], x.iloc[0]):
        m = SETTLE_MARK.search(part)
        if not m:
            continue
        rest = part[m.end() :]
        # a sentence ends at a full stop outside parentheses and not after an abbreviation ("e.g.", "i.e.", "cf.")
        end = next(
            (
                e
                for e in re.finditer(r"(?<=[a-z0-9)%'\]])\.(?=\s|$)", rest)
                if rest[: e.start()].count("(") <= rest[: e.start()].count(")") and not re.search(r"\b(?:e\.g|i\.e|cf|vs|etc)$", rest[: e.start()])
            ),
            None,
        )
        txt = ELICIT.sub("", rest[: end.start()] if end else rest).strip(" ;,.")
        txt = re.sub(r",?\s+(?:or|and)(?:\s+(?:the|an))?$", "", txt).strip(" ;,.")  # "..., or the [elicitation]"
        if not txt:
            continue
        return txt if len(txt) <= limit else txt[:limit].rsplit(" ", 1)[0] + "..."
    return None


def narrow_routes(s: Sources, param: str) -> list[str]:
    """The "What would narrow it" cell: the row's own derivation (settle_text), the open question that names it, the decision
    record's evidence for rows set by bounding (SETTLE); else that it is open. The expert elicitation is retired (D-HC-41): no row is
    sent to it."""
    how = []
    if st := settle_text(param):
        how.append(st)
    q = question_for(s, param)
    if q is not None:
        how.append(f"open question {q.question_id}" + ("" if str(q.kind) == "interview" else f" ({q.kind})") + f": {q.question}")
    if param in SETTLE:
        how.append(SETTLE[param])
    return how or ["open: no record in the corpus measures it (re-derivation, D-HC-41) and no elicitation is pending"]


WIDTH_OUTPUT = "fade+hold, none, 16q"  # validation/results/variance_share*.csv: the headline (US holds, no reprioritisation, 16 q)


def width_parts(results: Path = HI.RESULTS, k_groups: int = 3, k_rows: int = 5) -> dict | None:
    """What drives the width of the no-reprioritisation band at 16 quarters: the groups with the largest share of its variance
    and the rows with the largest first-order index above their noise floor (variance_share.csv; rows the model does not read or tied
    to another left out), with their grades. The groups from the joint fit where the file has it (share_joint: its
    shares add up to its own explained variance, total, and joint is True), else from each group's own additive fit, whose total is
    only what those fits attribute (joint False). None where the files lack them."""
    g, v = _csv(results / "variance_share_groups.csv"), _csv(results / "variance_share.csv")
    if g is None or v is None or not {"output", "group", "share_additive"} <= set(g.columns):
        return None
    g = g[g.output == WIDTH_OUTPUT]
    joint = "share_joint" in g.columns and g.share_joint.notna().any()
    if joint:
        total = float(g.loc[g.group == "all inputs (joint linear fit)", "share_joint"].iloc[0])
        col = "share_joint"
        g = g[~g.group.isin(["all inputs (joint linear fit)", "not attributed by the joint fit"])]
    else:
        total = float(g["share_additive"].clip(lower=0).sum())  # what the fit attributes at all
        col = "share_additive"
    g = g[g[col] > 0].sort_values(col, ascending=False).head(k_groups)
    blank = lambda c: v[c].fillna("").astype(str).isin(["", "False", "nan"]) if c in v.columns else True  # noqa: E731
    keep = v[blank("unread") & blank("tied_to")]
    if "above_noise" in v.columns:
        keep = keep[keep.above_noise.astype(str) == "True"]
    rows = keep.sort_values("variance_share", ascending=False).head(k_rows)
    if not len(g) or not len(rows):
        return None
    return dict(
        total=total,
        joint=joint,
        groups=list(zip(g.group, g[col])),
        rows=list(zip(rows.param, rows.variance_share, rows.grade.fillna("").astype(str) if "grade" in rows else [""] * len(rows))),
    )


def sobol_first_order(run_dir: Path | None, output: str = "relative delay, fade, hold, no reallocation") -> float | None:
    """The sum of the first-order Sobol indices of the run's own Sobol step (p6_sobol.csv) on the headline output, over the rows it
    varies and reads (screened rows left out): near 1, the output is close to additive in those rows. None where the file is not
    there."""
    f = Path(run_dir) / "p6_sobol.csv" if run_dir is not None else None
    if f is None or not f.exists():
        return None
    so = pd.read_csv(f)
    so = so[so.output == output]
    if "screened_out" in so.columns:
        so = so[so.screened_out.fillna("").astype(str).isin(["", "False", "nan"])]
    return float(so.S1.sum()) if len(so) else None


def width_text(s: Sources | None, results: Path = HI.RESULTS, lead: str = "**What drives the width of the band.** ", settle: int = 2) -> str:
    """One paragraph on what makes the no-reprioritisation band (16 quarters, US holds) wide, read from the variance-share
    files, with what would settle its largest rows (their derivations' own words); '' where the files lack it."""
    w = width_parts(results)
    if w is None:
        return ""
    h = cell(s, "M", "TC", 16) if s is not None else None
    band_txt = f" ({f1(h.p05)} to {f1(h.p95)} months)" if h is not None else ""
    weak = [p for p, _, gr in w["rows"] if gr in ("C", "D", "", "none", "nan")]
    grades = ", ".join(f"`{p}` {pct(x)} (grade {gr or 'none'})" for p, x, gr in w["rows"])
    pairs = [(p, settle_text(p)) for p, _, _ in w["rows"][:settle]]
    st = [f"`{p}`: {x}" for p, x in pairs if x]
    tot = w.get("total", sum(x for _, x in w["groups"]))
    if w.get("joint"):
        s1 = sobol_first_order(getattr(s, "run_dir", None))
        n = s.cfg.get("stochastic", {}).get("draws") if s is not None and isinstance(getattr(s, "cfg", None), dict) else None
        head = (
            f"Of the variance of the 5-95% band for no further reprioritisation at 16 quarters{band_txt}, one fit on every input at "
            f"once explains {pct(tot)} out of sample; the largest groups: "
            + ", ".join(f"{g} ({pct(x)})" for g, x in w["groups"])
            + f". The other {pct(1 - tot)} the fit does not attribute: curvature, interactions, and inputs too small to separate"
            + (f" on {n:,} draws" if n else "")
            + (
                f" (the run's Sobol step, on the inputs Morris ranks highest, finds the output close to additive: their first-order "
                f"indices sum to {pct(s1)} of the variance they make with every other input at its central)"
                if s1 is not None
                else ""
            )
            + " (`validation/results/variance_share_groups.csv`, share_joint). "
        )
    else:
        head = (
            f"Of the variance of the 5-95% band for no further reprioritisation at 16 quarters{band_txt}, an additive fit on each "
            f"group's rows attributes {pct(tot)} to the groups, most of it to the "
            + ", ".join(f"{g} rows ({pct(x)})" for g, x in w["groups"])
            + f"; the other {pct(1 - tot)} each group's own fit does "
            "not attribute (`validation/results/variance_share_groups.csv`). "
        )
    return (
        lead
        + head
        + "By row, the largest first-order indices are "
        + grades
        + " (`validation/results/variance_share.csv`; each row's own, overlapping, not shares of a whole). "
        + (
            (f"All {len(weak)} of these rows" if len(weak) == len(w["rows"]) else f"{len(weak)} of these {len(w['rows'])} rows")
            + " are judgements graded C or below or ungraded, and the re-derivation found no "
            "record that pins them (D-HC-41). "
            if weak
            else ""
        )
        + (f"What would settle the largest, in their derivations' words: {'; '.join(st)}." if st else "")
    )


def width_lines(s: Sources) -> list[str]:
    """The width paragraph as lines (none when there is no text)."""
    t = width_text(s)
    return [t, ""] if t else []


def decision_not_width(s: Sources, w: pd.DataFrame, skip: dict[str, str]) -> str:
    """The ranking below is for the plan's decisions, not the band's width: how many of the listed rows have no share of the
    size claims' loss (worth_learning.csv claims_share)."""
    x = w[~w.param.isin(list(skip))]
    if "claims_share" not in x.columns or not len(x):
        return ""
    zero = int((x.claims_share.fillna(0) < 0.01).sum())
    return (
        " **This ranks what would change the plan's decisions, chiefly the S. 4281 choice (enact or no bill), not what would "
        "narrow the size of the delay**"
        + (f": {zero} of the {len(x)} rows below have under 1% of the size claims' share" if zero else "")
        + "; the band's width comes from the rows above."
    )


def section3(s: Sources, top: int = 6) -> list[str]:
    """Section 3 of the brief: what would settle it (the top parameters by value of information)."""
    skip = not_read(s)
    ranked = s.worth.sort_values("voi_score", ascending=False)
    keep = ranked[~ranked.param.isin(list(skip))].head(top)
    w = ranked[ranked.voi_score >= keep.voi_score.min()] if len(keep) else ranked.head(top)
    out = (
        ["## 3. What would settle it", ""]
        + width_lines(s)
        + [
            "The parameters whose learning would most reduce the expected loss of the plan's decisions. The value of information is the "
            "mean, over the two decisions (the size claims at 16 quarters, and the S. 4281 choice), of the share of each one's expected loss "
            "that learning the parameter would remove (EVPPI / EVPI, each counted only above its noise floor; "
            "`validation/results/worth_learning.csv`, `docs/GAP_LIST.md`). It is not a share of any one loss: the two shares are beside it."
            + decision_not_width(s, w, skip),
            "",
            "| Rank | Parameter | What it is | Value of information (mean) | Size claims' share | S. 4281 choice's share | Evidence grade | What would narrow it |",
            "|---|---|---|---|---|---|---|---|",
        ]
    )
    changed: list[str] = []
    marked: list[str] = []
    i = 0
    for r in w.itertuples():
        if r.param in skip:
            marked.append(r.param)
            out.append(
                f"| (not ranked) | `{r.param}` | {plain(s, r.param)}. **Not counted:** {skip[r.param]} | {pct(r.voi_score)} | "
                f"{two_shares(r)} | {r.grade if r.grade == r.grade else 'none'} | not worth learning while the model does not read it |"
            )
            continue
        i += 1
        how = narrow_routes(s, r.param)
        out.append(
            f"| {i} | `{r.param}` | {plain(s, r.param)} | {pct(r.voi_score)} | {two_shares(r)} | "
            f"{r.grade if r.grade == r.grade else 'none'} | {'; '.join(how)} |"
        )
        a, b = range_of(s.params_used, r.param), range_of(s.params_now, r.param)
        if a and b and a != b:
            changed.append(f"`{r.param}` (this run drew {a}; the current tables have {b})")
    if changed:
        out += ["", "Changed since this run, so the next canonical run will re-rank them: " + "; ".join(changed) + "."]
    if marked:
        out += [
            "",
            f'Rows marked "not ranked" ({", ".join(f"`{m}`" for m in marked)}) are in this run\'s value of information but the '
            "model does not read them now (D-HC-23): they are not counted in the ranking, which continues below them.",
        ]
    out += blind_lines(s)
    out += evpi_lines(s, skip)
    if s.ib is not None:
        gov = s.ib[s.ib.band.astype(str).str.startswith("governing")]
        specs = gov[~gov.subject.astype(str).str.startswith("default")]
        if len(specs):
            out += [
                "",
                "For the binding specifications: a specification leaves the robustness gate only by failing a test of its own mechanism, "
                "registered before its data (D-HC-11). "
                + import_gate_text(specs, s.cfg)
                + " Idle tools have no clean exit test: the obvious public data (SMIC's and CXMT's "
                "utilisation) have been seen (D-HC-36). Campaign c16's record makes a large parked pool unlikely, which leans towards "
                "net_ai rather than net, but it measures neither (D-HC-39). " + HI.IDLE_OPEN + " The certification scenarios are settled "
                "only by what the allies file.",
            ]
    return out


def import_gate_text(specs: pd.DataFrame, cfg: dict) -> str:
    """The import-response backtest's governing verdicts, each subject read against the run's config: a mechanism the default
    carries (model.surge, model.pullforward: D-HC-49) is tested as the default, its alternative (`no_<subject>`) being the gate's
    specification; any other subject is a specification in the gate. Inconclusive leaves each where it is."""
    model = cfg.get("model") or {}
    on = lambda x: str(x.subject) in ("surge", "pullforward") and bool(model.get(str(x.subject)))  # noqa: E731
    word = {"surge": "surge", "pullforward": "pull-forward"}
    dflt = [x for x in specs.itertuples() if on(x)]
    rest = [x for x in specs.itertuples() if not on(x)]
    # the backtest's own words name its "default" the mechanism off and its "spec" the mechanism on
    # (pipeline.validation.import_backtest); with the mechanism the default's, they are restated in the run's terms
    restate = {
        "primary S cell neither excludes the default nor the spec": "the primary S cell excludes neither the surge nor `no_surge`",
        "the Q conjunction is not met": "the Q conjunction that would rule out the pull-forward is not met",
    }
    why = lambda x: restate.get(str(x.decided_by), str(x.decided_by))  # noqa: E731
    parts = []
    if dflt:
        parts.append("the default's " + " and ".join(f"{word[str(x.subject)]} ({x.verdict.lower()}: {why(x)})" for x in dflt))
    parts += [f"`{x.subject}` ({x.verdict.lower()}: {x.decided_by})" for x in rest]
    if not dflt:
        return "The import-response backtest tests the import parts of these specifications: " + "; ".join(parts) + ". Inconclusive leaves them in the gate."
    return (
        "The import-response backtest tests the import mechanisms: " + "; ".join(parts) + ". Inconclusive leaves the default's "
        "mechanisms in the headline and their alternatives ("
        + ", ".join(f"`no_{x.subject}`" for x in dflt)
        + ") in the gate"
        + (", and the other specifications in it too." if rest else ".")
    )


def factor_only(s: Sources) -> float | None:
    """The calibrated reading on YMTC's common response factor alone (headline_calibrated.csv, H1 median, M, TC, 16 q), for section
    4's history-weighted sentence (FIX-072)."""
    return factor_only_of(s.calibrated)


def factor_only_of(c: pd.DataFrame | None) -> float | None:
    """The calibrated factor-only headline (default spec, M/TC, 16 quarters, p50), or None."""
    if c is None or c.empty:
        return None
    x = c[
        (c.spec == "default")
        & (c.bottleneck_mode == "min")
        & (c.weighting == "registered")
        & (c.allied == "M")
        & (c.retaliation == "TC")
        & (c.q_since_cut == 16)
        & (c.section == "H1")
        & (c.statistic == "p50")
    ]
    return float(x.calibrated.iloc[0]) if len(x) else None


def prior_predictive_text(pp: pd.DataFrame, bold: bool = True) -> str:
    """The prior predictive checks counted by kind: model outputs against observations, and input rows against the evidence
    they were derived from (close to circular)."""
    b = (lambda t: f"**{t}**") if bold else (lambda t: t)
    ok = pp.verdict == "consistent"
    if "kind" not in pp.columns:
        return f"{b('Prior predictive checks')}: {int(ok.sum())} of {len(pp)} consistent."
    o, i = pp.kind == "output", pp.kind == "input"
    return (
        f"{b('Prior predictive checks')}: {int((ok & o).sum())} of {int(o.sum())} model outputs consistent with their observations ("
        + ", ".join(f"`{q}`" for q in pp.loc[o, "model_quantity"])
        + f"); {int((ok & i).sum())} of {int(i.sum())} input rows reproduce "
        "the evidence they were derived from, which is close to circular (a check of the derivation, not of the model)."
    )


def audit_text(audit: pd.DataFrame, bold: bool = True) -> str:
    """The audit's stratum-weighted error rate (the estimate for the evidence base; the sample is stratified by grade), the
    unweighted rate with its interval, and the stratum with the highest rate (validation/audit/results.csv)."""
    a = audit.set_index("stratum")
    u, w = "all (unweighted)", "all (weighted by stratum size)"
    if u not in a.index:
        return ""
    head = "**Independent audit**" if bold else "Independent audit"
    out = f"{head} of {int(a.loc[u, 'sampled'])} evidence rows, sampled by grade: errors in "
    if w in a.index:
        out += (
            f"{pct(a.loc[w, 'error_rate'])} of the evidence base (weighted by stratum size); {pct(a.loc[u, 'error_rate'])} of the "
            f"{int(a.loc[u, 'verifiable'])} rows it could verify"
        )
    else:
        out += f"{pct(a.loc[u, 'error_rate'])} of the {int(a.loc[u, 'verifiable'])} rows it could verify"
    ci = str(a.loc[u, "error_rate_ci95"]) if "error_rate_ci95" in a.columns else ""
    if re.match(r"^[\d.]+-[\d.]+$", ci):
        lo, hi = (float(x) for x in ci.split("-"))
        out += f" (95% interval {pct(lo)} to {pct(hi)})"
    out += f"; major errors in {pct(a.loc[u, 'major_error_rate'])}" + (f" ({pct(a.loc[w, 'major_error_rate'])} weighted)" if w in a.index else "")
    st = a[~a.index.astype(str).str.startswith("all") & (a.verifiable > 0)]
    if len(st):
        top = st.error_rate.idxmax()
        out += f". The highest error rate was in grade {top}: {int(st.loc[top, 'errors'])} of {int(st.loc[top, 'verifiable'])} verified"
    return out + "."


RECON_NOTE = "The check is on the model's inputs; no independent estimate of the bill's effect exists (AR9b L4)."


def section4(s: Sources) -> list[str]:
    """Section 4 of the brief: how much to trust it."""
    out = ["## 4. How much to trust it", ""]
    if sl := HI.smic_line(s.smic, s.smic_id):  # led by the informative statistic
        out.append("- **" + sl.replace(" (", "** (", 1))
    hm = s.hm.set_index("episode").nroy_share
    out.append(
        "- **History matching** on four past episodes (share of draws not ruled out): "
        + ", ".join(f"{k} {pct(v)}" for k, v in hm.items())
        + ". Only YMTC constrains the model; calibrated parameters are not adopted."
    )
    out += [f"- {x}" for x in HI.history_lines(s.smic, s.run, factor_only=factor_only(s))]  # FIX-063, FIX-072
    out.append(f"- {prior_predictive_text(s.pp)}")
    ov = s.rc.ranges_overlap.astype(bool)
    miss = s.rc.loc[~ov, "quantity"].tolist()
    out.append(
        f"- **Reconciliation** with independent estimates (CTS, Epoch, SemiAnalysis): {int(ov.sum())} of {len(ov)} ranges overlap"
        + (f"; not: {'; '.join(miss)}" if miss else "")
        + ". "
        + RECON_NOTE
    )
    if s.ib is not None:
        gov = s.ib[s.ib.band.astype(str).str.startswith("governing")]
        out.append(
            "- **Import-response backtest** (China's tool imports around past control dates, governing band): "
            + "; ".join(f"{x.subject} {x.verdict.lower()}" for x in gov.itertuples())
            + "."
        )
    g = s.grades[s.grades.context == "main"].grade.replace("", "none").value_counts()
    out.append(
        f"- **Evidence grades** of the model's {int(g.sum()):,} parameter rows in the current tables (A best, D weakest; none: judgement with no graded "
        "evidence): " + ", ".join(f"{k} {int(v)}" for k, v in g.sort_values(ascending=False).items()) + "."
    )
    at = audit_text(s.audit)
    if at:
        out.append(f"- {at}")
    out += (
        [
            "",
            "**Known limitations.**",
            "",
            "- Most parameters rest on the project's own reading of the evidence (judgements, many grade D or ungraded); "
            "`docs/ASSUMPTION_REGISTER.md` lists each one's derivation.",
            "- The result is a delay relative to the West, at the lead slice; other slices (set-up loss probability, SMIC operating point) "
            "are in the robustness set, never averaged in.",
            "- Structural choices made after results were seen are registered as deviations, not undone; the robustness table carries the alternatives.",
            f"- {HI.mechanism_limitation(s.run)}",
        ]
        + card_limitations(s)
        + ["- Not a point forecast of China's compute, and not a statement about any single firm or fab (`docs/MODEL_CARD.md`)."]
    )
    return out


def demand_limit(cfg: dict | None) -> str:
    """The demand-side limitation as the run has it: partial under model.demand_response on (rented compute, the stockpile and the
    compliant cards do not respond), none under demand_response off."""
    if demand_on(cfg):
        return (
            "China's demand-side response is partial (licensed purchases and smuggled chips answer the shortfall; compute rented "
            "abroad, the stockpile and the compliant cards do not; block DR)"
        )
    return "China gets no demand-side response (compute rented abroad, smuggled chips and licensed imports follow the same paths with and without the bill)"


def card_limitations(s: Sources) -> list[str]:
    """The model card's material limitations, in brief, by the direction they push the delay, with the uniform-draws reading
    of full priority where the run's robustness draws carry it."""
    u = uniform_pair(s.run_dir, mode_of(s.cfg))
    pert = (
        "- **How the ranges are drawn.** Every range whose central is off its midpoint is drawn Beta-PERT (mode at the central), "
        "about a third narrower than uniform"
        + (f"; with every range drawn uniform (`{UNIFORM}`), under full-priority reallocation " + uniform_full_text(u) if u else "")
        + " (section 2)."
    )
    up, down = direction_items(s.run_dir, s.cfg, s.params_used, pair_diff(s.draws, ("M+JPresist", "R0"), ("M", "R0")))
    return [
        "- **Further limitations** (the model card's, `docs/MODEL_CARD.md`, Known limitations), by the direction they push the delay. "
        "*Up* (they overstate China's delay): "
        + demand_limit(s.cfg)
        + "; the US lever's reach is applied fleet-wide (small; block ST); "
        + "; ".join(up)
        + ". *Down* "
        "(they flatter China): Chinese toolmakers have no capacity limit; ion implant, "
        "inspection and metrology and advanced deposition, where China's domestic share is lowest, are not modelled; moving a scanner "
        "between fabs costs only a derating, which flatters full priority; " + "; ".join(down) + ". *Either way*: the scanner service "
        "fade is uncalibrated in the years the service is cut (no history tests it)"
        # under chip_growth_hbm logic (the default, D267) only the design part of China's chip growth counts when its HBM chain
        # binds, so the clause is printed only under chip_growth_hbm all
        + ("; China's chip growth is overstated when its HBM chain binds" if (s.cfg.get("model") or {}).get("chip_growth_hbm", "all") != "logic" else "")
        + ".",
        pert,
    ]


def _central(params_used: pd.DataFrame, name: str) -> str | None:
    x = params_used[params_used.param == name] if "param" in params_used.columns else params_used.iloc[:0]
    return str(x.value_central.iloc[0]).strip() or None if len(x) else None


def direction_items(run_dir: Path, cfg: dict, params_used: pd.DataFrame, resist: dict | None) -> tuple[list[str], list[str]]:
    """Limitations by the direction they push the delay, each sized from the run where it carries the size (held
    slices, paired robustness changes, the photoresist companion `resist`, the run's own parameter centrals and config); in words
    otherwise. Returns (up, down): Up overstates China's delay, Down flatters China."""
    model = cfg.get("model") or {}
    up, down = [], []
    held = pd.read_csv(run_dir / "held_slices.csv") if (run_dir / "held_slices.csv").exists() else None
    if model.get("fade_floor", "none") == "none":
        ff = (
            held[(held.block == "fade_floor") & (held.allied == "M") & (held.retaliation == "TC") & (held.q_since_cut == 16) & (held.setting != "drawn")]
            if held is not None
            else pd.DataFrame()
        )
        ff = ff[ff.value > 0] if len(ff) else ff
        up.append(
            "an unserviced scanner's output has no floor, the strongest assumption on the fade"
            + (
                " (a floor of "
                + " or ".join(f"{r.value:g}" for r in ff.itertuples())
                + " gives "
                + " or ".join(f1(r.p50) for r in ff.itertuples())
                + " months at 16 quarters, `held_slices.csv`)"
                if len(ff)
                else ""
            )
        )
    if model.get("service_scope", "fleet") == "fleet":
        up.append(
            "servicing is cut across China's whole fleet, while the bill's servicing and spares denials reach covered facilities "
            "only (the countrywide control reaches US-produced equipment, not servicing), which drains the donor pool the "
            "reallocation rows draw on and overstates the rest of the fleet's loss (FE9 F8; AR9b H1)"
        )
    if model.get("resist") == "bill":  # ArF resist is in the headline (D-HC-49); its part is given beside the headline
        down.append(
            "other materials sold to covered facilities (beyond Japanese ArF photoresist, which is in the headline) are within "
            "the text's reach but not modelled"
        )
    elif resist is not None:
        down.append(
            f"photoresist and other materials sold to covered facilities are within the text's reach but outside the headline "
            f"(the companion `M+JPresist`: {resist['change']:+.1f} months at 16 quarters, with no retaliation)"
        )
    else:
        down.append("photoresist and other materials sold to covered facilities are within the text's reach but outside the headline")
    gs = paired_change(run_dir, "growth_slip", mode_of(cfg))
    down.append(
        "China's node and yield roadmap does not slip when tools and service are cut"
        + (f" (`growth_slip`: {gs['change']:+.1f} months at 16 quarters)" if gs is not None else "")
    )
    if model.get("dom_tool_parts", "none") == "none":
        down.append(
            "Chinese-made tools carry no Western subsystems: the imported RF, vacuum and flow parts of domestic toolmakers are "
            "not cut by default (`dom_tool_parts: none`; the variant `dom_tool_parts` is not in this run's robustness set)"
        )
    mem = _central(params_used, "mem.alt_share_max")
    down.append(
        "substitute memory can stand in for missing HBM on unsourced rows (`mem.alt_share_max`"
        + (f" central {mem}" if mem else "")
        + ", `mem.alt_inference_value`), which makes an HBM cut cheaper for China"
    )
    fu, fr = _central(params_used, "conv.fu.share_new.T2k"), _central(params_used, "nonfab.rented.fu_share")
    if (cfg.get("model") or {}).get("stock_def", "all") == "all":  # D-PILZ-MERGE-ALLCOMPUTE-01: every chip counts in full
        down.append(
            "compute rented abroad counts in China's stock and the bill does not cut it (Commerce's remote-access rule cuts it in the "
            "baseline and every scenario alike, D287)"
        )
    else:
        down.append(
            "compute rented abroad counts in full in the frontier-usable stock"
            + (f" (share {fr})" if fr else "")
            + " and the bill does not cut it (Commerce's remote-access rule cuts it in the baseline "
            "and every scenario alike, D287), while domestic output counts at a share" + (f" (central {fu})" if fu else "") + ", which dilutes the bill's cut"
        )
    gg = _central(params_used, "west.gate_growth")
    down.append(
        "the West's data-centre power additions grow slowly"
        + (f" (`west.gate_growth` central {gg} a quarter)" if gg else "")
        + ", below the 2024-26 growth the filings cited in "
        "its derivation give, a slowdown judgement that adds months to the West's side"
    )
    return up, down


CERT_SHORT = {"cert_none": "with no allied filing", "cert_CA": "with a limb (A) certification on case-by-case licensing"}


def robust_kinds(s: Sources) -> list[str]:
    """The full-set reading of each headline cell (PAIRS x QUARTERS): robust, robust false or neither (section 1's table)."""
    return [reading(floor(s, a, r, k))[0] for _, _, _, a, r in PAIRS for k in QUARTERS]


def in_short(s: Sources) -> list[str]:
    """The "In short" section: the five things a reader needs first, every figure read from the run.

    The three responses with the idle-tools pair, the filing as the condition with the no-filing figure, that no size claim is
    robust, and what the months mean; the allied layer's part and limb (A)'s two readings, the fade-and-parts share, and what is
    modelled (FIX-073). The condition before the figures; S. 4281's own timing as its own sentence beside the first row; the
    instruction to read the rows together under them; the non-fab share before the decomposition; the fade's no-floor assumption
    beside its share."""
    rs = s.cfg["robustness"]["robust_share"]
    h, mix, full = cell(s, "M", "TC", 16), cell(s, "M-mix", "TC", 16), cell(s, "M-full", "TC", 16)
    if h is None or mix is None or full is None:
        return []
    idle = [r for r in HI.idle_rows(s.run_dir, s.cfg, rs) if "missing" not in r]
    # the first row in the table's own words; the bullets say which response the record shows (FIX-073)
    cs = compute_share_line(s)
    lines = [
        "**In short.** "
        + cs
        + ("In months, the model" if cs else "Four years (16 quarters) after the controls bite, the model")
        + " puts China's installed AI compute behind where it would otherwise be, relative to the West's, by an amount that turns mainly on how "
        "China responds:",
        "",
        # the first row is labelled at the first figure as the upper reference the record argues against, and every
        # row carries its band and share over 1 month, so none reads as the central case (D-HC-21)
        "- **If China makes no further reprioritisation after the cut** (an upper reference, not a central case: the record already "
        "shows China putting AI work first inside its fabs, which this row assumes away): about "
        f"**{f1(h.p50)} months** ({bullet_band(h, s, 'M', of_draws=True)})."
        + slow_sentence(s)
        + (
            f" If China's AI fabs also hold idle tools, about {f1(min(r['p50'] for r in idle))} to {f1(max(r['p50'] for r in idle))} months."
            if len(idle) >= 2
            else ""
        ),
        f"- **If China puts AI work first inside each fab** (mix: the direction the record shows, at no measured speed or extent): "
        f"about **{f1(mix.p50)} months** ({bullet_band(mix, s, 'M-mix')}).",
        f"- **If China gives its AI fabs full priority across its fleet** (its channels have no record): about **{f1(full.p50)} "
        f"months** ({bullet_band(full, s, 'M-full')}).",
        "",
        "Which of these China does is the largest open question (D-HC-21); read the rows together, never the first alone."
        + (" " + nf if (nf := nonfab_text(s.pp, short=True, cfg=s.cfg, run_dir=s.run_dir)) else ""),
        "",
        reach_line(s),
        "",
    ]
    lines += [" ".join(["The rest of this paragraph decomposes the first, upper-reference figure."] + allied_sentences(s) + fade_sentence(s)), ""]
    kinds = robust_kinds(s)
    c = claim(s, 1, 16, "M", "TC")
    one = live_default(s.shares, s.cfg, s.classes, claim_name(s.cfg, 1, 16, "M", "TC"))
    para = []
    if kinds.count("robust") == 0:
        txt = (
            f"No delay size at 16 quarters passes the project's robustness test: under some plausible model variants, even \"more "
            f'than 1 month" holds in fewer than {pct(rs)} of the draws'
        )
        b = _binding(c.binding_specs, 1) if c is not None else []
        parts = []
        if one is not None and one["reading"] != "robust":
            sp = one["by_spec"].index[0]
            parts.append(f"among the variants still in use, as few as {pct(one['lo'])}" + (f" if {SPEC_WHAT[sp]}" if sp in SPEC_WHAT else "") + f" (`{sp}`)")
        if b and b[0][0].startswith("cert_"):
            parts.append(f"{CERT_SHORT.get(b[0][0], 'under `' + b[0][0] + '`')}, {pct(exact_share(s, c, b[0][0], b[0][1]))}")
        # the shares are the lowest over the bottleneck rules, while the medians are the default rule's (FIX-073)
        para.append(
            txt
            + (" (" + "; ".join(parts) + "; at the least favourable of the model's bottleneck rules)" if parts else "")
            + ", so read the figures as what the default model expects, not as established findings."
        )
    used = {x: float(u.p50) for x in ("relative_used_flat", "relative_used_trend") if (u := cell(s, "M", "TC", 16, series=x)) is not None}
    para.append(
        '"Months" means months of China\'s own growth lost, not months of a US-China capability lead'
        + (
            f"; in compute China actually uses, the first figure is about {f1(used['relative_used_trend'])} months if China's use "
            f"share keeps rising and {f1(used['relative_used_flat'])} if it stays flat."
            if len(used) == 2
            else "."
        )
    )
    lines += [" ".join(para), ""]
    m = modelled_text(s.cfg, s.params_used)
    return lines + ([m + modelled_more(s), ""] if m else [])


SPEC_WHAT = {  # the binding live specification in a reader's words, for the first screen
    "mechanisms_all": "China surges orders before the cut, buys imports ahead, holds idle tools and keeps the tool makers' local service staff, all at once",
    "idle_tools": "China's AI fabs hold idle tools and a free donor pool elsewhere",
    "power_stock": "China's data-centre power follows chip demand with a build lag",
}


def exact_share(s: Sources, c: pd.Series | None, spec: str, printed: str) -> float:
    """A binding specification's share as the run computed it (the lowest over the bottleneck rules in the run's
    ROBUSTNESS.csv, all draws), so that pct rounds the exact share and not the verdict table's two-decimal string; the string where
    the run's shares lack it."""
    if s.shares is not None and c is not None:
        x = s.shares[(s.shares.claim == c.claim) & (s.shares.spec == spec) & (s.shares.condition == "all draws")]
        if len(x):
            return float(x.share.min())
    return float(printed)


def slow_sentence(s: Sources) -> str:
    """The first row's figure at S. 4281's own timing (C-B-slow) and under C-A, as its own sentence: the
    headline's (c)(3) timing is SA 6691's."""
    d = default_scenario(s)
    slow, fast, ca = (cell(s, "M", "TC", 16, c) for c in ("C-B-slow", "C-B-fast", "C-A"))
    if d == "C-B-slow" and fast is not None:  # D-HC-49: S. 4281's own timing is the headline, SA 6691's the alternate
        return (
            f" That figure takes the allied rules on S. 4281's own text, which sets them no date; at SA 6691's timing (due with the "
            f"certification, C-B-fast) it is **{f1(fast.p50)}**"
            + (f"; if the allies are certified while keeping case-by-case licensing (C-A), {f1(ca.p50)}" if ca is not None else "")
            + "."
        )
    if d != "C-B-fast" or slow is None:
        return ""
    return (
        f" That figure takes the allied rules at SA 6691's timing; on S. 4281's own text, which sets them no date, it is "
        f"**{f1(slow.p50)}**" + (f"; if the allies are certified while keeping case-by-case licensing (C-A), {f1(ca.p50)}" if ca is not None else "") + "."
    )


MEASURE_NAMES = {"RASA": "RASA", "CSA": "the Chip Security Act", "OVERWATCH": "AI OVERWATCH"}
STREAM_NAMES = {
    "rented": "the compute rented abroad",
    "smuggled": "smuggled chips",
    "licensed": "licensed imports",
    "compliant": "the compliant cards",
    "stockpile": "the stockpile",
}
MEASURE_SPECS = ("measures_all", "ndaa_all_measures", "rasa_bill")


def measure_reach(cfg: dict) -> list[tuple[str, str]]:
    """(measure, stream) for each measure the run's config defines (its `measures` block: CHIPS_<stream> lever keys), in its order."""
    out = []
    for name, keys in ((cfg or {}).get("measures") or {}).items():
        for k in keys or {}:
            if isinstance(k, str) and k.startswith("CHIPS_"):
                out.append((name, k[len("CHIPS_") :]))
    return out


def demand_on(cfg: dict | None) -> bool:
    """Block DR (D268, D273): the demand-side response is in the run (model.demand_response on)."""
    return ((cfg or {}).get("model") or {}).get("demand_response", "off") in ("on", True)


def dr_text(cfg: dict | None) -> str:
    """The demand response as built (model.china.demand_setup; D268, D273): the two streams that answer China's own chip shortfall, a lag
    (`nonfab.response.lag_q`) after it, and the joint cap; "within the US cap" only where the run caps licensed exports, with the
    cap's horizon (cumulative over the run); the latch where the run has model.licensed_lift latch."""
    m = (cfg or {}).get("model") or {}
    cap = m.get("licensed_cap", False) not in (False, None, "none", "off")
    latch = m.get("licensed_lift", "quarterly") == "latch"
    return (
        "licensed purchases, where Beijing lifts its rationing in a share of draws that rises with China's own chip shortfall"
        + (" and, once lifted, keeps it lifted" if latch else "")
        + (", within the US cap (a cumulative total over the run, `nonfab.licensed.cap`, not a rate a year)" if cap else "")
        + ", and smuggled additions, which rise with the shortfall, each a lag "
        "(`nonfab.response.lag_q`) after it; together their extra never takes the stock above its baseline (block DR, D268, D273)"
    )


def nonfab_text(pp: pd.DataFrame | None, short: bool = False, cfg: dict | None = None, run_dir: Path | None = None) -> str:
    """The non-domestic share of what China adds to its compute (prior predictive `nonfab_share_2027`, the prior's median and
    5-95%); '' where the check is not in the file. `short`: the brief's first-screen form (it points to the figures below; the
    card's long form to the brief). What reaches those streams is read from the run: S. 4281 itself none of them; the
    measures that may travel with it (cfg `measures`, named where the run carries their figures, or in the headline under
    model.measures); and, under model.demand_response on, the two streams that answer the cut, sized by
    `demand_response_off` where the run's robustness draws carry it, with the streams that do not respond named. Under the flag off,
    the streams are held fixed and the model has no demand-side response."""
    if pp is None or "model_quantity" not in pp.columns:
        return ""
    x = pp[pp.model_quantity == "nonfab_share_2027"]
    if not len(x) or not {"prior_q05", "prior_q50", "prior_q95"} <= set(x.columns):
        return ""
    r = x.iloc[0]
    head = (
        f"About {pct(r.prior_q50)} of what China adds to its AI compute in 2027 (5-95%: {pct(r.prior_q05)} to {pct(r.prior_q95)}) "
        "is not made in its own fabs (licensed imports, licence-free compliant cards, smuggled chips, stockpiles and compute rented "
        "abroad)"
    )
    model = (cfg or {}).get("model") or {}
    reach = measure_reach(cfg or {})
    inhead = [m for m in (model.get("measures") or [])]
    mode = mode_of(cfg) if cfg else "min"
    figs = run_dir is not None and any(paired_change(run_dir, k, mode) is not None for k in MEASURE_SPECS)
    named = lambda ms: ", ".join(f"{MEASURE_NAMES.get(m, m)} {STREAM_NAMES.get(st, st)}" for m, st in reach if m in ms)  # noqa: E731
    touch = "; S. 4281 itself touches none of it"
    if inhead and named(inhead):
        touch += f" (the measures in these figures do: {named(inhead)})"
    elif figs and reach:
        touch += f" (the measures that may travel with it do: {named({m for m, _ in reach})}; " + (
            "their figures are below)" if short else "the brief gives their figures)"
        )
    if not demand_on(cfg):
        return (
            head + touch + ", and the model holds those streams fixed across the scenarios, so a cut to domestic supply is diluted in "
            "the counted stock. The model gives China no demand-side response: Beijing lifting its own rationing of licensed "
            "purchases is not in it."
        )
    off = paired_change(run_dir, "demand_response_off", mode) if run_dir is not None else None
    return (
        head + touch + ", so a cut to domestic supply is diluted in the counted stock. The model lets two of those streams answer "
        "the cut: "
        + dr_text(cfg)
        + (
            "; switching that response off moves the "
            + ("first figure" if short else "headline delay")
            + f" by {off['change']:+.1f} months (`demand_response_off`, "
            + ("section 2)" if short else "the brief's section 2)")
            if off is not None
            else ""
        )
        + ". Compute rented abroad, the stockpile and the compliant cards follow the same paths with and without the bill: China "
        "renting more compute abroad in answer to the cut is not modelled."
    )


def modelled_more(s: Sources) -> str:
    """Which fabs the bill covers (the non-fab share is on the first screen above it)."""
    return (
        " The bill's servicing, spares and end-use controls reach " + COVERED + "; the model's AI subfleet (SMIC's advanced lines, "
        "the Huawei-linked fabs, CXMT) is covered."
    )


def compute_share_line(s: Sources) -> str:
    """The brief's lead sentence: the condition first (the default filing, the US holding), then the compute-share
    reading in the measure that is not converted through the growth-rate judgements (relative_compute_pct, as the compute paragraph in
    section 1 reads it), worded so it cannot be shortened to "the bill cuts China's compute by X%"; '' for a run without it."""
    rows = [
        ("if China makes no further change to how it runs its fabs", "M"),
        ("if it puts AI work first inside each fab", "M-mix"),
        ("if it gives its AI fabs full priority across its fleet", "M-full"),
    ]
    got = [(lbl, rc) for lbl, a in rows if (rc := cell(s, a, "TC", 16, series="relative_compute_pct")) is not None]
    if not got:
        return ""
    (l0, r0), rest = got[0], got[1:]
    d = default_scenario(s)
    filing = (
        "the allies file the strongest certification the bill allows (C-B-fast)"
        if d == "C-B-fast"
        else f"the allies file certification scenario {d} ({CERT_TEXT.get(d, d)})"
    )
    w = window(s.cfg, s.params_used, 16)
    return (
        f"If {filing} and the US holds its controls, then four years (16 quarters) after the cuts begin"
        + (f" ({w})" if w else "")
        + ", China's installed AI compute, measured against the West's, is lower with the bill than "
        f"without it by about {f1(r0.p50)}% {l0} (5-95% of draws: {f1(r0.p05)} to {f1(r0.p95)}%)"
        + "".join(f"{',' if i < len(rest) - 1 else ', and'} about {f1(r.p50)}% {lbl} ({f1(r.p05)} to {f1(r.p95)}%)" for i, (lbl, r) in enumerate(rest))
        + ". "
        + growth_sentence(growth_dependence(s.run_dir))
    )


def growth_sentence(gd: dict | None) -> str:
    """The compute share is not converted through the growth-rate judgements, but it is not free of them (the run's draws:
    a faster-growing China loses a larger share for the same cut and fewer months); stated from the draws where they are here."""
    head = "This share is not a conversion through the growth-rate judgements, but it is not free of them"
    if gd is None:
        return (
            head + ": for the same cut, a faster-growing China tends to lose a larger share of its compute. The months below "
            "convert the loss at each side's own growth; both turn on the same question, how China responds. "
        )
    return (
        head + " (" + growth_clause(gd) + "). The months below convert the loss at each side's own growth; both turn on the same question, how China responds. "
    )


def bullet_band(c: pd.Series, s: Sources | None = None, allied: str | None = None, of_draws: bool = False) -> str:
    """'5-95%: 2.9 to 17.2; > 1 month in 98% of draws; with a C-A filing, 1.8': a response row's band and share over 1 month, as the In
    short gives each row, and the same row's median under C-A beside the default filing's, the bounding pair of the
    certification route, where the run's grid carries it. With `of_draws`, the first row's: "5-95% of draws" written
    out, and C-A left to the sentence after it (slow_sentence), which gives S. 4281's own timing beside it."""
    out = f"5-95%{' of draws' if of_draws else ''}: {f1(c.p05)} to {f1(c.p95)}; over 1 month in {pct(c.share_over_1)} of draws"
    if not of_draws and s is not None and allied is not None and default_scenario(s) != "C-A":
        ca = cell(s, allied, "TC", 16, "C-A")
        if ca is not None:
            out += f"; with a C-A filing, {f1(ca.p50)}"
    return out


def pair_diff(d: pd.DataFrame | None, a: tuple[str, str], b: tuple[str, str], q: int = 16) -> dict | None:
    """Two pairs of the lead slice's per-draw relative delays (installed, outputs/draws.parquet) on the same draws: {a, b (medians),
    change (the median of the per-draw differences a - b), p05, p95 (of a)}; None where the run's draws lack either."""
    if d is None:
        return None
    pick = lambda al, r: d[(d.series == SERIES) & (d.allied == al) & (d.retaliation == r) & (d.q_since_cut == q)].sort_values("draw")  # noqa: E731
    x, y = pick(*a), pick(*b)
    if not len(x) or len(x) != len(y):
        return None
    xv, yv = x.value.to_numpy(dtype=float), y.value.to_numpy(dtype=float)
    return dict(
        a=float(np.median(xv)),
        b=float(np.median(yv)),
        change=float(np.median(xv - yv)),
        mean_change=float((xv - yv).mean()),
        p05=float(np.quantile(xv, 0.05)),
        p95=float(np.quantile(xv, 0.95)),
    )


RESIST_SC2 = (
    "SC2 measured +4.6 months for this companion (+4.7 with the rules at C-B timing) at 16 quarters with the truce collapse "
    "charged, as a change in the median, on the parameters before the re-derivation (D-HC-41); a reference, not this run"
)


def reach_line(s: Sources) -> str:
    """The filing pair the bullets show, the source of the (c)(3) timing (S. 4281's own figure is the first bullet's next
    sentence), the truce collapse charged to the bill, resist at covered facilities (within the
    text's reach, outside the headline; the comparison the run has, named, and SC2's pre-re-derivation measurement labelled as such),
    and stockpiling reported beside it (the run's paired changes)."""
    d = default_scenario(s)
    ca = cell(s, "M", "TC", 16, "C-A")
    out = []
    if d == "C-B-fast" and ca is not None:
        out.append(
            "Each figure is under the strongest allied filing (C-B-fast); beside it, the same response under a limb (A) filing on "
            "case-by-case licensing (C-A): the two bound what the certification route can do. C-B-fast's timing (the (c)(3) rules "
            "at about day 150) is that of SA 6691 sec. 6040, which makes them due with the certification; S. 4281's own text gives "
            "them no date, which is C-B-slow's timing (`docs/hillclimb/readings/SC2.md`, F6)."
        )
    su, pf = (paired_change(s.run_dir, k, mode_of(s.cfg)) for k in ("surge", "pullforward"))
    r0 = pair_diff(s.draws, ("M", "R0"), ("M", "TC"))
    if r0 is not None:  # the headline charges the whole truce collapse to the bill
        lower = r0["a"] > r0["b"]
        out.append(
            "The figures count China's retaliation (the collapse of the trade truce) as a cost of the bill, which "
            + ("lowers" if lower else "raises")
            + " the relative delay because the West loses compute too. If the truce would "
            f"have collapsed anyway, the first figure is {f1(r0['a'])} months, not {f1(r0['b'])} (medians; the mean change per "
            f"draw {r0['mean_change']:+.1f}). Charging it to the bill is "
            + ("the conservative choice." if lower else "not the conservative choice: it makes the bill look larger.")
        )
    jr = pair_diff(s.draws, ("M+JPresist", "R0"), ("M", "R0"))
    jtc = pair_diff(s.draws, ("M+JPresist", "TC"), ("M", "TC"))
    if s.cfg.get("model", {}).get("resist") == "bill":  # D-HC-49: resist in the headline; its share from the rule before
        rc = paired_change(s.run_dir, "resist_companion", mode_of(s.cfg))
        out.append(
            "Japanese ArF photoresist sold to covered facilities is in the figures: it is within the text's reach (\"applicable "
            "items\", sec. 3(c)(3)(C) and 3(g)(3)) and takes Japan's filing; whether BIS would assert jurisdiction over a Japanese "
            "resist with no US content is an implementation question the text does not settle"
            + (
                f". Without it the first figure is {f1(rc['spec'])} months, not {f1(rc['base'])} (the per-draw median change "
                f"{-rc['change']:+.1f} is resist's part)."
                if rc is not None
                else "."
            )
        )
        jr = jtc = None
    else:
        out.append(
            'Photoresist and other materials sold to covered facilities are within the text\'s reach ("applicable items", sec. '
            "3(c)(3)(C) and 3(g)(3)) but outside the headline (SC2 D2)."
        )
    if jtc is not None:  # the headline's own conditions, where the run carries them
        out.append(
            f"The companion with Japanese ArF photoresist to covered facilities (`M+JPresist`) moves the first figure by "
            f"{jtc['change']:+.1f} months at 16 quarters (the per-draw median, the truce collapse charged, as in the headline)."
        )
    elif jr is not None:  # the run has the companion with no retaliation only; say so, and give SC2's figure labelled
        out.append(
            f"The companion with Japanese ArF photoresist to covered facilities (`M+JPresist`) is in this run only with no "
            f"retaliation charged (R0), not under the headline's truce collapse; there it moves the first figure by "
            f"{jr['change']:+.1f} months at 16 quarters (the per-draw median; {jr['a'] - jr['b']:+.1f} as the change in the "
            f"median). {RESIST_SC2}."
        )
    ns = paired_change(s.run_dir, "no_stockpile", mode_of(s.cfg))
    if s.cfg.get("model", {}).get("surge") and ns is not None:  # D-HC-49: stockpiling in the headline
        out.append(
            "China's buying ahead of the bill (a surge of tool orders between passage and the US rules, and the run-off of buying "
            f"already ahead of controls) is in the figures, as the bill itself expects (sec. 3(c)(4)); without it the first figure "
            f"is {f1(ns['spec'])} months, not {f1(ns['base'])} (buying ahead's own part is {-ns['change']:+.1f} months, the per-draw "
            "median)."
        )
    elif su is not None and pf is not None:
        out.append(
            f"Stockpiling before the cut is reported beside the headline: `surge` {su['change']:+.1f} months and `pullforward` "
            f"{pf['change']:+.1f} at 16 quarters (section 2)."
        )
    nv, nd = (paired_change(s.run_dir, k, mode_of(s.cfg)) for k in ("vehicle_sa6691", "ndaa_all_measures"))
    if nv is not None:  # D-HC-50: the NDAA vehicle as a full alternative text, reported beside S. 4281, never averaged; D263: its two
        # scenarios: MATCH alone in the NDAA, and MATCH with RASA, the Chip Security Act and AI OVERWATCH
        out.append(
            "If the bill is enacted as the NDAA text instead (SA 6691 sec. 6040: the allies' rules due with the certification, "
            "the servicing reach on direct jurisdiction, a narrower covered-facility list that still takes every AI and HBM fab "
            f"the model holds, D-HC-50's reading of sec. 6040's list), the first figure is {f1(nv['spec'])} months, not {f1(nv['base'])} (per-draw median change "
            f"{nv['change']:+.1f}; over 1 month in {pct(nv['spec_over_1'])} of draws)"
            + (
                f"; with RASA, the Chip Security Act and AI OVERWATCH in the NDAA as well (RASA is in neither NDAA text, so this "
                f"assumes it is added), {f1(nd['spec'])}"
                if nd is not None
                else ""
            )
            + ". The amendment is submitted, not adopted: the Senate NDAA failed cloture on 14 July and the House NDAA has no "
            "MATCH section (D-HC-50)."
        )
    out += measures_sentences(s)
    return " ".join(out)


# D263: the US's strength against China's response, every cell. Rows from the weakest US case to the strongest;
# columns China's three responses (section 1's rows). The executive's rows are scenarios of the run's draws (group `measures`); the
# bill's texts and measures are robustness specifications on the same draws. Medians at 16 quarters, US holds, truce collapse.
US_ROWS = [
    ("The executive enforces in part (US rules late, waivers, no allied filing)", "scenario", "execpartial"),
    ("The executive issues the US rules late (the allies' filings slip with them)", "scenario", "execlate"),
    ("S. 4281 as written (the default)", "spec", "default"),
    ("MATCH alone in the NDAA (SA 6691 sec. 6040)", "spec", "vehicle_sa6691"),
    ("MATCH with RASA, the Chip Security Act and AI OVERWATCH in the NDAA", "spec", "ndaa_all_measures"),
]
CHINA_COLS = [("M", "no further reprioritisation"), ("M-mix", "AI work first within each fab"), ("M-full", "full priority across the fleet")]


def strength_cell(s: Sources, kind: str, key: str, allied: str) -> np.ndarray | None:
    """The per-draw relative delays (installed, 16 quarters, TC) of one cell of the US-strength grid; None where the run lacks it."""
    if kind == "spec":
        x = HI.spec_draws(s.run_dir, key, mode_of(s.cfg), allied=allied, retaliation="TC", qs=(16,))
        return None if x is None else x[16]
    d = getattr(s, "draws", None)
    if d is None:
        return None
    a = f"M-{key}" if allied == "M" else f"{allied}-{key}"
    x = d[(d.series == SERIES) & (d.allied == a) & (d.retaliation == "TC") & (d.q_since_cut == 16)].value
    return x.to_numpy(dtype=float) if len(x) else None


def strength_grid(s: Sources) -> list[str]:
    """The brief's grid of the US's strength against China's response (D263): median (5-95%) months and the share over 1 month."""
    rows = []
    for label, kind, key in US_ROWS:
        got = [strength_cell(s, kind, key, a) for a, _ in CHINA_COLS]
        cells = [c for c in got if c is not None]
        if len(cells) < len(got):
            continue
        rows.append(
            f"| {label} | "
            + " | ".join(
                f"{f1(float(np.median(c)))} ({f1(float(np.quantile(c, 0.05)))} to {f1(float(np.quantile(c, 0.95)))}); {pct(float(np.mean(c > 1)))} > 1 month"
                for c in cells
            )
            + " |"
        )
    if not rows:
        return []
    return (
        [
            "**By the strength of the US's action and China's response** (16 quarters, US holds, truce collapse charged to the bill; "
            "median months (5-95%) and the share of draws over 1 month; the same draws in every cell). Read across a row for what China's "
            "response does to a given US action, down a column for what the US's action does against a given response. RASA is in "
            "neither NDAA text: the last row assumes it is added. The executive rows assume S. 4281; with the executive ignoring the "
            "law the bill does nothing in every column (D261, D263).",
            "",
            "| The US's action | China: " + " | China: ".join(t for _, t in CHINA_COLS) + " |",
            "|---|---|---|---|",
        ]
        + rows
        + [""]
    )


def measures_sentences(s: Sources) -> list[str]:
    """The measures that may pass with the bill (the Remote Access Security Act, the Chip Security Act, AI OVERWATCH; the bill's arm
    only, or RASA in both arms) and the executive not enforcing the law, beside the headline, never averaged into it (the run's
    paired changes and the report group `measures`; D261)."""
    out = []
    mode = mode_of(s.cfg)
    rb, ma, re_ = (paired_change(s.run_dir, k, mode) for k in ("rasa_bill", "measures_all", "rasa_enacted"))
    if ma is not None:
        out.append(
            "If the measures that may travel with the bill pass too (the Remote Access Security Act on compute Chinese firms rent "
            "abroad, which passed the House 369-22 and is in neither NDAA text; the Chip Security Act's location verification and "
            "AI OVERWATCH's licence review, both in SA 6691), the first figure is "
            f"{f1(ma['spec'])} months, not {f1(ma['base'])} (per-draw median change {ma['change']:+.1f})"
            + (f"; RASA alone {f1(rb['spec'])}" if rb is not None else "")
            + '. RASA\'s text only permits a rule ("may"), so these figures also assume the rule is issued (D261).'
        )
    if re_ is not None:
        out.append(
            f"If RASA is already law and its rule in force whatever happens to MATCH, MATCH's own figure is {f1(re_['spec'])} "
            f"months (per-draw median change {re_['change']:+.1f})."
        )
    ig, lt, pt = (pair_diff(s.draws, (a, "TC"), ("M", "TC")) for a in ("M-execignore", "M-execlate", "M-execpartial"))
    if ig is not None or lt is not None or pt is not None:
        out.append(
            "The figures assume the executive enforces the law. No MATCH text gives a remedy for a missed rulemaking deadline or a "
            "private right of action (block ENF). If the executive ignores it, the bill does nothing by construction"
            + (f" (first figure {f1(ig['a'])} months)" if ig is not None else "")
            + (f"; if it issues the US rules late, as the TikTok law went unenforced for about four quarters, {f1(lt['a'])}" if lt is not None else "")
            + (f"; if it enforces in part, with waivers, {f1(pt['a'])}" if pt is not None else "")
            + " (D261)."
        )
    return out


def allied_layer(s: Sources) -> dict | None:
    """The allied layer's part of the first row (FIX-073): per draw, the default minus `cert_none` (the US layer, sec. 3(c)(1),
    alone) at 16 quarters under the run's default bottleneck rule, from the run's robustness draws: {default, none (medians), layer
    (the median of the per-draw differences), share (layer over the default's median)}."""
    x = paired_change(s.run_dir, "cert_none", mode_of(s.cfg))
    if x is None or not x["base"]:
        return None
    return dict(default=x["base"], none=x["spec"], layer=-x["change"], share=-x["change"] / x["base"])


def allied_sentences(s: Sources) -> list[str]:
    """The filing the figures assume (FIX-073), how much of the first figure is the allied layer, and what a limb (A) filing
    gives on either reading (C-A as D-HC-02 defines it; `cert_CA_mirror`, an ally adopting the denial policy itself)."""
    d = default_scenario(s)
    head = (
        "Under the strongest filing (C-B-fast, the model's default: the US imposes the sec. 3(c)(3) controls on the allies' tools, their servicing and parts)"
        if d == "C-B-fast"
        else f"The figures assume certification scenario {d} (the model's default: {CERT_TEXT.get(d, d)})"
    )
    a = allied_layer(s)
    none = cell(s, "M", "TC", 16, "C-none")
    if a is not None:
        word = "nearly all" if a["share"] >= 0.85 else "most" if a["share"] > 0.5 else "part"
        out = [
            head + f", {word} of the first figure is the allied layer: {f1(a['layer'])} of its {f1(a['default'])} months (the "
            f"median of the per-draw differences), so the figure is "
            + ("chiefly " if a["share"] > 0.5 else "partly ")
            + "a statement about the bill's extension of controls to the allies' items; with no allied filing (the US's own sec. "
            f"3(c)(1) controls alone) it falls to about {f1(a['none'])} months."
        ]
    else:
        out = [
            ("The figures assume the strongest filing (C-B-fast)." if d == "C-B-fast" else head + ".")
            + (f" With no allied filing, the first figure falls to about {f1(none.p50)} months." if none is not None else "")
        ]
    ca = cell(s, "M", "TC", 16, "C-A")
    mirror = paired_change(s.run_dir, "cert_CA_mirror", mode_of(s.cfg))
    if ca is not None and mirror is not None:
        out.append(
            "The delay comes from the allied cut itself, whichever government imposes it: allies that deny the items under "
            f"their own rules (limb (A) read narrowly) give about {f1(mirror['spec'])} months; allies certified under limb (A) while "
            f"keeping case-by-case licensing (C-A) give {f1(ca.p50)} (section 1)."
        )
    return out


# --- the ends of the bands, the high tail's split, the lag's basis ----------------------------------------------------------------

TAIL_FILE = "tail_split.csv"  # pipeline.validation.tail_split
BAND_ROWS = ("M", "M-mix", "M-full")


def q16_draws(run_dir: Path, series: tuple[str, ...], q: int = 16) -> pd.DataFrame | None:
    """The lead slice's per-draw values at q quarters, US holds (TC), of `series` for BAND_ROWS: one column per series, indexed by
    (allied, draw); None where the run's draws.parquet is not here or lacks a series."""
    f = run_dir / "outputs" / "draws.parquet"
    if not f.exists():
        return None
    x = pd.read_parquet(
        f,
        columns=["slice", "draw", "allied", "retaliation", "series", "q_since_cut", "value"],
        filters=[("series", "in", list(series)), ("q_since_cut", "==", q), ("retaliation", "==", "TC"), ("allied", "in", list(BAND_ROWS))],
    )
    x = x[x.slice == f"p-{LEAD['p']}_op-{LEAD['smic_op']}"]
    if set(series) - set(x.series):
        return None
    return x.pivot_table(index=["allied", "draw"], columns="series", values="value")


def tail_split(run: str, results: Path | None = None) -> pd.DataFrame | None:
    """The document's run's rows of validation/results/tail_split.csv (pipeline.validation.tail_split; `results` defaults to
    history_idle.RESULTS, read at the call); None where the file is not here, does not name the run, or lacks a column."""
    f = (results or HI.RESULTS) / TAIL_FILE
    if not f.exists():
        return None
    d = pd.read_csv(f)
    need = {"run", "row", "draw", "value", "scanner_uptime", "fade_ai", "parts_loss", "fade_loss", "litho_limit", "bind_hbm", "tools_reach", "top"}
    if not need <= set(d.columns):
        return None
    d = d[d.run.astype(str) == run]
    return d if len(d) else None


def tail_share(top: float) -> str:
    """The top share of draws a tail_split row set holds, in words."""
    return {0.9: "tenth", 0.95: "twentieth", 0.75: "quarter"}.get(round(float(top), 4), f"{1 - float(top):.0%}")


def band_ends_lines(s: Sources) -> list[str]:
    """The negative end of every row's band (full priority's included) is the West's own loss from the truce
    collapse, with the West's delay beside it (the run's draws), and the full-priority row's positive tail is the groups full priority
    cannot help (tail_split.csv). [] where the run's draws lack the series."""
    d = q16_draws(s.run_dir, (SERIES, "delay_china_installed", "delay_west_installed"))
    if d is None or not len(d):
        return []
    rel, ch, we = d[SERIES], d["delay_china_installed"], d["delay_west_installed"]
    neg = rel < -1e-9
    n_neg = int(neg.sum())
    west_more = int((we[neg] > ch[neg]).sum())
    w = we.xs("M", level="allied") if "M" in we.index.get_level_values("allied") else we
    lo = float(ch.min())
    if n_neg:
        who = (
            "in every draw where a row's relative delay is negative the West's delay exceeds China's"
            if west_more == n_neg
            else f"in {west_more / n_neg:.0%} of the draws where a row's relative delay is negative the West's delay exceeds China's"
        )
        txt = (
            f"**The ends of the bands.** The negative end of every row, full priority's included, is the West's own loss from the "
            f"truce collapse, not a gain for China: {who} ({n_neg:,} of the {len(d):,} draws of the three rows), and China's own delay "
            f"is never below {f1(lo)} months in any row. "
        )
    else:
        txt = "**The ends of the bands.** No row's relative delay is negative in this run's draws. "
    txt += (
        f"The West's delay at 16 quarters (the same draws in every row, US holds, the truce collapse charged to the bill): median "
        f"{f1(np.median(w))}, 90th percentile {f1(np.quantile(w, 0.9))}, 95th {f1(np.quantile(w, 0.95))}, largest {f1(w.max())} months."
    )
    t = tail_split(s.run)
    full = t[t.row == "M-full"] if t is not None else None
    if full is not None and len(full):
        hbm = full.bind_hbm.astype(bool)
        rest = full[~hbm]
        txt += (
            f" Full priority's positive tail is the groups it cannot help: in the {tail_share(full.top.iloc[0])} of draws where its "
            f"delay is largest (above {f1(full.value.min())} months), {hbm.mean():.0%} bind at 16 quarters on an HBM back-end group, "
            "whose tools and parts no donor in the rest of the fleet holds (CXMT's HBM lines; D271)"
            + (
                f", the rest mostly on scanners where the drawn reach of the moved tools (`realloc.tools.reach`) is a median {rest.tools_reach.median():.2f}"
                if len(rest)
                else ""
            )
            + " (`validation/results/tail_split.csv`), not the logic fabs the row reallocates."
        )
    return [txt, ""]


def tail_parts_sentence(s: Sources) -> list[str]:
    """The high tail of the first row in one sentence, the parts channel beside the fade (tail_split.csv); [] where the
    file does not name the run."""
    t = tail_split(s.run)
    m = t[t.row == "M"] if t is not None else None
    if m is None or not len(m):
        return []
    up, fade = float(m.scanner_uptime.median()), float(m.fade_ai.median())
    pl, fl = 1 - up, 1 - fade
    how = (
        "more of the scanners' throughput than the fade does"
        if pl > 1.1 * fl
        else "about as much of the scanners' throughput as the fade does"
        if pl >= 0.9 * fl
        else "less of the scanners' throughput than the fade does"
    )
    lim = m.litho_limit.value_counts()
    named = [f"{PART_WORDS.get(k, k)} in {v}" for k, v in lim.items() if k in PART_WORDS]
    return [
        f"The high tail is both channels at once: in the {tail_share(m.top.iloc[0])} of draws with the largest first figure (above "
        f"{f1(m.value.min())} months), the AI subfleet's Western scanners run at a median {up:.2f} of their no-cut uptime for want of "
        "parts the cut leaves unrepaired or unsupplied"
        + (f" (the limiting part: {', '.join(named)} of {len(m)})" if named else "")
        + f", and the fade leaves them {fade:.2f} of their output: unrepaired or unsupplied parts take {how} (more in {(m.parts_loss > m.fade_loss).mean():.0%} "
        "of these draws), and the knock-outs above leave the light source on (`validation/results/tail_split.csv`"
        + (
            "; the held slice of `litho.light_src.r_keep` in section 2 gives the first figure at the ends of its range"
            if held_has(s.run_dir, "light_src_r_keep")
            else ""
        )
        + ")."
    ]


def held_has(run_dir: Path, block: str) -> bool:
    """Whether the run's held_slices.csv carries a block."""
    f = run_dir / "held_slices.csv"
    return f.exists() and block in set(pd.read_csv(f, usecols=["block"]).block)


PART_WORDS = {"light_src": "the light source", "resist": "the resist supply"}


STOCK_WORDS = {"fu": "frontier-usable ", "fu_pen": "penalised all-compute "}  # the starting stock's name by model.stock_def (all: none)


def leased_share(run_dir: Path, cfg: dict, params_used: pd.DataFrame) -> np.ndarray | None:
    """Per draw, the leased part of China's starting stock as china.simulate sets it (conv.rent_stock0 x conv.N_Z0_quarters x
    nonfab.rented.fu_share over the frontier-usable starting stock under stock_def fu, with the compliant cards' and the IDC upside's
    additions to that stock; at most conv.fu.rent_share_max.<T> under rent_fu_bound record, else 1), from the run's draw parameters;
    None where the run has no leased part (stock_scope in_china, no rental) or lacks a row."""
    f = run_dir / "outputs" / "draw_parameters.parquet"
    m = cfg.get("model") or {}
    if not f.exists() or m.get("stock_scope", "with_offshore") == "in_china" or m.get("nonfab", "merged") != "components":
        return None
    X = pd.read_parquet(f)
    cen = params_used.set_index("param").value_central

    def row(name):
        if name in X.columns:
            return X[name].to_numpy(dtype=float)
        v = cen.get(name, "")
        return np.full(len(X), float(v)) if v not in ("", None) else None

    tier = m.get("fu_threshold", "T2k")
    fu = m.get("stock_def", "all") in ("fu", "fu_pen")
    # stock_def fu_pen (D-PILZ-ALLCOMPUTE-02; china.stock_pen): the FU weights at w + d(1 - w), the FU starting stock at FU + d(all - FU)
    d = None
    if m.get("stock_def", "all") == "fu_pen":  # model.small_cluster_d (D-PILZ-MERGE-ALLCOMPUTE-01): the row or a scenario's per-draw d
        from model.china import SCV_ROWS, stock_pen
        need = SCV_ROWS[m.get("small_cluster_d", "row")] + ("conv.N_Z0_quarters", "conv.N_Z0_quarters.in_china", f"conv.fu.N_Z0_quarters.{tier}",
                                                          "conv.fu.N_Z0_quarters.T2k.in_china")
        rows_d = {k: row(k) for k in need}
        if all(v is not None for k, v in rows_d.items() if k in SCV_ROWS[m.get("small_cluster_d", "row")]):
            d = np.broadcast_to(np.asarray(stock_pen(m, rows_d), float), (len(X),))
    pen = (lambda w: w) if d is None else (lambda w: w + d * (1 - w))  # noqa: E731
    r0, nz0 = row("conv.rent_stock0"), row("conv.N_Z0_quarters")
    if r0 is None or nz0 is None:
        return None
    if not fu and m.get("compliant_stock0", "none") != "in" and m.get("stock_idc", "none") != "high":
        return r0
    n0, wr = (row(f"conv.fu.N_Z0_quarters.{tier}"), row("nonfab.rented.fu_share")) if fu else (nz0, np.ones(len(X)))
    if n0 is None or wr is None or (fu and d is None and m.get("stock_def") == "fu_pen"):
        return None
    if d is not None:
        n0, wr = n0 + d * (nz0 - n0), pen(wr)
    if m.get("compliant_stock0", "none") == "in":
        cs0, out_q, wc = row("conv.compliant_stock0"), row("conv.output_mh100e_q"), row(f"nonfab.compliant.fu_share.{tier}")
        if cs0 is None or out_q is None or wc is None:
            return None
        n0 = n0 + cs0 / out_q * (pen(wc) if fu else 1.0)
    if m.get("stock_idc", "none") == "high":
        idc, out_q, wl = row("conv.idc_extra"), row("conv.output_mh100e_q"), row(f"nonfab.licensed.fu_share.{tier}")
        if idc is None or out_q is None or wl is None:
            return None
        n0 = n0 + idc / out_q * (pen(wl) if fu else 1.0)
    top = row(f"conv.fu.rent_share_max.{tier}") if fu and m.get("rent_fu_bound", "one") == "record" else None
    return np.minimum(top if top is not None else 1.0, r0 * nz0 * wr / n0)


def lag_basis_sentence(s: Sources) -> str:
    """One sentence on what the delay dates a level on (the run's model.lag_basis), with the share of China's starting
    stock that is compute rented abroad (why a remote-access rule can move the no-cut path)."""
    m = s.cfg.get("model") or {}
    if m.get("rented_rule", "none") == "none" and m.get("lag_basis", "level") == "level":
        return ""
    sh = leased_share(s.run_dir, s.cfg, s.params_used)
    why = ""
    if sh is not None and len(sh):
        rr = s.params_used.set_index("param").value_central.get("nonfab.rented.rule_reach", "")
        why = (
            f" (compute rented abroad is a median {np.median(sh):.0%} of China's {STOCK_WORDS.get(m.get('stock_def'), '')}"
            f"starting stock, 5-95% {np.quantile(sh, 0.05):.0%} to {np.quantile(sh, 0.95):.0%}"
            + (f", and the rule takes a central {float(rr):.0%} of it" if rr not in ("", None) else "")
            + ")"
        )
    if m.get("lag_basis", "level") == "falls_out":
        return (
            " Where China's no-cut path itself falls in a quarter, as when the drawn US remote-access rule takes part of the compute "
            f"China rents abroad in both arms at once{why}, that quarter is carried at the path's last rise, so the fall reads as no "
            "delay and a scenario a fraction of a percent off the path stays a fraction of a month off it (`model.lag_basis` "
            "falls_out; review AR13)."
        )
    return (
        " Where China's no-cut path itself falls in a quarter, as when the drawn US remote-access rule takes part of the compute "
        f"China rents abroad in both arms at once{why}, a delay measured across the fall includes the fall's own width, and in the "
        "quarters around it a scenario a fraction of a percent off the path can read as months (`model.lag_basis` level; review AR13 "
        "F3, which found the 4-quarter readings carry it)."
    )


def fade_sentence(s: Sources) -> list[str]:
    """How much of the first figure runs through the service fade and parts depletion (FIX-073; the knock-outs for this run,
    validation/results/sb_decomposition.csv), each knock-out alone beside both together (so parts depletion is not read as additive
    where it moves nothing alone), in SB's words (the histories cannot separate pace from damage), and the no-floor assumption
    beside it with the floors' figures (the run's held_slices.csv); nothing where the file does not name the run."""
    k = HI.sb_knockouts(s.run)
    if k is None:
        return []
    dft, both, fade, parts = k["default"], k["both"], k["fade"], k["parts"]
    # FIX-075 (RP4): the share is the median of the per-draw differences over the file's own default median, both on its first n
    # draws; the knock-out's median is printed beside that default, not beside the opening's figure from all the run's draws
    share = pct(-both["change"] / dft["median"])
    alone = (
        f"the service fade off alone lowers it by {f1(-fade['change'])} months and the parts channels off alone by "
        f"{f1(abs(parts['change']))}"
        + (", so the parts stocks matter only once the fade is off" if abs(parts["change"]) < 0.05 else "")
        + "; medians of per-draw differences, which do not add"
    )
    out = [
        f"About {share} of the first figure ({f1(-both['change'])} of {f1(dft['median'])} months on this run's first {k['n']:,} "
        "draws, `validation/results/sb_decomposition.csv`, section 4) runs through one mechanism: tools losing output when their "
        f"makers stop servicing them, with parts stocks running down ({alone}; with both off about {f1(both['median'])} months "
        "remain). The mechanism is untested where it matters: on the process tools the two histories cannot separate pace from "
        "damage, and put the model's damage on the high side of what happened (block SB's diagnosis, section 4); on the scanners no history tests it (ASML serviced "
        "every scanner in China through the record)."
    ]
    out += tail_parts_sentence(s)
    ff = fade_floors(s.run_dir, s.cfg)
    if ff:
        out.append(
            "The headline also takes the strongest form of it, an unserviced scanner's output heading to zero; with a floor of "
            + " or ".join(f"{v:g}" for v, _ in ff)
            + " the first figure is "
            + " or ".join(f1(m) for _, m in ff)
            + " months (`held_slices.csv`)."
        )
    return out


def fade_floors(run_dir: Path, cfg: dict, q: int = 16) -> list[tuple[float, float]]:
    """[(floor, median)]: the first row's median at q quarters with the scanner fade's floor held at each value above 0 (the run's
    held_slices.csv, block fade_floor); [] where the run has a floor by default or lacks the file."""
    f = run_dir / "held_slices.csv"
    if (cfg.get("model") or {}).get("fade_floor", "none") != "none" or not f.exists():
        return []
    h = pd.read_csv(f)
    h = h[(h.block == "fade_floor") & (h.allied == "M") & (h.retaliation == "TC") & (h.q_since_cut == q) & (h.setting != "drawn")]
    return [(float(r.value), float(r.p50)) for r in h.itertuples() if r.value > 0]


def build(s: Sources) -> list[str]:
    """The whole brief as Markdown lines."""
    head = [
        "# Decision brief: S. 4281 and China's AI compute",
        "",
        f"Generated by `python -m pipeline.reports.decision_brief` from the canonical run's own outputs ({provenance(s.run)}). Do not edit "
        "by hand. Companion to `docs/MODEL_CARD.md`; method and detail in `docs/report/report.html`.",
        "",
    ]
    head += uncommitted_warning() + changed_note(s.run)
    return head + in_short(s) + section1(s) + [""] + section2(s) + [""] + section3(s) + [""] + section4(s) + [""]


def uncommitted_warning() -> list[str]:
    """A document built from uncommitted code says so in its header, not only in the hash's suffix."""
    sha = git_sha()
    if not sha.endswith("+uncommitted"):
        return []
    return [
        f"**Not a release document: built from uncommitted code (code {sha}; the model, configs, parameters or pipeline differ from "
        f"commit {sha.split('+')[0]}). Regenerate from a committed tree.**",
        "",
    ]


def _args(argv: list[str] | None, what: str):
    import argparse

    ap = argparse.ArgumentParser(description=f"write {what}")
    ap.add_argument("--release", action="store_true", help="refuse a tree with uncommitted model, config, parameter or pipeline changes")
    ap.add_argument("--out", help=f"write here in place of {what} (a check render; the run is MATCH_RUN_ID, else the canonical run)")
    ap.add_argument("--grid-run", help="a grid run id (grid-YYYYMMDD-xxxxxxxx): write from the grid's files (D-RS-DOCS-01)")
    ap.add_argument("--pending", action="store_true", help="with --grid-run: a run not yet canonical, labelled 'pending canonical'")
    return ap.parse_args(argv)


def out_arg(argv: list[str] | None, default: Path) -> Path:
    """`--out PATH`: where to write the document (default: its place under docs/)."""
    a = _args(argv, str(default.relative_to(ROOT)))
    return Path(a.out) if a.out else default


def refuse_uncommitted(argv: list[str] | None, what: str) -> None:
    """`--release`: refuse to write from a tree with uncommitted model, config, parameter or pipeline changes (D-HC-23)."""
    if _args(argv, what).release and git_sha().endswith("+uncommitted"):
        raise SystemExit(f"{what}: refused for release: the tree has uncommitted changes (code {git_sha()}); commit them first")


def main(argv: list[str] | None = None) -> None:
    """Write docs/DECISION_BRIEF.md."""
    refuse_uncommitted(argv, "docs/DECISION_BRIEF.md")
    out = out_arg(argv, OUT)
    a = _args(argv, "docs/DECISION_BRIEF.md")
    if not os.environ.get("MATCH_RUN_ID"):
        from . import grid_docs

        if grid_docs.is_grid(a.grid_run):  # D-RS-DOCS-01: a grid run is written from the grid's own files
            grid_docs.write(grid_docs.decision_brief(grid_docs.load(a.grid_run, a.pending)), out)
            return
    s = load()
    out.write_text("\n".join(build(s)))
    print(f"{out} written for run {s.run}")


if __name__ == "__main__":
    main()
