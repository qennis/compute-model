"""Waterfall v2 (D368; analysis_plan/prereg/retal_v2/SPEC_v2.md sections 0-7). A monthly supply balance per input, buyer country and
buyer firm class, vectorised over Monte Carlo draws, with two branches reported side by side and never chained:

  physical branch (months 0-12+): G -> L (rerouting) -> A (substitution) -> stocks -> Short -> staged allocation -> output loss
  price branch (year 1):          USGS stage 2 on (G - L) -> P'/P, n' -> price transfer and quantity component (unmodified)

Identity checked on every draw and month (physical branch): G = L + A + S_rel + Short (N and D live in the price branch).
The order gross -> rerouting -> substitution -> stocks -> missing is the DISPLAY order; the model is a monthly balance in which the
stock is the only carry-over and later cover is never credited to earlier months (SPEC 1.6).

A state is a YAML file (see pipeline/retal/states_v2/README in the state folder) holding, per input: baseline China-origin supply by
buyer class, reach and licensing dial by class, the leakage class and the bound on rerouted Chinese material, the substitution
schedule, the stock mixture, users (use share, value per unit, tau, value added, criticality with its hashed qualification time),
and the stage-2 inputs. Every ranged value is [low, high] (uniform) or {dist: lognormal, p05, p95}.

D379 engine fixes (default ON; proofs in ~/match_data/retal_v2_runs/d379_proofs/):
  (1) C378-43 fractional in-transit cover: month t is covered by goods in transit for the share clip(transit - t, 0, 1) of its
      gap; the stock classes meet the rest (gap x (1 - that share)). Identity unchanged.
  (2) C378-62 exact allocation for mixed Leontief / CES windows (market_allocation with a Leontief mask: Leontief users enter at
      their constant marginal value tau x VA / U, CES users through the common multiplier; the jump is filled lowest value first).
  (3) C378-63 ces_loss at sigma = 1 (|sigma - 1| < 1e-6): the Cobb-Douglas limit 1 - (1 - m)^s.
  (4) C378-64 common random numbers: every draw() call consumes exactly n uniforms (rng.random(n)) whatever the spec: a held
      number or a zero-width range consumes them too, and the lognormal is drawn by the inverse CDF of the same uniforms. Uniform
      ranges give bit-identical values to the old rng.uniform(lo, hi, n). Variants that differ in one input share every other draw.

D380 sensitivity flags (default OFF; --sens NAME, repeatable; tagged _SENS-<name> in every output file and listed in MANIFEST). Any
extra random number a flag needs comes from a separate generator (seed + 7919), so a flagged run shares every headline draw:
  switching_nonchina      C378-50: physical-branch N term. Existing spare non-China supply responds to the post-rerouting gap:
                          N(t) = min(spare_share x O x R_N(t), G - L), taken before substitution (A is a share of G - L - N, so A + N
                          never exceeds the gap). Identity: G = L + N + A + S_rel + Short. Parameters from the state's
                          inp["switching_nonchina"] if present, else pipeline/retal/sens_defaults_d380.yaml (judgement values, reasons).
  transit_no_double       C378-44: no separate in-transit term (the class covers are taken to include goods in transit).
  frontload_one           C378-45: front_load = 1 (diagnostic for the 2025 first-shortfall comparison); the draw is still consumed.
  gholz_stockbuilding     C378-48 as narrowed by D380a (1): no stock release while leakage is still ramping (t < t_full, the
                          draw's leakage t_full_m); from t_full on, release as in the headline (Gholz & Hughes 2019: firms built
                          stocks while leakage was building). In-transit arrivals still land; withheld stocks are kept, not lost.
  gholz_stockbuilding_literal  D380's original wording: release withheld in every month with L > 0. Never releases in these states
                          (+120% to +1,700% at 500 draws); kept for the record, not reported (D380a).
  no_double_credit        C378-68: where the Sprecher substitution A is non-zero in a draw, sigma is held at its m6 draw (no ramp to
                          m12). A is kept because it is the sourced, tonne-denominated term in the physical identity; the ramp is the
                          production-function stand-in for the same 12-24 month substitution.
  postcut_price_costshare C378-69: the Hulten cost share and the SPEC 4 multiple use price x P'/P (stage-2 algebra on year-1 G - L);
                          applied only where the input has a price_branch (C0 inputs), else unchanged and logged in V2_CHECKS.

D381 (registered before the code; proofs in ~/match_data/retal_v2_runs/d381_proofs/):
  (1) a user's tau or use_share may be a range [lo, hi], drawn uniformly on the same uniforms that drive point x U(0.5, 1.5) for a
      point (common random numbers: a state with no range gives bit-identical draws). A point stays point x U(0.5, 1.5) (D373 (3)).
      tau <= 1. Use shares are renormalised to the sum of the centrals (a point, or a range's midpoint), as before.
  (5) draw() accepts {dist: pert, min, mode, max}: the standard PERT (lambda = 4), Beta(1 + 4(mode - min)/(max - min),
      1 + 4(max - mode)/(max - min)) on [min, max], drawn by the inverse CDF of the same n uniforms (D379 (4)).
  D381 (2): two more sensitivity flags (default OFF, as the D380 flags; extra draws from the seed + 7919 generator):
  china_share             C378-65: China's share of the block's use is drawn from a sourced range (the state's inp["china_share"] if
                          present, else pipeline/retal/sens_defaults_d381.yaml keyed by "<country>.<input>" exactly) and
                          U0 = sum O / share (a joint draw), in place of the independent U0 repaired by U0 = max(U0, sum O). The
                          headline U0 draw is still consumed. A block with no sourced share keeps the headline U0 (logged).
  kappa_ramp              C378-71: in the price branch the non-China capacity kappa ramps in linearly over r months, r ~ U(6, 24)
                          (Gholz & Hughes 2019: new supply took ~2 years). Year-1 capacity = rbar x min(kappa_share, the
                          unconstrained stage-2 supply response (P'/P)^eS - 1), rbar = the mean over months 0-11 of min((t + 0.5)/r, 1);
                          the C0 states carry no kappa_share (capacity slack, the back-solve basis), so the ramp caps the response
                          itself. The headline engine has no ramp (SPEC 1.3's "6-month ramp" was never in the engine; a 6-month ramp
                          alone would give rbar = 0.75). Price branch only.

D393 (registered before the code; D391a (2), C378-49; proofs in ~/match_data/retal_v2_runs/d393_proofs/). One more sensitivity flag,
default OFF as the D380 flags (byte-identical output with the flag off; extra draws from the seed + 7919 generator only):
  restock                 restocking after resumption. Parameters from the state's inp["restock"] if present, else
                          pipeline/retal/sens_defaults_d393.yaml keyed by the input name exactly (a share for US buyers and one for
                          other buyers, and the rebuild period). An input with no entry is unchanged (logged in V2_CHECKS).
    What "resumption" is in this engine. A state has no end date for a cut: every class's gross cut is
    G_b(t) = O_b x reach x (1 - a(t)), a(t) = 0 before delay_m and = approval after it, held to month 24. No state lets a cut
    lapse within the 24-month horizon (the S2 / S4 legal snap-back and lapse dates are month 0 of those states, not an end). The
    only point at which China-origin supply comes back is the arrival of approvals at delay_m, the structure of the 2025 magnet
    episode the evidence measures (Ann. 18 stayed in force; licences resumed in June 2025) and C378-49's registered reading
    ("after approvals arrive"). So class b resumes in month t_res = ceil(delay_m) (the first month with T >= delay_m), in a draw
    where approval > 0 and 0 < t_res < 24. A class licensed from month 0 (delay 0) never drew stock before resuming and does not
    restock; a class whose delay is 24 months or more has no resumption in the horizon and is unchanged.
    The added demand. D_b = the class's own stock release in months t < t_res (the headline balance; goods in transit are not
    stock and are not rebuilt). Restock demand on China-origin supply R_b(t) = share x D_b x w(t), w(t) = the overlap of month t
    with [t_res, t_res + P) divided by P (uniform spread), share and P drawn per draw (P ~ U(6, 10) months). Demand falling after
    month 23 is outside the horizon (reported).
    What the extra demand does here (the engine's own logic). Losses come only from the physical shortfall after rerouting,
    switching, substitution and stocks, in the months it occurs; demand that is met has no loss term. After resumption a
    licence application is approved at the class's rate, so restock applications are approved like any other: the part
    (1 - c_b) of R_b, c_b(t) = G_b(t) / O_b = reach x (1 - approval) (the class's remaining cut), is shipped (the 2025 surge) and
    moves no loss. Where the cut has fully gone for a class (c_b = 0) restocking changes nothing. The denied part
    dG_b(t) = c_b(t) x R_b(t) is added to the class's gross cut and goes through the waterfall as any G does: rerouting (its
    third-country bound shared pro rata), switching and substitution take their shares; the remainder is NOT met from stocks or
    from goods in transit (a rebuild cannot be met from the stock it rebuilds) and is booked as shortfall, which the allocation
    turns into lost use. That last step is the one assumption the flag adds, stated here: C378-49's mechanism, the rebuild
    competes with production (the class fills its stock before its lines; Alessandria et al. 2023). No new loss channel: the
    added shortfall is valued by the same allocation and CES as the headline's. Shipped restock tonnes are not credited to the
    stock against later gaps (crediting them would let extra applications raise the licensed quantity, which the dial fixes), so
    the monthly shortfall can only rise or stay (proved). The loss nearly always rises with it; a few draws fall slightly because a
    larger shortfall can start the stock-out clock (D368a (3)) earlier, which starts the sigma ramp and the T_c window earlier (the
    engine's own clock; S2 at 500 draws: paired minimum -3 USD m against a median +13). Stock drawn is taken from the headline balance (pass 1); the waterfall
    is then re-run with G + dG on the same draws (pass 2). Identity: G + dG = L + N + A + S_rel + Short. The price branch is
    unchanged (its inputs, Ga / Ge / Sb, have restock share 0 by the evidence). V2_STEPS gains the steps restock_demand (R) and
    restock_denied (dG); "gross" then includes dG.

D410 (registered before the code; D409a, C378-60; proofs in ~/match_data/retal_v2_runs/d410/PROOF.csv, d410b/PROOF.csv). One more sensitivity
flag, default OFF as the D380 flags (byte-identical output with the flag off; extra draws from the seed + 7919 generator only):
  third_country_components  magnets cut to third-country component makers. Parameters from pipeline/retal/sens_defaults_d410.yaml.
    Per draw (one draw for the economy, drawn in main before the blocks): indirect = magnet_bearing_share (the RE-magnet-bearing
    third-country import share of US use, D409a; D410b dropped the separate import-share factor, which it already holds) x
    china_dependence x maker_cut, in months 0 .. months_m - 1 (2), 0 after. For the listed blocks only (the US magnet blocks: the
    D409a shares are US shares), every user's cut share of the input (stage 1 pro rata, or its market allocation; the same share
    in the CES (Baqaee-Farhi) cap and in the tonnes missing) becomes min(cut share + indirect, 1) before ces_loss. The indirect
    cut is to imported components, not to the block's magnets: it does not enter the physical balance or the stock-out clock and
    is not reallocated between users. V2_CHECKS logs the draws per block.

D380a (3): D379 (4) changed what draw() returns for a given seed. The registered prediction scripts t6_predict.py and
t78_predict.py must NOT be re-run on this engine: their hashed, timestamped outputs are the registered predictions, made on the engine
at the tag retal-v2-engine-frozen. Both refuse to run unless this file's sha256 equals that engine's (pipeline/retal/engine_guard.py),
or --allow-new-engine is given (output then not the registered prediction).

D382 (reporting only; no loss changes): every run also writes the loss per user line (country x input x user key) per draw:
  V2_SECTORS_DRAWS<tag>.npz  arrays [draws x lines] "<variant>/<line>/<window>" (variant Tc0/Tc3/Tcinf; line direct / headline,
                             headline = the SPEC 4 capped value per user; window year_1 / year_2), the block totals
                             "block/<variant>/<line>/<window>" [draws x blocks], and the line labels (country, input, user, sector);
                             the case is the file tag (headline, bound, sens, off), also stored as "case".
  V2_SECTORS<tag>.csv        quantiles per line, per sector x country and per sector (a sector's lines summed per draw over inputs
                             and countries). Sector = reader-term name from states_v2/inputs/sector_names.csv (user key -> sector).
  V2_SECTORS_GATE<tag>.csv   the D382 gate: max over draws of sector_sum_gap() (the per-draw max |sum over lines - block total|),
                             per variant, line and window, and the same against the ALL totals; bar < 1e-6.
D383 (engine half): --off MEASURE (repeatable). Reads states_v2/inputs/MEASURE_TAGS.csv (or --measure-tags): columns path (or
  path_prefix), measure, optional off_value (a YAML literal), optional state (state file stem; blank or * = every state). A path is
  dot-separated from the state root ("countries." optional), each segment an fnmatch glob. For a measure other than crackdown /
  squeeze, every buyer class whose path and a tag path agree on their common segments (the tag is a prefix of the class, or points
  inside it) has its gross cut G set to 0 (the class's draws are still consumed). For crackdown and squeeze every node matching the
  full tag path is replaced by off_value (the tolerated / unsqueezed setting); draw() consumes n uniforms whatever the spec, so the
  off run shares every draw with the full run (common random numbers). Tagged _OFF-<measure> in file names; MANIFEST lists the
  measures, the tag file hash and every change applied.

D435 / D435a-c (default OFF; byte-identical output without --line-sub; proofs in ~/match_data/retal_v2_runs/d435/): --line-sub
  ENGINE_D435.csv [--line-sigma SIGMA_D435.csv] [--unresolved-as sub|nosub] replaces each listed user line's state critical / qual_m
  / sigma by its D435 treatment: leontief_to_q (Leontief for 0 <= t - stock-out <= q, q drawn per draw in [low, high], then CES at
  the line's sigma), split (the replaced share, drawn in [lo, hi], is not short for that line; the rest as leontief_to_q), ces (the
  line's sigma / m24, else the block's generic); UNRESOLVED lines as ces (sub, the lo run) or leontief_to_q / split at the hi share
  (nosub, the hi run). Line draws come from default_rng(seed + LINE_SUB_SEED_OFFSET), 5 x n uniforms per user whatever the
  treatment, so lo and hi share every draw. SPEC 4: the hashed line file lists the cells allowed above the CES value (Leontief-window
  lines); the CES value is taken at each line's own sigma. Not combinable with --bound (the outer bounds stay as registered).
  Tag _LINESUB-<sub|nosub>.

D438-v (registered before the code; note 177): a user's use_share (or tau) may be a PERT dict {dist: pert, min, mode, max}, drawn in
  user_draws by the D381 (5) inverse CDF (pert_inv, the same function draw() uses) on the same per-user uniform that drives a point
  or a [lo, hi] range: one value from one uniform, so the generator stream is unchanged and a state with no PERT use share gives
  bit-identical draws. Its central (the renormalisation target and every midpoint reader: use_central) is the mode.

D438-z5 (2) (note 186; default OFF; with it off every output file is the 27b7fe58 engine's byte for byte, and the MANIFEST
  gains no key: tools/d438/check_z5.py): --save-step-draws, or env D435_STEP_DRAWS=1 ('0' / unset = off; anything else refused),
  also writes the per-draw waterfall steps that V2_STEPS summarises by q():
  V2_STEP_DRAWS<tag>.npz  "step/<step>/<window>" [draws x blocks] float64 (exact: q() of a column is V2_STEPS's row), step = every
                          V2_STEPS step of the run (gross, after_rerouting, [after_switching], after_substitution, after_stocks,
                          [restock_demand, restock_denied]), window months_0_3 / months_0_6 / year_1 / year_2 (tonnes summed over
                          the window's months); labels block_country, block_input (the V2_SECTORS_DRAWS block order), steps,
                          windows, case. The steps are physical: no contract variant (Tc) dimension (Tc acts only on the
                          allocation of the shortfall). The substitution share per draw is (after_rerouting - after_substitution)
                          / gross. MANIFEST step_draws (on, source, file, dtype) only when ON.
                          D438-z10a (4): also "stockout_month" [draws x blocks], the block's stock-out month (the D368a (3) clock:
                          first month with a shortfall > 1e-12 t; 24 if none), for the off <= on gate (tools/d438/check_offon.py).

D438-z5 (n189) (note 189; default OFF; with it off every output file is the 7959fa5f engine's byte for byte and the MANIFEST gains no
  key: tools/d438/check_n189.py): --save-class-draws, or env D435_CLASS_DRAWS=1 ('0' / unset = off; anything else refused), also
  writes the buyer-class (route) split per block and draw (output only: the class arrays are accumulated beside the engine's own,
  in the same loops, and nothing the engine computes reads them):
  V2_CLASS_DRAWS<tag>.npz  labels class_country, class_input, class_name (the state's buyer_classes keys: direct, via_third,
                           china_owned_hub, feedstock_third, ...), class_block (index into block_country / block_input, the
                           V2_SECTORS_DRAWS block order); per class [draws x classes], float64:
                             "gross/<w>"     the class's gross cut G_b (the block G = their sum);
                             "short/<w>"     the class's shortfall after its own stocks (need - release in the class loop; with
                                             --sens restock the pass-2 shortfall plus the class's denied rebuild); the block
                                             shortfall = their sum (the in-transit share is release, not shortfall);
                             "loss/<Tc>/<direct|headline>/<w>"  a CONVENTION, labelled so: the block's loss in each month split
                                             pro rata to the classes' shares of that month's block shortfall (loss is a non-linear
                                             function of the block total; no class has a loss of its own), summed over the window;
                           per block [draws x blocks]: "unallocated/<Tc>/<line>/<w>" = block loss in months with no shortfall
                           (> 1e-12 t; e.g. --sens third_country_components), so classes + unallocated = the block loss per draw.
                           w = months_0_6 / year_1 / year_2. MANIFEST class_draws (on, source, file, dtype, convention) only when ON.

D438-z10 / D438-z10a (bug fix, registered before the code): market_allocation's post-bisection residual gap goes only to the users at
  the clearing multiplier (allocation changing across the final bisection bracket), pro rata to that change; the gap left after
  that fill must be <= 1e-9 x the shortfall (else AssertionError). Proofs: tests/test_d438z10_alloc.py (unit sweep),
  validation/d438/Z10_TOLERANCE.csv (tolerance against 7adaaac4), tools/d438/check_z10.py.

D438-z10f (sizing only; registered before the code): --alloc-sigma-floor F, or env D435_ALLOC_SIGMA_FLOOR=F (the flag wins), sets
  the sigma floor of ces_marginal_inverse (the allocator's CES marginal; the registered D435p floor 0.05). Default 0.05: every output
  file is the 891be2bc engine's byte for byte and the MANIFEST gains no key. Allowed range [0.02, 0.05] (below 0.02 a line is
  Leontief in the allocator and the valuation; anything else refused). Non-default: MANIFEST alloc_sigma_floor (value, source);
  output file names are unchanged (use a separate output root). The valuation (ces_loss at each line's own sigma) is unchanged.

usage: python -m pipeline.retal.waterfall_v2 STATE.yaml --draws 2000 --seed 1 --out DIR [--dummy] [--sens NAME ...] [--off M ...]
"""
from __future__ import annotations

import argparse
import copy
import csv
import fnmatch
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import brentq
from scipy.special import betaincinv, ndtri

MONTHS = 24
QS = (5, 10, 25, 50, 75, 90, 95)
TC_VARIANTS = {"Tc0": 0.0, "Tc3": 3.0, "Tcinf": np.inf}     # SPEC 2: allocation stage-1 period, registered variants
SENS = ("switching_nonchina", "transit_no_double", "frontload_one", "gholz_stockbuilding", "gholz_stockbuilding_literal",
        "no_double_credit", "postcut_price_costshare",                              # D380 flags, default off
        "china_share", "kappa_ramp",                                                # D381 (2) flags, default off
        "restock",                                                                  # D393 flag, default off
        "third_country_components")                                                 # D410 flag, default off
SENS_DEFAULTS = Path(__file__).with_name("sens_defaults_d380.yaml")
SENS_DEFAULTS_D381 = Path(__file__).with_name("sens_defaults_d381.yaml")
SENS_DEFAULTS_D393 = Path(__file__).with_name("sens_defaults_d393.yaml")
SENS_DEFAULTS_D410 = Path(__file__).with_name("sens_defaults_d410.yaml")
SECTOR_NAMES = Path(__file__).with_name("states_v2") / "inputs" / "sector_names.csv"      # D382
MEASURE_TAGS = Path(__file__).with_name("states_v2") / "inputs" / "MEASURE_TAGS.csv"      # D383
OFF_RESTORE = ("crackdown", "squeeze")          # D383: "off" restores the tolerated / unsqueezed setting instead of G = 0
SECTOR_WINDOWS = (("year_1", slice(0, 12)), ("year_2", slice(12, 24)))
STEP_WINDOWS = (("months_0_3", slice(0, 3)), ("months_0_6", slice(0, 6)), ("year_1", slice(0, 12)), ("year_2", slice(12, 24)))


def class_draws_from_env():
    """D438-z5 (n189): env D435_CLASS_DRAWS, '0' / unset = off, '1' = on; anything else is refused."""
    v = os.environ.get("D435_CLASS_DRAWS", "0").strip() or "0"
    if v not in ("0", "1"):
        raise SystemExit(f"D435_CLASS_DRAWS={v!r}: only 0 (off, the default) or 1 (on) (refused)")
    return v == "1"


ALLOC_SIGMA_FLOOR_DEFAULT = 0.05                               # D435p: ces_marginal_inverse's numerical sigma floor
ALLOC_SIGMA_FLOOR = ALLOC_SIGMA_FLOOR_DEFAULT                  # D438-z10f: set by main() from --alloc-sigma-floor / env (sizing only)


def alloc_sigma_floor_from(arg, env=None):
    """D438-z10f: the allocator sigma floor from --alloc-sigma-floor (arg, str or None) or env D435_ALLOC_SIGMA_FLOOR; the flag wins;
    neither -> 0.05 (the registered D435p floor). Returns (floor, source); a value outside [0.02, 0.05] or not a number is refused."""
    env = os.environ.get("D435_ALLOC_SIGMA_FLOOR", "").strip() if env is None else env.strip()
    raw, src = (arg, "--alloc-sigma-floor") if arg is not None else ((env, "env D435_ALLOC_SIGMA_FLOOR") if env else (None, None))
    if raw is None:
        return ALLOC_SIGMA_FLOOR_DEFAULT, None
    try:
        v = float(raw)
    except ValueError:
        raise SystemExit(f"{src}={raw!r}: not a number (refused)")
    if not (0.02 <= v <= 0.05):
        raise SystemExit(f"{src}={raw!r}: only 0.02 <= floor <= 0.05 (refused)")
    return v, src


def step_draws_from_env():
    """D438-z5 (2): env D435_STEP_DRAWS, '0' / unset = off, '1' = on; anything else is refused."""
    v = os.environ.get("D435_STEP_DRAWS", "0").strip() or "0"
    if v not in ("0", "1"):
        raise SystemExit(f"D435_STEP_DRAWS={v!r}: only 0 (off, the default) or 1 (on) (refused)")
    return v == "1"


# ------------------------------------------------------------------------------------------------------------ parameter draws
def draw(spec, n, rng):
    """A ranged value -> (n,) draws. [lo, hi] uniform; {dist: lognormal, p05, p95}; {dist: pert, min, mode, max} (D381 (5)); a
    number is held.
    D379 (4), C378-64: every call consumes exactly n uniforms whatever the spec (common random numbers across variants)."""
    u = rng.random(n)
    if isinstance(spec, bool):
        raise ValueError(f"unreadable ranged value {spec!r}")
    if isinstance(spec, (int, float)):
        return np.full(n, float(spec))
    if isinstance(spec, list) and len(spec) == 2:
        lo, hi = float(spec[0]), float(spec[1])
        return lo + (hi - lo) * u if hi > lo else np.full(n, lo)       # bit-identical to rng.uniform(lo, hi, n)
    if isinstance(spec, dict) and spec.get("dist") == "lognormal":
        lo, hi = np.log(spec["p05"]), np.log(spec["p95"])
        mu, sd = (lo + hi) / 2, (hi - lo) / (2 * 1.6448536)
        return np.exp(mu + sd * ndtri(np.clip(u, 1e-16, 1 - 1e-16)))
    if isinstance(spec, dict) and spec.get("dist") == "pert":            # D381 (5): standard PERT, lambda = 4, inverse CDF
        return pert_inv(spec, u)
    raise ValueError(f"unreadable ranged value {spec!r}")


def pert_inv(spec, u):
    """D381 (5): the standard PERT (lambda = 4) inverse CDF on the uniforms u: Beta(1 + 4(mode - min)/(max - min), 1 + 4(max -
    mode)/(max - min)) on [min, max]; max == min gives min. Moved out of draw() unchanged for D438-v (user_draws uses it too)."""
    lo, mo, hi = float(spec["min"]), float(spec["mode"]), float(spec["max"])
    if not lo <= mo <= hi:
        raise ValueError(f"PERT needs min <= mode <= max: {spec!r}")
    if hi <= lo:
        return np.full(np.shape(u), lo)
    a, b = 1 + 4 * (mo - lo) / (hi - lo), 1 + 4 * (hi - mo) / (hi - lo)
    return lo + (hi - lo) * betaincinv(a, b, u)


def is_pert(v):
    """D438-v: a PERT dict {dist: pert, min, mode, max}."""
    return isinstance(v, dict) and v.get("dist") == "pert"


def use_central(v):
    """D381 (1) / D438-v: the central of a user's use_share (or tau): a point itself, a [lo, hi] range its midpoint, a PERT dict
    its mode."""
    if is_pert(v):
        return float(v["mode"])
    return (float(v[0]) + float(v[1])) / 2 if isinstance(v, (list, tuple)) else float(v)


def ramp(t, t_half, t_full):
    """R(t): 0 at t0, 0.5 at t_half, 1 at t_full (piecewise linear); t, t_half, t_full broadcastable (months)."""
    t = np.asarray(t, float)
    a = np.clip(t / np.maximum(t_half, 1e-9), 0, 1) * 0.5
    b = 0.5 + 0.5 * np.clip((t - t_half) / np.maximum(t_full - t_half, 1e-9), 0, 1)
    return np.where(t <= t_half, a, b)


def sched(t, knots):
    """Piecewise-linear schedule over months from knots [(month, (n,) values), ...]; flat after the last knot."""
    ms = [k[0] for k in knots]
    vals = np.stack([k[1] for k in knots], axis=1)            # (n, K)
    return np.stack([np.array([np.interp(tt, ms, row) for row in vals]) for tt in t], axis=1)   # (n, T)


# ------------------------------------------------------------------------------------------------------------ the price branch
def stage2(n_cut, eS, eD, kappa_share=np.inf):
    """USGS OFR stage-2 algebra (usgs_repro/repro.py): n = (P'/P)^eS - (P'/P)^eD; capacity binds at kappa (share of Q).
    Returns (r = P'/P, n_prime = share of demand unmet)."""
    if n_cut <= 0:
        return 1.0, 0.0
    r = brentq(lambda x: x ** eS - x ** eD - n_cut, 1.0, 1e6)
    if r ** eS - 1 > kappa_share:
        n_prime = n_cut - kappa_share
        return (1 - n_prime) ** (1 / eD), n_prime
    return r, 1 - r ** eD


# ------------------------------------------------------------------------------------------------------------ the physical branch
def ces_loss(m, s, sigma):
    """Output loss share when the input falls by share m (0..1), cost share s, elasticity sigma, other inputs fixed (CES).
    sigma -> 0 is Leontief: loss = m. D379 (3), C378-63: |sigma - 1| < 1e-6 is Cobb-Douglas: loss = 1 - (1 - m)^s."""
    m = np.clip(np.asarray(m, float), 0, 1)
    sigma = np.broadcast_to(np.asarray(sigma, float), m.shape)
    s = np.broadcast_to(np.asarray(s, float), m.shape)        # D373 (1): per-draw cost shares
    out = np.empty_like(m)
    leon = sigma < 0.02
    cd = (~leon) & (np.abs(sigma - 1) < 1e-6)
    ces = (~leon) & (~cd)
    out[leon] = m[leon]
    out[cd] = np.clip(1 - np.power(1 - m[cd], s[cd]), 0, 1)
    sg, sc = sigma[ces], s[ces]
    rho = (sg - 1) / sg
    with np.errstate(divide="ignore", invalid="ignore"):
        y = ((1 - sc) + sc * np.power(np.maximum(1 - m[ces], 1e-12), rho)) ** (1 / rho)
    out[ces] = np.clip(1 - y, 0, 1)
    return out


def ces_marginal_inverse(c, s, sigma):
    """D368b: cut share m at which the CES marginal output loss dLoss/dm equals c (output share per unit cut share).
    Marginal is s at m = 0 and rises with m; returns m in [0, 1].
    D438-z10f: the sigma floor is ALLOC_SIGMA_FLOOR (0.05, the registered D435p floor, unless --alloc-sigma-floor sets it)."""
    sg = np.maximum(sigma, ALLOC_SIGMA_FLOOR)
    sg = np.where(np.abs(sg - 1) < 1e-3, 1 - 1e-3, sg)
    rho = (sg - 1) / sg
    a = 1 - s
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        inner = (np.maximum(c, 1e-300) / s) ** (rho / (1 - rho)) - s
        z = np.where(inner > 0, (inner / a) ** (-1 / rho), 0.0)
    m = 1 - np.clip(np.nan_to_num(z, nan=0.0, posinf=1.0), 0, 1)
    return np.where(c <= s, 0.0, m)


def market_allocation(sh, U, w, s, sig, leon=None):
    """D368b: loss-minimising split of shortfall sh (n,) over users with use U (k, n), value weight w = tau x VA (k,) or (k, n),
    cost share s (k,) or (k, n), sigma sig (k, n). Equalises w_k / U_k x CES'(m_k) across users with 0 < m_k < 1. Returns m (k, n).
    D379 (2), C378-62: leon (k, n) marks users whose loss is Leontief (w x m): their marginal value per tonne is the constant
    w / U, so at multiplier lambda they are cut in full below it and not at all above it; the jump at the clearing lambda is
    filled lowest marginal value first (exact; no sigma 0.2 stand-in).
    D438-z10 / z10a: the post-bisection gap is filled by the users whose allocation changes across the final bracket, pro rata to
    that change (the users at the clearing multiplier); then the pro-rata close of the bisection dust."""
    k, n = U.shape
    leon = np.zeros((k, n), bool) if leon is None else np.broadcast_to(leon, (k, n))
    w = np.broadcast_to(np.asarray(w, float).reshape(k, -1), (k, n))
    thr = w / np.maximum(U, 1e-12)                              # Leontief marginal value per tonne
    tot = U.sum(axis=0)
    full = sh >= tot - 1e-12

    def m_at(lam):
        mc = np.stack([ces_marginal_inverse(lam * U[j] / np.maximum(w[j], 1e-12), s[j], sig[j]) for j in range(k)])
        return np.where(leon, (thr < lam[None, :]).astype(float), mc)

    lo, hi = np.full(n, -60.0), np.full(n, 60.0)                 # log lambda
    for _ in range(90):
        mid = (lo + hi) / 2
        m = m_at(np.exp(mid))
        cut = (m * U).sum(axis=0)
        over = cut > sh
        hi = np.where(over, mid, hi)
        lo = np.where(over, lo, mid)
    m = m_at(np.exp(lo))                                        # cut <= sh at lo; the gap is closed below
    mh = m_at(np.exp(hi))                                       # cut > sh at hi
    cut = (m * U).sum(axis=0)
    gap = np.maximum(sh - cut, 0)
    # D438-z10 / z10a (1): the residual gap goes only to the users AT the clearing multiplier, i.e. those whose allocation changes
    # across the final bracket [lo, hi] (a Leontief user whose threshold w/U lies in it, or a CES user at a numerical jump of
    # ces_marginal_inverse), pro rata to that change max(m_at(exp(hi)) - m_at(exp(lo)), 0) x U. Before D438-z10 every Leontief user
    # with m < 1 took it, lowest threshold first, whatever its threshold (a high-value Leontief line could absorb a saturating CES
    # line's jump: S4_policed seed 3 draw 186 month 8).
    jump = np.maximum(mh - m, 0) * U                            # tonnes each user adds across the bracket
    J = jump.sum(axis=0)
    f = np.where(J > 0, np.minimum(gap / np.maximum(J, 1e-300), 1.0), 0.0)
    m = m + np.where(U > 0, jump * f[None, :] / np.maximum(U, 1e-12), 0.0)
    gap = np.maximum(gap - J * f, 0)
    live = ~(full | (sh <= 1e-12))
    if np.any(live & (gap > 1e-9 * np.abs(sh))):                # D438-z10a (1): what is left after the jump fill is bisection dust
        bad = np.where(live & (gap > 1e-9 * np.abs(sh)))[0]
        raise AssertionError(f"D438-z10a: allocator gap after the jump fill > 1e-9 x shortfall on {bad.size} draws "
                             f"(max {float((gap[bad] / np.abs(sh[bad])).max()):.3g})")
    # close the small bisection gap pro rata on the users not yet fully cut
    room = ((1 - m) * U).sum(axis=0)
    m = m + (1 - m) * np.where(room > 0, gap / np.maximum(room, 1e-12), 0)
    m = np.where(full[None, :], 1.0, np.clip(m, 0, 1))
    m = np.where((sh <= 1e-12)[None, :], 0.0, m)
    return m


def alloc_sigma_leon(sig_t, sig_tK, win_all):
    """The allocator's sigma (k, n) and Leontief mask (k, n). Without line mode (sig_tK None; D368b / c): the generic sigma
    floored at 0.2, Leontief = the users in a Leontief window. D435p (line mode): each line's own sigma path (no 0.2 floor), as
    the valuation uses; a user with sigma < 0.02 (exactly Leontief in ces_loss) enters as a Leontief user (constant marginal
    value); ces_marginal_inverse's numerical floor 0.05 is unchanged (sigma 0.02-0.05 is allocated at 0.05)."""
    if sig_tK is None:
        return np.repeat(np.maximum(sig_t, 0.2)[None, :], win_all.shape[0], axis=0), win_all
    return sig_tK, win_all | (sig_tK < 0.02)


def stage2_allocation(sh, Uk, w, cs, sig_alloc, leon):
    """Stage 2 (D368b/c) market allocation of shortfall sh (n,) over users Uk (k, n). D379 (2), C378-62: Leontief users enter
    exactly (constant marginal value), not as sigma 0.2. D373a: where every user of the block is Leontief in that month
    (D435p: window or sigma < 0.02), the exact lowest-marginal-value-first (w / use) allocation, ordered per draw."""
    frac_val = market_allocation(sh, Uk, w, cs, sig_alloc, leon=leon)
    if leon.any():
        lex = np.zeros_like(frac_val)
        rem = sh.copy()
        order_d = np.argsort(w / np.maximum(Uk, 1e-12), axis=0, kind="stable")
        cols = np.arange(Uk.shape[1])
        for r in range(order_d.shape[0]):
            kr = order_d[r]
            take = np.minimum(rem, Uk[kr, cols])
            lex[kr, cols] = take / np.maximum(Uk[kr, cols], 1e-12)
            rem = rem - take
        frac_val = np.where(leon.all(axis=0)[None, :], lex, frac_val)
    return frac_val


def switching_params(name, inp, defaults):
    """D380 C378-50: the input's switching parameters: the state's own block if present, else the first matching key of the
    sensitivity defaults file (keys are matched as substrings of the input name, in file order), else zero spare."""
    if "switching_nonchina" in inp:
        return inp["switching_nonchina"], "state"
    for key, v in (defaults or {}).get("inputs", {}).items():
        if key in name:
            return v, f"defaults:{key}"
    return (defaults or {}).get("fallback", {"spare_share": 0.0}), "defaults:fallback"


def china_share_spec(name, country, inp, defaults):
    """D381 (2), C378-65: the block's China share-of-use range: the state's own inp["china_share"], else the D381 defaults entry whose
    key equals "<country>.<input>" exactly (block definitions differ between states: S2's KR.magnets_DyTb_SmCo is not
    S0q's KR.magnets), else None (the headline U0 is kept)."""
    if "china_share" in inp:
        return inp["china_share"], "state"
    key = f"{country}.{name}"
    v = (defaults or {}).get("china_share", {}).get(key)
    return (v["share"], f"defaults:{key}") if v else (None, "none")


def restock_spec(name, country, inp, defaults):
    """D393: the block's restock share range and rebuild period: the state's own inp["restock"] ({share, period_m}), else the D393
    defaults entry keyed by the input name exactly (share_us for US buyers, share_other otherwise), else None (unchanged)."""
    if "restock" in inp:
        return inp["restock"], "state"
    d = defaults or {}
    v = d.get("restock", {}).get(name)
    if v is None:
        return None, "none"
    return dict(share=v["share_us"] if country == "US" else v["share_other"], period_m=v.get("period_m", d.get("period_m", [6, 10]))), \
        f"defaults:{name}"


def restock_demand(T, delay, appr, rel_b, share, P):
    """D393: one class's restock demand R_b (n, MONTHS) and its resumption month t_res (n,). Resumption: approvals arrive (approval
    > 0) in month t_res = ceil(delay) with 0 < t_res < MONTHS. Stock drawn D = the class's stock release before t_res (rel_b, the
    headline balance); R = share x D spread uniformly over [t_res, t_res + P)."""
    t_res = np.ceil(delay)
    res = (appr > 0) & (t_res > 0) & (t_res < len(T))
    drawn = np.where(T[None, :] < t_res[:, None], rel_b, 0.0).sum(axis=1) * res
    lo = np.clip(T[None, :] - t_res[:, None], 0, P[:, None])
    hi = np.clip(T[None, :] + 1 - t_res[:, None], 0, P[:, None])
    return share[:, None] * drawn[:, None] * (hi - lo) / P[:, None], t_res, res, drawn


def user_draws(vals, u):
    """D381 (1): per-user values (k,) of a point or a [lo, hi] range, on the uniforms u (k, n): a point is point x (0.5 + u) (=
    point x U(0.5, 1.5), D373 (3), bit-identical to the former rng.uniform), a range lo + (hi - lo) x u. D438-v: a PERT dict
    {dist: pert, min, mode, max} is the D381 (5) inverse CDF of its uniform u[k] (pert_inv; one value per uniform), central the
    mode. Returns (draws, centrals)."""
    out, cen = np.empty_like(u), np.empty(len(vals))
    for k, v in enumerate(vals):
        if isinstance(v, (list, tuple)):
            lo, hi = float(v[0]), float(v[1])
            out[k], cen[k] = lo + (hi - lo) * u[k], (lo + hi) / 2
        elif is_pert(v):                                       # D438-v
            out[k], cen[k] = pert_inv(v, u[k]), float(v["mode"])
        elif isinstance(v, dict):
            raise ValueError(f"unreadable user value {v!r} (a point, a [lo, hi] range or a PERT dict)")
        else:
            out[k], cen[k] = float(v) * (0.5 + u[k]), float(v)
    return out, cen


def tcc_draws(spec, n, srng):
    """D410 / D410b: the per-draw indirect cut share (n,) = magnet_bearing_share x china_dependence x maker_cut, and the three
    factor draws (from srng, in that order). D410b: no separate import-share factor (magnet_bearing_share is already an import
    share: EVIDENCE_D409.csv row 2)."""
    f = {k: draw(spec[k], n, srng) for k in ("magnet_bearing_share", "china_dependence", "maker_cut")}
    return f["magnet_bearing_share"] * f["china_dependence"] * f["maker_cut"], f


# ------------------------------------------------------------------------------------------------------------ D435 per-line substitution
# D435 / D435a constants (registered parameters, for review). Off unless --line-sub is given.
LINE_SUB_SEED_OFFSET = 15485863        # D435: q / sigma / m24 line draws come from default_rng(seed + this); the headline stream is untouched
LINE_SUB_QUARTERS = ("2027Q1", "2027Q2", "2027Q3", "2027Q4", "2028Q1", "2028Q2", "2028Q3", "2028Q4")   # month t -> quarter t // 3
                                       # (months count from the cut t0 = Jan 2027 in every state; the last quarter is held after)
LINE_SUB_TREATMENTS = ("leontief_to_q", "split", "ces")
LINE_SUB_GENERIC_Q_M = (6.0, 24.0)     # D435a (1): the generic qualification range (months) for an UNRESOLVED line with no q of its own
                                       # and no sourced q for its input. PLACEHOLDER, label "generic (no input evidence)"; to be
                                       # set by main from evidence. Used only under --unresolved-as nosub; every use is logged in V2_CHECKS.
LINE_SUB_GENERIC_Q_LABEL = "generic (no input evidence): LINE_SUB_GENERIC_Q_M"
SIGMA_D435_MAP = Path(__file__).with_name("states_v2") / "inputs" / "SIGMA_D435_MAP.csv"   # D435c: SIGMA_D435.csv labels -> yaml keys
_LS_UNRESOLVED = ("mixture", "unresolved")
_LS_NA = ("n/a", "na", "")


def _ls_norm(h):
    return "".join(ch if ch.isalnum() else "_" for ch in str(h).strip().lower()).strip("_")


def _ls_get(row, *names):
    for nm in names:
        v = row.get(nm)
        if v is not None and str(v).strip() != "" and str(v).strip().lower() != "nan":
            return str(v).strip()
    return ""


def _ls_rows(path):
    with open(path, newline="") as f:
        return [{_ls_norm(k): v for k, v in r.items() if k is not None} for r in csv.DictReader(f)]


def _ls_qcols(row, end=None):
    """The replaced-share columns by quarter (headers replaced_share[_lo | _hi]_2027Q1 .. 2028Q4), in quarter order; end "lo" / "hi"
    picks the bracketed columns (ENGINE_D435.csv), None the single set."""
    import re
    out = {}
    for k in row:
        m = re.fullmatch(r"replaced_share_" + (end + "_" if end else "") + r"(20\d\d)_?q([1-4])", k)
        if m and f"{m.group(1)}Q{m.group(2)}" in LINE_SUB_QUARTERS:
            out[f"{m.group(1)}Q{m.group(2)}"] = k
    return [out.get(qq) for qq in LINE_SUB_QUARTERS]


def _ls_state_match(r, state_stem):
    """A row belongs to the run's state: state_file (a path; its stem) or state (a stem or glob; blank = every state)."""
    sf = _ls_get(r, "state_file")
    if sf:
        return Path(sf).stem == state_stem
    return fnmatch.fnmatchcase(state_stem, _ls_get(r, "state") or "*")


def _ls_sigma_index(sig_rows, sigma_map):
    """D435c: a SIGMA file keyed by readable labels (input, use; no input_key column) is read through the map (country_key,
    input_key, user_key globs -> sigma_input, sigma_use; first match wins). Every map label must exist in the SIGMA file."""
    if not sig_rows or "input_key" in sig_rows[0]:
        return None
    lab = {(_ls_get(s, "input"), _ls_get(s, "use")): s for s in sig_rows}
    mp = _ls_rows(sigma_map)
    miss = sorted({(_ls_get(m, "sigma_input"), _ls_get(m, "sigma_use")) for m in mp} - set(lab))
    if miss:
        raise ValueError(f"D435c: the sigma map names labels not in the SIGMA file: {miss}")
    return mp, lab


def load_line_sub(path, sigma_path, state_stem, st, unresolved_as, sigma_map=SIGMA_D435_MAP):
    """D435 / D435a: the per-line treatment of every user line of this state. Returns ({(country, input): {user: spec}}, log rows).
    ENGINE file (one row per state x economy x input x user): treatment leontief_to_q / split / ces, or UNRESOLVED (a verdict column
    UNRESOLVED, or treatment mixture / unresolved) resolved by unresolved_as: sub -> ces; nosub -> split where any replaced share > 0,
    else leontief_to_q (hi run: at the replaced_share_hi columns). N/A rows (treatment blank / n/a) keep the state's own setting.
    q_months_low / high (months after stock-out); replaced_share[_lo / _hi] by quarter 2027Q1 .. 2028Q4. SIGMA file (optional):
    keyed (input_key, user_key: a user key, or blank / * / generic for the whole input) or labelled (input, use: read through
    sigma_map, D435c); sigma m6 / m12 low / high, m24 low / high (the material substitution share at month 24); a line with no
    match takes the block's generic and is listed ("SIGMA no match")."""
    rows = [r for r in _ls_rows(path) if _ls_state_match(r, state_stem)]
    if not rows:
        raise ValueError(f"D435 --line-sub {path}: no row for state {state_stem}")
    sig_rows = _ls_rows(sigma_path) if sigma_path else []
    sidx = _ls_sigma_index(sig_rows, sigma_map)
    blocks = {(c, k): inp for c, ins in st["countries"].items() for k, inp in ins.items()}
    unres_any = any(_ls_get(r, "verdict").upper() == "UNRESOLVED" or _ls_get(r, "treatment").lower() in _LS_UNRESOLVED for r in rows)
    if unres_any and unresolved_as not in ("sub", "nosub"):
        raise ValueError("D435a: the line file has UNRESOLVED rows; --unresolved-as sub|nosub is required")

    def fnum(r, *names):
        v = _ls_get(r, *names)
        return float(v) if v else None

    # the input's sourced q (D435a (1)): the envelope of the q ranges of its other lines, same economy first, else any economy
    qsrc = {}
    for r in rows:
        lo, hi = fnum(r, "q_months_low", "q_low"), fnum(r, "q_months_high", "q_high")
        if lo is not None and hi is not None:
            for key in ((_ls_get(r, "country_key", "economy", "country"), _ls_get(r, "input_key", "input")),
                        ("*", _ls_get(r, "input_key", "input"))):
                a, b = qsrc.get(key, (np.inf, -np.inf))
                qsrc[key] = (min(a, lo), max(b, hi))
    out, log = {}, []
    for r in rows:
        c, i = _ls_get(r, "country_key", "economy", "country"), _ls_get(r, "input_key", "input")
        u = _ls_get(r, "user_key", "user", "use")
        if (c, i) not in blocks or u not in blocks[(c, i)]["users"]:
            raise ValueError(f"D435 --line-sub: {state_stem} row {c}.{i}.{u} names no user line of the state")
        tr = _ls_get(r, "treatment").lower()
        unres = _ls_get(r, "verdict").upper() == "UNRESOLVED" or tr in _LS_UNRESOLVED
        two = any(k.startswith("replaced_share_lo_") for k in r)
        rq_lo, rq_hi = (np.array([float(r[k]) if k and _ls_get(r, k) else 0.0 for k in _ls_qcols(r, e)])
                        for e in (("lo", "hi") if two else (None, None)))
        if np.any(rq_lo < 0) or np.any(rq_hi > 1) or np.any(rq_lo > rq_hi):
            raise ValueError(f"D435 --line-sub: {c}.{i}.{u} replaced share not 0 <= lo <= hi <= 1: {rq_lo} {rq_hi}")
        rq = rq_hi
        if tr in _LS_NA and not unres:
            log.append(f"{c}.{i}.{u}: N/A row, state setting kept")
            continue
        if unres:                                              # D435a / D435b: lo = as SUB (ces); hi = as NO-SUB, split where
            tr = "ces" if unresolved_as == "sub" else ("split" if rq.max() > 0 else "leontief_to_q")   # partial, at the hi share
            if tr == "split":
                rq_lo = rq_hi
        if tr not in LINE_SUB_TREATMENTS:
            raise ValueError(f"D435 --line-sub: {c}.{i}.{u} unknown treatment {tr!r}")
        qlo, qhi, qlab = fnum(r, "q_months_low", "q_low"), fnum(r, "q_months_high", "q_high"), "own"
        if tr != "ces" and (qlo is None or qhi is None):
            if not unres:
                raise ValueError(f"D435 --line-sub: {c}.{i}.{u} is {tr} with no sourced q (SPEC_v2.md:122: Leontief needs a sourced q)")
            for key, lab in (((c, i), f"input's sourced q ({c}.{i})"), (("*", i), f"input's sourced q ({i}, other economy)")):
                if key in qsrc:
                    (qlo, qhi), qlab = qsrc[key], lab
                    break
            else:
                (qlo, qhi), qlab = LINE_SUB_GENERIC_Q_M, LINE_SUB_GENERIC_Q_LABEL
        if tr == "split" and rq.max() <= 0:
            log.append(f"{c}.{i}.{u}: split with replaced share 0 in every quarter (equals leontief_to_q)")
        if tr == "leontief_to_q" and rq.max() > 0:
            raise ValueError(f"D435 --line-sub: {c}.{i}.{u} leontief_to_q carries a replaced share; use split")
        sg = None
        for m in (sidx[0] if sidx else ()):                    # D435c: labelled SIGMA file, through the map
            if all(fnmatch.fnmatchcase(x, _ls_get(m, y) or "*") for x, y in ((c, "country_key"), (i, "input_key"), (u, "user_key"))):
                sg = sidx[1][(_ls_get(m, "sigma_input"), _ls_get(m, "sigma_use"))]
                break
        for s in (sig_rows if sidx is None else ()):
            use = _ls_get(s, "user_key", "use", "user")
            if _ls_get(s, "input_key", "input") == i and fnmatch.fnmatchcase(c, _ls_get(s, "country_key", "economy", "country") or "*") \
                    and use == u:
                sg = s
                break
        if sg is None and sidx is None:
            for s in sig_rows:
                use = _ls_get(s, "user_key", "use", "user").lower()
                if _ls_get(s, "input_key", "input") == i and fnmatch.fnmatchcase(c, _ls_get(s, "country_key", "economy", "country") or "*") \
                        and use in ("", "*", "generic", "all"):
                    sg = s
                    break
        sig = m24 = None
        if sg is None and sigma_path:
            log.append(f"SIGMA no match: {c}.{i}.{u} takes the block's generic sigma and m24")
        if sg is not None:
            p6 = (fnum(sg, "sigma_m6_low", "m6_low"), fnum(sg, "sigma_m6_high", "m6_high"))
            p12 = (fnum(sg, "sigma_m12_low", "m12_low"), fnum(sg, "sigma_m12_high", "m12_high"))
            p24 = (fnum(sg, "m24_low", "sub_m24_low"), fnum(sg, "m24_high", "sub_m24_high"))
            if None not in p6 and None not in p12:
                sig = dict(m6=p6, m12=p12)
            if None not in p24:
                m24 = p24
        if qlab == "own" and _ls_get(r, "q_basis"):
            qlab = _ls_get(r, "q_basis")
        # SPEC 4 (SPEC_v2.md:155-156): in this mode the hashed D435 file (its sha256 in MANIFEST) is the list of cells allowed above
        # the CES value; each Leontief-window row names input, user and its q basis (tau from the state). CES rows are not on it.
        out.setdefault((c, i), {})[u] = dict(treat=tr, unresolved=unres, q=(qlo, qhi), q_label=qlab, rq_lo=rq_lo, rq_hi=rq_hi,
                                             sigma=sig, m24=m24, ess=tr != "ces")
        log.append(f"{c}.{i}.{u}: {tr}{' (UNRESOLVED as ' + unresolved_as + ')' if unres else ''}; q {qlo}-{qhi} [{qlab}]; "
                   f"sigma {'line' if sig else 'block generic'}; m24 {'line' if m24 else 'block'}; "
                   f"replaced {'max lo ' + format(rq_lo.max(), '.3g') + ' hi ' + format(rq_hi.max(), '.3g') if tr == 'split' else 'none'}")
    return out, log


def line_draws(lines, names, n, lsrng):
    """D435: per-user draws from the line generator. Every user consumes exactly 5 x n uniforms (q, sigma6, sigma12, m24, replaced
    share) whatever its treatment, so the lo / hi (D435a) runs and any two treatments share every draw. The replaced share of a
    split line is lo + (hi - lo) x u per quarter with one u per line and draw (comonotone across quarters), mapped to months
    (quarter t // 3 from the cut; the last quarter held)."""
    out = {}
    for j in names:
        u = lsrng.random((5, n))
        sp = (lines or {}).get(j)
        if sp is None:
            continue
        lo, hi = sp["q"] if sp["q"][0] is not None else (0.0, 0.0)
        d = dict(q=lo + (hi - lo) * u[0])
        if sp["sigma"]:
            (a6, b6), (a12, b12) = sp["sigma"]["m6"], sp["sigma"]["m12"]
            d["s6"], d["s12"] = a6 + (b6 - a6) * u[1], a12 + (b12 - a12) * u[2]
        if sp["m24"]:
            a, b = sp["m24"]
            d["m24"] = a + (b - a) * u[3]
        if sp["treat"] == "split":
            qd = sp["rq_lo"][None, :] + (sp["rq_hi"] - sp["rq_lo"])[None, :] * u[4][:, None]          # (n, 8)
            d["rq"] = qd[:, np.minimum(np.arange(MONTHS) // 3, len(LINE_SUB_QUARTERS) - 1)]           # (n, MONTHS)
        out[j] = d
    return out


def run_input(name, inp, country, n, rng, dummy=False, sens=(), srng=None, sens_defaults=None, tcc=None, lines=None,
              lsrng=None, class_draws=False):
    """One input x buyer country: monthly physical balance per draw, allocation variants, output loss; and the price branch.
    sens: D380 flags (default none); srng: the generator for any draw a flag adds (keeps the headline stream common).
    tcc: D410, None (default) or dict(ind=(n,) indirect cut share, months=int) for a block the flag applies to.
    lines: D435, None (default: the state's own critical / qual_m / sigma) or {user: spec} from load_line_sub; lsrng: its generator."""
    sens = set(sens)
    ld = line_draws(lines, list(inp["users"]), n, lsrng) if lsrng is not None else None   # D435: before any use; own stream
    srng = srng if srng is not None else np.random.default_rng(0)
    info = []
    T = np.arange(MONTHS, dtype=float)
    cls = inp["buyer_classes"]                                # {b: {O: t/month baseline China-origin, reach, approval, delay_m}}
    G = np.zeros((n, MONTHS))
    Osum = np.zeros(n)
    Gb, Ob = [], []                                            # D373 (2): per buyer class
    Db, Ab = [], []                                            # D393: per class delay and approval draws (kept, not redrawn)
    for c in cls.values():
        base = draw(c["O"], n, rng)
        Osum += base
        Ob.append(base)
        reach = draw(c["reach"], n, rng)
        appr = draw(c.get("approval", 0.0), n, rng)
        delay = draw(c.get("delay_m", 0.0), n, rng)
        Db.append(delay)
        Ab.append(appr)
        # depth: reach x (1 - approval); approvals arrive only after the delay (before it, nothing is licensed)
        a_t = np.where(T[None, :] >= delay[:, None], appr[:, None], 0.0)
        g_b = base[:, None] * reach[:, None] * (1 - a_t)
        if c.get("_off"):                                      # D383: the class's measure is off; its draws were consumed above
            g_b = g_b * 0.0
        Gb.append(g_b)
        G += g_b
    if dummy:
        G *= 0.0
        Gb = [g * 0.0 for g in Gb]
    # S1: rerouting, bounded by China's exports to third countries net of their demand (share c)
    lk = inp["leakage"]
    Lbar = draw(lk["plateau"], n, rng)
    t_half, t_full = draw(lk.get("t_half_m", [2, 5]), n, rng), draw(lk.get("t_full_m", [6, 10]), n, rng)
    R = ramp(T[None, :], t_half[:, None], t_full[:, None])
    bound = draw(lk.get("third_bound", 1e12), n, rng)[:, None] * np.ones(MONTHS)
    L = np.minimum(Lbar[:, None] * R * G, bound)
    gap1 = G - L
    # D380 C378-50 (flag switching_nonchina): existing spare non-China supply responds to the post-L gap with a ramp; before A
    N = np.zeros((n, MONTHS))
    spare = RN = None
    if "switching_nonchina" in sens:
        sp, src = switching_params(name, inp, sens_defaults)
        spare = draw(sp.get("spare_share", 0.0), n, srng) * Osum
        RN = ramp(T[None, :], draw(sp.get("t_half_m", [3, 6]), n, srng)[:, None], draw(sp.get("t_full_m", [9, 18]), n, srng)[:, None])
        N = np.clip(np.minimum(spare[:, None] * RN, gap1), 0, None)
        if "cap_q" in sp:                                      # D398c: N never above the non-China supply ledger's cap in the quarter
            cq = np.asarray(sp["cap_q"], dtype=float)         # (share of O by quarter since the cut; the last quarter held after)
            N = np.minimum(N, cq[np.minimum((T // 3).astype(int), len(cq) - 1)][None, :] * Osum[:, None])
            info.append(f"switching_nonchina capped by the ledger (D398c): cap_q {list(cq)}")
        info.append(f"switching_nonchina from {src}: spare_share {sp.get('spare_share', 0.0)}")
    gapN = gap1 - N
    # S2: substitution (physical branch only), share of the post-L (post-N under the flag) gap
    sb = inp["substitution"]
    A_sched = sched(T, [(0, np.zeros(n)), (6, draw(sb["m6"], n, rng)), (12, draw(sb["m12"], n, rng)),
                        (24, draw(sb.get("m24", sb["m12"]), n, rng))]) if not (ld and any("m24" in d for d in ld.values())) else None
    if A_sched is None:                                        # D435: a line m24 (SIGMA file): the block's month-24 knot is the
        a6, a12, a24 = draw(sb["m6"], n, rng), draw(sb["m12"], n, rng), draw(sb.get("m24", sb["m12"]), n, rng)   # use-weighted
        uc = {j: use_central(u["use_share"])                   # mean of the lines' m24 (central use shares, D438-v: a PERT's
              for j, u in inp["users"].items()}                # mode; a line without one: the block draw)
        a24 = sum(uc[j] * ld.get(j, {}).get("m24", a24) for j in uc) / max(sum(uc.values()), 1e-12)
        info.append("D435 line m24: block month-24 substitution = use-weighted mean of line m24 (" +
                    ", ".join(j for j in uc if "m24" in ld.get(j, {})) + ")")
        A_sched = sched(T, [(0, np.zeros(n)), (6, a6), (12, a12), (24, a24)])
    A = A_sched * gapN
    gap2 = gapN - A
    # S3: stocks, a mixture of firm classes; transit gives in-transit arrivals before the gap starts; front-loading scales cover
    st = inp["stocks"]
    transit = draw(st.get("transit_m", [1, 2]), n, rng)
    front = draw(st.get("front_load", 1.0), n, rng)
    if "frontload_one" in sens:                                # D380 C378-45: diagnostic; the draw above is still consumed
        front = np.ones(n)
    # D379 (1), C378-43: share of month t's gap met by goods already in transit (fractional month); the classes meet the rest
    cov_tr = np.clip(transit[:, None] - T[None, :], 0, 1)
    if "transit_no_double" in sens:                            # D380 C378-44: transit taken to be inside the class covers
        cov_tr = np.zeros((n, MONTHS))
    hold = np.zeros((n, MONTHS), bool)                         # D380 C378-48: months in which stocks are withheld
    if "gholz_stockbuilding" in sens:                          # D380a (1): while leakage is still ramping (t < t_full)
        hold |= T[None, :] < t_full[:, None]
    if "gholz_stockbuilding_literal" in sens:                  # D380 wording, literal: whenever L > 0 (not reported)
        hold |= L > 1e-12
    U0 = draw(inp["baseline_use"], n, rng)                    # t/month of total use by this country's users
    if "china_share" in sens:                                  # D381 (2), C378-65: joint draw U0 = sum O / China's share of use
        spec, src = china_share_spec(name, country, inp, sens_defaults)
        if spec is not None:
            share = np.clip(draw(spec, n, srng), 1e-6, 1.0)
            U0 = np.where(Osum > 0, Osum / share, U0)
            info.append(f"china_share from {src}: {spec}")
        else:
            info.append("china_share: no sourced share for this block; headline U0 kept")
    U0 = np.maximum(U0, Osum)                                  # D368c (1): use cannot be below the China-origin flow
    S_rel = np.zeros((n, MONTHS))
    short = np.zeros((n, MONTHS))
    # D373 (2): stocks per buyer class b; each class covers only its own gap (gap2 x G_b / G); rerouting and substitution are
    # shared pro rata to G_b.
    # D397 (1): class b holds cover x O_b x w_k, sized on the class's own China-origin use. The former cover x U0 x w_k x s_b
    # equals cover x O_b x w_k x (U0 / sum O): where national use exceeds the China-origin flow it credited China-dependent
    # classes with stock held against everyone's use (non-China buyers' stocks pooled against the targeted gap). A buyer
    # class is defined by its China-origin flow and no per-class China share exists, so O_b / china_share_b with the national
    # share reproduces the error; with the class's own share (1 for a China-sourced class) it is O_b.
    covers = {k: draw(fc["cover_m"], n, rng) * front for k, fc in st["classes"].items()}
    rs_spec = None
    if "restock" in sens:                                      # D393: the share and period draws come from srng (after the above)
        rs_spec, rs_src = restock_spec(name, country, inp, sens_defaults)
        if rs_spec is None:
            info.append("restock: no restock share for this input (no evidence); unchanged")
        else:
            rs_share, rs_P = draw(rs_spec["share"], n, srng), draw(rs_spec.get("period_m", [6, 10]), n, srng)
    relb = [np.zeros((n, MONTHS)) for _ in Gb] if rs_spec is not None else None   # D393: per-class stock release (record only)
    shb = [np.zeros((n, MONTHS)) for _ in Gb] if class_draws else None   # D438-z5 (n189): per-class shortfall (output only)
    for i, (g_b, o_b) in enumerate(zip(Gb, Ob)):
        sh_b = np.where(G > 1e-12, g_b / np.maximum(G, 1e-12), 0.0)
        for k, fc in st["classes"].items():
            w = float(fc["weight"])
            S = covers[k] * o_b * w                        # D397 (1): was covers[k] * U0 * w * s_b
            for t in range(MONTHS):
                need = gap2[:, t] * sh_b[:, t] * w * (1 - cov_tr[:, t])  # in-transit arrivals cover the first months
                rel = np.where(hold[:, t], 0.0, np.minimum(S, need))
                S = S - rel
                S_rel[:, t] += rel
                short[:, t] += need - rel
                if shb is not None:
                    shb[i][:, t] += need - rel
                if relb is not None:
                    relb[i][:, t] += rel
    # covered by shipments already in transit (counted as stock release). Where G = 0 (no class share) the whole gap2 (= 0 up to
    # rounding) is booked here, so the identity holds exactly
    in_transit = np.where(G > 1e-12, gap2 * cov_tr, gap2)
    S_rel += in_transit
    G0, L0 = G, L                                              # the headline cut; the price branch always uses these
    restock = None
    if rs_spec is not None:                                    # D393: restock demand after resumption, then pass 2
        Rb, dGb, resb = [], [], []
        for i, (g_b, o_b) in enumerate(zip(Gb, Ob)):
            R_b, t_res, res, drawn = restock_demand(T, Db[i], Ab[i], relb[i], rs_share, rs_P)
            c_b = np.where(o_b[:, None] > 1e-12, g_b / np.maximum(o_b[:, None], 1e-12), 0.0)   # remaining cut share after t_res
            Rb.append(R_b)
            dGb.append(R_b * c_b)
            resb.append(dict(t_res=t_res, resumed=res, drawn=drawn, c=c_b))
        R_tot, dG = sum(Rb), sum(dGb)
        beyond = sum(rs_share * r["drawn"] for r in resb) - R_tot.sum(axis=1)
        restock = dict(demand=R_tot, denied=dG, by_class=dict(zip(cls, ({**r, "R": a, "dG": b} for r, a, b in zip(resb, Rb, dGb)))),
                       share=rs_share, period=rs_P)
        anyres = np.any(np.stack([r["resumed"] & (r["drawn"] > 1e-12) for r in resb]), axis=0)
        info.append(f"restock from {rs_src}: share {rs_spec['share']}, period {rs_spec.get('period_m', [6, 10])} m; draws with a "
                    f"resumption after stock was drawn {anyres.mean():.3f}; mean restock demand {R_tot.sum(axis=1).mean():.4g} t, "
                    f"denied (added to G) {dG.sum(axis=1).mean():.4g} t, beyond month 23 {beyond.mean():.4g} t")
        if dG.max() > 0:
            # pass 2: the waterfall on G + dG with the same draws; the denied rebuild is not met from stocks or goods in transit
            G = G0 + dG
            L = np.minimum(Lbar[:, None] * R * G, bound)
            gap1 = G - L
            N = np.clip(np.minimum(spare[:, None] * RN, gap1), 0, None) if spare is not None else np.zeros((n, MONTHS))
            gapN = gap1 - N
            A = A_sched * gapN
            gap2 = gapN - A
            S_rel = np.zeros((n, MONTHS))
            short = np.zeros((n, MONTHS))
            rs_part = np.zeros((n, MONTHS))
            shb = [np.zeros((n, MONTHS)) for _ in Gb] if class_draws else None   # D438-z5 (n189): pass 2 (output only)
            for i, (g_b, o_b) in enumerate(zip(Gb, Ob)):
                tot_b = g_b + dGb[i]
                sh_b = np.where(G > 1e-12, tot_b / np.maximum(G, 1e-12), 0.0)
                rho = np.where(tot_b > 1e-12, dGb[i] / np.maximum(tot_b, 1e-12), 0.0)
                rs_part += gap2 * sh_b * rho                    # the denied rebuild left after L, N, A: shortfall
                if shb is not None:
                    shb[i] += gap2 * sh_b * rho
                for k, fc in st["classes"].items():
                    w = float(fc["weight"])
                    S = covers[k] * o_b * w                # D397a (5): as D397 (1); was covers[k] * U0 * w * s_b
                    for t in range(MONTHS):
                        need = gap2[:, t] * sh_b[:, t] * (1 - rho[:, t]) * w * (1 - cov_tr[:, t])
                        rel = np.where(hold[:, t], 0.0, np.minimum(S, need))
                        S = S - rel
                        S_rel[:, t] += rel
                        short[:, t] += need - rel
                        if shb is not None:
                            shb[i][:, t] += need - rel
            short += rs_part
            S_rel += np.where(G > 1e-12, (gap2 - rs_part) * cov_tr, gap2)
        else:
            info.append("restock: no denied restock demand in any draw (no resumption with stock drawn, share 0, or no remaining "
                        "cut); unchanged")
    ident = np.abs(G - (L + N + A + S_rel + short)).max()
    # allocation and output loss, three T_c variants on common draws
    loss = {}
    users = inp["users"]
    names = list(users)
    uj_raw = [users[j]["use_share"] for j in names]           # D381 (1): a point or a [lo, hi] range; D438-v: or a PERT dict
    tau_raw = [users[j]["tau"] for j in names]
    uj = np.array([use_central(v) for v in uj_raw])           # centrals (D438-v: a PERT's mode)
    vam = np.array([float(users[j]["va_month"]) for j in names])
    cs = np.array([float(users[j]["cost_share"]) for j in names])
    crit_flag = np.array([bool(users[j].get("critical", False)) for j in names])
    qual = np.array([float(users[j].get("qual_m", 0)) for j in names])
    ess = np.array([bool(users[j].get("essential_chain")) for j in names])
    # D368a (2): sigma drawn once, common to the three T_c variants
    sigma6, sigma12 = draw(inp["sigma"]["m6"], n, rng), draw(inp["sigma"]["m12"], n, rng)
    if "no_double_credit" in sens:                             # D380 C378-68: hold sigma at m6 where A > 0 in the draw
        sigma12 = np.where((A > 1e-12).any(axis=1), sigma6, sigma12)
    rq = sig6K = sig12K = None
    if ld is not None:                                         # D435 (--line-sub): the line's treatment replaces the state's own
        qual = np.repeat(qual[:, None], n, axis=1)             # critical flag / qual_m (q drawn per draw, (k, n)); lines not in the
        sig6K = np.repeat(sigma6[None, :], len(names), axis=0)  # file keep the state's setting and the block's generic sigma
        sig12K = np.repeat(sigma12[None, :], len(names), axis=0)
        rq = np.zeros((len(names), n, MONTHS))                 # split: replaced share by draw and month (line_draws)
        for k, j in enumerate(names):
            sp = (lines or {}).get(j)
            if sp is None:
                continue
            crit_flag[k] = sp["treat"] != "ces"                # leontief_to_q / split: Leontief for 0 <= t - stock-out <= q
            if crit_flag[k]:
                qual[k] = ld[j]["q"]
            ess[k] = ess[k] or sp["ess"]                       # SPEC 4: the hashed D435 row names the chain's source
            if "s6" in ld[j]:                                  # the line's own sigma (SIGMA file), else the block's generic
                sig6K[k], sig12K[k] = ld[j]["s6"], ld[j]["s12"]
                if "no_double_credit" in sens:
                    sig12K[k] = np.where((A > 1e-12).any(axis=1), sig6K[k], sig12K[k])
            if sp["treat"] == "split":
                rq[k] = ld[j]["rq"]
    # D368a (3): clocks from each draw's stock-out (first month with a shortfall after stocks; MONTHS if none)
    has = short > 1e-12
    so = np.where(has.any(axis=1), has.argmax(axis=1), MONTHS).astype(float)
    price = draw(inp["price_usd_per_t"], n, rng) if "price_usd_per_t" in inp else None
    # D373 (3): grade-D points drawn: tau, use_share = point x U(0.5, 1.5); tau <= 1; use shares renormalised to their sum
    # D381 (1): a [lo, hi] range is drawn uniformly on the same uniforms (common random numbers)
    tau = np.minimum(user_draws(tau_raw, rng.random((len(names), n)))[0], 1.0)
    ujd = user_draws(uj_raw, rng.random((len(names), n)))[0]
    ujd = ujd * (uj.sum() / np.maximum(ujd.sum(axis=0, keepdims=True), 1e-12))
    pb = inp.get("price_branch")
    if "postcut_price_costshare" in sens and price is not None:  # D380 C378-69: price x P'/P (stage 2 on year-1 G - L)
        if pb:
            Qa = float(pb["Q_annual"])
            cut_y1 = (G0[:, :12] - L0[:, :12]).sum(axis=1) / max(Qa, 1e-12)
            kap = float(pb.get("kappa_share", np.inf))
            price = price * np.array([stage2(x, float(pb["eS"]), float(pb["eD"]), kap)[0] for x in cut_y1])
            info.append("postcut_price_costshare applied")
        else:
            info.append("postcut_price_costshare not applied (no price_branch)")
    # D373 (1): cost share from price x use (Hulten floor): price x U0 x use_share / (tau x VA_month), capped at 0.95
    if price is not None:
        cs = np.clip(price[None, :] * U0[None, :] * ujd / np.maximum(tau * vam[:, None] * 1e6, 1e-9), 1e-6, 0.95)
    else:
        cs = np.repeat(cs[:, None], n, axis=1)
    prop = draw(inp.get("propagation", [1.5, 2.0]), n, rng)
    if tcc is not None:                                        # D410: the indirect cut through third-country components
        ind_all = np.where(np.asarray(dummy), 0.0, tcc["ind"])
        info.append(f"third_country_components: indirect cut share in months 0-{tcc['months'] - 1}: mean {ind_all.mean():.4g}, "
                    f"q05 {np.percentile(ind_all, 5):.4g}, q95 {np.percentile(ind_all, 95):.4g}")
    for vname, Tc in TC_VARIANTS.items():
        by_user = np.zeros((len(names), n, MONTHS))
        by_user_ces = np.zeros((len(names), n, MONTHS))              # D368c (2): the Baqaee-Farhi (CES) value for the same cut
        miss = np.zeros((len(names), n, MONTHS))                     # tonnes of the input missing, per user
        for t in range(MONTHS):
            sh = short[:, t]
            rel = t - so                                              # months since stock-out (negative before)
            stage1 = rel < Tc                                         # contracts / pro rata during the first T_c months after stock-out
            # stage 1: each user loses the same share of its use (pro rata); within the using lines CES (Leontief on hashed
            # critical cells within qual_m of stock-out)
            frac_pro = np.clip(sh / np.maximum(U0 * uj.sum(), 1e-12), 0, 1)
            # D368c (3): the sigma ramp counts from stock-out (months 0-6 after it at sigma6, then to sigma12 by month 12)
            ramp_w = np.clip((rel - 6) / 6, 0, 1)
            sig_t = sigma6 + (sigma12 - sigma6) * ramp_w
            sig_tK = sig6K + (sig12K - sig6K) * ramp_w[None, :] if ld is not None else None   # D435: per line (k, n)
            # stage 2 (D368b/c): the market allocation; floor sigma 0.2 in the allocator (D435p: line mode uses each line's own
            # sigma); if every user is Leontief, the exact lowest-marginal-value-first allocation
            win_all = np.stack([crit_flag[k] & (rel >= 0) & (rel <= qual[k]) for k in range(len(names))])
            sig_alloc, leon_alloc = alloc_sigma_leon(sig_t, sig_tK, win_all)
            Uk = U0[None, :] * ujd
            frac_val = stage2_allocation(sh, Uk, tau * vam[:, None], cs, sig_alloc, leon_alloc)
            ind_t = ind_all if (tcc is not None and t < tcc["months"]) else None   # D410: None with the flag off
            for k in range(len(names)):
                in_window = crit_flag[k] & (rel >= 0) & (rel <= qual[k])
                sk = sig_t if ld is None else sig_tK[k]                 # D435: the line's own sigma path
                sg = np.where(in_window, 0.0, sk)
                fp_k = frac_pro if ind_t is None else np.minimum(frac_pro + ind_t, 1.0)        # D410: cut share + indirect, <= 1
                fv_k = frac_val[k] if ind_t is None else np.minimum(frac_val[k] + ind_t, 1.0)
                if rq is not None and rq[k, :, t].any():               # D435 split: the replaced share is not short (the line's
                    fp_k, fv_k = fp_k * (1 - rq[k, :, t]), fv_k * (1 - rq[k, :, t])   # own qualified supplier); rest leontief_to_q
                lf_pro = tau[k] * ces_loss(fp_k.copy(), cs[k], sg)
                lf_val = tau[k] * ces_loss(fv_k.copy(), cs[k], sg)   # D368b: CES loss at the market allocation
                lf = np.where(stage1, lf_pro, lf_val)
                fr = np.where(stage1, fp_k, fv_k)
                by_user[k, :, t] = lf * vam[k]
                by_user_ces[k, :, t] = tau[k] * ces_loss(fr.copy(), cs[k], sk) * vam[k]   # D435: at the line's sigma
                miss[k, :, t] = fr * U0 * ujd[k]
        # D368c (2): SPEC 4 as registered. A cell above its CES (Baqaee-Farhi) value keeps the excess only with a hashed
        # essential_chain; otherwise the headline takes the CES value (capped, not zeroed). The multiple is a diagnostic only.
        va_y1 = by_user[:, :, :12].sum(axis=2)
        miss_y1 = miss[:, :, :12].sum(axis=2)
        mult = va_y1 * 1e6 / np.maximum(miss_y1 * price[None, :], 1e-9) if price is not None else np.full_like(va_y1, np.nan)
        capped = np.where(ess[:, None, None], by_user, np.minimum(by_user, by_user_ces))
        excl = (by_user[:, :, :12].sum(axis=2) - capped[:, :, :12].sum(axis=2)) > 1e-9
        direct = by_user.sum(axis=0)
        headline = capped.sum(axis=0)
        loss[vname] = dict(direct=direct, headline=headline, excluded=direct - headline, with_propagation=direct * prop[:, None], headline_with_propagation=headline * prop[:, None],
                           by_user={names[k]: by_user[k] for k in range(len(names))},
                           by_user_headline={names[k]: capped[k] for k in range(len(names))},     # D382
                           mult={names[k]: mult[k] for k in range(len(names))},
                           excl_share={names[k]: float(excl[k].mean()) for k in range(len(names))},
                           price_applied=price is not None)
    # price branch (year 1), unmodified USGS algebra on the annual (G - L); quantity component k x n' (pp)
    price = None
    if pb:
        Q = float(pb["Q_annual"])
        r_, np_ = np.zeros(n), np.zeros(n)
        cut = (G0[:, :12] - L0[:, :12]).sum(axis=1) / max(Q, 1e-12)
        eS, eD = float(pb["eS"]), float(pb["eD"])
        kap = float(pb.get("kappa_share", np.inf))
        rbar = None
        if "kappa_ramp" in sens:                               # D381 (2), C378-71: kappa ramps in over r ~ U(6, 24) months
            r_m = draw([6, 24], n, srng)
            rbar = np.minimum((np.arange(12)[None, :] + 0.5) / r_m[:, None], 1.0).mean(axis=1)
            info.append(f"kappa_ramp applied (kappa_share {kap}; year-1 ramp mean {rbar.mean():.3f})")
        for i in range(n):
            if rbar is None:
                r_[i], np_[i] = stage2(cut[i], eS, eD, kap)
            else:                                              # the year-1 response: rbar x min(kappa, unconstrained response)
                r_free = stage2(cut[i], eS, eD)[0]
                r_[i], np_[i] = stage2(cut[i], eS, eD, rbar[i] * min(kap, r_free ** eS - 1))
        PM = float(pb["PM_musd"])
        price_comp = (r_ - 1) * PM * (1 - np_)
        qty_comp = float(pb["k_musd_per_pp"]) * 100 * np_
        m = draw(pb.get("precaution_m", {"dist": "lognormal", "p05": 0.5, "p95": 3.5}), n, rng)
        price = dict(r=r_, n_prime=np_, price_musd=price_comp, qty_musd=qty_comp,
                     precaution_line_musd=(np.maximum(r_ - 1, 0) * m) * PM * (1 - np_))
    out = dict(Osum=Osum, G=G, L=L, N=N, A=A, S_rel=S_rel, short=short, identity_max=float(ident), loss=loss, price=price, info=info,
               restock=restock, so=so)                         # so: D438-z10a (4) output only (the step-draws file's stock-out month)
    if class_draws:                                            # D438-z5 (n189): output only (the gross per class: G_b, plus dG_b in pass 2)
        gb_out = [g + restock["by_class"][c_]["dG"] for g, c_ in zip(Gb, cls)] if restock is not None and G is not G0 else Gb
        out["by_class"] = dict(names=list(cls), gross=gb_out, short=shb)
    return out


def q(x):
    return {f"q{p:02d}": float(np.percentile(x, p)) for p in QS} | {"mean": float(np.mean(x))}


# ------------------------------------------------------------------------------------------------------------ D382 sectors
def load_sector_names(path=SECTOR_NAMES):
    """D382: user key -> reader-term sector name."""
    with open(path, newline="") as f:
        return {r["user_key"]: r["sector"] for r in csv.DictReader(f)}


def sector_sum_gap(lines, line_block, blocks):
    """D382 gate: per draw, max over blocks of |sum of the block's lines - the block total|.
    lines (n, n_lines), line_block (n_lines,) block index of each line, blocks (n, n_blocks). Returns (n,)."""
    s = np.zeros_like(blocks)
    for j, b in enumerate(line_block):
        s[:, b] += lines[:, j]
    return np.abs(s - blocks).max(axis=1) if blocks.shape[1] else np.zeros(blocks.shape[0])


def write_sectors(out, tag, recs, blocks, totals, n, sector_names):
    """D382: per-draw line file, quantile table per line / sector x country / sector, and the sum gate. recs: [(country, input,
    user, {(variant, line, window): (n,)})]; blocks: [(country, input, {(variant, line, window): (n,)})]; totals: the ALL sums."""
    miss = sorted({u for _, _, u, _ in recs} - set(sector_names))
    if miss:
        raise ValueError(f"D382: user keys missing from {SECTOR_NAMES.name}: {miss}")
    keys = list(recs[0][3]) if recs else []
    bidx = {(c, i): k for k, (c, i, _) in enumerate(blocks)}
    line_block = np.array([bidx[(c, i)] for c, i, _, _ in recs], dtype=int)
    sec = np.array([sector_names[u] for _, _, u, _ in recs])
    arrs = {"case": np.array(tag.lstrip("_") or "HEADLINE"), "line_country": np.array([r[0] for r in recs]),
            "line_input": np.array([r[1] for r in recs]), "line_user": np.array([r[2] for r in recs]), "line_sector": sec,
            "line_block": line_block, "block_country": np.array([b[0] for b in blocks]), "block_input": np.array([b[1] for b in blocks])}
    rows, gate = [], []
    for key in keys:
        v, ln, w = key
        X = np.stack([r[3][key] for r in recs], axis=1) if recs else np.zeros((n, 0))
        B = np.stack([b[2][key] for b in blocks], axis=1) if blocks else np.zeros((n, 0))
        arrs[f"{v}/{ln}/{w}"], arrs[f"block/{v}/{ln}/{w}"] = X, B
        lab = f"{ln}_va_musd"
        gate.append(dict(variant=v, line=lab, window=w, level="block", max_abs_diff=float(sector_sum_gap(X, line_block, B).max()), bar="< 1e-6"))
        tot = totals[(v, ln, w)]
        secs = sorted(set(sec))
        S = np.stack([X[:, sec == s_].sum(axis=1) for s_ in secs], axis=1) if secs else np.zeros((n, 0))
        gate.append(dict(variant=v, line=lab, window=w, level="all", max_abs_diff=float(np.abs(S.sum(axis=1) - tot).max()), bar="< 1e-6"))
        for j, (c, i, u, _) in enumerate(recs):
            rows.append(dict(level="line", country=c, input=i, user=u, sector=sec[j], variant=v, line=lab, window=w, **q(X[:, j])))
        for c in sorted({r[0] for r in recs}):
            for s_ in sorted(set(sec[arrs["line_country"] == c])):
                m = (sec == s_) & (arrs["line_country"] == c)
                rows.append(dict(level="sector_country", country=c, input="ALL", user="ALL", sector=s_, variant=v, line=lab, window=w,
                                 **q(X[:, m].sum(axis=1))))
        for k, s_ in enumerate(secs):
            rows.append(dict(level="sector", country="ALL", input="ALL", user="ALL", sector=s_, variant=v, line=lab, window=w, **q(S[:, k])))
    np.savez_compressed(out / f"V2_SECTORS_DRAWS{tag}.npz", **arrs)
    pd.DataFrame(rows).to_csv(out / f"V2_SECTORS{tag}.csv", index=False, float_format="%.6g")
    G = pd.DataFrame(gate)
    G["pass"] = G["max_abs_diff"] < 1e-6
    G.to_csv(out / f"V2_SECTORS_GATE{tag}.csv", index=False)
    return G


CLASS_WINDOWS = (("months_0_6", slice(0, 6)), ("year_1", slice(0, 12)), ("year_2", slice(12, 24)))
CLASS_CONVENTION = ("loss split per month pro rata to the classes' shares of the block shortfall (> 1e-12 t), summed over the "
                    "window; months with no shortfall: unallocated/<Tc>/<line>/<w> per block (D438-z5 (n189))")


def class_split(r):
    """D438-z5 (n189): per class {key: (n,)} (gross, short, loss share) and the block's unallocated loss {key: (n,)}; output only."""
    bc = r["by_class"]
    short = r["short"]
    has = short > 1e-12
    shares = [np.where(has, s / np.where(has, short, 1.0), 0.0) for s in bc["short"]]
    recs, unal = [], {}
    for i, b in enumerate(bc["names"]):
        d = {}
        for w, sl in CLASS_WINDOWS:
            d[("gross", w)] = bc["gross"][i][:, sl].sum(axis=1)
            d[("short", w)] = bc["short"][i][:, sl].sum(axis=1)
        for v, L in r["loss"].items():
            for ln in ("direct", "headline"):
                X = L[ln] * shares[i]
                for w, sl in CLASS_WINDOWS:
                    d[("loss", v, ln, w)] = X[:, sl].sum(axis=1)
        recs.append((b, d))
    for v, L in r["loss"].items():
        for ln in ("direct", "headline"):
            X = np.where(has, 0.0, L[ln])
            for w, sl in CLASS_WINDOWS:
                unal[("unallocated", v, ln, w)] = X[:, sl].sum(axis=1)
    return recs, unal


def write_class_draws(out, tag, recs, unal, blocks):
    """D438-z5 (n189): V2_CLASS_DRAWS<tag>.npz (float64); class_block indexes the V2_SECTORS_DRAWS block order."""
    bidx = {(c, i): k for k, (c, i, _) in enumerate(blocks)}
    arrs = {"case": np.array(tag.lstrip("_") or "HEADLINE"), "class_country": np.array([r[0] for r in recs]),
            "class_input": np.array([r[1] for r in recs]), "class_name": np.array([r[2] for r in recs]),
            "class_block": np.array([bidx[(r[0], r[1])] for r in recs], dtype=int),
            "block_country": np.array([u[0] for u in unal]), "block_input": np.array([u[1] for u in unal]),
            "convention": np.array(CLASS_CONVENTION)}
    for k in (recs[0][3] if recs else {}):
        arrs["/".join(k)] = np.stack([r[3][k] for r in recs], axis=1).astype(np.float64)
    for k in (unal[0][2] if unal else {}):
        arrs["/".join(k)] = np.stack([u[2][k] for u in unal], axis=1).astype(np.float64)
    f = out / f"V2_CLASS_DRAWS{tag}.npz"
    np.savez_compressed(f, **arrs)
    return dict(file=f.name, dtype="float64", classes=len(recs), blocks=len(unal), convention=CLASS_CONVENTION)


def write_step_draws(out, tag, recs, n):
    """D438-z5 (2): per-draw waterfall steps, "step/<step>/<window>" [draws x blocks] (float64), block labels in run order."""
    keys = list(recs[0][2]) if recs else []
    arrs = {"case": np.array(tag.lstrip("_") or "HEADLINE"), "block_country": np.array([r[0] for r in recs]),
            "block_input": np.array([r[1] for r in recs]), "steps": np.array(list(dict.fromkeys(k[0] for k in keys))),
            "windows": np.array([w for w, _ in STEP_WINDOWS])}
    for k in keys:
        arrs[f"step/{k[0]}/{k[1]}"] = np.stack([r[2][k] for r in recs], axis=1).astype(np.float64)
    if recs:                                                  # D438-z10a (4): the block's stock-out month per draw (the clock)
        arrs["stockout_month"] = np.stack([r[3] for r in recs], axis=1).astype(np.float64)
    f = out / f"V2_STEP_DRAWS{tag}.npz"
    np.savez_compressed(f, **arrs)
    return dict(file=f.name, dtype="float64", blocks=len(recs), draws=n, arrays=[k for k in arrs if k.startswith("step/")])


# ------------------------------------------------------------------------------------------------------------ D383 measures off
def load_measure_tags(path):
    """D383: the tag table as a list of dicts (path, measure, off_value, state)."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        p = (r.get("path") or r.get("path_prefix") or "").strip()
        m = (r.get("measure") or "").strip()
        if not p or not m:
            continue
        out.append(dict(path=p, measure=m, off_value=(r.get("off_value") or "").strip(), state=(r.get("state") or "").strip()))
    return out


def _segs(path):
    s = [x for x in path.strip().split(".") if x]
    return s[1:] if s and s[0] == "countries" else s


def _match(a, b):
    """True if the segment lists agree (fnmatch, either side may glob) on their common length."""
    return all(fnmatch.fnmatchcase(x, y) or fnmatch.fnmatchcase(y, x) for x, y in zip(a, b))


def _restore(node, rest, here, m, val, changes):
    """D383: replace every node matching the glob path rest by val (a copy per node), logging each change."""
    if not rest or not isinstance(node, dict):
        return
    for k in list(node):
        if fnmatch.fnmatchcase(str(k), rest[0]):
            if len(rest) == 1:
                changes.append(dict(measure=m, path="countries." + ".".join(here + [str(k)]), action="restore", old=node[k], new=val))
                node[k] = copy.deepcopy(val)
            else:
                _restore(node[k], rest[1:], here + [str(k)], m, val, changes)


def apply_off(st, measures, tags, state_stem):
    """D383: switch the measures off in the state dict (in place). Returns the list of changes applied."""
    known = {t["measure"] for t in tags}
    bad = sorted(set(measures) - known)
    if bad:
        raise ValueError(f"D383: measure(s) not in the tag file: {bad} (known: {sorted(known)})")
    changes = []
    for m in measures:
        rows = [t for t in tags if t["measure"] == m and fnmatch.fnmatchcase(state_stem, t["state"] or "*")]
        for t in rows:
            tp = _segs(t["path"])
            if m in OFF_RESTORE:
                if not t["off_value"]:
                    raise ValueError(f"D383: {m} row {t['path']} has no off_value")
                _restore(st["countries"], tp, [], m, yaml.safe_load(t["off_value"]), changes)
            else:
                for c, inputs in st["countries"].items():
                    for name, inp in inputs.items():
                        for b, cl in inp["buyer_classes"].items():
                            if _match([c, name, "buyer_classes", str(b)], tp) and not cl.get("_off"):
                                cl["_off"] = True
                                changes.append(dict(measure=m, path=f"countries.{c}.{name}.buyer_classes.{b}", action="G=0"))
        if not any(ch["measure"] == m for ch in changes):
            changes.append(dict(measure=m, path=None, action="no match in this state (off run equals the full run)"))
    return changes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("state")
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dummy", action="store_true", help="every gross cut set to 0: every output must be 0")
    ap.add_argument("--bound", choices=("none", "all_ces", "all_leontief", "magnets_leontief"), default="none",
                    help="SPEC 2 bounding variants: every user CES (no critical cell) or every user Leontief for 24 months after stock-out")
    ap.add_argument("--sens", action="append", choices=SENS, default=[],
                    help="D380 sensitivity flag (default off; repeatable); see the module docstring")
    ap.add_argument("--off", action="append", default=[], help="D383: switch a measure off (repeatable); see the module docstring")
    ap.add_argument("--fabtool", choices=("D423",), default=None,
                    help="D423b: the fab-tool layer (pipeline/retal/fabtool_layer.py); no state carries a tool_parts input, so it is "
                         "recorded and checked and moves no number; a state with a tool_parts input is refused")
    ap.add_argument("--line-sub", default=None,
                    help="D435: per-line substitution file (ENGINE_D435.csv; default off: the state's own settings, byte-identical)")
    ap.add_argument("--line-sigma", default=None, help="D435: per-line sigma / m24 file (SIGMA_D435.csv; needs --line-sub)")
    ap.add_argument("--line-sigma-map", default=str(SIGMA_D435_MAP),
                    help="D435c: SIGMA file labels (input, use) -> yaml keys (default states_v2/inputs/SIGMA_D435_MAP.csv)")
    ap.add_argument("--unresolved-as", choices=("sub", "nosub"), default=None,
                    help="D435a: UNRESOLVED lines as SUB (ces; the lo run) or NO-SUB (leontief_to_q, split where partial; the hi run)")
    ap.add_argument("--measure-tags", default=str(MEASURE_TAGS), help="D383: the tag table (default states_v2/inputs/MEASURE_TAGS.csv)")
    ap.add_argument("--save-step-draws", action="store_true",
                    help="D438-z5 (2): also write V2_STEP_DRAWS<tag>.npz (per-draw waterfall steps; default off). Also env D435_STEP_DRAWS=1")
    ap.add_argument("--save-class-draws", action="store_true",
                    help="D438-z5 (n189): also write V2_CLASS_DRAWS<tag>.npz (per buyer class gross / short / loss share per draw; default off). "
                         "Also env D435_CLASS_DRAWS=1")
    ap.add_argument("--alloc-sigma-floor", default=None,
                    help="D438-z10f (sizing only): ces_marginal_inverse's sigma floor, 0.02-0.05 (default 0.05, the registered D435p floor: "
                         "byte-identical outputs). Also env D435_ALLOC_SIGMA_FLOOR")
    a = ap.parse_args(argv)
    global ALLOC_SIGMA_FLOOR
    ALLOC_SIGMA_FLOOR, asf_src = alloc_sigma_floor_from(a.alloc_sigma_floor)    # D438-z10f
    asf_man = ({"alloc_sigma_floor": dict(value=ALLOC_SIGMA_FLOOR, source=asf_src)}
               if ALLOC_SIGMA_FLOOR != ALLOC_SIGMA_FLOOR_DEFAULT else {})   # D438-z10f: no key at the default
    env_sd = step_draws_from_env()                             # D438-z5 (2)
    save_steps = bool(a.save_step_draws or env_sd)
    sd_src = " ".join(x for x in ("--save-step-draws" if a.save_step_draws else "", "env D435_STEP_DRAWS=1" if env_sd else "") if x)
    step_recs = []                                             # D438-z5 (2): [(country, input, {(step, window): (n,)})]
    env_cd = class_draws_from_env()                            # D438-z5 (n189)
    save_cls = bool(a.save_class_draws or env_cd)
    cd_src = " ".join(x for x in ("--save-class-draws" if a.save_class_draws else "", "env D435_CLASS_DRAWS=1" if env_cd else "") if x)
    cls_recs, cls_unal = [], []                                # D438-z5 (n189): [(country, input, class, {key: (n,)})], [(c, i, {key: (n,)})]
    sens = sorted(set(a.sens))
    sens_defaults = yaml.safe_load(open(SENS_DEFAULTS)) if "switching_nonchina" in sens else None
    if "china_share" in sens:                                  # D381 (2): the china_share ranges (a separate file; D380's is unchanged)
        sens_defaults = (sens_defaults or {}) | yaml.safe_load(open(SENS_DEFAULTS_D381))
    if "restock" in sens:                                      # D393: restock shares and period (a separate file)
        sens_defaults = (sens_defaults or {}) | yaml.safe_load(open(SENS_DEFAULTS_D393))
    tcc_spec = yaml.safe_load(open(SENS_DEFAULTS_D410)) if "third_country_components" in sens else None   # D410
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    st = yaml.safe_load(open(a.state))
    off = sorted(set(a.off))
    ft = None
    if a.fabtool:                                              # D423b: the layer's rc.*.tool_parts rows have no waterfall input here
        from pipeline.retal.fabtool_layer import layer as fabtool_layer
        ft_over, ft_sha = fabtool_layer(a.fabtool, "rc.")
        hit = sorted(f"{c}.{k}" for c, inputs in st["countries"].items() for k in inputs if "tool_parts" in k or "fabtool" in k)
        if hit:
            raise SystemExit(f"--fabtool {a.fabtool}: state inputs {hit} carry tool parts; the layer defines no waterfall mapping for them")
        ft = dict(layer=a.fabtool, sha256=ft_sha, rows=ft_over, applied_to="none: the state has no tool_parts input")
    off_changes = apply_off(st, off, load_measure_tags(a.measure_tags), Path(a.state).stem) if off else []
    sector_names = load_sector_names()
    line_sub, line_log = {}, []
    if a.line_sigma and not a.line_sub:
        raise SystemExit("--line-sigma needs --line-sub")
    if a.unresolved_as and not a.line_sub:
        raise SystemExit("--unresolved-as needs --line-sub")
    if a.line_sub:                                             # D435: the outer bounds stay as registered (state settings only)
        if a.bound != "none":
            raise SystemExit("--line-sub is the D435 headline mode; the SPEC 2 bounds (--bound) are run without it")
        line_sub, line_log = load_line_sub(a.line_sub, a.line_sigma, Path(a.state).stem, st, a.unresolved_as, a.line_sigma_map)
    if a.bound != "none":                                   # SPEC 2 bounding variants (D368a, D368f), on the same draws as the headline
        for inputs in st["countries"].values():
            for key, inp in inputs.items():
                is_mag = ("magnet" in key) or ("dy_tb" in key)
                leon = a.bound == "all_leontief" or (a.bound == "magnets_leontief" and is_mag)
                for u in inp["users"].values():
                    u["critical"] = leon
                    if leon:
                        u["qual_m"] = 24
    rng = np.random.default_rng(a.seed)
    srng = np.random.default_rng(a.seed + 7919)                # D380: draws added by a flag; the headline stream is untouched
    tcc_ind = tcc_draws(tcc_spec, a.draws, srng)[0] if tcc_spec is not None else None   # D410: one draw per draw, before the blocks
    lsrng = np.random.default_rng(a.seed + LINE_SUB_SEED_OFFSET) if a.line_sub else None   # D435: line draws; headline untouched
    rows, lrows, prows, checks = [], [], [], []
    checks += [dict(country="ALL", input="ALL", check=f"D435 {m}", value=float("nan"), bar="info") for m in line_log]
    totals = {}                                              # per-draw sums across every country x input block, by variant and line
    sec_recs, sec_blocks = [], []                            # D382: per-draw user lines and block totals (year 1, year 2)
    for c, inputs in st["countries"].items():
        for name, inp in inputs.items():
            tcc = (dict(ind=tcc_ind, months=int(tcc_spec["months_m"])) if tcc_spec is not None and f"{c}.{name}" in tcc_spec["blocks"]
                   else None)                                  # D410
            r = run_input(name, inp, c, a.draws, rng, a.dummy, sens=sens, srng=srng, sens_defaults=sens_defaults, tcc=tcc,
                          **({"lines": line_sub.get((c, name), {}), "lsrng": lsrng} if a.line_sub else {}),
                          **({"class_draws": True} if save_cls else {}))
            if save_cls:                                       # D438-z5 (n189): the class split (output only)
                cls_recs_b, unal_b = class_split(r)
                cls_recs += [(c, name, b, d_) for b, d_ in cls_recs_b]
                cls_unal.append((c, name, unal_b))
            idn = "identity G = L + N + A + S_rel + Short" if "switching_nonchina" in sens else "identity G = L + A + S_rel + Short"
            if "restock" in sens:
                idn += " (G incl. the denied restock dG, D393)"
            checks.append(dict(country=c, input=name, check=idn, value=r["identity_max"], bar="< 1e-6"))
            for msg in r["info"]:
                checks.append(dict(country=c, input=name, check=f"{'D381' if msg.startswith(('china_share', 'kappa_ramp')) else 'D393' if msg.startswith('restock') else 'D410' if msg.startswith('third_country') else 'D380'} {msg}", value=float("nan"), bar="info"))
            steps = [("gross", r["G"]), ("after_rerouting", r["G"] - r["L"])]
            if "switching_nonchina" in sens:
                steps.append(("after_switching", r["G"] - r["L"] - r["N"]))
            steps += [("after_substitution", r["G"] - r["L"] - r["N"] - r["A"]), ("after_stocks", r["short"])]
            if "restock" in sens:                              # D393: restock demand and its denied part (in "gross")
                z = np.zeros_like(r["G"])
                steps += [("restock_demand", r["restock"]["demand"] if r["restock"] else z),
                          ("restock_denied", r["restock"]["denied"] if r["restock"] else z)]
            for step, X in steps:
                for h, sl in (("months_0_3", slice(0, 3)), ("months_0_6", slice(0, 6)), ("year_1", slice(0, 12)), ("year_2", slice(12, 24))):
                    rows.append(dict(country=c, input=name, step=step, window=h, unit="t", **q(X[:, sl].sum(axis=1))))
            if save_steps:                                     # D438-z5 (2): the same sums V2_STEPS takes q() of
                step_recs.append((c, name, {(step, h): X[:, sl].sum(axis=1) for step, X in steps for h, sl in STEP_WINDOWS}, r["so"]))
            bt = {}
            ut = {}
            for vname, L in r["loss"].items():
                for ln, src in (("direct", "by_user"), ("headline", "by_user_headline")):     # D382
                    for w, sl in SECTOR_WINDOWS:
                        bt[(vname, ln, w)] = L[ln][:, sl].sum(axis=1)
                        for j, X in L[src].items():
                            ut.setdefault(j, {})[(vname, ln, w)] = X[:, sl].sum(axis=1)
            sec_blocks.append((c, name, bt))
            sec_recs += [(c, name, j, d) for j, d in ut.items()]
            for vname, L in r["loss"].items():
                for ln in ("direct", "headline", "excluded", "with_propagation", "headline_with_propagation"):
                    for w, sl in (("year_1", slice(0, 12)), ("year_2", slice(12, 24))):
                        totals.setdefault((vname, ln, w), np.zeros(a.draws))
                        totals[(vname, ln, w)] += L[ln][:, sl].sum(axis=1)
                for h, sl in (("months_0_6", slice(0, 6)), ("year_1", slice(0, 12)), ("year_2", slice(12, 24))):   # D368f (1)
                    lrows.append(dict(country=c, input=name, variant=vname, line="direct_va_musd", window=h, **q(L["direct"][:, sl].sum(axis=1))))
                    lrows.append(dict(country=c, input=name, variant=vname, line="headline_va_musd", window=h, **q(L["headline"][:, sl].sum(axis=1))))
                    lrows.append(dict(country=c, input=name, variant=vname, line="excluded_cells_va_musd", window=h, **q(L["excluded"][:, sl].sum(axis=1))))
                    lrows.append(dict(country=c, input=name, variant=vname, line="with_propagation_musd", window=h,
                                      **q(L["with_propagation"][:, sl].sum(axis=1))))
                    lrows.append(dict(country=c, input=name, variant=vname, line="headline_with_propagation_musd", window=h,
                                      **q(L["headline_with_propagation"][:, sl].sum(axis=1))))
                    for j, X in L["by_user"].items():
                        lrows.append(dict(country=c, input=name, variant=vname, line=f"user:{j}", window=h, **q(X[:, sl].sum(axis=1))))
                if L["price_applied"]:
                    for j, mm in L["mult"].items():
                        lrows.append(dict(country=c, input=name, variant=vname, line=f"multiple:{j}", window="year_1",
                                          **q(np.nan_to_num(mm, nan=0.0, posinf=1e9)), excl_share=L["excl_share"][j]))
                else:
                    checks.append(dict(country=c, input=name, check=f"SPEC 4 not applied for {vname} (no price_usd_per_t)", value=float("nan"), bar="info"))
            if r["price"]:
                for k in ("r", "n_prime", "price_musd", "qty_musd", "precaution_line_musd"):
                    prows.append(dict(country=c, input=name, item=k, **q(r["price"][k])))
    if ft is not None:
        checks.append(dict(country="ALL", input="ALL", check=f"D423b --fabtool {ft['layer']}: no tool_parts input in this state; the layer reads nothing",
                           value=float("nan"), bar="info"))
    tag = ("_DUMMY" if a.dummy else "") + ("" if a.bound == "none" else f"_{a.bound.upper()}") + "".join(f"_SENS-{x}" for x in sens)
    _off = "".join(f"_OFF-{x}" for x in off)                  # D383
    if len(_off) > 150:                                       # D399d: a long OFF list is hashed (file-name limit); MANIFEST lists it
        import hashlib as _hl
        _off = "_OFF-h" + _hl.sha1(",".join(sorted(off)).encode()).hexdigest()[:10]
    tag += _off
    if a.line_sub:                                            # D435 / D435a: lo (UNRESOLVED as sub) / hi (as nosub)
        tag += "_LINESUB" + (f"-{a.unresolved_as}" if a.unresolved_as else "")
    pd.DataFrame(rows).to_csv(out / f"V2_STEPS{tag}.csv", index=False, float_format="%.6g")
    for (vname, ln, w), x in totals.items():
        lrows.append(dict(country="ALL", input="ALL", variant=vname, line=f"{ln}_musd" if "propagation" in ln else f"{ln}_va_musd",
                          window=w, **q(x)))
    pd.DataFrame(lrows).to_csv(out / f"V2_LOSSES{tag}.csv", index=False, float_format="%.6g")
    pd.DataFrame(prows).to_csv(out / f"V2_PRICE_BRANCH{tag}.csv", index=False, float_format="%.6g")
    C = pd.DataFrame(checks)
    C.to_csv(out / f"V2_CHECKS{tag}.csv", index=False)
    sec_gate = write_sectors(out, tag, sec_recs, sec_blocks, totals, a.draws, sector_names)        # D382
    sd_man = {}
    if save_steps:                                            # D438-z5 (2)
        sd_man = {"step_draws": write_step_draws(out, tag, step_recs, a.draws) | dict(on=True, source=sd_src)}
    if save_cls:                                              # D438-z5 (n189)
        sd_man["class_draws"] = write_class_draws(out, tag, cls_recs, cls_unal, sec_blocks) | dict(on=True, source=cd_src)
    git = lambda *x: subprocess.run(["git", *x], capture_output=True, text=True).stdout   # noqa: E731
    (out / f"MANIFEST{tag}.json").write_text(json.dumps(dict(
        state=a.state, state_sha256=hashlib.sha256(Path(a.state).read_bytes()).hexdigest(), draws=a.draws, seed=a.seed,
        commit=git("rev-parse", "HEAD").strip(), diff_sha256=hashlib.sha256(git("diff", "HEAD").encode()).hexdigest(),
        module_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), wall_s=round(time.time() - t0, 1), dummy=a.dummy, bound=a.bound,
        sens=sens, sens_defaults_sha256=(hashlib.sha256(SENS_DEFAULTS.read_bytes()).hexdigest() if "switching_nonchina" in sens else None),
        sens_defaults_d381_sha256=(hashlib.sha256(SENS_DEFAULTS_D381.read_bytes()).hexdigest() if "china_share" in sens else None),
        **({"sens_defaults_d393_sha256": hashlib.sha256(SENS_DEFAULTS_D393.read_bytes()).hexdigest()} if "restock" in sens else {}),
        **({"sens_defaults_d410_sha256": hashlib.sha256(SENS_DEFAULTS_D410.read_bytes()).hexdigest()} if tcc_spec is not None else {}),
        sector_names_sha256=hashlib.sha256(SECTOR_NAMES.read_bytes()).hexdigest(),
        sector_gate_max_abs_diff=float(sec_gate["max_abs_diff"].max()) if len(sec_gate) else 0.0,
        off=off, measure_tags=(a.measure_tags if off else None),
        measure_tags_sha256=(hashlib.sha256(Path(a.measure_tags).read_bytes()).hexdigest() if off else None),
        off_changes=off_changes, **({"fabtool": ft} if ft is not None else {}),
        **({"line_sub": dict(path=a.line_sub, sha256=hashlib.sha256(Path(a.line_sub).read_bytes()).hexdigest(),
                             sigma_path=a.line_sigma,
                             sigma_sha256=(hashlib.sha256(Path(a.line_sigma).read_bytes()).hexdigest() if a.line_sigma else None),
                             sigma_map=(a.line_sigma_map if a.line_sigma else None),
                             sigma_map_sha256=(hashlib.sha256(Path(a.line_sigma_map).read_bytes()).hexdigest() if a.line_sigma else None),
                             sigma_no_match=[m for m in line_log if m.startswith("SIGMA no match")],
                             unresolved_as=a.unresolved_as, seed_offset=LINE_SUB_SEED_OFFSET,
                             generic_q_m=list(LINE_SUB_GENERIC_Q_M), generic_q_label=LINE_SUB_GENERIC_Q_LABEL,
                             lines=sum(len(v) for v in line_sub.values()))} if a.line_sub else {}), **sd_man, **asf_man), indent=1, default=str))
    print(C.to_string(index=False))
    if a.dummy:
        L = pd.read_csv(out / f"V2_LOSSES{tag}.csv")
        S = pd.read_csv(out / f"V2_STEPS{tag}.csv")
        print("DUMMY max |loss|", float(L[["q95", "mean"]].abs().max().max()), "max |steps|", float(S[["q95", "mean"]].abs().max().max()))
    print("D382 sector gate max |sum - total|", float(sec_gate["max_abs_diff"].max()) if len(sec_gate) else 0.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
