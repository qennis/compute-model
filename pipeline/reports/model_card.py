"""The model card, generated from the evidence database so its numbers cannot drift from the results.

Writes docs/MODEL_CARD.md. The prose is fixed here; every number is a query (run: MATCH_RUN_ID, else the canonical run).
A grid run (--grid-run ID [--pending], or a canonical run that is a grid run) is written by pipeline.reports.grid_docs (D-RS-DOCS-01).

Following D-HC-23: the SMIC backtest is the canonical run's own (decision_brief.smic_run, as the decision brief reads it); the
forecasts are counted from validation/forecasts.yaml; the live set counts only the run's specifications; value-of-information rows
the model does not read are marked and not counted; a tree with uncommitted code is marked in the header, and `--release` refuses
it.

Usage: python -m pipeline.reports.model_card [--release]
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd
import yaml

from model import mcerror as MC
from model import verdicts as V

from . import decision_brief as DB
from . import history_idle as HI
from . import verdicts_md
from .stamp import changed_note, provenance

ROOT = Path(__file__).resolve().parents[2]
LEAD = "p-central_op-defect"


def calibrated_lines(hc: pd.DataFrame, hp: pd.DataFrame, draws: int = 1000, cert: tuple[str, dict[str, float]] | None = None, idle: str = "") -> list[str]:
    """The calibrated reading beside the prior, never in its place (pipeline.validation.calibrated; D-HC-16, D214).

    cert: (the default certification scenario, {other scenario: the claim to watch's share under it}) (FIX-056): the claim is
    conditional on the scenario, and the line says so. idle: the sentence naming the idle-tools assumption with the live
    specifications' shares (history_idle.claim_idle_text; FIX-067)."""
    if hc.empty:
        return []
    h1 = hc[(hc.section == "H1") & (hc.statistic == "p50") & (hc.q_since_cut == 16)].set_index(["allied", "retaliation"])
    cl = hc[(hc.section == "claim") & (hc.spec == "default") & (hc.bottleneck_mode == "min")].set_index(["allied", "retaliation", "threshold_months"])
    cm = hc[hc.section == "claim_min"].set_index(["allied", "retaliation", "threshold_months"])
    sens = hc[(hc.section == "sensitivity") & (hc.statistic == "p50") & (hc.allied == "M") & (hc.retaliation == "TC")]
    ess = hc[(hc.section == "ess") & (hc.spec == "default") & (hc.bottleneck_mode == "min")].calibrated
    lead = str(hc.lead.iloc[0])
    pair = lambda a, r: f"{DB.f1(h1.loc[(a, r), 'calibrated'])} (prior {DB.f1(h1.loc[(a, r), 'prior'])})" if (a, r) in h1.index else "n/a"
    out = [
        f"- **Calibrated reading, beside the prior** (D-HC-16, deviation D214; the **{lead}** leads"
        + (f": {hp.rule.iloc[0]}" if len(hp) else "")
        + "): the canonical draws weighted by the YMTC record's likelihood on China's common "
        f"response factor alone (graded dip, the record counted once, weights per spec; effective sample size {float(ess.iloc[0]):.0f} of {draws:,}). "
        f"Relative delay at 16 quarters, months: US holds, no reallocation {pair('M', 'TC')}; fold {pair('M-fold', 'TCf')}; full priority "
        f"{pair('M-full', 'TC')}. Under the sensitivity readings (the dip's grading, no dip, the 3-sigma indicator, the record counted twice, "
        f"the smoother) the first is {sens.calibrated.min():.1f} to {sens.calibrated.max():.1f}."
    ]
    k = ("M", "TC", 3)
    if k in cl.index:
        c = cl.loc[k]
        low = (
            f"; its lowest share over every spec and bottleneck rule {cm.loc[k, 'prior']:.3f} prior, {cm.loc[k, 'calibrated']:.3f} calibrated"
            if k in cm.index
            else ""
        )
        sc = f", certification scenario {cert[0]}" if cert else ""
        others = (
            (
                " The claim is conditional on that scenario, the strongest filing; under the others it holds in "
                + ", ".join(f"{DB.share2(v)} ({k})" for k, v in cert[1].items())
                + " of draws (prior; the scenarios are conditions the allies' "
                "governments choose, reported side by side, never averaged)."
            )
            if cert and cert[1]
            else ""
        )
        # FIX-054's rule, two standard errors: the prior share's binomial s.e. at the line, the calibrated share's own (FIX-062)
        pse = MC.share_se(0.9, draws)
        near = [MC.close(c.prior, 0.9, pse), MC.close(c.calibrated, 0.9, float(c.calibrated_se))]
        rule = f"two standard errors: {2 * pse:.3f} for the prior (binomial at the line, {draws:,} draws), {2 * float(c.calibrated_se):.3f} calibrated (twice {float(c.calibrated_se):.4f})"
        out.append(
            f"- The claim to watch, 'relative delay > 3 months at 16 quarters, US holds, no reallocation{sc}': {c.prior:.3f} of draws under the prior, "
            f"{c.calibrated:.3f} (standard error {c.calibrated_se:.3f}) calibrated, against the 0.9 assertion line. "
            + (
                f"Marginal under both readings (each within {rule} of the line): not a firm claim either way."
                if all(near)
                else f"Not marginal at the default specification: each reading is more than {rule} from the line."
                if not any(near)
                else f"Marginal under one reading (within {rule} of the line)."
            )
            + (f" It is not robust: {low[2:]}." if low else "")
            + idle
            + others
        )
    return out


def cert_watch(run: str, cfg_run: dict) -> tuple[str, dict[str, float]] | None:
    """(the run's default certification scenario, {scenario: share of draws with relative delay > 3 months at 16 quarters, US holds,
    no reallocation, lead slice}) for the other scenarios the run's headline_grid6.csv carries, C-A and C-none first (FIX-056)."""
    f = ROOT / "runs" / run / "headline_grid6.csv"
    if not f.exists() or not cfg_run:
        return None
    g = pd.read_csv(f)
    g = g[
        (g.p == "central")
        & (g.smic_op == "defect")
        & (g.series == "relative_installed")
        & (g.retaliation == "TC")
        & (g.q_since_cut == 16)
        & (g.allied.str.split("~").str[0] == "M")
    ]
    d = DB.V.scenario_of(cfg_run, ["default"])["default"] or "C-B-fast"
    order = [c for c in ("C-A", "C-none", "C-B-partial", "C-B-slow") if c != d] + sorted(set(g.cert) - {"C-A", "C-none", "C-B-partial", "C-B-slow", d})
    return d, {c: float(g[g.cert == c].share_over_3.iloc[0]) for c in order if (g.cert == c).any()}


def cert_lines(run_dir: Path, cfg_run: dict) -> list[str]:
    """What each certification scenario is in the model (the brief's glosses), the allied layer's part of the headline (default
    minus cert_none per draw) and limb (A) on its narrow reading (cert_CA_mirror), from the run's robustness draws (FIX-073)."""
    if not cfg_run:
        return []
    mode = DB.mode_of(cfg_run)
    none, mirror = DB.paired_change(run_dir, "cert_none", mode), DB.paired_change(run_dir, "cert_CA_mirror", mode)
    txt = "- The certification scenarios: " + "; ".join(f"{c}: {g}" for c, g in DB.CERT_TEXT.items()) + "."
    if none is not None:
        txt += (
            f" Of the headline's {none['base']:.1f} months (US holds, no reallocation, 16 quarters), {-none['change']:.1f} (the median "
            f"of the per-draw differences from `cert_none`) are the allied layer; the US's own controls alone give {none['spec']:.1f}."
        )
    if mirror is not None:
        txt += (
            " Limb (A) on its narrow reading, the allies adopting licensing with a policy of denial themselves (`cert_CA_mirror`"
            f"{DB.mirror_caveat(V.load_classes())}), "
            f"gives {mirror['spec']:.1f}."
        )
    if lv := DB.lever_text(
        run_dir.name, full=none["n"] if none else None, where="the figures before it"
    ):  # the headline by lever, where the file names the run (FIX-074)
        txt += " " + lv
    return ["", txt]


def mc_band(x, digits: int = 1) -> str:
    """'10.5 [10.2, 10.8] (5-95%: 3.4 [3.0, 3.9] to 18.1 [17.6, 18.6])': the median and the 5% and 95% points of per-draw values, each
    with its distribution-free 95% order-statistic interval in brackets (FIX-054; model.mcerror.quantile_interval). The point
    estimates are the database's (linear interpolation, as headline_summary computes them)."""
    import numpy as np

    x = np.asarray(x, dtype=float)
    f = lambda v: (lambda s: s.lstrip("-") if float(s) == 0 else s)(f"{v:.{digits}f}")  # noqa: E731  (never "-0.0": AR12 N2)
    part = lambda q: f"{f(np.quantile(x, q))} [{f(MC.quantile_interval(x, q)[0])}, {f(MC.quantile_interval(x, q)[1])}]"  # noqa: E731
    return f"**{part(0.5)} months** (5-95%: {part(0.05)} to {part(0.95)})"


def per_share_note(shares: pd.DataFrame | None) -> str:
    """The note that the Monte Carlo check is per share (FIX-062): a verdict reads the smallest (largest) of a claim's shares over
    the run's specifications and bottleneck rules."""
    if shares is None or not len(shares):
        return ""
    ns, nr = shares.spec.nunique(), shares.bottleneck_mode.nunique()
    return (
        f" The check is per share, while a verdict reads the smallest (for robust false, the largest) of a claim's {ns * nr:,} "
        f"shares ({ns} specifications by {nr} bottleneck rules): that extreme is biased slightly towards the line's far side (the "
        "shares share common random numbers, so the bias is small), and its sampling error is not one share's binomial error."
    )


def mc_verdict_count(v: pd.DataFrame, n: int, rs: float, fs: float) -> tuple[int, int]:
    """(claims whose full-set verdict, claims whose robust-false reading) rests on a share within 2 binomial s.e. of the rule's line
    that decides it (model.mcerror.verdict_lines)."""
    lines = [MC.verdict_lines(lo, hi, n, rs, fs) for lo, hi in zip(v.min_share, v.max_share)]
    return (sum(bool({"robust", "fragile", "split"} & set(x)) for x in lines), sum("robust false" in x for x in lines))


def forecasts() -> pd.DataFrame:
    """The registered forecasts (validation/forecasts.yaml, the file the database is built from), by resolution date."""
    doc = yaml.safe_load((ROOT / "validation" / "forecasts.yaml").read_text())
    return pd.DataFrame([dict(forecast_id=f["id"], resolution_date=str(f["resolution_date"])) for f in doc["forecasts"]]).sort_values(
        "resolution_date", kind="stable", ignore_index=True
    )


def smic_scores(con, run: str) -> tuple[str | None, pd.DataFrame]:
    """The canonical run's own SMIC backtest (decision_brief.smic_run: MATCH_SMIC_ID, else the backtest made at the run's commit),
    read from its scores file as the decision brief reads it; the database's table where the file is not here."""
    sid = DB.smic_run(run)
    if sid is None:
        return None, pd.DataFrame()
    f = ROOT / "runs" / sid / "smic_backtest6_scores.csv"
    df = pd.read_csv(f) if f.exists() else con.execute("SELECT * FROM smic_backtest_scores WHERE run_id = ?", [sid]).df()
    return sid, df[df.variant == "default"]


def wl_lines(wl: pd.DataFrame, skip: dict[str, str], top: int = 6) -> list[str]:
    """The value-of-information list: the top rows the model reads, with any row it does not read marked and not counted."""
    keep = wl[~wl.param.isin(list(skip))].head(top)
    rows = wl[wl.voi_score >= keep.voi_score.min()] if len(keep) else wl.head(top)
    out = []
    for r in rows.itertuples():
        g = r.grade or "none"
        if r.param in skip:
            out.append(f"- (not counted) `{r.param}`: {100 * r.voi_score:.0f}% in this run, but {skip[r.param]} (grade {g})")
        else:
            out.append(f"- `{r.param}`: {100 * r.voi_score:.0f}% (first-order index {100 * r.variance_share:.0f}%; grade {g})")
    return out


def not_for_sizes(size: pd.DataFrame, shares: pd.DataFrame | None, cfg: dict) -> str:
    """The card's "Not for" clause: it says no 16-quarter size claim is robust (full set) where none is, and names the live
    specifications that keep '> 1 month' under the robust line within the default scenario. '' where one is robust."""
    x = size[(size.q == 16) & size.allied.isin(["M", "M-fold", "M-full", "M-full-fold"])]
    if not len(x) or (x.verdict == "robust").any():
        return ""
    out = "quoting any delay size as robust: no size claim at 16 quarters is robust in the full set for any headline case"
    if shares is not None and cfg and "robustness" in cfg:
        r = DB.live_default(shares, cfg, V.load_classes(), DB.claim_name(cfg, 1, 16, "M", "TC"))
        if r is not None and r["reading"] != "robust":
            b = DB.not_robust_because(r, cfg["robustness"]["robust_share"])[:3]
            out += (
                " (the certification scenarios are not the only specifications that bind it: see the binding list under "
                f"Robustness; in the live set within the default scenario ({DB.V.scenario_of(cfg, ['default'])['default'] or 'C-B-fast'}), "
                + ", ".join(f"`{sp}` ({DB.share2(v)})" for sp, v in b)
                + f" keep even '> 1 month', US holds, no reallocation, under "
                f"{DB.pct(cfg['robustness']['robust_share'])} of draws)"
            )
    return out + "; the medians are what the default model expects; "


def _rng(pu: pd.DataFrame, name: str) -> tuple[float, float] | None:
    """(low, high) of a row in the run's params_used.csv, None where it has no range."""
    x = pu[pu.param == name] if "param" in pu else pu.iloc[:0]
    if not len(x) or not str(x.value_low.iloc[0]).strip() or not str(x.value_high.iloc[0]).strip():
        return None
    return float(x.value_low.iloc[0]), float(x.value_high.iloc[0])


def _trio(pu: pd.DataFrame, name: str) -> str:
    """'low | central | high' of a row, from the run's params_used.csv, else from params/ (the card never hard-codes a range)."""
    x = pu[pu.param == name] if "param" in pu else pu.iloc[:0]
    if not len(x):
        allp = pd.concat([pd.read_csv(p, dtype=str, keep_default_na=False) for p in sorted((ROOT / "params").glob("*.csv"))])
        x = allp[allp.param == name]
    if not len(x):
        return "unset"
    r = x.iloc[0]
    return " | ".join(f"{float(v):g}" for v in (r.value_low, r.value_central, r.value_high) if str(v).strip())


def near_midpoint(pu: pd.DataFrame, cfg: dict, within: float = 0.1) -> int:
    """How many of the run's ranged rows are drawn PERT with their central within `within` of their width of the midpoint (the switch
    to uniform sits at 1e-6 of the width: model.core; the rows of stochastic.triangular and .split are drawn otherwise)."""
    import fnmatch

    if not {"param", "value_low", "value_central", "value_high"} <= set(pu.columns):
        return 0
    st = cfg.get("stochastic") or {}
    other = list(st.get("triangular") or []) + list(st.get("split") or [])
    pu = pu[[not any(fnmatch.fnmatchcase(p, x) for x in other) for p in pu.param]]
    v = pu[["value_low", "value_central", "value_high"]].apply(pd.to_numeric, errors="coerce").dropna()
    w = v.value_high - v.value_low
    v, w = v[w > 0], w[w > 0]
    off = (v.value_central - (v.value_low + v.value_high) / 2).abs() / w
    return int(((off > 1e-6) & (off <= within)).sum())


def _ns(run_dir: Path, cfg: dict):
    """A stand-in for decision_brief.Sources with the run's headline grid and config, for the brief's cell readers."""
    from types import SimpleNamespace

    f = run_dir / "headline_grid6.csv"
    return SimpleNamespace(grid=pd.read_csv(f), cfg=cfg) if f.exists() and cfg else None


def uniform_full_clause(run_dir: Path, mode: str) -> str:
    """Full priority under `draws_uniform`, where the run's robustness draws carry it, and whether its median reaches 1
    month there (the brief's statement that full priority leaves the median under a month then fails)."""
    u = DB.uniform_pair(run_dir, mode)
    if not u:
        return ""
    fails = [q for q in sorted(u) if u[q]["spec"] >= 1]
    return (
        " Under full-priority reallocation it matters more: "
        + DB.uniform_full_text(u)
        + (
            f", so the full-priority median is over one month at {' and '.join(str(q) for q in fails)} quarters under uniform draws and under one under PERT"
            if fails
            else ""
        )
        + "."
    )


def mt_limitations(run: str, run_dir: Path, cfg: dict, params_used: pd.DataFrame) -> list[str]:
    """The card's model limitations, each number read from this run's outputs or validation results (none typed here); a clause
    whose number the run lacks is left out, the statement kept."""
    from types import SimpleNamespace

    out = []
    f1 = DB.f1
    grid = pd.read_csv(run_dir / "headline_grid6.csv") if (run_dir / "headline_grid6.csv").exists() else None
    ns = SimpleNamespace(grid=grid, cfg=cfg)
    cell = (lambda a, k, series=DB.SERIES: DB.cell(ns, a, "TC", k, series=series)) if grid is not None and cfg else (lambda *a, **k: None)
    mode = DB.mode_of(cfg)
    beside = DB.beside_changes(run_dir, mode) if cfg else {}

    def chg(sp: str, both: bool = False) -> str:
        c = beside.get(sp)
        if not c:
            return ""
        return f"{c[16]['change']:+.1f} months at 16 quarters" + (f" and {c[28]['change']:+.1f} at 28" if both else "")

    # 1. the months metric against the relative change in compute
    g = _rng(params_used, "conv.chip_growth_q")
    m16, m8 = cell("M", 16), cell("M", 8)
    rc = cell("M", 16, "relative_compute_pct")
    dis = (m16.get("share_sign_disagree") if m16 is not None else None, m8.get("share_sign_disagree") if m8 is not None else None)
    txt = (
        "- **Months and the relative change in compute.** Months of delay convert each side's loss of compute into time at that side's "
        "own baseline growth rate, and those growth rates are wide judgements (`conv.chip_growth_q`"
        + (f" {DB.pct(g[0])} to {DB.pct(g[1])} a quarter" if g else "")
        + "). The same proportional loss is worth more months in a "
        "slow-growth draw than in a fast one, and a faster-growing China loses more compute but fewer months. The relative change in "
        "compute, which is not converted through the growth rates (though it still moves with China's own chip growth"
        + (f": {DB.growth_clause(gd)}" if (gd := DB.growth_dependence(run_dir)) else "")
        + "), is reported beside every month figure"
    )
    if rc is not None:
        txt += f" (US holds, no reallocation, 16 quarters: {f1(rc.p50)}%, 5-95% {f1(rc.p05)} to {f1(rc.p95)}%)"
    if dis[0] is not None and dis[0] == dis[0]:
        txt += (
            f"; the two disagree in sign in {DB.pct(dis[0])} of draws at 16 quarters"
            + (f" ({DB.pct(dis[1])} at 8)" if dis[1] is not None and dis[1] == dis[1] else "")
            + ", near zero on both measures"
        )
    out.append(txt + ".")
    # 2. the scanner service fade
    k = HI.sb_knockouts(run)
    share = (
        (
            f" Switching off the scanner and process-tool service fade lowers the 16-quarter delay by a median of {f1(-k['fade']['change'])} "
            f"months per draw on this run's first {k['n']:,} draws, about {DB.pct(-k['fade']['change'] / k['default']['median'])} of its "
            f"default median {f1(k['default']['median'])} (`validation/results/sb_decomposition.csv`)."
        )
        if k
        else ""
    )
    floor = (cfg.get("model") or {}).get("fade_floor", "none")
    held = (
        pd.read_csv(run_dir / "held_slices.csv")
        if (run_dir / "held_slices.csv").exists()
        else pd.DataFrame(columns=["block", "param", "setting", "value", "allied", "retaliation", "q_since_cut", "p50"])
    )
    ff = held[(held.block == "fade_floor") & (held.allied == "M") & (held.retaliation == "TC") & (held.q_since_cut == 16)]
    fl = (
        (
            "; held at "
            + ", ".join(f"{r.value:g}" for r in ff[ff.setting != "drawn"].itertuples())
            + " it gives "
            + ", ".join(f"{f1(r.p50)}" for r in ff[ff.setting != "drawn"].itertuples())
            + " months at 16 quarters (`held_slices.csv`)"
        )
        if len(ff)
        else "; the floor's slices await the row `svc.scanner_q1.floor`"
    )
    out.append(
        "- **The scanner service fade is uncalibrated where it matters.** The fade comes from 20 scanner drift rates (56%: scanner "
        "drift 47%, matching 6%, remote diagnostics 3%), a stability-loop coupling term growing with the square of time since the "
        "cut (29%), set-up events (13%) and process-tool drift (2%), all grade C / D; see validation/restructure/FADE_DECOMP.csv (an "
        "exact 12-mechanism Shapley decomposition over 500 draws; all mechanisms off equals `service_mode: none` exactly). The "
        "scanner table's two set-up drift rows (setup, setup_up) are not read under the event mode (set-up events replace them), and "
        "the `svc.severity.*` route is void under the copula (a pinned severity row becomes the 0.5 quantile, not a multiplier). No "
        "measurement supports these rates (no unserviced scanner's drift has been measured; research/Q1/bracket.md) and no backtest "
        "tests them: ASML serviced every "
        "scanner in China through the 2022-2026 record the model is checked against, so the fade is not calibrated in the years "
        "the service is cut."
        + share
        + (
            " The headline takes the strongest assumption on an unserviced scanner's output, no floor (`model.fade_floor: none`): "
            "at central values it heads to zero. The floor is a mechanism (`fade_floor: row`) reported in slices, never averaged" + fl + "."
            if floor == "none"
            else f" The headline reads a floor (`model.fade_floor: {floor}`)" + fl + "."
        )
        + " The 22-row drift table's rates keep their own stated ranges and move together through a copula at correlation 0.5 (block MT2, D246),"
        " because one team made every estimate by one method; no source gives the correlation."
        + (
            f" On a common severity factor kept inside about five times each central (`drift_common`, the rule before) the delay moves"
            f" by {chg('drift_common')}."
            if chg("drift_common")
            else ""
        )
        + (f" Drawing the 22 drift-table rates independently moves it by {chg('drift_independent')}." if chg("drift_independent") else "")
    )
    # 3. PERT against uniform
    nm = near_midpoint(params_used, cfg) if (cfg.get("stochastic") or {}).get("distribution") == "pert" else 0
    out.append(
        "- **PERT and the midpoint switch.** A range whose central sits exactly at its midpoint is drawn uniform; any other range is "
        "drawn Beta-PERT with its mode at the central (Quinn's decision 6, D136). The switch is discontinuous: a central moved by a "
        "hair from the midpoint narrows the draw's spread by about a third"
        + (
            f"; {nm:,} of the ranges drawn Beta-PERT (the triangular and split rows aside; rows exactly at the midpoint, drawn "
            "uniform, not counted) have their central within a tenth of their width of the midpoint"
            if nm
            else ""
        )
        + "."
        + (f" Drawing every range uniform (`draws_uniform`) moves the delay by {chg('draws_uniform', True)}." if chg("draws_uniform") else "")
        + uniform_full_clause(run_dir, mode)
    )
    # 4. the US lever's reach (docs/ODD.md, "The US lever's reach")
    out.append(
        "- **The US lever's reach.** The US lever reaches the tools of US firms wherever they are built, with their servicing: the "
        "bill's reach at covered facilities. Countrywide it reaches only equipment produced in the United States; US-firm tools "
        "built in Singapore or Malaysia reach non-covered fabs only through the allied-supplier track or BIS's own authority. "
        "Because a group's fleet is one pool, the model applies the covered-facility reach fleet-wide and so overstates the cut on "
        "the non-covered part of the donor pool; block ST measured the effect on the headline as small (`docs/ODD.md`). "
        "The allied levers' servicing and spares denials (3(c)(3)(B)-(C)) are limited to covered facilities in the same way. "
        + DB.REST_REACH.replace("This loss", "The rest of the fleet's loss the brief reports", 1)
    )
    # 5. China's response factor
    f = run_dir / "slice_p-central_op-defect" / "response_strength5.csv"
    rs = ""
    if f.exists():
        r = pd.read_csv(f)
        r = r[(r.q_since_cut == 16) & (r.regime == "hold") & (r.policy == "none")]
        if len(r):
            rs = (
                " The headline by the weakest, middle and strongest third of that factor, 16 quarters, US holds: "
                + ", ".join(f"{f1(v.p50)} months" for v in r.itertuples())
                + " (`response_strength5.csv`; no probability on the thirds)."
            )
    out.append(
        "- **China's response is one latent factor.** China's ability to substitute and repair is about a hundred judgement rows "
        "moving together through one common factor (the china_soften copula), the largest single source of spread among China's "
        "response assumptions." + rs + " The retaliation and fold rows move together through a one-factor copula whose "
        "correlation rests on a confounded record."
    )
    # 6. chip growth when HBM binds and the West's compute per watt
    if ((cfg or {}).get("model") or {}).get("chip_growth_hbm", "all") == "logic":  # the default (D267)
        out.append(
            "- **Compute per chip.** The yield-and-node part of chip growth (`conv.chip_growth_tool_share` of `conv.chip_growth_q`) "
            "raises only the chips the logic chain makes, so when the domestic HBM chain is the bottleneck only the design part "
            "of that growth counts (output tracks HBM capacity while HBM binds)."
            + (
                f" Applying all of it to every chip made (`chip_growth_hbm_all`, the rule before) moves the delay by {chg('chip_growth_hbm_all', True)}."
                if chg("chip_growth_hbm_all")
                else ""
            )
        )
    else:
        out.append(
            "- **Compute per chip.** Chip growth (`conv.chip_growth_q`) applies at one rate whichever chain binds; when the domestic HBM "
            "chain is the bottleneck, the yield part of that growth adds logic dies with no memory to pair them with, so China's "
            "baseline growth is overstated there."
        )
    # allied spares at the US lever's leak row, on the consistency ground; the rule before beside it (D251)
    al = beside.get("ally_leak_service")
    out.append(
        "- **Allied spare parts leak as US spare parts do.** Under the Act a Dutch, Japanese or Korean denial of spares to covered "
        'facilities is the same instrument as the US denial (3(c)(2)(A)(ii); 3(c)(3)(A), (C); "a component therefor", '
        "3(g)(10)(A)), so the model reads both at one judgement row, the share of a spares denial that binds "
        f"(`scenario.cut_effectiveness.part`, {_trio(params_used, 'scenario.cut_effectiveness.part')}), for the whole horizon (block MT2, D251). The rule before gave allied "
        "spares the 1.3-quarter grandfather window measured on the 2023 Dutch scanner deliveries and then denied them in full, which "
        "made an allied spares denial tighter than the US one for 14 of 16 quarters; the window is a tool-delivery episode and no "
        "parts denial on the record (the US rules since October 2022: US-origin 8486.90 parts into China 0.48 of the pre-rule year, "
        "with no window) shows a stop. The leak of allied spares under a denial is **unmeasured**: the allied controls of 2023-24 "
        "licensed spares case by case or did not reach them, and Dutch- and Japanese-origin parts into China rose (2.45x, 1.36x), "
        "which says nothing about a denial. This one row now carries the leak of every levered spare part and is "
        + DB.spares_rank().replace("section 3", "the brief's section 3").replace("section 2", "the brief's section 2")
        + "."
        + (
            f" Under the rule before (`ally_leak_service`: allied parts denied in full after the window) the median relative delay at "
            f"16 quarters is {f1(al[16]['spec'])} months against {f1(al[16]['base'])} ({chg('ally_leak_service', True)} on the same draws)."
            + DB.spares_other_rows(run_dir, cfg).replace("(section 2)", "(the brief's depth table)")
            if al
            else ""
        )
        + " The change was adopted after its effect was measured; the direction of the effect was known before the customs "
        "evidence was gathered."
    )
    if ((cfg or {}).get("model") or {}).get("west_perf", "fleet") == "embodied2":  # D309 (D-HC-87): the default
        out.append(
            "- **The West's compute per watt** (`west.perf_growth_q`, measured on accelerators sold) enters the West's fleet only "
            "with new hardware, as China's gain is per cohort, so the two sides' months are in one unit (D309). The West's compute "
            "is a ledger of vintages on the running peak of its level: a rise above the peak enters at that quarter's compute per "
            "watt, a fall idles the stack pro rata across vintages, and a recovery restores the idled vintages at their own perf "
            "(D356). When the level rejoins a baseline that kept growing during a dip, the catch-up is built at the later, higher "
            "perf, so the West's delay can end slightly below zero."
            + (
                f" Applying the gain to the whole installed fleet instead (`west_perf_fleet`, the rule before D309) moves the relative "
                f"delay by {chg('west_perf_fleet')}."
                if chg("west_perf_fleet")
                else ""
            )
        )
    else:
        out.append(
            "- **The West's compute per watt** grows on its whole installed fleet (`west.perf_growth_q`, measured on accelerators "
            "sold): applied to baseline and scenario alike, it changes no ratio and shortens the West's months for a given loss. "
            "Carrying it by each quarter's new hardware instead, as China's gain is per cohort (`west_perf_embodied`, block MT2's "
            "D250, reverted by D252), would treat the two sides alike, but that rule removes no compute when the West's level falls "
            "and books every recovery as new hardware, so a dip and recovery reads as a negative West delay; a ledger by cohort is "
            "next phase." + (f" Under that rule the relative delay moves by {chg('west_perf_embodied')}." if chg("west_perf_embodied") else "")
        )
    # 7. the omissions on each side
    if DB.demand_on(cfg):  # the demand response is in the run (D268, D273)
        out.append(
            "- **Demand-side response, partial.** Two of the non-fab streams answer the cut: "
            + DB.dr_text(cfg)
            + (
                f"; switching the response off (`demand_response_off`) moves the delay by {chg('demand_response_off', True)}"
                if chg("demand_response_off")
                else ""
            )
            + ". Compute rented abroad, the stockpile and the compliant cards follow the same paths with and without the bill: "
            "China renting more compute abroad in answer to the cut is not modelled, which overstates China's delay."
        )
    else:
        out.append(
            "- **No demand-side response.** China's compute rented abroad, smuggled chips and licensed imports follow the same "
            "paths with and without the bill: the model gives China no demand-side substitution when domestic supply falls short, "
            "which overstates China's delay. Beijing lifting its own rationing of licensed purchases is not modelled."
        )
    slip = "The model does not slow China's node and yield roadmap when Western tools and service are cut" + (
        f" (letting it slip with the lithography shortfall, `growth_slip`: {chg('growth_slip', True)})" if chg("growth_slip") else ""
    )
    record = "the record shows one such surge, Dutch scanners in 2023 under a known licensing window, and none for US rules or parts"
    nstock = DB.paired_change(run_dir, "no_stockpile", mode) if cfg else None
    if ((cfg or {}).get("model") or {}).get("surge"):  # buying ahead is in the headline (D-HC-49)
        out.append(
            "- **No roadmap slip.** "
            + slip
            + ". Buying ahead between enactment and the cut is in the headline (D-HC-49; "
            + record
            + ")"
            + (f"; without it the delay is {f1(nstock['spec'])} months, not {f1(nstock['base'])} (`no_stockpile`)" if nstock is not None else "")
            + "."
        )
    else:
        out.append(
            "- **No roadmap slip, no surge.** " + slip + "; buying ahead between enactment and the cut is not in the headline "
            "either (" + record + "; the brief gives `surge`)."
        )
    eh = held[(held.block == "etch_headroom") & (held.allied == "M") & (held.retaliation == "TC") & (held.q_since_cut == 16) & (held.setting != "drawn")]
    out.append(
        "- **The scarcest input decides.** Each side's output is limited by its scarcest input, and the inputs' uncertainties are "
        "drawn independently across the input groups, apart from the copula groups (the drift rows, D246; the response rows' "
        "common factor; the retaliation and fold rows; the truce collapse's tied depths); more and wider placeholder inputs push a side's draws toward binding. Whether China's advanced lines "
        "are short of etch or of lithography at the start decides whether the first part of the scanner fade costs any chips"
        + (
            ": with `etch.headroom` held at "
            + ", ".join(f"{r.value:g}" for r in eh.itertuples())
            + " the 16-quarter delay is "
            + ", ".join(f1(r.p50) for r in eh.itertuples())
            + " months (`held_slices.csv`; slices, never averaged)"
            if len(eh)
            else ""
        )
        + ". No line-level equipment list settles it."
    )
    out.append(
        "- **Tool groups and parts.** The logic chain's process tools are etch and coater/developers only; ion implant, inspection "
        "and metrology and advanced deposition, where China's domestic share is lowest, are not modelled. Chinese-made etch, track "
        "and HBM tools carry no Western subsystems and Chinese toolmakers have no capacity limit, which flatters China's response. "
        "Moving a scanner between fabs costs only a derating (no set-up calibration), which flatters the full-priority slice; "
        "idling a tool to strip its parts is free and complete. CXMT's scanners are not logic capacity (`front_end_split: split`): "
        "the AI subfleet's scanners fade on the AI logic curve alone and CXMT's share drops out of the logic chain; its HBM "
        "back-end tools fade on their own tables. The yield-curve rows cancel on the AI logic lines and shape only the rest of "
        "the fleet."
    )
    up, down = DB.direction_items(run_dir, cfg, params_used, DB.pair_diff(DB.lead_draws(run_dir), ("M+JPresist", "R0"), ("M", "R0")))
    out.append(
        "- **Reach and counting, by direction** (FE9, AR9a M6). *Up* (they overstate China's delay): "
        + "; ".join(up)
        + ". *Down* (they flatter China): "
        + "; ".join(down)
        + "."
    )
    out.append(
        "- **Reading the rankings.** A row's value of information is counted only above the 95th percentile of its decision's "
        "permutation noise floor, and rows the model does not read score zero (`validation/results/voi_conditional.csv` marks them, "
        "FIX-076); the Morris and Sobol screens map each row through its own drawn family (D249), and Morris effects are per unit of "
        "quantile. Part failures are expected values. The "
        "robustness verdict takes the minimum share over specifications, which Monte Carlo selection biases low."
    )
    return out


def main(argv: list[str] | None = None) -> None:
    """Write docs/MODEL_CARD.md."""
    DB.refuse_uncommitted(argv, "docs/MODEL_CARD.md")
    out_path = DB.out_arg(argv, ROOT / "docs" / "MODEL_CARD.md")
    a = DB._args(argv, "docs/MODEL_CARD.md")
    if not os.environ.get("MATCH_RUN_ID"):
        from . import grid_docs

        if grid_docs.is_grid(a.grid_run):  # D-RS-DOCS-01: a grid run is written from the grid's own files
            grid_docs.write(grid_docs.model_card(grid_docs.load(a.grid_run, a.pending)), out_path)
            return
    con = duckdb.connect(str(ROOT / "evidence" / "match.duckdb"), read_only=True)
    q = lambda sql, *a: con.execute(sql, list(a)).df()
    one = lambda sql, *a: (con.execute(sql, list(a)).fetchone() or (None,))[0]
    run = os.environ.get("MATCH_RUN_ID") or q("SELECT run_id FROM canonical_run").run_id.tolist()[0]
    hs = q("SELECT * FROM headline_summary WHERE run_id = ? AND slice = ?", run, LEAD)
    try:  # the per-draw outputs at the lead slice (FIX-054: the headline quantiles' Monte Carlo intervals)
        draws = q(
            "SELECT allied, retaliation, series, q_since_cut, value FROM outputs WHERE run_id = ? AND slice = ? AND q_since_cut = 16 "
            "AND series IN ('relative_installed', 'relative_used_trend', 'relative_used_flat', 'd_china')",
            run,
            LEAD,
        )
    except duckdb.Error:
        draws = pd.DataFrame()

    def h(a: str, r: str, s: str, k: int, stat: str = "p50") -> float:
        x = hs[(hs.allied == a) & (hs.retaliation == r) & (hs.series == s) & (hs.q_since_cut == k)]
        return float(x[stat].iloc[0]) if len(x) else float("nan")

    rbt = q("SELECT claim, any_value(verdict) AS verdict FROM robustness WHERE run_id = ? AND condition = 'all draws' GROUP BY claim", run)
    rb = rbt.verdict.value_counts()
    size = rbt.claim.str.extract(r"^relative delay \((?P<measure>\w+)\) > (?P<months>\d+) months at (?P<q>\d+)q, (?P<allied>[^,]+), (?P<retaliation>\S+)$")
    size = size.assign(verdict=rbt.verdict).dropna(subset=["months"]).astype({"months": int, "q": int})

    def robust_size(a: str, r: str, k: int) -> str:
        """The largest threshold X for which 'relative delay > X months at k quarters' is robust for the pair."""
        x = size[(size.allied == a) & (size.retaliation == r) & (size.q == k) & (size.verdict == "robust")]
        return f"over {int(x.months.max())} months" if len(x) else "no size claim"

    # the readings beside the full-set verdict (D-HC-11), which stays first (model.verdicts, from the run's robustness table)
    cfg_r = yaml.safe_load((ROOT / "runs" / run / "config.yaml").read_text()) if (ROOT / "runs" / run / "config.yaml").exists() else {}
    rv, shares, two_sided = [], None, ""
    if (ROOT / "runs" / run / "ROBUSTNESS.csv").exists():
        shares = pd.read_csv(ROOT / "runs" / run / "ROBUSTNESS.csv")
        shares = shares[shares.condition == "all draws"]
        vt0, ft0 = verdicts_md.rebind_tables(*verdicts_md.tables(run), shares)  # one rounding for every share
        classes = V.load_classes()
        # FIX-062: the brief's Monte Carlo check (decision_brief.reading_mc_notes) on every column of the floors table
        mc = (lambda f, name: DB.reading_mc_notes(vt0, shares, cfg_r, f, name, classes)) if "robustness" in cfg_r else None
        rd = vt0.reading.value_counts() if "reading" in vt0.columns else pd.Series(dtype=int)
        two_sided = (
            (
                f"; each claim's two-sided reading, on the same column as the live set below: {int(rd.get('robust', 0))} robust, "
                f"{int(rd.get('in between', 0))} in between, {int(rd.get('fragile', 0)):,} fragile, {int(rd.get('robust false', 0)):,} "
                "robust false (FIX-072, AR6 M6)"
            )
            if len(rd)
            else ""
        )
        rv = verdicts_md.lines(
            vt0,
            ft0,
            specs=verdicts_md.run_specs(run),
            mc=mc,
            n_draws=DB.n_draws(cfg_r) if cfg_r else None,
            fragile_share=(cfg_r.get("robustness") or {}).get("fragile_share"),
        )
    mc_note = ""  # FIX-054: how many verdicts rest on a share within Monte Carlo error of the rule's lines
    if rv and "robustness" in cfg_r:
        vt = verdicts_md.tables(run)[0]
        rcfg = cfg_r["robustness"]
        k = mc_verdict_count(vt, DB.n_draws(cfg_r), rcfg["robust_share"], rcfg["fragile_share"])
        mc_note = (
            f" Within Monte Carlo error (a deciding share within two binomial standard errors of its line at {DB.n_draws(cfg_r):,} "
            f"draws; FIX-054): {k[0]:,} verdicts (the {rcfg['robust_share']:g} or {rcfg['fragile_share']:g} line) and {k[1]:,} "
            f"robust-false readings (the {1 - rcfg['robust_share']:g} line)." + per_share_note(shares)
        )
    der = q("SELECT method, count(*) AS n, sum(CASE WHEN traceable THEN 1 ELSE 0 END) AS traced FROM derivations GROUP BY method")
    grades = q("SELECT grade, count(*) AS n FROM parameters WHERE context = 'main' GROUP BY grade ORDER BY n DESC, grade")
    au = q("SELECT * FROM audit_results").set_index("stratum")
    smic_id, smic = smic_scores(con, run)
    hm = q("SELECT episode, nroy_share FROM history_matching").set_index("episode").nroy_share
    pp = q("SELECT * FROM prior_predictive")
    rc = q("SELECT ranges_overlap FROM reconciliation").ranges_overlap
    wl = q("SELECT * FROM worth_learning ORDER BY voi_score DESC")
    fc = forecasts()
    dev = one("SELECT count(*) FROM deviations")
    seen = q("SELECT lower(trim(results_seen_first)) AS r FROM deviations").r.fillna("").str.extract(r"^(yes|partly|likely|debate|no)")[0]
    seen_n = seen.value_counts()
    has = lambda t: bool(one("SELECT count(*) FROM information_schema.tables WHERE table_name = ?", t))
    hc = q("SELECT * FROM headline_calibrated") if has("headline_calibrated") else pd.DataFrame()
    hp = q("SELECT * FROM calibration_promotion WHERE item = 'verdict'") if has("calibration_promotion") else pd.DataFrame()
    con.close()
    run_dir = ROOT / "runs" / run
    cfg_run = yaml.safe_load((run_dir / "config.yaml").read_text()) if (run_dir / "config.yaml").exists() else {}
    used = run_dir / "params_used.csv"
    params_used = pd.read_csv(used, dtype=str, keep_default_na=False) if used.exists() else pd.DataFrame(columns=["param"])
    params_now = set(pd.concat([pd.read_csv(p, usecols=["param"]) for p in sorted((ROOT / "params").glob("*.csv"))]).param)
    skip = DB.not_read_rows(
        cfg_run,
        yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text()),
        set(pd.read_csv(used, usecols=["param"]).param) if used.exists() else set(),
        params_now,
        wl,
    )
    f1 = DB.f1
    pct = DB.pct  # FIX-062: one formatter for shares in the brief and the card

    def hb(a: str, r: str = "TC", s: str = "relative_installed", k: int = 16) -> str:
        """The headline cell with its quantiles' Monte Carlo intervals (FIX-054), from the per-draw outputs; the bare band where the
        per-draw files are not here."""
        x = draws[(draws.allied == a) & (draws.retaliation == r) & (draws.series == s) & (draws.q_since_cut == k)].value if len(draws) else []
        if len(x):
            return mc_band(x)
        return f"**{f1(h(a, r, s, k))} months** (5-95%: {f1(h(a, r, s, k, 'p05'))} to {f1(h(a, r, s, k, 'p95'))})"

    def hmed(a: str, s: str, r: str = "TC", k: int = 16) -> str:
        """A median with its Monte Carlo interval (FIX-054) and the share over 3 months (FIX-055)."""
        x = draws[(draws.allied == a) & (draws.retaliation == r) & (draws.series == s) & (draws.q_since_cut == k)].value if len(draws) else []
        o3 = h(a, r, s, k, "share_over_3")
        mark = " (within MC error of 90%)" if o3 == o3 and MC.share_close(o3, 0.9, DB.n_draws(cfg_run)) else ""
        if len(x):
            lo, hi = MC.quantile_interval(x, 0.5)
            return f"{f1(h(a, r, s, k))} [{f1(lo)}, {f1(hi)}], > 3 months in {DB.pct(o3)}{mark}"
        return f"{f1(h(a, r, s, k))}, > 3 months in {DB.pct(o3)}{mark}"

    def kept() -> str:
        """The share of its no-cut compute China keeps at 16 quarters (the months are on China's own growth path; FIX-057)."""
        import numpy as np

        txt = (
            "- The months are on each side's own no-cut growth path (China's trails its own baseline), so the same loss of compute is "
            "more months on a slower path; they are not months of a US-China capability lead. "
        )
        d = draws[(draws.series == "d_china") & (draws.retaliation == "TC")] if len(draws) else draws
        if not len(d):
            return txt + (
                f"The share of China's no-cut compute the bill removes is not in run {run}'s outputs (written from the next canonical run on; FIX-057)."
            )
        parts = []
        for lbl, a in (("no further reprioritisation", "M"), ("mix", "M-mix"), ("full priority", "M-full")):
            x = np.exp(d[d.allied == a].value.to_numpy())
            if len(x):
                parts.append(f"{lbl} {np.median(x):.2f} ({np.quantile(x, 0.05):.2f} to {np.quantile(x, 0.95):.2f})")
        return txt + "Share of its no-cut installed compute China keeps at 16 quarters, US holds, median (5-95%): " + "; ".join(parts) + "."

    n_par = int(der.n.sum())
    judg = der.set_index("method").loc["judgement"] if "judgement" in set(der.method) else pd.Series(dict(n=0, traced=0))
    lines = [
        "# Model card: the ChinaTalk compute model (the MATCH Act's compute gap)",
        "",
        f"Generated by `python -m pipeline.reports.model_card` from the evidence database ({provenance(run)}). Do not edit by hand.",
        "",
        *DB.uncommitted_warning(),
        *changed_note(run),
        "## Model",
        "",
        "- **What it is:** a quarterly stochastic stock-flow simulation of China's AI compute (chipmaking tools, their parts and service, HBM,",
        "  non-fab compute) and the West's (data-centre build-out and its Chinese inputs), run as a Monte Carlo ensemble over the",
        "  parameters' ranges with common random numbers. Python (`model/`), described in `docs/ODD.md`.",
        "- **What it estimates:** the delay, in months, that the MATCH Act (S. 4281) and allied follow-on controls put on China's AI compute",
        "  relative to the West's, net of China's response (reallocation of tools to its AI fabs, domestic substitution) and of Chinese",
        "  retaliation on the West's inputs; by regime (US hold or fold), reallocation policy and quarter since the cut.",
        *(
            [
                f"- **What is modelled:** {m}"
                + " The bill's servicing, spares and end-use controls reach "
                + DB.COVERED
                + "."
                + (" " + nf if (nf := DB.nonfab_text(pp, cfg=cfg_run, run_dir=run_dir)) else "")
            ]
            if (m := DB.modelled_text(cfg_run, params_used, lead=""))
            else []
        ),  # FIX-073
        "- **Version:** the canonical run below; code and parameter versions in the line above.",
        "",
        "## Intended use",
        "",
        "- Comparing control designs and China's possible responses on a common footing, with the uncertainty carried through.",
        "- Ranking what is worth learning (value of information) and what the conclusions rest on (robustness across specifications).",
        "- For a decision-maker: the decision brief (`docs/DECISION_BRIEF.md`, `python -m pipeline.reports.decision_brief`) puts the answer,",
        "  what it turns on, what would settle it and how much to trust it on one page, from the same run's outputs.",
        "",
        "**Not for:** point forecasts of China's compute; statements about a single firm or fab; "
        + not_for_sizes(size, shares, cfg_r)
        + "any claim the robustness table marks fragile; use outside the scenario definitions of `analysis_plan/analysis_plan.yaml` ("
        + (DB.bill_named(cfg_run) or "the bill as written")
        + ", allied follow-on, truce collapse) without re-running.",
        "",
        "## Headline (lead slice: set-up loss probability p central, SMIC defect-limited)",
        "",
        "- Relative delay, installed compute, 16 quarters after the cut, US holds, by China's response (D-HC-21: three unranked rows, no "
        "central case; which applies is the largest open uncertainty):",
        "  - no further reprioritisation after the cut (upper reference, not a central case: the record shows China putting AI work "
        "first inside its fabs, which this row assumes away): " + hb("M") + "; "
        f"28 quarters: {f1(h('M', 'TC', 'relative_installed', 28))};",
        HI.card_idle_line(run_dir, cfg_run, (cfg_run.get("robustness") or {}).get("robust_share", 0.9)),  # FIX-063 (D-HC-36)
        "  - AI fabs first within each fab (mix; direction recorded, speed and ceiling unmeasured): " + hb("M-mix") + "; "
        f"28 quarters: {f1(h('M-mix', 'TC', 'relative_installed', 28))};",
        "  - full priority to the AI fabs (no record of its channels): " + hb("M-full") + ".",
        "  Brackets: each quantile's distribution-free 95% Monte Carlo interval (order statistics of the run's draws; FIX-054): the "
        "run's own sampling error, not the uncertainty the band describes. " + DB.LONG_NOTE,
        *(
            [
                f"- Compute in use (the plan's outcomes beside the headline; installed compute leads), 16 quarters, US holds, median [MC 95%]: "
                f"China's use share rising: no further reprioritisation {hmed('M', 'relative_used_trend')}; mix {hmed('M-mix', 'relative_used_trend')}; "
                f"full priority {hmed('M-full', 'relative_used_trend')}. Use share flat: no further reprioritisation {hmed('M', 'relative_used_flat')}; "
                f"mix {hmed('M-mix', 'relative_used_flat')}; full priority {hmed('M-full', 'relative_used_flat')} (FIX-055)."
            ]
            if (hs.series == "relative_used_flat").any()
            else []
        ),
        kept(),
        f"- China's own delay, 16 quarters: {f1(h('M', 'R0', 'delay_china_installed', 16))} months (it does not depend on the retaliation; "
        "the relative delay subtracts from it the West's delay from China's retaliation).",
        *(
            [
                f"- The same relative delays on the all-chips stock (stock_all, beside the frontier-usable stock of the headline), 16 quarters: "
                f"US holds, no reallocation {f1(h('M', 'TC', 'relative_installed_all', 16))} months; full priority "
                f"{f1(h('M-full', 'TC', 'relative_installed_all', 16))}."
            ]
            if (hs.series == "relative_installed_all").any()
            else []
        ),
        f"- Robustness ({int(rb.sum()):,} claims, every structural specification and bottleneck rule): {int(rb.get('robust', 0))} robust, "
        f"{int(rb.get('in between', 0))} in between, {int(rb.get('fragile', 0)):,} fragile (the gate's verdicts){two_sided}.{mc_note} "
        "Robust at 16 / 28 quarters: "
        + "; ".join(
            f"{label}: {robust_size(a, r, 16)} / {robust_size(a, r, 28)}"
            for label, a, r in (
                ("hold, none", "M", "TC"),
                ("fold, none", "M-fold", "TCf"),
                ("hold, full priority", "M-full", "TC"),
                ("fold, full priority", "M-full-fold", "TCf"),
            )
        )
        + " (`docs/report/report.html`).",
        *rv,
        *cert_lines(run_dir, cfg_run),
        "",
        "## Evidence and parameters",
        "",
        f"- {n_par:,} parameter rows in every context (the main model's and the backtests'), each produced by a derivation (`evidence/tables/derivations.csv`): "
        + ", ".join(f"{r.method} {int(r.n)}" for r in der.sort_values("n", ascending=False).itertuples())
        + ".",
        f"- {int(der.traced.sum()):,} of them trace to evidence rows; {int(judg.n) - int(judg.traced):,} are judgements with no evidence row.",
        "- Evidence grades of the main model's rows: " + ", ".join(f"{r.grade or 'none'} {int(r.n)}" for r in grades.itertuples()) + ".",
        f"- {DB.audit_text(au.reset_index(), bold=False)}",
        f"- {dev} deviations from the analysis plan are registered (`analysis_plan/deviations.yaml`): {int(seen_n.get('yes', 0))} of them "
        f"made after results were seen, {int(seen_n.get('partly', 0)) + int(seen_n.get('likely', 0))} partly or likely after, "
        f"{int(seen_n.get('debate', 0))} settled in debate and {int(seen_n.get('no', 0))} before any result (the entries' "
        "`results_seen_first`).",
        "",
        "## Validation",
        "",
    ]
    if sl := HI.smic_line(smic if len(smic) else None, smic_id):  # led by the informative statistic
        lines.append(f"- {sl}")
    lines += (
        [
            "- History matching on four episodes (share of draws not ruled out): "
            + ", ".join(f"{k} {pct(v)}" for k, v in hm.items())
            + ". Only YMTC constrains; calibrated parameters are not adopted.",
            *[f"- {x}" for x in HI.history_lines(smic, run, factor_only=DB.factor_only_of(hc))],  # FIX-063, FIX-072
            *calibrated_lines(hc, hp, DB.n_draws(cfg_run), cert_watch(run, cfg_run), HI.claim_idle_text(run_dir, cfg_run) if cfg_run else ""),
            f"- {DB.prior_predictive_text(pp, bold=False)}",
            f"- Reconciliation with independent estimates (CTS, Epoch, SemiAnalysis): {int(rc.sum())} of {len(rc)} ranges overlap. " + DB.RECON_NOTE,
            f"- {len(fc)} forecasts registered and frozen; the first resolves on {fc.resolution_date.iloc[0]} (`validation/forecasts.yaml`). "
            + DB.promotion_text(),
            "",
            "## What the results rest on",
            "",
            "The learnable parameters with the largest value of information for the analysis plan's decisions (asserting the size claims at",
            "16 quarters, and S. 4281 against no bill): the share of the decisions' expected loss that learning the parameter would remove",
            "(EVPPI / EVPI, `pipeline.validation.voi`), with its first-order index beside it (Var(E[headline | row]) / Var(headline)). The "
            f"first-order indices are each row's own and overlap: under the copula every member of a group picks up the group's common factor, "
            f"so they sum to {wl.variance_share.sum():.1f} over the {len(wl):,} rows, not to 1, and none is a share of a whole (FIX-059):",
            "",
        ]
        + wl_lines(wl, skip)
        + [
            "",
            "This ranking is for the plan's decisions, chiefly the S. 4281 choice (enact or no bill); it is not what makes the headline's "
            "band wide. " + DB.width_text(_ns(run_dir, cfg_run), lead=""),
            "",
            "The gap list (`docs/GAP_LIST.md`) ranks every learnable parameter on this measure. No expert elicitation is pending: the "
            "questionnaire was retired on 2026-10-26 and every open row re-derived from the corpus (D-HC-41); each judgement row's "
            "derivation states what would settle it (`evidence/tables/derivations.csv`).",
            "",
            "## Known limitations",
            "",
            "- Most parameters (judgements, many grade D or ungraded) rest on the project's own reading of the evidence; the assumption",
            "  register lists each one's derivation and reason.",
            "- The rest of China's fleet loses scanner uptime without node scaling, and the process tools keep the node_x rule (open",
            "  questions from phase 6, `archive/recovered_scratchpad/43544470-ca20-4d43-a359-2d5b210f8d7c/p6status.md`).",
            "- Structural choices made after results were seen are registered, not undone; the robustness table carries the alternatives.",
            f"- {HI.mechanism_limitation(run)}",
            *mt_limitations(run, run_dir, cfg_run, params_used),
            "- Bit-for-bit reproduction holds for one platform and environment (`uv.lock`, CPython 3.12, macOS arm64); other platforms",
            "  should agree to floating-point tolerance, not byte for byte.",
            "",
        ]
    )
    out_path.write_text("\n".join(lines))
    print(f"{out_path} written for run", run)


if __name__ == "__main__":
    import sys

    main(sys.argv[1:])
