"""Two reporting pieces the brief and the card share (FIX-063; D-HC-36). Reporting only.

1. The idle-tools rows beside "none" (D-HC-36): the answer with no further reprioritisation assumes no idle tools at China's AI fabs
   beyond the model's own slack at t=0. Beside it, the two live idle-tools specifications, read from the run's robustness draws
   (runs/<run>/outputs/robustness_draws.parquet, US holds, no reprioritisation, installed compute, the run's default bottleneck
   rule, the lead slice the robustness set is run at):
   - idle_tools (model.idle_pool net: every idle tool at the AI fabs under any policy, net of the slack the model holds; FIX-060);
   - idle_tools_net_ai (only the AI lines' own idle tools; the same fabs' other lines' through the mix channel).
   Each with its median (and the median's order-statistic 95% Monte Carlo interval, model.mcerror), 5-95% band, P(> 1) and P(> 3)
   (P(> 3) marked where within two binomial standard errors of the robust line). A run made before FIX-060 (its config has no
   model.idle_pool) ran idle_tools on the superseded gross pool and has no idle_tools_net_ai: the rows say so and give no number.
2. "What history says": YMTC's registered years 2-4 test as registered (validation/results/ymtc_y24_scores_registered.csv; D236)
   and its re-score after FIX-064 beside it, labelled results seen (validation/results/ymtc_y24_scores.csv; FIX-065), the SMIC
   backtest's reading (the run's own backtest scores), the SB diagnosis of the histories (always printed as a dated finding: no
   step recomputes it; FIX-072), "both still pass" only where both scorings pass (FIX-070), how much of the headline rests on the
   fade and parts (validation/results/sb_decomposition.csv for the document's run, else "not computed"; FIX-072), and the
   headline weighted by both histories' likelihoods with the range under its sensitivity rows
   (validation/results/history_weighted.csv; pipeline.validation.history_weighted; FIX-068), labelled secondary (results seen).
3. The live idle-tools specifications' shares for the card's claim to watch (claim_idle_text; FIX-067).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from model import mcerror as MC

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation" / "results"
NONE_LABEL = (
    "No further reprioritisation after the cut (upper reference; the plan's registered pair; assumes no idle tools beyond the model's own slack at t=0)"
)
IDLE_SPECS = (
    ("idle_tools", "None, plus idle tools at the AI fabs (`idle_tools`: net)"),
    ("idle_tools_net_ai", "None, plus the AI lines' own idle tools only (`idle_tools_net_ai`)"),
)
BOTH = "both histories (SMIC; YMTC year 1 and years 2-4)"
# the expert elicitation is retired (D-HC-41), so nothing scheduled decides between the two idle rows; they are conditions
IDLE_OPEN = (
    "Nothing scheduled will decide between `idle_tools` and `idle_tools_net_ai`: the expert elicitation that was to ask was "
    'retired on 2026-10-26 (D-HC-41) and the public record measures neither pool, so both stay beside "none" as conditions '
    "reported side by side, never averaged. What would settle it: a line-level count of the idle scanners and etch tools on the AI "
    "fabs' phone-chip and DRAM lines at the start (an equipment list for SMIC's SN fabs or a Huawei-linked fab), which no filing "
    "or customs series in the corpus gives (D-HC-39)."
)
# the knock-out behind the fade-and-parts share switches off every OEM service fade, the scanners' included, while the
# histories exercise only the process tools' fade (ASML serviced every scanner in China through the record) and the parts
MECH = (
    "the OEM service fade (on the process tools, where, as block SB diagnosed, the histories cannot separate pace from damage and "
    "put the model's damage on the high side of what happened, and on the scanners, which no history tests: ASML serviced every "
    "scanner in China through the record) and the depletion of parts stocks"
)
REGISTERED = "ymtc_y24_scores_registered.csv"  # the YMTC scoring as registered (c8e04da), before FIX-064; never rewritten (FIX-065)


def _pct(x: float) -> str:
    from .decision_brief import pct  # the one share formatter (FIX-062)

    return pct(x)


# The robustness draws are read once a process (the brief and the card ask for them some forty times, and each read decodes the
# 312 MB file's key columns): the key columns once, each value column once, keyed by the file's path, size and
# modification time (a rewritten file is read again). The rows a call selects, in the file's order, are those pyarrow's filter gave,
# and they are sorted the same way: the same numbers, bit for bit. Every call returns new arrays and frames.


def _stamp(f: Path) -> tuple[str, int, int]:
    st = f.stat()
    return str(f.resolve()), st.st_size, st.st_mtime_ns


@lru_cache(maxsize=4)
def _names(stamp: tuple) -> frozenset:
    import pyarrow.parquet as pq

    return frozenset(pq.ParquetFile(stamp[0]).schema_arrow.names)


@lru_cache(maxsize=4)
def _keys(stamp: tuple) -> pd.DataFrame:
    import pyarrow.parquet as pq

    return pq.read_table(stamp[0], columns=["spec", "bottleneck_mode", "draw"]).to_pandas()


@lru_cache(maxsize=128)
def _column(stamp: tuple, col: str) -> pd.Series:
    import pyarrow.parquet as pq

    return pq.read_table(stamp[0], columns=[col]).to_pandas()[col]


def robustness_rows(f: Path, cols: list[str], spec: str | None = None, mode: str | None = None) -> pd.DataFrame | None:
    """The robustness draws' spec, bottleneck_mode and draw with `cols`, on the rows of `spec` (if given) and `mode` (if given), in the
    file's order (what pq.read_table(f, columns=..., filters=[("spec", "==", spec), ("bottleneck_mode", "==", mode)]).to_pandas()
    gives), from the process's cache; None where f is not here or lacks a column."""
    if not f.exists():
        return None
    st = _stamp(f)
    if not set(cols) <= _names(st):
        return None
    k = _keys(st)
    keep = np.ones(len(k), bool)
    if spec is not None:
        keep &= (k["spec"] == spec).to_numpy()
    if mode is not None:
        keep &= (k["bottleneck_mode"] == mode).to_numpy()
    rows = np.flatnonzero(keep)
    d = k.iloc[rows].reset_index(drop=True)
    for c in cols:
        d[c] = _column(st, c).iloc[rows].reset_index(drop=True)
    return d


def spec_draws(run_dir: Path, spec: str, mode: str, allied: str = "M", retaliation: str = "TC", qs=(16, 28)) -> dict[int, np.ndarray] | None:
    """A robustness spec's per-draw relative delays (installed) at the quarters qs, under the bottleneck rule mode; None where the
    run's robustness draws are not here or lack the spec."""
    cols = [f"{allied}|{retaliation}|installed|{q}" for q in qs]
    d = robustness_rows(run_dir / "outputs" / "robustness_draws.parquet", cols, spec=spec, mode=mode)
    if d is None or not len(d):
        return None
    d = d.sort_values("draw")
    return {q: d[c].to_numpy(dtype=float) for q, c in zip(qs, cols)}


def idle_rows(run_dir: Path, cfg: dict, robust_share: float = 0.9) -> list[dict]:
    """One dict per idle-tools spec: spec, label, and either the reading (p50, p05, p95, mc_lo, mc_hi, over_1, over_3, mark_3, p50_28,
    p05_28, p95_28, n) or `missing`, the reason the run cannot give it."""
    model = cfg.get("model") or {}
    pre_fix = "idle_pool" not in model
    mode = model.get("bottleneck_mode", "min")
    out = []
    for spec, label in IDLE_SPECS:
        row: dict = dict(spec=spec, label=label)
        x = None if pre_fix else spec_draws(run_dir, spec, mode)
        if pre_fix:
            row["missing"] = (
                f"run {run_dir.name} predates FIX-060 "
                + (
                    "(its `idle_tools` ran the superseded gross pool, which counts the model's own slack twice)"
                    if spec == "idle_tools"
                    else "and has no `idle_tools_net_ai`"
                )
                + ": from the next canonical run"
            )
        elif x is None:
            row["missing"] = f"not in run {run_dir.name}'s robustness draws"
        else:
            a, b = x[16], x[28]
            lo, hi = MC.quantile_interval(a, 0.5)
            o3 = float((a > 3).mean())
            row.update(
                n=len(a),
                p50=float(np.median(a)),
                p05=float(np.quantile(a, 0.05)),
                p95=float(np.quantile(a, 0.95)),
                mc_lo=lo,
                mc_hi=hi,
                over_1=float((a > 1).mean()),
                over_3=o3,
                mark_3=MC.share_close(o3, robust_share, len(a)),
                p50_28=float(np.median(b)),
                p05_28=float(np.quantile(b, 0.05)),
                p95_28=float(np.quantile(b, 0.95)),
            )
        out.append(row)
    return out


def idle_cells(r: dict, robust_share: float = 0.9) -> tuple[str, str, str, str]:
    """(16 q band, > 1, > 3, 28 q band) for an idle row, as the brief's table prints them."""
    if "missing" in r:
        return (f"n/a: {r['missing']}", "n/a", "n/a", "n/a")
    f = lambda v: (lambda s: "0.0" if s == "-0.0" else s)(f"{v:.1f}")  # noqa: E731  (never "-0.0": AR12 N2)
    b16 = f"{f(r['p50'])} [MC {f(r['mc_lo'])}, {f(r['mc_hi'])}] ({f(r['p05'])} to {f(r['p95'])})"
    o3 = _pct(r["over_3"]) + (f" (within MC error of {_pct(robust_share)})" if r["mark_3"] else "")
    return b16, _pct(r["over_1"]), o3, f"{f(r['p50_28'])} ({f(r['p05_28'])} to {f(r['p95_28'])})"


def idle_note() -> str:
    """The note under the brief's idle-tools rows."""
    return (
        'The two idle-tools rows are the live specifications beside "none" (D-HC-36): `idle_tools` gives the AI fabs every idle '
        "tool they hold under any policy, net of the slack the model already holds at t=0 (FIX-060); `idle_tools_net_ai` frees only "
        "the AI lines' own idle tools, the same fabs' phone-chip and DRAM lines' only through the mix channel. The gap between them "
        "is idle scanners on those other lines, which no record measures and nothing scheduled will (the elicitation is retired, D-HC-41): "
        "the two rows are conditions, reported side by side. Read from the run's robustness draws at the default bottleneck rule; "
        "brackets: the median's order-statistic 95% Monte Carlo interval."
    )


def card_idle_line(run_dir: Path, cfg: dict, robust_share: float = 0.9) -> str:
    """The card's line under the headline's 'no further reprioritisation' entry."""
    parts = []
    for r in idle_rows(run_dir, cfg, robust_share):
        label = r["label"][0].lower() + r["label"][1:]
        if "missing" in r:
            parts.append(f"{label}: n/a, {r['missing']}")
        else:
            b16, _, o3, b28 = idle_cells(r, robust_share)
            parts.append(f"{label}: {b16}, > 3 months in {o3}, 28 quarters {b28}")
    return (
        "  - the first row assumes no idle tools at the AI fabs beyond the model's own slack at t=0; beside it (D-HC-36), 16 quarters, "
        "median [MC 95%] (5-95%): " + "; ".join(parts) + ";"
    )


# ---- what history says --------------------------------------------------------------------------------------------------------

NAMES = {"out_2026q1": "output at 2026Q1", "out_2024q4": "output at 2024Q4", "dom_share_added": "the domestic share of tools added"}


def share_text(v: float) -> str:
    """A share as a percentage; one decimal where the whole percentage would read 99% or 100% for a share under 1 (FIX-072:
    0.987 is 'above 98.7% of draws', not 'above 99%')."""
    v = float(v)
    return f"{100 * v:.1f}%" if 0.985 <= v < 1 else _pct(v)


def _ymtc_reading(y: pd.DataFrame) -> tuple[str, str, str] | None:
    """(verdicts, flags, O1's numbers) of one scoring of the YMTC years 2-4 test, or None where the file lacks an observable."""
    y = y.set_index("observable")
    if not set(NAMES) <= set(y.index):
        return None
    verdicts = [str(y.loc[k, "verdict"]) for k in NAMES]
    above = lambda v: "every draw" if float(v) >= 1 else f"{share_text(v)} of draws"
    flagged = [
        f"{NAMES[k]} (the record's central above {above(y.loc[k, 'record_percentile'])})" for k in NAMES if str(y.loc[k, "directional_flag"]) == "model low"
    ]
    v = "all three observables pass" if all(x == "PASS" for x in verdicts) else "verdicts " + ", ".join(f"{NAMES[k]} {x}" for k, x in zip(NAMES, verdicts))
    f = f"the model reads low on {' and '.join(flagged)}" if flagged else ""
    ok = (
        f", {_pct(y.loc['out_2026q1', 'share_ok'])} of draws not ruled out"
        if "share_ok" in y.columns and y.loc["out_2026q1", "share_ok"] == y.loc["out_2026q1", "share_ok"]
        else ""
    )
    o1 = f"median output at 2026Q1 {y.loc['out_2026q1', 'pred_p50']:.2f}x the start{ok}, record {y.loc['out_2026q1', 'value']:.2f}x"
    return v, f, o1


def _ymtc_text(y: pd.DataFrame | None, reg: pd.DataFrame | None = None) -> str | None:
    """The YMTC years 2-4 sentence (FIX-065): the registered scoring (validation/results/ymtc_y24_scores_registered.csv, commit
    c8e04da, fixed) is the test; the current file is the re-score after FIX-064 changed the replay's etch vendor split, a change
    made after the first results had been diagnosed (results seen), printed beside it under that label."""
    now = _ymtc_reading(y) if y is not None else None
    first = _ymtc_reading(reg) if reg is not None else None
    if first is None:
        if now is None:
            return None
        v, f, o1 = now
        return "YMTC years 2-4 (held out, D236; scored on the replay as it now stands, not the registered scoring): " + v + (f"; {f}" if f else "") + f" ({o1})"
    v, f, o1 = first
    out = "YMTC years 2-4 (held out, registered before the run; D236), as registered: " + v + (f"; {f}" if f else "") + f" ({o1})"
    if now is not None:
        v2, f2, o12 = now
        same = v2 == v and f2 == f
        out += (
            "; re-scored after FIX-064 (results seen: the replay's etch vendor split was changed after these results had been diagnosed): "
            + ("verdicts and flags unchanged" if same else v2 + (f"; {f2}" if f2 else ""))
            + f" ({o12})"
        )
    return out


def _smic_text(smic: pd.DataFrame | None) -> str | None:
    if smic is None:
        return None
    x = smic[smic.variant == "default"]
    if not len(x):
        return None
    x = x.iloc[0]
    return (
        f"the SMIC backtest also reads low (median growth {x.growth_p50:.2f}x against a record of about 2.7x; "
        f"{_pct(x.at_central_2_7_or_more)} of draws at or above it" + (f", the 95th percentile {x.growth_p95:.2f}x" if "growth_p95" in x else "") + ")"
    )


def smic_line(smic: pd.DataFrame | None, sid: str | None) -> str | None:
    """The SMIC backtest led by its informative statistic: the record's range is wide (SMIC_RECORD), so a draw inside it says
    little; the model's 95th percentile against the record's central (about 2.7x), and the share of draws at or above it, come
    first."""
    if smic is None:
        return None
    x = smic[smic.variant == "default"]
    if not len(x):
        return None
    x = x.iloc[0]
    lo, hi = SMIC_RECORD
    p95 = f"the model's 95th percentile is {x.growth_p95:.2f}x, " if "growth_p95" in x.index else ""
    return (
        f"SMIC backtest (advanced-line output 2023Q4 to 2025Q4; record {lo:g}x to {hi:g}x, about 2.7x central; run {sid}): "
        f"{p95}{_pct(x.at_central_2_7_or_more)} of draws reach the record's central, median {x.growth_p50:.2f}x. The record's range is "
        f"wide (a factor of {hi / lo:.1f}), so the {_pct(x.within_record_1_3_5)} of draws inside it say little. The etch channel is not yet "
        "tested by it (the 2025 step came from stockpiled US tools, which the model does not have)."
    )


def weighted_text(hw: pd.DataFrame | None, run: str, factor_only: float | None = None) -> str | None:
    """The history-weighted headline, labelled secondary, from validation/results/history_weighted.csv. factor_only: the
    calibrated reading on YMTC's common response factor alone (headline_calibrated.csv), named beside it (FIX-072)."""
    if hw is None or BOTH not in set(hw.weighting):
        return None
    t = hw.set_index("weighting")
    b, u = t.loc[BOTH], t.loc[hw.weighting.iloc[0]]
    other = "" if str(b.run) == run else f" (computed on run {b.run}, not this document's run {run})"
    # the sensitivity rows (the likelihood's choices), where the file carries them (FIX-068)
    sens = hw[hw.role == "sensitivity"] if "role" in hw.columns else hw.iloc[0:0]
    rng = (
        (
            f" Under the likelihood's other choices (O1 and O2 independent, O2 dropped, YMTC's year-1 record counted twice, the rule "
            f"before FIX-068) the weighted median is {sens['median'].min():.1f} to {sens['median'].max():.1f} months and P(> 3) "
            f"{_pct(sens.p_gt3.min())} to {_pct(sens.p_gt3.max())}; the interval in brackets is Monte Carlo error only."
        )
        if len(sens)
        else ""
    )
    return (
        f"Weighted by both histories' likelihoods, the headline (16 quarters, US holds, no reprioritisation) is "
        f"{b['median']:.1f} months [MC 95% {b.median_mc_lo:.1f}, {b.median_mc_hi:.1f}]"
        + (f" (5-95%: {b.p05:.1f} to {b.p95:.1f})" if {"p05", "p95"} <= set(hw.columns) else "")
        + f", P(> 3) {_pct(b.p_gt3)}, against "
        f"{u['median']:.1f}"
        + (f" ({u.p05:.1f} to {u.p95:.1f})" if {"p05", "p95"} <= set(hw.columns) else "")
        + f" and {_pct(u.p_gt3)} on the same {int(b.draws)} draws unweighted (shift {b['shift']:+.1f} months, MC 95% "
        f"{b.shift_mc_lo:+.1f} to {b.shift_mc_hi:+.1f}){other}"
        + (f"; the calibrated reading on YMTC's common response factor alone gives {factor_only:.1f}" if factor_only is not None else "")
        + f". This is **secondary**: the data were seen before it was computed, "
        f"and it rests on an effective sample of {b.ess:.0f} of {int(b.draws)} draws (`validation/results/history_weighted.csv`)."
        + rng
        + low_tail(b)
        + " The prior's figure above stays the answer."
    )


def low_tail(b: pd.Series) -> str:
    """The weighting moves the lower tail more than the median; say so where its 5th percentile falls under 1 month."""
    if "p05" not in b.index or b.p05 != b.p05 or b.p05 >= 1:
        return ""
    return f" The weighting moves the lower tail far more than the median: its 5th percentile, {b.p05:.1f} months, is under the '> 1 month' bar."


def history_lines(smic: pd.DataFrame | None, run: str, results: Path = RESULTS, factor_only: float | None = None) -> list[str]:
    """The 'what history says' paragraph: [] where neither the YMTC test nor the weighted file is here."""
    read = lambda name: pd.read_csv(results / name) if (results / name).exists() else None
    y, reg = read("ymtc_y24_scores.csv"), read(REGISTERED)
    hw = read("history_weighted.csv")
    yt, st, wt = _ymtc_text(y, reg), _smic_text(smic), weighted_text(hw, run, factor_only)
    if yt is None and wt is None:
        return []
    head = "; ".join(t for t in (yt, st) if t)
    y = reg if reg is not None else y  # the claim below reads the registered scoring (FIX-065)
    o1_low = y is not None and "out_2026q1" in set(y.observable) and str(y.set_index("observable").loc["out_2026q1", "directional_flag"]) == "model low"
    x = smic[smic.variant == "default"] if smic is not None else None
    smic_low = x is not None and len(x) and float(x.growth_p50.iloc[0]) < 2.7
    same = (
        f"Both histories read low on output under the controls{pace_text(y)}; on what remains, the model's damage from controls "
        "is on the high side of what happened. "
        if o1_low and smic_low
        else ""
    )
    return [
        (
            "**What history says.** "
            + (head + ". " if head else "")
            + same
            + sb_text(run, results)
            + (pass_text(results) if both_pass(y, smic) else "")
            + mechanism_text(run, results)
            + (wt or "")
        )
    ]


def pace_text(y: pd.DataFrame | None) -> str:
    """How much of YMTC's shortfall at 2026Q1 is the baseline's pace, not the controls' damage: the record against the
    replay's no-control baseline (the scoring's `diagnostic: base_2026q1` median) and against the replay with the controls; '' where
    the scoring lacks the diagnostic."""
    if y is None or "observable" not in y.columns:
        return ""
    t = y.set_index("observable")
    if not {"out_2026q1", "diagnostic: base_2026q1"} <= set(t.index):
        return ""
    rec, mod, base = float(t.loc["out_2026q1", "value"]), float(t.loc["out_2026q1", "pred_p50"]), float(t.loc["diagnostic: base_2026q1", "pred_p50"])
    if not rec > mod:
        return ""
    return (
        f", but not all of it is the controls: for SMIC most of the gap is the baseline's pace (block SB), and for YMTC the replay's "
        f"no-control baseline already reads {base:.2f}x against the record's {rec:.2f}x, so {max(rec - base, 0):.2f}x of the "
        f"{rec - mod:.2f}x gap at 2026Q1 (record {rec:.2f}x, model {mod:.2f}x, as registered) is pace and the rest the controls' damage"
    )


# The SB diagnosis of the two histories (where the model's loss comes from in the SMIC and YMTC replays) was made once, on the run
# SB_READING names, and no pipeline step recomputes it: it is always printed as a dated finding, in the past tense (FIX-070,
# FIX-072). validation/results/sb_decomposition.csv (FIX-071) recomputes only how much of the headline rests on the fade and parts
# (mechanism_text), and is read as this run's only where its `run` column names the document's run.
SB_FILE = "sb_decomposition.csv"
SB_READING = ("`docs/hillclimb/readings/SB.md`", "2026-10-23", "p6-10a81535e424")
SMIC_RECORD = (1.3, 5.0)  # the record's range of SMIC's advanced-line growth 2023Q4-25Q4


def sb_text(run: str, results: Path = RESULTS) -> str:
    """The SB diagnosis of the histories, as its dated finding."""
    where, when, on = SB_READING
    return (
        f"Block SB's diagnosis of the histories ({where}, {when}, on run {on}; not recomputed by any pipeline step): in both "
        "histories the model's loss deepened over years 2-4 through the OEM service fade on the process tools (ASML serviced the "
        "scanners throughout) and the depletion of parts stocks, with "
        "no matching domestic catch-up, and the tool-import cut was not that mechanism; most of the SMIC gap was the baseline's "
        "pace (the scanner fleet's growth), not the controls. "
    )


def both_pass(y: pd.DataFrame | None, smic: pd.DataFrame | None) -> bool:
    """Whether both histories pass (FIX-070): every observable of the YMTC scoring the paragraph reads is PASS, and the SMIC
    backtest's median growth is inside the record's range."""
    if y is None or smic is None or "verdict" not in y.columns:
        return False
    yv = y.set_index("observable").reindex(list(NAMES)).verdict
    x = smic[smic.variant == "default"]
    return bool(len(x)) and bool((yv == "PASS").all()) and SMIC_RECORD[0] <= float(x.growth_p50.iloc[0]) <= SMIC_RECORD[1]


def pass_text(results: Path = RESULTS) -> str:
    """The histories pass, but they cannot separate the baseline's pace from the controls' damage; YMTC's replay in the
    headline's unit where the episode's draws are here (ymtc_months)."""
    return (
        "Both histories still pass with the mechanism at full strength, but they cannot separate pace from damage, so they "
        "neither ask for the mechanism's removal nor test its size. " + ymtc_months(results)
    )


YMTC_STEP_2026Q1 = 13  # pipeline.validation.episodes: the YMTC replay's quarter step 13 is 2026Q1 (D236)


def ymtc_months(results: Path = RESULTS) -> str:
    """The YMTC replay in months: per draw, the controls' cut at 2026Q1 (cut_ratio_2026q1) read as time on the draw's own
    no-control baseline grown exponentially from the start (base_2026q1 over YMTC_STEP_2026Q1 quarters), and the share of draws whose
    baseline the record's central exceeds (validation/results/episode_ymtc.parquet; the record from the registered scoring)."""
    f = results / "episode_ymtc.parquet"
    reg = results / REGISTERED
    if not f.exists() or not reg.exists():
        return ""
    d = pd.read_parquet(f, columns=["base_2026q1", "cut_ratio_2026q1"])
    y = pd.read_csv(reg).set_index("observable")
    if "out_2026q1" not in y.index:
        return ""
    rec = float(y.loc["out_2026q1", "value"])
    ok = d[(d.base_2026q1 > 1) & (d.cut_ratio_2026q1 > 0)]
    m = 3 * YMTC_STEP_2026Q1 * np.log(1 / ok.cut_ratio_2026q1) / np.log(ok.base_2026q1)
    if not len(m):
        return ""
    return (
        f"In the headline's unit, the YMTC replay's US-only cut is a median delay of about {np.median(m):.0f} months at 2026Q1 "
        f"(5-95%: {np.quantile(m, 0.05):.0f} to {np.quantile(m, 0.95):.0f}; the cut read as time on each draw's own no-control "
        f"baseline, grown exponentially), while the record ({rec:.2f}x the start) is above the model's own no-control baseline in "
        f"{(rec > d.base_2026q1).mean() * 100:.0f}% of draws, so in those draws, read literally, the record shows no delay at all "
        "(`validation/results/episode_ymtc.parquet`). "
    )


def claim_idle_text(run_dir: Path, cfg: dict) -> str:
    """The claim to watch's share assumes no idle tools beyond the model's slack; the live idle-tools
    specifications' shares of '> 3 months at 16 quarters' in the same run (its robustness draws: the default scenario and bottleneck
    rule, US holds, no reprioritisation). '' where the run gives neither (FIX-067)."""
    rows = [r for r in idle_rows(run_dir, cfg) if "missing" not in r]
    if not rows:
        return ""
    return (
        " The share assumes no idle tools at the AI fabs beyond the model's own slack at t=0; under the live idle-tools "
        "specifications, in the same scenario at the default bottleneck rule, it is "
        + " and ".join(f"{r['over_3']:.3f} (`{r['spec']}`)" for r in rows)
        + " (D-HC-36)."
    )


# ---- how much of the headline runs through the fade and parts (FIX-072) ---------------------------------------------------------
# Read only from validation/results/sb_decomposition.csv for the document's run (its arms: default, no_fade, no_parts_hist,
# no_hist_mech; medians with order-statistic MC intervals, P(> 3), paired median changes with bootstrap intervals).
# No figure is typed here: the file is the record.
ARMS = {"default": "default", "fade": "no_fade", "parts": "no_parts_hist", "both": "no_hist_mech"}
CHANGE = ("paired_median_change", "paired_median_change_lo", "paired_median_change_hi")


def sb_knockouts(run: str, results: Path = RESULTS) -> dict | None:
    """The document's run's knock-outs from validation/results/sb_decomposition.csv: {arm: {median, p_gt3, change, lo, hi}} for
    default, fade, parts and both, and n (draws); None where the file is not here, does not name the run, or lacks an arm or column."""
    f = results / SB_FILE
    if not f.exists():
        return None
    d = pd.read_csv(f)
    need = {"run", "whatif", "median", "p_gt3", "n_draws", *CHANGE}
    if not need <= set(d.columns):
        return None
    d = d[d.run.astype(str) == run].drop_duplicates("whatif").set_index("whatif")
    if not set(ARMS.values()) <= set(d.index):
        return None
    out: dict = {
        k: dict(
            median=float(d.loc[a, "median"]),
            p_gt3=float(d.loc[a, "p_gt3"]),
            change=float(d.loc[a, CHANGE[0]]),
            lo=float(d.loc[a, CHANGE[1]]),
            hi=float(d.loc[a, CHANGE[2]]),
        )
        for k, a in ARMS.items()
    }
    out["n"] = int(d["n_draws"].iloc[0])
    return out


def _chg(x: dict) -> str:
    """A knock-out's paired median change with its bootstrap interval, in months."""
    return f"{x['change']:+.2f} months [{x['lo']:+.2f}, {x['hi']:+.2f}]"


def mechanism_text(run: str, results: Path = RESULTS) -> str:
    """How much of the headline's median runs through the service fade and parts depletion (this run's knock-outs, else a
    statement that they are not computed for it; the knock-out includes the scanners' fade, which no history tests), with campaign
    15's record in words (D-HC-37)."""
    k = sb_knockouts(run, results)
    if k is None:
        head = (
            f"How much of the headline rests on that mechanism is not computed for this run (`validation/results/{SB_FILE}`, "
            "block SD's knock-outs, does not name it). "
        )
    else:
        dft, both = k["default"], k["both"]
        head = (
            f"How much of the headline rests on that mechanism, on this run (`validation/results/{SB_FILE}`, the first {k['n']:,} "
            "draws, paired; a diagnosis made after the results were seen): against the default's median of "
            f"{dft['median']:.2f} months, the paired median change is {_chg(k['fade'])} with the OEM service fade off, "
            f"{_chg(k['parts'])} with the parts channels the histories exercise switched off, and {_chg(both)} with both off "
            f"(median {both['median']:.2f}, P(> 3) {both['p_gt3']:.3f} against {dft['p_gt3']:.3f}; brackets: bootstrap 95% "
            f"intervals), so about {_pct(-both['change'] / dft['median'])} of the median runs through these two channels. The fade "
            "knock-out switches off the scanners' fade as well as the process tools'; no history tests the scanners' part. "
        )
    return (
        head + "Campaign 15's record bears on both sides (D-HC-37): domestic replacement of the installed fleet's parts stayed "
        "small, as the model has it, but YMTC's prospectus gives its utilisation rising to near full through 2026Q1 and SMIC's "
        "2025 maintenance incident was one event, not a drift, consistent with the histories' reading that the model's loss "
        "deepens and the record's does not. No record measures the mechanism's strength, so its rows stay as drawn. "
    )


def mechanism_limitation(run: str, results: Path = RESULTS) -> str:
    """The fade-and-parts limitation, for both documents."""
    k = sb_knockouts(run, results)
    share = (
        f"About {_pct(-k['both']['change'] / k['default']['median'])} of the headline's median (this run's first {k['n']:,} "
        f"draws, `validation/results/{SB_FILE}`: the median of the per-draw differences over the default's median; FIX-075)"
        if k is not None
        else "A large part of the headline's median (block SB, on another run; not computed for this run)"
    )
    return f"{share} runs through {MECH}; neither part is refuted or measured (see what history says)."
