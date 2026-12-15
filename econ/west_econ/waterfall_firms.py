"""Waterfall, firm-native (D438; analysis_plan/prereg/retal_v2/D438_FIRMS.md). Named firms are the native buyer unit of a block
(buyer country x input); the rest of each buyer class and user line is the "other firms" remainder, modelled exactly as
waterfall_v2 models the cell. waterfall_v2.py is NOT changed (its sha256 is pinned by every runner): this module imports its
functions and carries an adapted copy of run_input (run_input_firms) and main (main_firms).

Reduction (D438 (R)). With no --firms, or a firm table with no data row, main() hands the run to waterfall_v2.main unchanged (the
same argv minus --firms): every output is waterfall_v2's own, byte for byte (MANIFEST differs only by wall time, as between any
two v2 runs; numpy's .npz zip entries carry the write time, so the .npz is compared array by array).

FIRMS.csv (one row per firm x country x input x user key; blank = the cell default; validate_firms() / tools/d438/validate_firms.py):
  firm, country, input, user_key             the block (country, input) and the v2 user line (a key of the block's users)
  licence_class                              a buyer class of the block (blank = other_civilian). D438 extension: "*" = the firm
                                             buys from every class of the block pro rata to the classes' O (needed to express the
                                             registered (S) check, "one firm holding 50% of every class's O"; see main's report)
  req_share_lo/hi                            the firm's evidence range for its share of the block's use U0 (required; 0 < lo <=
                                             hi). D438-b: drawn jointly (Dirichlet) with the other-firms remainder
  line_split                                 the share of the firm's requirement on this line (blank on every row of the
                                             firm-block = the cell's drawn use shares restricted to the firm's lines, renormalised)
  approval_lo/hi, delay_lo/hi                the firm's licensing dial (blank = its class's drawn dial)
  china_share_lo/hi                          the China share of the firm's supply (blank = the block's sum O / U0, i.e. O_f =
                                             req x sum O; for "*", O_fb = req x O_b)
  cover_m_lo/hi                              months of own stock cover, S_f = cover_f x O_f, one pool (blank = v2's stock-class
                                             mixture applied to each of the firm's class slices, with the state's front-loading)
  sigma_m6_lo/hi, sigma_m12_lo/hi            the firm line's sigma (blank = the line's own: SIGMA_D435 in line mode, else the
                                             block's generic)
  qual_m                                     months of Leontief window after the BLOCK clock (D438-x / D438-x1: the remainder's
                                             stock-out; was the firm's own stock-out) (blank = the line's own critical flag / q;
                                             given: the line is Leontief for 0 <= t - so_block <= qual_m; 0 = never)
  va_share                                   the firm's share of the line's value added (blank = its share of the line's use)
  grade                                      A-D (the row's weakest field); firm totals carry the weakest of their rows
  source_ids                                 free text
Firm-level fields (licence_class, req_share, approval, delay, china_share, cover_m) must be identical on every row of a firm-block.

Mechanics per block and draw (D438 section 4):
  1. every v2 draw is made in v2's order on v2's generators. Class b's flow O_b is split into the named slices O_fb and the
     remainder O_b,rem = O_b - sum_f O_fb; G_fb = O_fb x reach_b x (1 - a_f(t)); the remainder uses the class dial.
     D438-b: the firms' requirement shares and the other-firms remainder are ONE Dirichlet draw per block (means: the midpoints of
     the evidence ranges, the remainder 1 - their sum; one concentration per block from CONC_GRID minimising the squared distance
     of each firm's marginal Beta 5th / 95th percentiles to its range ends; dirichlet_fit). They sum to 1 on every draw (asserted,
     SUM_BAR). A block whose firm means sum to 1 or more, or with a firm whose low end exceeds 1, is REFUSED before any draw
     (FirmConflictError, exit 5: "firm evidence conflicts with U0", an input question; nothing is absorbed).
     (C) scope, still stops (FirmScopeError, exit 4; nothing rescaled), because these are not true by construction: sum_f O_fb <=
     O_b per class (a single-class firm, or a firm with its own china share, can exceed its class's flow), sum_f U_fk <= U_k and
     sum_f va_share_fk <= 1 per line (a firm on some lines only can exceed them). The old stop on the sum of requirement shares
     is removed (true by construction).
  2. rerouting L, switching N, substitution A at block level as v2, shared pro rata to each buyer's G.
  3. stocks: own stock per firm (cover_f) or v2's class mixture per slice; the remainder per class as v2. In-transit as v2.
  4. stock-out clock (D438-x, D438-x1): ONE clock per block, so_block = the first month the OTHER-FIRMS REMAINDER (every buyer
     not named: v2's class-mixture stocks, v2's in-transit) is short: short_rem > 1e-12 x (1 - sum_f req_f), i.e. v2's 1e-12 t
     block threshold scaled to the remainder's share of the block's modelled use (relative; with no firm the factor is exactly 1
     and the clock is v2's to the bit). No named firm's field enters it, so one firm's cover (or dial) cannot move every line's
     window. Fallback: in a draw where the remainder is never short while a named firm is, the block uses the D438-x clock (the
     first month with a block shortfall, short > 1e-12, i.e. the first buyer's stock-out); counted per block (V2_FIRMS
     level=clock_fallback, value = draws; MANIFEST block_clock). Every firm line and remainder line counts its stage-1 test, sigma
     ramp and Leontief (qual_m) window from it, and so does the stage-2 allocator, as waterfall_v2 (rel = t - so). The buyers' own clocks (firm; remainder; remainder class: the first month with their own short >
     1e-12) are computed and reported (V2_FIRMS stock-out month) but no longer time anything (before D438-x each line ran on its
     buyer's clock). A firm's own stock still lowers its own shortfall short_f, so its cut inside the block's window.
  5. stage 1 (t - so_block < Tc): a firm line bears short_f / (req_f U0); a remainder line short_rem / (U0 sum uj - sum req_f U0).
     Stage 2: the block shortfall over every firm and remainder line by v2's stage2_allocation (each line's own sigma, window;
     value weight tau x VA_month x va_share; use U_line). D438-x: every line of a block is in the same stage in a given month.
     DISCLOSED (D438-x1): a named firm that is short before the remainder (the market) bears its own shortfall alone (stage 1,
     its own fraction, valued at the month-6 sigma with no Leontief window yet) until the block clock starts, at every Tc
     including Tc0 (rel < 0 < Tc). It is not pooled with the other buyers then. On current inputs this occurs only with filled
     approval / delay or own cover (e.g. Ford at cover 0, S0q Tc0, 500 draws: 219 under D438-x1 vs 29 under D438-x); with
     blank fields a firm slice is a scaled copy of the remainder's and both cross the threshold in the same month (K = X).
  6. loss per line tau x ces_loss x VA_month x va (D438-o: va = the line's use share of the key); SPEC 4 cap per line (min with
     its CES value unless essential_chain).
  7. firm-only draws, one generator PER BLOCK (D438-k (1)): default_rng(seed + 104729 + block_hash(country, input)), block_hash =
     the first 8 hex digits of sha256("country.input") as an integer (firm_rng); within a block, first the Dirichlet ((k + 1) x n
     uniforms, gammas by the inverse CDF), then per firm (sorted by name) approval, delay, china_share, cover (n uniforms each,
     blank or not), then per firm line (block user order) sigma m6, m12 (n each). Naming or refusing one block does not move
     another block's firm draws; the v2 streams are untouched (a block with no firm draws nothing from its generator).
  Not supported with firms: --sens restock (refused).

D438-d (the other model's review, REVIEW_D438_ENGINE.csv 295f391; registered before this code):
  (1) stage 2 allocates over the USER KEYS with v2's own stage2_allocation inputs (key use, tau x VA, cost share, the key's sigma,
      windows and the BLOCK clock as v2); each key's cut fraction then applies to every stage-2 line of the key (pro rata to use),
      so identical buyers bear identical fractions (no index-order tie fill).
  (2) tonnes: in a month where some lines are in stage 1 (their buyer's own shortfall fraction) and others in stage 2, stage 2
      allocates the block shortfall NET of the stage-1 tonnes over the stage-2 part of each key (its use, value added and cost
      share scaled to that part). D438-x: with one block clock no month is mixed (tonne gate mixed_draw_months = 0 by
      construction), so the netting is dead code: in a stage-2 month charged1 = 0 and sh2 = sh (v2's allocator on the full
      shortfall), in a stage-1 month the allocator's result is not used. The path is kept (harmless; it would serve a per-line
      clock again, e.g. the B side's window cap, reported not adopted). Tonne gate per block, variant, draw and month:
      |tonnes charged - min(shortfall, use)| <= 1e-9 relative + 1e-12 t (v2's allocator floor); V2_CHECKS, V2_FIRMS
      level=tonne_gate, MANIFEST; a failure exits 3 as (A).
  (3) requirement shares are of the modelled use U0 x sum uj (the block's central use-share sum, as v2's stage-1 denominator).
  (4) concentration grid logspace(0, 6, 601); infinity only when every firm range of the block is a point; per firm a fit quality
      (covered / partly / poor, from min(recall, precision) of the Beta 5-95% against the range: >= 0.8 / >= 0.4) and a grid-edge
      flag, written beside every firm number in V2_FIRMS and in V2_FIRMS_FIT.
  (5) a conflicting block's firms stay in the remainder for that block (reported: stdout, V2_CHECKS, V2_FIRMS level=refused_block,
      MANIFEST); the run goes on.
  (6) a firm line's cost share = the key's x (its use share of the key / its value-added share), clipped as v2; computed only in a
      user key where some firm gives its own va_share (with the defaults the ratio is 1 by definition and is set to exactly 1).
  (7) --firm-path runs this adapted path with an explicit empty firm set; every shortfall is accumulated in v2's order and the
      no-firm lines reduce to v2's arithmetic, so its v2 files equal waterfall_v2's byte for byte ((R2), tools/runs/run_d438_r2.sh).
      With no firm named or refused in the state, V2_CHECKS carries no D438 row.

D438-j (registered 53de83a, before this code): the joint draw is made within the use of the firms' SECTOR.
  (1) the sector of a block = the user lines its named firms sit on (the union of their user keys; block_sector). The firms and an
      other-firms remainder are ONE Dirichlet over the sector's drawn use s_d = sum of the drawn ujd over those lines: firm use
      (share of U0) = x_f x s_d, so firms + remainder = s_d on every draw (asserted, SUM_BAR); the block's other users are untouched.
      A firm's mean = its requirement midpoint (a share of U0 x sum uj) x sum uj / the sector's central use share s_c (the
      midpoints of the lines' use shares); the concentration is fitted as D438-b / D438-d on these sector-relative ranges. A firm
      on several lines of the sector: one Dirichlet over the sector total, then its sector share split over its lines by line_split
      (blank: the drawn ujd restricted to its lines). req (a share of the modelled use) = x_f x s_d / sum uj drives O_f as before.
      The line draws (sigma, price, tau, ujd, propagation) are made right after the stock covers, in v2's order on v2's generator
      (nothing between draws from it), so s_d is known before the firm slices are cut.
  (2) the per-line use test holds by construction when every firm sits on every sector line with the default split; it is kept
      as an assertion there (bar 1e-12 relative; an engine error). With a firm's own split or a subset of the sector's lines it
      is not by construction and remains the (C) stop (exit 4). A block whose sector-relative means sum to >= 1, or with a firm
      whose sector-relative low end exceeds 1, is REFUSED for that block (its firms stay in the remainder): an input question
      (the firm evidence exceeds the state's sector use), reported with the numbers (firm need at the midpoints and the sector's
      central use, both as shares of U0) in stdout, V2_CHECKS, V2_FIRMS level=refused_block and MANIFEST.
  Fit rows (V2_FIRMS_FIT, V2_FIRMS level=fit): range / Beta / drawn quantiles on the sector basis (basis=sector), with the block
  ranges, sector lines and s_c beside them.

D438-k (the other model's verification VERIFY_FIRM_RESULTS.csv 331e05d; registered 6512b16, before this code):
  (1) the firm generator is seeded per block (item 7 above; firm_rng).
  (2) the unimodal concentration floor: c >= max over the Dirichlet components (firms and remainder) of 1 / min(mean_i, 1 - mean_i),
      so every Beta marginal has both parameters >= 1 (no U-shaped draw). A block whose fitted c is below the floor takes the floor;
      its firms are flagged "fit at the unimodal floor" (FLOOR_FLAG; fit rows: floor_flag, unimodal_floor, fitted_concentration).
  (3) the input-question flag below refusal: on a KEPT block, a firm whose sector-relative evidence high end exceeds 1 (its high end
      exceeds the sector's central use) is flagged "evidence range exceeds the sector's use" (IQ_FLAG) beside every firm number
      (V2_FIRMS / V2_FIRMS_FIT column input_question), in V2_CHECKS and in MANIFEST firms.input_questions.

D438-o (the other model's verification VERIFY_D438M_EFFECTS.csv 7af1736; registered eb89a8a, before this code):
  (1) va_share is EXPOSURE only: every firm line's VA share and cost share scale with its own input use (the D438-k valuation: va =
      its use share of the key, cost share = the key's), so a line's loss = its own tonnes short x the key's value per tonne at most
      (Leontief) and never moves between firms; a filled va_share is carried to V2_FIRMS firm_line rows as va_exposure (the firm's
      share of the line's VA), printed beside the loss. The (C) stop on summed va shares above 1 reads the exposures. With every
      va_share blank the run is bit-identical to D438-k / D438-n.
  (2) clocks: a stage-1 line is valued (sigma ramp, Leontief window) on its buyer's clock; a stage-2 line on the BLOCK clock, the
      one the allocator used to set its cut. With no firm, or a buyer clock equal to the block clock, nothing changes to the bit.
      Superseded by D438-x: every line is valued on the block clock (rel_v = the block's t - so in both stages).
  (3) the cost-share clip (D438-d (6) on the lines: a no-op under (1); the mixed-clock stage-2 cost share cs2) is gated: sum_L
      cs_L x va_L = the key's cost share per key and draw, cs2 x VA2 = cs x U2 / Uk per key, draw, month and variant, relative
      CLIP_BAR; V2_CHECKS (named blocks only), V2_FIRMS level=cost_clip_gate, MANIFEST cost_clip_gate; a failure exits 3.
      D438-x: the line-level part is evaluated as before (every key and draw); the stage-2 part has no mixed key-month left (a
      key is all-stage-1 or all-stage-2, cs2 = cs), so it is evaluated on an empty set (stage2_mixed = 0, reported).

D438-x (ruling, analysis_plan/deviations.yaml D438-x; the two-agent debate DEBATE_FORD_R1_A / _B): the firm engine's stage-1 clock
  is the block (key) clock, as waterfall_v2 (item 4). Under the buyer clock a firm's own stock slid its stage-1 window later onto
  the full cut, so more own cover could raise its loss (Ford, Tc3). With no firm, or every buyer clock equal to the block clock,
  nothing changes to the bit. Reported, not adopted: the B side's window cap (stage 1 also while the firm still holds own stock).
D438-x1 (ruling; DEBATE_CLOCK_R1_K / _X): under D438-x a zero-cover firm that stocked out first set the block clock for every line
  (Ford's Tc0 loss rose with its cover 0 -> 0.5; GM's Tc3 loss moved 42-62% with Ford's cover). The block clock is now the
  remainder's stock-out (item 4), with the fallback and the disclosure above. Blank-field tables are unchanged. Reported, not
  adopted: KW (this clock plus the window cap).
D438-x5 (ruling; DEBATE_KW_R1_K / _W): K (D438-x1) stays the headline; KW is a Tc0 sensitivity behind an engine flag, the window
  cap, OFF by default (--window-cap, or env D438_WINDOW_CAP=1; any other value than 0 / 1 is refused). OFF: every output file is
  the D438-x1 engine's (ad0afcd1) byte for byte; only the MANIFEST gains window_cap (on = false). ON: a FIRM line is in stage 1
  while t < its own buyer's stock-out (the firm's own clock, first month with its own short > 1e-12) OR t - so_block < Tc;
  remainder lines stay on the block clock alone. Valuation (sigma ramp, Leontief window) and the stage-2 allocator stay on the
  block clock. Mixed stage-1 / stage-2 months reappear (the D438-d (2) netting and the D438-o (3) stage-2 clip gate are live):
  they are REPORTED (tonne gate mixed_draw_months, V2_CHECKS D438-x5 row, MANIFEST window_cap.mixed_draw_months), never a stop;
  the tonne gate and the clip gate still stop the run (exit 3). With no firm, or blank fields (a firm slice crosses the threshold
  with the remainder), the cap adds no month: R2 holds with the flag on.

Outputs: the v2 files under v2's names and tag (V2_LOSSES user:<key> rows and V2_SECTORS lines are the per-user sums of firm
and remainder lines, so they read exactly as v2's); plus V2_FIRMS<tag>.csv (the D438-b fit rows level=fit; quantiles per firm line, firm x block, firm total,
remainder line, remainder class / firm physical gross and shortfall tonnes and stock-out month); V2_FIRMS_FIT<tag>.csv (per
firm: evidence range, mean, concentration, Beta 5-95%, drawn 5 / 50 / 95%, sum-rule deviation; and the remainder); V2_SECTORS_DRAWS<tag>.npz gains
"firmline/<variant>/<line>/<window>" [draws x firm lines] with labels firmline_firm ("other firms" for remainder lines),
firmline_country / _input / _user / _sector / _block / _licence_class / _grade. (A) additivity gate in V2_CHECKS (D438 (A) rows)
and MANIFEST; a failure exits 3 after writing.

usage: python -m pipeline.retal.waterfall_firms STATE.yaml --draws 200 --seed 1 --out DIR [v2 arguments] [--firms FIRMS.csv]

D438-z5 (2) (note 186; default OFF; with it off every output file is the c5245064 engine's byte for byte and the MANIFEST gains no
  key: tools/d438/check_z5.py): --save-firm-draws, or env D438_FIRM_DRAWS=1 ('0' / unset = off; anything else refused), also
  writes V2_FIRM_DRAWS<tag>.npz, float64 (exact: q() of a firm's per-draw total reproduces V2_FIRMS firm_total), for the blocks with
  a named firm only:
    "loss/<Tc>/<line>/<window>"  [draws x firm-blocks]: a firm's loss in one block (its lines summed, as V2_FIRMS firm_block), Tc
                                 Tc0 / Tc3 / Tcinf, line direct / headline, window months_0_6 / year_1 / year_2; the other-firms
                                 remainder of the same block is a column too (fb_buyer = remainder). A firm's total = the sum of
                                 its columns (V2_FIRMS firm_total).
    labels fb_firm, fb_country, fb_input, fb_buyer (firm / remainder), fb_block (index into the V2_SECTORS_DRAWS blocks)
    "phys/<gross_t|shortfall_t>/<window>", "phys/stockout_month" [draws x buyers]: tonnes per buyer (named firm, remainder class,
                                 remainder; as V2_FIRMS *_physical), labels phys_firm, phys_country, phys_input, phys_buyer,
                                 phys_class.
  MANIFEST firm_draws (on, source, file, dtype, sizes) only when ON. The run with no firm row (main hands it to waterfall_v2)
  writes no firm file.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.special import betaincinv, gammaincinv

from econ.west_econ import waterfall_v2 as V   # F1 (D-RS-F1-01): these two imports (were pipeline.retal.waterfall_v2) are the only edits
from econ.west_econ.waterfall_v2 import (   # F1 (D-RS-F1-01): was pipeline.retal.waterfall_v2
    MEASURE_TAGS,
    MONTHS,
    SECTOR_WINDOWS,
    SENS,
    SIGMA_D435_MAP,
    TC_VARIANTS,
    alloc_sigma_leon,
    apply_off,
    ces_loss,
    china_share_spec,
    draw,
    line_draws,
    load_line_sub,
    load_measure_tags,
    load_sector_names,
    q,
    ramp,
    sched,
    stage2,
    stage2_allocation,
    switching_params,
    tcc_draws,
    use_central,
    user_draws,
    write_sectors,
)

FIRM_SEED_OFFSET = 104729
REMAINDER = "other firms"
FIRM_COLS = ("firm", "country", "input", "user_key", "licence_class", "req_share_lo", "req_share_hi", "line_split", "approval_lo",
             "approval_hi", "delay_lo", "delay_hi", "china_share_lo", "china_share_hi", "cover_m_lo", "cover_m_hi", "sigma_m6_lo",
             "sigma_m6_hi", "sigma_m12_lo", "sigma_m12_hi", "qual_m", "va_share", "grade", "source_ids")
FIRM_LEVEL = ("licence_class", "req", "appr", "delay", "china", "cover")
GRADES = ("A", "B", "C", "D")
ALL_CLASSES = "*"
DEFAULT_CLASS = "other_civilian"
SCOPE_TOL = 1e-12                 # relative rounding allowance in the (C) scope checks (no rescaling)
GATE_BAR = 1e-6
CONC_GRID = tuple(np.logspace(0, 6, 601))               # D438-d (4): the concentration grid (1 .. 1e6, 100 per decade); infinity
                                                        # (the point mass at the means) only when every firm range is a point
FIT_COVERED, FIT_PARTLY = 0.8, 0.4                       # D438-d (4) fit quality: min(recall, precision) of the Beta 5-95% interval
                                                        # against the evidence range: >= 0.8 covered, >= 0.4 partly, else poor
SUM_BAR = 1e-12                                         # D438-b (4): |sum of firm shares + remainder - 1| per draw
CLIP_BAR = 1e-9                                         # D438-n (2) / D438-o (3): cost conservation through the cost-share clip
FLOOR_FLAG = "fit at the unimodal floor"                # D438-k (2)
IQ_FLAG = "evidence range exceeds the sector's use"     # D438-k (3)


class FirmTableError(ValueError):
    """The firm table is malformed or names something the state does not have."""


class FirmConflictError(ValueError):
    """D438-b (3): firm evidence conflicts with U0. D438-d (5): no longer raised by the engine (the block's firms stay in the
    remainder and are reported); kept for callers."""


class FirmScopeError(RuntimeError):
    """D438 (C): a named firm exceeds its class's flow, the cell's use or the line's value added on some draw. The run stops."""


# ------------------------------------------------------------------------------------------------------------ the firm table
def _num(r, k, lo=None, hi=None, ctx=""):
    v = (r.get(k) or "").strip()
    if v == "" or v.lower() == "nan":
        return None
    try:
        x = float(v)
    except ValueError:
        raise FirmTableError(f"{ctx}: {k} = {v!r} is not a number") from None
    if (lo is not None and x < lo) or (hi is not None and x > hi):
        raise FirmTableError(f"{ctx}: {k} = {x} outside [{lo}, {hi}]")
    return x


def _pair(r, base, lo=None, hi=None, ctx=""):
    a, b = _num(r, f"{base}_lo", lo, hi, ctx), _num(r, f"{base}_hi", lo, hi, ctx)
    if a is None and b is None:
        return None
    if a is None or b is None:
        raise FirmTableError(f"{ctx}: {base}_lo / _hi must both be given or both blank")
    if a > b:
        raise FirmTableError(f"{ctx}: {base}_lo {a} > {base}_hi {b}")
    return (a, b)


def load_firms(path):
    """Parse and check FIRMS.csv (schema, ranges, grades, duplicates). Returns a list of parsed rows (empty for a table with no
    data row). State-dependent checks are in resolve_firms."""
    p = Path(path)
    if p.stat().st_size == 0:
        return []
    with open(p, newline="") as f:
        rd = csv.DictReader(f)
        cols = [c.strip() for c in (rd.fieldnames or [])]
        missing = [c for c in FIRM_COLS if c not in cols]
        if missing:
            raise FirmTableError(f"{path}: missing columns {missing}")
        extra = [c for c in cols if c not in FIRM_COLS]
        if extra:
            raise FirmTableError(f"{path}: unknown columns {extra}")
        raw = [{k.strip(): (v or "") for k, v in r.items() if k is not None} for r in rd]
    raw = [r for r in raw if any(v.strip() for v in r.values())]
    out, seen = [], set()
    for n_, r in enumerate(raw, start=2):
        ctx = f"{path} line {n_}"
        key = tuple(r[k].strip() for k in ("firm", "country", "input", "user_key"))
        if not all(key):
            raise FirmTableError(f"{ctx}: firm, country, input and user_key are required")
        if key in seen:
            raise FirmTableError(f"{ctx}: duplicate row {key}")
        seen.add(key)
        req = _pair(r, "req_share", 0.0, None, ctx)          # D438-b: lo > 1 is a block conflict (resolve_firms), not a parse error
        if req is None:
            raise FirmTableError(f"{ctx}: req_share is required (a firm with no requirement estimate is not named)")
        if req[0] <= 0:
            raise FirmTableError(f"{ctx}: req_share_lo must be > 0 (D438 (C): no firm in a block whose input it does not use)")
        s6, s12 = _pair(r, "sigma_m6", 0.0, None, ctx), _pair(r, "sigma_m12", 0.0, None, ctx)
        if (s6 is None) != (s12 is None):
            raise FirmTableError(f"{ctx}: sigma_m6 and sigma_m12 must both be given or both blank")
        g = r["grade"].strip().upper()
        if g not in GRADES:
            raise FirmTableError(f"{ctx}: grade {r['grade']!r} not in A-D")
        out.append(dict(firm=key[0], country=key[1], input=key[2], user=key[3],
                        licence_class=r["licence_class"].strip() or DEFAULT_CLASS, req=req,
                        split=_num(r, "line_split", 0.0, 1.0, ctx), appr=_pair(r, "approval", 0.0, 1.0, ctx),
                        delay=_pair(r, "delay", 0.0, None, ctx), china=_pair(r, "china_share", 0.0, 1.0, ctx),
                        cover=_pair(r, "cover_m", 0.0, None, ctx), s6=s6, s12=s12, qual=_num(r, "qual_m", 0.0, None, ctx),
                        va=_num(r, "va_share", 0.0, 1.0, ctx), grade=g, source_ids=r["source_ids"].strip(), line=n_))
        if out[-1]["china"] is not None and out[-1]["china"][0] <= 0:
            raise FirmTableError(f"{ctx}: china_share_lo must be > 0")
    # firm-level fields identical on every row of a firm-block; line_split all given (sum 1) or all blank
    for fb in sorted({(r["firm"], r["country"], r["input"]) for r in out}):
        rs = [r for r in out if (r["firm"], r["country"], r["input"]) == fb]
        for k in FIRM_LEVEL:
            if len({repr(r[k]) for r in rs}) > 1:
                raise FirmTableError(f"{path}: {fb} has different {k} on its rows (lines {[r['line'] for r in rs]})")
        sp = [r["split"] for r in rs]
        if any(x is None for x in sp) and not all(x is None for x in sp):
            raise FirmTableError(f"{path}: {fb} line_split given on some rows and blank on others")
        if sp[0] is not None and abs(sum(sp) - 1) > 1e-6:
            raise FirmTableError(f"{path}: {fb} line_split sums to {sum(sp)}, not 1")
    return out


def fit_quality(lo, hi, q05, q95):
    """D438-d (4): covered / partly / poor. recall = overlap / evidence width (a point: 1 if inside), precision = overlap / drawn
    width (a point drawn as a point: 1 if equal); quality from min(recall, precision) against FIT_COVERED / FIT_PARTLY."""
    ov = max(0.0, min(hi, q95) - max(lo, q05))
    rec = ov / (hi - lo) if hi > lo else float(q05 <= lo <= q95)
    pre = ov / (q95 - q05) if q95 > q05 else float(lo <= q05 <= hi)
    x = min(rec, pre)
    return "covered" if x >= FIT_COVERED else "partly" if x >= FIT_PARTLY else "poor"


def block_hash(country, inp):
    """D438-k (1): a fixed hash of "country.input": the first 8 hex digits of its sha256, as an integer (never Python's hash())."""
    return int(hashlib.sha256(f"{country}.{inp}".encode()).hexdigest()[:8], 16)


def firm_rng(seed, country, inp):
    """D438-k (1): the block's own firm generator, default_rng(seed + FIRM_SEED_OFFSET + block_hash(country, input))."""
    return np.random.default_rng(seed + FIRM_SEED_OFFSET + block_hash(country, inp))


def unimodal_floor(means):
    """D438-k (2): the smallest concentration at which every component's Beta marginal Beta(c m_i, c (1 - m_i)) has both
    parameters >= 1: max over components of 1 / min(m_i, 1 - m_i)."""
    m = np.asarray(means, float)
    lim = np.minimum(m, 1.0 - m)
    return float("inf") if (lim <= 0).any() else float((1.0 / lim).max())


def dirichlet_fit(ranges):
    """D438-b (2) / D438-d (4): the block's Dirichlet over (firm_1 .. firm_k, remainder). Means: each firm's midpoint of [lo, hi],
    the remainder 1 - their sum. Every range a point: c = inf (the means). Else one finite concentration c (a_i = c x mean_i) from
    CONC_GRID minimising sum over firms of (q05_i - lo_i)^2 + (q95_i - hi_i)^2, q from the marginal Beta(a_i, c - a_i) (scipy
    betaincinv); first minimum on ties; edge = "lower" / "upper" when c is the grid's end. Per firm a fit quality (fit_quality).
    D438-k (2): a finite c below unimodal_floor(means) is replaced by the floor (at_floor True; fitted_conc keeps the grid's
    minimiser; edge then refers to the chosen c, i.e. none).
    Returns dict(means, conc, q05, q95, objective, edge, quality, floor, fitted_conc, at_floor). Callers check conflicts first
    (sum of means < 1, lo <= 1)."""
    lo = np.array([r[0] for r in ranges], float)
    hi = np.array([r[1] for r in ranges], float)
    m = (lo + hi) / 2
    means = np.append(m, 1.0 - m.sum())
    if np.all(hi == lo):
        best = dict(means=means, conc=float("inf"), q05=m.copy(), q95=m.copy(), objective=0.0, edge="")
    else:
        best = None
        for c in CONC_GRID:
            a = c * m
            q05, q95 = betaincinv(a, c - a, 0.05), betaincinv(a, c - a, 0.95)
            obj = float(((q05 - lo) ** 2 + (q95 - hi) ** 2).sum())
            if best is None or obj < best["objective"]:
                best = dict(means=means, conc=float(c), q05=q05, q95=q95, objective=obj)
        best["edge"] = "lower" if best["conc"] == CONC_GRID[0] else "upper" if best["conc"] == CONC_GRID[-1] else ""
    best["floor"] = unimodal_floor(means)
    best["fitted_conc"] = best["conc"]
    best["at_floor"] = bool(np.isfinite(best["conc"]) and best["conc"] < best["floor"])
    if best["at_floor"]:                                       # D438-k (2): the unimodal floor
        c = best["floor"]
        a = c * m
        best.update(conc=c, q05=betaincinv(a, c - a, 0.05), q95=betaincinv(a, c - a, 0.95), edge="")
        best["objective"] = float(((best["q05"] - lo) ** 2 + (best["q95"] - hi) ** 2).sum())
    best["quality"] = [fit_quality(lo[i], hi[i], best["q05"][i], best["q95"][i]) for i in range(len(m))]
    return best


def _central(v):
    return use_central(v)                                      # D438-v: a point, a [lo, hi] midpoint or a PERT dict's mode


def block_sector(specs, inp):
    """D438-j (1): the SECTOR of a block's named firms = the user lines they sit on (the union of their user keys, in the block's
    user order). Returns dict(lines, idx, uj (central use shares of the block's lines, v2's midpoints), usum (= sum uj, the
    block's modelled-use denominator), s_c (the sector's central use share of U0), by_construction (every firm on every sector line
    with the default split: the per-line use test then holds by construction; else a firm's own split or a subset of lines can
    still breach it, and the (C) stop stays))."""
    names = list(inp["users"])
    uj = np.array([_central(inp["users"][j]["use_share"]) for j in names])
    lines = [j for j in names if any(r["user"] == j for f in specs for r in f["rows"])]
    idx = [names.index(j) for j in lines]
    byc = all({r["user"] for r in f["rows"]} == set(lines) and all(r["split"] is None for r in f["rows"]) for f in specs)
    return dict(lines=lines, idx=idx, uj=uj, usum=float(uj.sum()), s_c=float(uj[idx].sum()), by_construction=byc)


def sector_ranges(specs, sec):
    """D438-j (1): each firm's requirement range restated on the sector basis: req (a share of the block's modelled use
    U0 x sum uj) x sum uj / the sector's central use share."""
    k = sec["usum"] / sec["s_c"] if sec["s_c"] > 0 else float("inf")
    return [(f["req"][0] * k, f["req"][1] * k) for f in specs]


def block_conflicts(specs, sec=None):
    """D438-j (2) (replaces D438-b (3) on the block basis): the block's conflicts with its SECTOR's use (list of messages; empty =
    none): the firms' sector-relative means sum to 1 or more, or a firm's sector-relative low end exceeds 1. Each message carries
    the numbers (firm need vs sector use, both as shares of the block's U0). sec None (callers outside the engine): the sector is
    the whole block (s_c = sum uj = 1)."""
    sec = sec or dict(lines=["(block)"], usum=1.0, s_c=1.0)
    if sec["s_c"] <= 0:
        return [f"the sector ({'; '.join(sec['lines'])}) has central use share {sec['s_c']:g} of U0: no use to share"]
    rr = sector_ranges(specs, sec)
    mids = [(lo + hi) / 2 for lo, hi in rr]
    need = [(f["req"][0] + f["req"][1]) / 2 * sec["usum"] for f in specs]       # firm need at the midpoint, share of U0
    sl = "; ".join(sec["lines"])
    out = [f"firm {f['firm']}: need at its low end {f['req'][0] * sec['usum']:.6g} of U0 exceeds the sector's use "
           f"{sec['s_c']:.6g} of U0 ({sl}): sector-relative low end {rr[k][0]:.6g} > 1"
           for k, f in enumerate(specs) if rr[k][0] > 1]
    if sum(mids) >= 1:
        out.append(f"firm need at the midpoints {sum(need):.6g} of U0 vs the sector's central use {sec['s_c']:.6g} of U0 ({sl}): "
                   f"the sector-relative means sum to {sum(mids):.6g} >= 1 (no room for the other-firms remainder): " +
                   ", ".join(f"{f['firm']} {need[k]:.6g} ({mids[k]:.6g})" for k, f in enumerate(specs)))
    return out


def resolve_firms(rows, st, state_stem):
    """The state's firm specs {(country, input): [firm spec, ...]} (firms sorted by name, rows in the block's user order) and log
    lines. A row whose block is not in this state is skipped (logged). In a block of the state the user key and the licence
    class must exist (else FirmTableError)."""
    blocks = {(c, k): inp for c, ins in st["countries"].items() for k, inp in ins.items()}
    out, log, refused = {}, [], []
    skipped = sorted({(r["country"], r["input"]) for r in rows if (r["country"], r["input"]) not in blocks})
    if skipped:
        log.append(f"firm rows for blocks not in state {state_stem} skipped: {', '.join(f'{c}.{i}' for c, i in skipped)}")
    for (c, i), inp in blocks.items():
        rs = [r for r in rows if (r["country"], r["input"]) == (c, i)]
        if not rs:
            continue
        users = list(inp["users"])
        for r in rs:
            if r["user"] not in users:
                raise FirmTableError(f"{state_stem}: firm {r['firm']} row {c}.{i}.{r['user']} names no user line of the block "
                                     f"(users: {users})")
            if r["licence_class"] != ALL_CLASSES and r["licence_class"] not in inp["buyer_classes"]:
                raise FirmTableError(f"{state_stem}: firm {r['firm']} in {c}.{i}: licence class {r['licence_class']!r} is not a "
                                     f"buyer class of the block ({list(inp['buyer_classes'])})")
        specs = []
        for fname in sorted({r["firm"] for r in rs}):
            fr = sorted((r for r in rs if r["firm"] == fname), key=lambda r: users.index(r["user"]))
            f0 = fr[0]
            specs.append(dict(firm=fname, cls=f0["licence_class"], req=f0["req"], appr=f0["appr"], delay=f0["delay"],
                              china=f0["china"], cover=f0["cover"], grade=max(r["grade"] for r in fr), rows=fr))
            log.append(f"firm {fname} in {c}.{i}: class {f0['licence_class']}, req {f0['req']}, lines "
                       f"{[r['user'] for r in fr]}, dial {'own' if f0['appr'] is not None or f0['delay'] is not None else 'class'}, "
                       f"china share {'own' if f0['china'] else 'block'}, cover {'own' if f0['cover'] else 'class mixture'}")
        sec = block_sector(specs, inp)                         # D438-j: the firms share their sector's use, not the block's
        cf = block_conflicts(specs, sec)
        need = sum((f["req"][0] + f["req"][1]) / 2 for f in specs) * sec["usum"]
        if cf:                                                 # D438-d (5) / D438-j (2): this block's firms stay in the remainder
            refused.append(dict(country=c, input=i, firms=[f["firm"] for f in specs], sector_lines=sec["lines"],
                                sector_use_central=sec["s_c"], firm_need_mid=need,
                                need_over_sector_use=(need / sec["s_c"] if sec["s_c"] > 0 else float("inf")),
                                firm_need_lo_hi={f["firm"]: [f["req"][0] * sec["usum"], f["req"][1] * sec["usum"]] for f in specs},
                                note="input question: firm evidence exceeds the state's sector use: " + "; ".join(cf)))
            log.append(f"REFUSED {c}.{i}: firm evidence exceeds the state's sector use (its firms stay in the other-firms "
                       f"remainder): " + "; ".join(cf))
            continue
        rr = sector_ranges(specs, sec)
        fit = dirichlet_fit(rr)
        for k, f in enumerate(specs):
            f["sector"] = sec
            f["sec_range"] = rr[k]
            f["fit"] = dict(mean=float(fit["means"][k]), conc=fit["conc"], q05=float(fit["q05"][k]), q95=float(fit["q95"][k]),
                            objective=fit["objective"], remainder_mean=float(fit["means"][-1]), quality=fit["quality"][k],
                            edge=fit["edge"], floor=fit["floor"], fitted_conc=fit["fitted_conc"],
                            floor_flag=FLOOR_FLAG if fit["at_floor"] else "")
            f["input_question"] = IQ_FLAG if rr[k][1] > 1 else ""           # D438-k (3): kept, but flagged for Quinn
        log.append(f"D438-j {c}.{i}: sector {sec['lines']} central use {sec['s_c']:.6g} of U0 (block sum uj {sec['usum']:.6g}); "
                   f"firm need at the midpoints {need:.6g} of U0; per-line use test "
                   f"{'by construction' if sec['by_construction'] else 'NOT by construction (own split / subset of lines): (C) stop kept'}; "
                   f"Dirichlet concentration {fit['conc']:.6g} (objective {fit['objective']:.3g}); remainder mean "
                   f"{fit['means'][-1]:.6g}{'; GRID EDGE ' + fit['edge'] if fit['edge'] else ''}"
                   f"{'; UNIMODAL FLOOR (fitted ' + format(fit['fitted_conc'], '.6g') + ')' if fit['at_floor'] else ''}; " +
                   "; ".join(f"{f['firm']} sector range [{f['sec_range'][0]:.4g}, {f['sec_range'][1]:.4g}] -> 5-95% "
                             f"[{f['fit']['q05']:.4g}, {f['fit']['q95']:.4g}] ({f['fit']['quality']})"
                             f"{'; INPUT QUESTION: ' + IQ_FLAG if f['input_question'] else ''}" for f in specs))
        out[(c, i)] = specs
    return out, log, refused


def validate_firms(path, state_paths):
    """Static validation of a firm table against the printed states: the schema (load_firms); every row's input exists for its
    country in at least one state; in every state that has the block the user key and the licence class exist (resolve_firms).
    Returns (rows, messages). Raises FirmTableError on the first error."""
    rows = load_firms(path)
    msgs, seen_blocks = [], set()
    for sp in state_paths:
        st = yaml.safe_load(open(sp))
        _, log, ref = resolve_firms(rows, st, Path(sp).stem)
        msgs += [f"{Path(sp).stem}: CONFLICT {r['country']}.{r['input']} ({', '.join(r['firms'])}): {r['note']}" for r in ref]
        seen_blocks |= {(c, k) for c, ins in st["countries"].items() for k in ins}
        msgs += [f"{Path(sp).stem}: {m}" for m in log]
    unknown = sorted({(r["country"], r["input"]) for r in rows} - seen_blocks)
    if unknown:
        raise FirmTableError(f"{path}: rows name blocks in no state: {unknown}")
    msgs += [f"warning: {r['firm']} {r['country']}.{r['input']}.{r['user']} grade D (D438 names a firm at req grade C or better)"
             for r in rows if r["grade"] == "D"]
    return rows, msgs


def dirichlet_draw(firms, n, frng):
    """D438-b: the block's joint shares (k + 1, n) over (firms in order, remainder): gammas Gamma(c x mean_i) by the inverse CDF
    of exactly n uniforms per component (scipy gammaincinv), normalised; c = inf gives the means (the uniforms still consumed).
    The sum rule is asserted per draw (SUM_BAR)."""
    if not firms:
        return np.zeros((1, n)) + 1.0
    fit = firms[0]["fit"]
    means = np.array([f["fit"]["mean"] for f in firms] + [fit["remainder_mean"]])
    u = frng.random((len(means), n))
    if np.isinf(fit["conc"]):
        sh = np.repeat(means[:, None], n, axis=1)
    else:
        g = gammaincinv(fit["conc"] * means[:, None], u)
        tot = g.sum(axis=0)
        if (tot <= 0).any():
            raise FloatingPointError("D438-b: a Dirichlet draw with every gamma 0 (concentration too low for the means)")
        sh = g / tot
    dev = np.abs(sh.sum(axis=0) - 1.0).max()
    if dev > SUM_BAR:
        raise AssertionError(f"D438-b sum rule: |sum of shares - 1| = {dev:.3g} > {SUM_BAR:g}")
    return sh


def firm_draws(firms, n, frng):
    """D438 (7) / D438-b: the firm-only draws: first the block's joint shares (dirichlet_draw: (k + 1) x n uniforms), then per firm
    n uniforms per field whether blank or not (common random numbers across tables)."""
    out = {}
    sh = dirichlet_draw(firms, n, frng)
    for k, f in enumerate(firms):
        d = {k_: draw(list(f[k_]) if f[k_] is not None else 0.0, n, frng) for k_ in ("appr", "delay", "china", "cover")}
        d["sec"] = sh[k]                                       # D438-j: the firm's share of its SECTOR's use (x U0 x s_d later)
        d["s6"], d["s12"] = {}, {}
        for r in f["rows"]:
            d["s6"][r["user"]] = draw(list(r["s6"]) if r["s6"] else 0.0, n, frng)
            d["s12"][r["user"]] = draw(list(r["s12"]) if r["s12"] else 0.0, n, frng)
        out[f["firm"]] = d
    out["__remainder__"] = sh[-1]
    out["__sumdev__"] = float(np.abs(sh.sum(axis=0) - 1.0).max())
    return out


def window_cap_from_env():
    """D438-x5: env D438_WINDOW_CAP, '0' / unset = off, '1' = on; anything else is refused."""
    v = os.environ.get("D438_WINDOW_CAP", "0").strip() or "0"
    if v not in ("0", "1"):
        raise SystemExit(f"D438_WINDOW_CAP={v!r}: only 0 (off, the default) or 1 (on) (refused)")
    return v == "1"


def firm_draws_from_env():
    """D438-z5 (2): env D438_FIRM_DRAWS, '0' / unset = off, '1' = on; anything else is refused."""
    v = os.environ.get("D438_FIRM_DRAWS", "0").strip() or "0"
    if v not in ("0", "1"):
        raise SystemExit(f"D438_FIRM_DRAWS={v!r}: only 0 (off, the default) or 1 (on) (refused)")
    return v == "1"


def _scope_fail(msg, bad):
    raise FirmScopeError(f"D438 (C) scope violated: {msg} on {int(bad.sum())} of {bad.size} draws; the run stops (nothing is "
                         f"rescaled). Fix the firm table.")


# ------------------------------------------------------------------------------------------------------------ one block
def run_input_firms(name, inp, country, n, rng, firms, frng, dummy=False, sens=(), srng=None, sens_defaults=None, tcc=None,
                    lines=None, lsrng=None, keep_stage=False, window_cap=None):
    """waterfall_v2.run_input with named firms (module docstring). Every v2 draw is made in v2's order; the physical balance is
    computed after the last stock draw. Returns run_input's dict plus 'firm' (lines, buyers). keep_stage (D438-o checks, in
    process only): each variant's loss dict also carries the per-line tonnes short (miss_line) and the stage-1 mask (stage1_line).
    window_cap (D438-x5): True / False; None reads env D438_WINDOW_CAP (window_cap_from_env)."""
    if window_cap is None:
        window_cap = window_cap_from_env()
    sens = set(sens)
    if "restock" in sens:
        raise ValueError("D438: --sens restock is not defined for the firm engine")
    ctx = f"{country}.{name}"
    ld = line_draws(lines, list(inp["users"]), n, lsrng) if lsrng is not None else None   # D435: own stream, first
    fd = firm_draws(firms, n, frng)                                                         # D438: own stream
    srng = srng if srng is not None else np.random.default_rng(0)
    info = []
    T = np.arange(MONTHS, dtype=float)
    cls = inp["buyer_classes"]
    cnames = list(cls)
    Osum = np.zeros(n)
    Ob, Rch, Ab, Db, offb = [], [], [], [], []
    for c in cls.values():                                     # v2 order: O, reach, approval, delay per class
        base = draw(c["O"], n, rng)
        Osum += base
        Ob.append(base)
        Rch.append(draw(c["reach"], n, rng))
        Ab.append(draw(c.get("approval", 0.0), n, rng))
        Db.append(draw(c.get("delay_m", 0.0), n, rng))
        offb.append(bool(c.get("_off")))
    lk = inp["leakage"]
    Lbar = draw(lk["plateau"], n, rng)
    t_half, t_full = draw(lk.get("t_half_m", [2, 5]), n, rng), draw(lk.get("t_full_m", [6, 10]), n, rng)
    R = ramp(T[None, :], t_half[:, None], t_full[:, None])
    bound = draw(lk.get("third_bound", 1e12), n, rng)[:, None] * np.ones(MONTHS)
    spare = RN = cq = None
    if "switching_nonchina" in sens:
        sp, src = switching_params(name, inp, sens_defaults)
        spare = draw(sp.get("spare_share", 0.0), n, srng) * Osum
        RN = ramp(T[None, :], draw(sp.get("t_half_m", [3, 6]), n, srng)[:, None], draw(sp.get("t_full_m", [9, 18]), n, srng)[:, None])
        if "cap_q" in sp:
            cq = np.asarray(sp["cap_q"], dtype=float)
            info.append(f"switching_nonchina capped by the ledger (D398c): cap_q {list(cq)}")
        info.append(f"switching_nonchina from {src}: spare_share {sp.get('spare_share', 0.0)}")
    sb = inp["substitution"]
    A_sched = sched(T, [(0, np.zeros(n)), (6, draw(sb["m6"], n, rng)), (12, draw(sb["m12"], n, rng)),
                        (24, draw(sb.get("m24", sb["m12"]), n, rng))]) if not (ld and any("m24" in d for d in ld.values())) else None
    if A_sched is None:
        a6, a12, a24 = draw(sb["m6"], n, rng), draw(sb["m12"], n, rng), draw(sb.get("m24", sb["m12"]), n, rng)
        uc = {j: use_central(u["use_share"]) for j, u in inp["users"].items()}   # D438-v: a PERT's mode
        a24 = sum(uc[j] * ld.get(j, {}).get("m24", a24) for j in uc) / max(sum(uc.values()), 1e-12)
        info.append("D435 line m24: block month-24 substitution = use-weighted mean of line m24 (" +
                    ", ".join(j for j in uc if "m24" in ld.get(j, {})) + ")")
        A_sched = sched(T, [(0, np.zeros(n)), (6, a6), (12, a12), (24, a24)])
    st = inp["stocks"]
    transit = draw(st.get("transit_m", [1, 2]), n, rng)
    front = draw(st.get("front_load", 1.0), n, rng)
    if "frontload_one" in sens:
        front = np.ones(n)
    cov_tr = np.clip(transit[:, None] - T[None, :], 0, 1)
    if "transit_no_double" in sens:
        cov_tr = np.zeros((n, MONTHS))
    U0 = draw(inp["baseline_use"], n, rng)
    if "china_share" in sens:
        spec, src = china_share_spec(name, country, inp, sens_defaults)
        if spec is not None:
            share = np.clip(draw(spec, n, srng), 1e-6, 1.0)
            U0 = np.where(Osum > 0, Osum / share, U0)
            info.append(f"china_share from {src}: {spec}")
        else:
            info.append("china_share: no sourced share for this block; headline U0 kept")
    U0 = np.maximum(U0, Osum)
    covers = {k: draw(fc["cover_m"], n, rng) * front for k, fc in st["classes"].items()}
    # ---- D438-j: the line draws are made HERE, in v2's order on v2's generator (nothing between this point and v2's own place
    # for them draws from rng), so the sector's drawn use is known before the firm slices are cut
    users = inp["users"]
    names = list(users)
    K0 = len(names)
    uj_raw = [users[j]["use_share"] for j in names]
    tau_raw = [users[j]["tau"] for j in names]
    uj = np.array([use_central(v) for v in uj_raw])           # D438-v: a PERT's mode
    sigma6, sigma12 = draw(inp["sigma"]["m6"], n, rng), draw(inp["sigma"]["m12"], n, rng)
    price = draw(inp["price_usd_per_t"], n, rng) if "price_usd_per_t" in inp else None
    tau = np.minimum(user_draws(tau_raw, rng.random((K0, n)))[0], 1.0)
    ujd = user_draws(uj_raw, rng.random((K0, n)))[0]
    ujd = ujd * (uj.sum() / np.maximum(ujd.sum(axis=0, keepdims=True), 1e-12))
    prop = draw(inp.get("propagation", [1.5, 2.0]), n, rng)
    usum = uj.sum()                                            # D438-d (3): requirement shares are of the modelled use U0 x sum uj
    for f in firms:                                            # D438-j: firm use (share of U0) = its sector share x the sector's
        d = fd[f["firm"]]                                      # drawn use; req = the same as a share of the modelled use
        d["s_d"] = ujd[f["sector"]["idx"]].sum(axis=0)
        d["use"] = d["sec"] * d["s_d"]
        d["req"] = d["use"] / usum

    # ---- D438 (1): buyers. Firm slices O_fb, then the class remainders; G summed per class in v2's class order
    fslices = {f["firm"]: [] for f in firms}                  # firm -> [(class index, O_fb)]
    Ofirm_cls = [np.zeros(n) for _ in cls]
    for f in firms:
        d = fd[f["firm"]]
        bidx = list(range(len(cls))) if f["cls"] == ALL_CLASSES else [cnames.index(f["cls"])]
        if f["china"] is None:                                 # china share = sum O / U0: O_f = req x U0 x sum O / U0 = req x sum O
            obs = {b: d["req"] * (Ob[b] if f["cls"] == ALL_CLASSES else Osum) for b in bidx}
        else:
            Of = d["req"] * U0 * d["china"]
            obs = {b: (Of * np.where(Osum > 0, Ob[b] / np.maximum(Osum, 1e-300), 0.0) if f["cls"] == ALL_CLASSES else Of)
                   for b in bidx}
        for b, o in obs.items():
            fslices[f["firm"]].append((b, o))
            Ofirm_cls[b] = Ofirm_cls[b] + o
    for b in range(len(cls)):                                  # (C): sum_f O_fb <= O_b on every draw
        bad = Ofirm_cls[b] > Ob[b] * (1 + SCOPE_TOL) + 1e-300
        if bad.any():
            _scope_fail(f"{ctx} class {cnames[b]}: sum of named firms' China-origin flow exceeds the class's O "
                        f"(max ratio {float(np.max(Ofirm_cls[b] / np.maximum(Ob[b], 1e-300))):.6g})", bad)
    Orem = [np.maximum(Ob[b] - Ofirm_cls[b], 0.0) for b in range(len(cls))]

    def gross(o, b, appr, delay):
        a_t = np.where(T[None, :] >= delay[:, None], appr[:, None], 0.0)
        g = o[:, None] * Rch[b][:, None] * (1 - a_t)
        if offb[b]:                                            # D383: the class's measure is off
            g = g * 0.0
        if dummy:
            g = g * 0.0
        return g

    g_rem = [gross(Orem[b], b, Ab[b], Db[b]) for b in range(len(cls))]
    g_firm = {}                                                # firm -> [(b, O_fb, g_fb)]
    for f in firms:
        d = fd[f["firm"]]
        own_dial = f["appr"] is not None or f["delay"] is not None
        g_firm[f["firm"]] = [(b, o, gross(o, b, d["appr"] if f["appr"] is not None else Ab[b],
                                          d["delay"] if f["delay"] is not None else Db[b]) if own_dial else gross(o, b, Ab[b], Db[b]))
                             for b, o in fslices[f["firm"]]]
    G = np.zeros((n, MONTHS))
    for b in range(len(cls)):
        acc = g_rem[b]
        for f in firms:
            for bb, _, g in g_firm[f["firm"]]:
                if bb == b:
                    acc = acc + g
        G += acc
    # ---- block level as v2: rerouting, switching, substitution
    L = np.minimum(Lbar[:, None] * R * G, bound)
    gap1 = G - L
    N = np.zeros((n, MONTHS))
    if spare is not None:
        N = np.clip(np.minimum(spare[:, None] * RN, gap1), 0, None)
        if cq is not None:
            N = np.minimum(N, cq[np.minimum((T // 3).astype(int), len(cq) - 1)][None, :] * Osum[:, None])
    gapN = gap1 - N
    A = A_sched * gapN
    gap2 = gapN - A
    hold = np.zeros((n, MONTHS), bool)
    if "gholz_stockbuilding" in sens:
        hold |= T[None, :] < t_full[:, None]
    if "gholz_stockbuilding_literal" in sens:
        hold |= L > 1e-12
    # ---- D438 (3): stocks per buyer. D438-d (R2): every shortfall is added in place in v2's order (class, stock class, month), so
    # with no firm the block shortfall and the remainder's are v2's to the bit
    S_rel = np.zeros((n, MONTHS))
    short = np.zeros((n, MONTHS))
    short_rem = np.zeros((n, MONTHS))

    def mixture(g, o, outs):                                   # v2's class mixture on one slice (D397 (1): sized on its own O)
        sh_b = np.where(G > 1e-12, g / np.maximum(G, 1e-12), 0.0)
        for k, fc in st["classes"].items():
            w = float(fc["weight"])
            S = covers[k] * o * w
            for t in range(MONTHS):
                need = gap2[:, t] * sh_b[:, t] * w * (1 - cov_tr[:, t])
                rel = np.where(hold[:, t], 0.0, np.minimum(S, need))
                S = S - rel
                S_rel[:, t] += rel
                d = need - rel
                for X in outs:
                    X[:, t] += d

    short_rem_cls = [np.zeros((n, MONTHS)) for _ in cls]
    short_firm = {f["firm"]: np.zeros((n, MONTHS)) for f in firms}
    for b in range(len(cls)):                                  # class order; remainder slice, then the mixture-stock firm slices
        mixture(g_rem[b], Orem[b], (short, short_rem, short_rem_cls[b]))
        for f in firms:
            if f["cover"] is not None:
                continue
            for bb, o, g in g_firm[f["firm"]]:
                if bb == b:
                    mixture(g, o, (short, short_firm[f["firm"]]))
    for f in firms:                                            # own stock: one pool S_f = cover_f x O_f over the firm's slices
        if f["cover"] is None:
            continue
        gf = sum(g for _, _, g in g_firm[f["firm"]])
        Of = sum(o for _, o, _ in g_firm[f["firm"]])
        sh_f = np.where(G > 1e-12, gf / np.maximum(G, 1e-12), 0.0)
        S = fd[f["firm"]]["cover"] * Of
        for t in range(MONTHS):
            need = gap2[:, t] * sh_f[:, t] * (1 - cov_tr[:, t])
            rel = np.where(hold[:, t], 0.0, np.minimum(S, need))
            S = S - rel
            S_rel[:, t] += rel
            d = need - rel
            short_firm[f["firm"]][:, t] += d
            short[:, t] += d
    in_transit = np.where(G > 1e-12, gap2 * cov_tr, gap2)
    S_rel += in_transit
    G0, L0 = G, L
    ident = np.abs(G - (L + N + A + S_rel + short)).max()

    # ---- lines (v2 draws in v2 order)
    loss = {}
    vam = np.array([float(users[j]["va_month"]) for j in names])
    cs = np.array([float(users[j]["cost_share"]) for j in names])
    crit_flag = np.array([bool(users[j].get("critical", False)) for j in names])
    qual = np.array([float(users[j].get("qual_m", 0)) for j in names])
    ess = np.array([bool(users[j].get("essential_chain")) for j in names])
    if "no_double_credit" in sens:
        sigma12 = np.where((A > 1e-12).any(axis=1), sigma6, sigma12)
    line_mode = ld is not None
    qualK = np.repeat(qual[:, None], n, axis=1)
    sig6K = np.repeat(sigma6[None, :], K0, axis=0)
    sig12K = np.repeat(sigma12[None, :], K0, axis=0)
    rq = np.zeros((K0, n, MONTHS))
    if line_mode:
        for k, j in enumerate(names):
            sp = (lines or {}).get(j)
            if sp is None:
                continue
            crit_flag[k] = sp["treat"] != "ces"
            if crit_flag[k]:
                qualK[k] = ld[j]["q"]
            ess[k] = ess[k] or sp["ess"]
            if "s6" in ld[j]:
                sig6K[k], sig12K[k] = ld[j]["s6"], ld[j]["s12"]
                if "no_double_credit" in sens:
                    sig12K[k] = np.where((A > 1e-12).any(axis=1), sig6K[k], sig12K[k])
            if sp["treat"] == "split":
                rq[k] = ld[j]["rq"]
    pb = inp.get("price_branch")
    if "postcut_price_costshare" in sens and price is not None:
        if pb:
            Qa = float(pb["Q_annual"])
            cut_y1 = (G0[:, :12] - L0[:, :12]).sum(axis=1) / max(Qa, 1e-12)
            kap = float(pb.get("kappa_share", np.inf))
            price = price * np.array([stage2(x, float(pb["eS"]), float(pb["eD"]), kap)[0] for x in cut_y1])
            info.append("postcut_price_costshare applied")
        else:
            info.append("postcut_price_costshare not applied (no price_branch)")
    if price is not None:
        cs = np.clip(price[None, :] * U0[None, :] * ujd / np.maximum(tau * vam[:, None] * 1e6, 1e-9), 1e-6, 0.95)
    else:
        cs = np.repeat(cs[:, None], n, axis=1)
    ind_all = None
    if tcc is not None:
        ind_all = np.where(np.asarray(dummy), 0.0, tcc["ind"])
        info.append(f"third_country_components: indirect cut share in months 0-{tcc['months'] - 1}: mean {ind_all.mean():.4g}, "
                    f"q05 {np.percentile(ind_all, 5):.4g}, q95 {np.percentile(ind_all, 95):.4g}")

    # ---- D438 (5): firm lines and remainder lines; the block clock (D438-x; the buyers' clocks are reported only)
    def clock(s):
        has = s > 1e-12
        return np.where(has.any(axis=1), has.argmax(axis=1), MONTHS).astype(float)

    Uk = U0[None, :] * ujd                                     # v2's line use (k, n)
    use_sum = sum(fd[f["firm"]]["use"] for f in firms) if firms else np.zeros(n)   # the firms' use, share of U0
    so_rem = clock(short_rem)                                  # the buyers' own clocks: reported (V2_FIRMS), they time nothing
    # D438-x1: the block clock = the remainder's stock-out, threshold v2's 1e-12 t scaled by the remainder's share of the modelled
    # use (1 - sum req_f; exactly 1 with no firm, so v2's clock to the bit); fallback (remainder never short while a named firm is):
    # the D438-x clock (first month with a block shortfall), counted
    rem_frac = np.clip(1.0 - use_sum / usum, 0.0, 1.0)         # (n,)
    has_rem = short_rem > 1e-12 * rem_frac[:, None]
    so_K = np.where(has_rem.any(axis=1), has_rem.argmax(axis=1), MONTHS).astype(float)
    firm_short = np.zeros(n, bool)
    for f in firms:
        firm_short |= (short_firm[f["firm"]] > 1e-12).any(axis=1)
    fallback = (so_K >= MONTHS) & firm_short
    so_blk = np.where(fallback, clock(short), so_K)            # every line's stage, sigma ramp, window and the allocator
    den_rem = np.maximum(U0 * usum - use_sum * U0, 1e-12)     # the remainder's use over the whole block (the other users too)
    byc = bool(firms) and firms[0]["sector"]["by_construction"]
    if firms:                                                  # D438-j: firms + remainder = the sector's drawn use (bar SUM_BAR)
        s_d = fd[firms[0]["firm"]]["s_d"]
        dev = np.abs(use_sum + fd["__remainder__"] * s_d - s_d) / np.maximum(s_d, 1e-300)
        if dev.max() > SUM_BAR:
            raise AssertionError(f"D438-j {ctx}: |firms + remainder - sector use| / sector use = {dev.max():.3g} > {SUM_BAR:g}")
    meta, kidx, ush_L, va_L, s6_L, s12_L, qual_L, crit_L, sh_L, den_L = [], [], [], [], [], [], [], [], [], []
    vexp_L = []                                                # D438-o (1): the firm's VA EXPOSURE (filled va_share; else = va)
    for f in firms:
        f["_so"] = clock(short_firm[f["firm"]])
        users_f = [r["user"] for r in f["rows"]]
        f["_ujF"] = sum(ujd[names.index(u)] for u in users_f)
    for k, j in enumerate(names):
        ushf, vafirms, vexpf = np.zeros(n), np.zeros(n), np.zeros(n)   # line use as a share of U0 (v2: U0 x ujd)
        for f in firms:
            r = next((r for r in f["rows"] if r["user"] == j), None)
            if r is None:
                continue
            d = fd[f["firm"]]
            split = r["split"] if r["split"] is not None else ujd[k] / np.maximum(f["_ujF"], 1e-300)
            ush = d["use"] * split
            # D438-o (1): the loss uses the D438-k valuation (the line's VA share = its use share of the key, so loss = own tonnes
            # short x the key's value per tonne); a filled va_share is the firm's VA EXPOSURE, printed beside the loss, never used
            va = np.where(ujd[k] > 0, ush / np.maximum(ujd[k], 1e-300), 0.0)
            vexp = np.full(n, r["va"]) if r["va"] is not None else va
            ushf, vafirms, vexpf = ushf + ush, vafirms + va, vexpf + vexp
            s6, s12 = (d["s6"][j], d["s12"][j]) if r["s6"] is not None else (sig6K[k], sig12K[k])
            if r["s6"] is not None and "no_double_credit" in sens:
                s12 = np.where((A > 1e-12).any(axis=1), s6, s12)
            meta.append(dict(firm=f["firm"], user=j, licence_class=f["cls"], grade=r["grade"], buyer="firm", va_exposure=r["va"]))
            kidx.append(k)
            ush_L.append(ush)
            va_L.append(va)
            vexp_L.append(vexp)
            s6_L.append(s6)
            s12_L.append(s12)
            qual_L.append(np.full(n, r["qual"]) if r["qual"] is not None else qualK[k])
            crit_L.append((r["qual"] > 0) if r["qual"] is not None else bool(crit_flag[k]))
            sh_L.append(short_firm[f["firm"]])
            den_L.append(np.maximum(d["use"] * U0, 1e-12))
        bad = ushf > ujd[k] * (1 + SCOPE_TOL) + 1e-300
        if bad.any() and byc:                                  # D438-j (2): true by construction; a breach is an engine error
            raise AssertionError(f"D438-j {ctx} line {j}: named firms' use exceeds the line's use (by construction it cannot; "
                                 f"max ratio {float(np.max(ushf / np.maximum(ujd[k], 1e-300))):.17g})")
        if bad.any():                                          # a firm's own split or a subset of the sector's lines: (C) stop
            _scope_fail(f"{ctx} line {j}: named firms' use exceeds the line's use", bad)
        bad = vexpf > 1 + SCOPE_TOL                            # (C): the firms' VA exposures (filled va_share) sum above 1
        if bad.any():
            _scope_fail(f"{ctx} line {j}: named firms' value-added shares sum above 1", bad)
        meta.append(dict(firm=REMAINDER, user=j, licence_class="", grade="", buyer="remainder"))
        kidx.append(k)
        ush_L.append(np.maximum(ujd[k] - ushf, 0.0))
        va_L.append(np.maximum(1.0 - vafirms, 0.0))
        vexp_L.append(np.maximum(1.0 - vexpf, 0.0))
        s6_L.append(sig6K[k])
        s12_L.append(sig12K[k])
        qual_L.append(qualK[k])
        crit_L.append(bool(crit_flag[k]))
        sh_L.append(short_rem)
        den_L.append(den_rem)
    kidx = np.array(kidx)
    if window_cap:                                             # D438-x5: each firm line's own buyer clock (remainder lines unused)
        _sof = {f["firm"]: f["_so"] for f in firms}
        so_L = np.stack([_sof[m_["firm"]] if m_["buyer"] == "firm" else so_rem for m_ in meta])   # (K, n)
        isf_L = np.array([m_["buyer"] == "firm" for m_ in meta])
    ush_L, va_L, s6_L, s12_L, qual_L = map(np.stack, (ush_L, va_L, s6_L, s12_L, qual_L))   # (K, n)
    U_L = U0[None, :] * ush_L                                  # line use, t / month (no firm: v2's U0 x ujd to the bit)
    crit_L = np.array(crit_L)
    sh_L, den_L = np.stack(sh_L), np.stack(den_L)             # (K, n, T), (K, n)
    tau_L, vam_L, ess_L, rq_L = tau[kidx], vam[kidx], ess[kidx], rq[kidx]
    vexp_L = np.stack(vexp_L)
    # D438-d (6) / D438-o (1): a line's cost share = the key's x (its use share of the key) / (its value-added share). Under D438-o
    # every line's VA share IS its use share (the D438-k valuation), so the ratio is 1 by definition and is set exactly (no rounding
    # ulp enters v2's ces_loss near zero loss); the clip [1e-6, 0.95] is then a no-op on the lines. D438-o (3): the clip (here and in
    # the mixed-clock stage-2 cost share cs2 below) is gated: sum_L cs_L x va_L = the key's cost share per key and draw, and
    # cs2 x VA2 = cs x U2 / Uk per key, draw, month and variant (bar CLIP_BAR relative); a failure stops the run (exit 3).
    cs_L = cs[kidx]
    K = len(kidx)
    members = [np.flatnonzero(kidx == k) for k in range(K0)]
    Utot = Uk.sum(axis=0)
    cl = dict(line_max_rel=0.0, line_va_sum_max_dev=0.0, stage2_max_rel=0.0, stage2_clipped=0, stage2_mixed=0, passed=True)
    for k in range(K0):                                        # line level: sum_L cs_L x va_L = cs_key (per draw)
        m_ = members[k]
        tgt = cs[k]
        dv = np.abs((cs_L[m_] * va_L[m_]).sum(axis=0) - tgt) / np.maximum(np.abs(tgt), 1e-300)
        cl["line_max_rel"] = max(cl["line_max_rel"], float(dv.max()))
        cl["line_va_sum_max_dev"] = max(cl["line_va_sum_max_dev"], float(np.abs(va_L[m_].sum(axis=0) - 1.0).max()))
    cl["passed"] = cl["line_max_rel"] <= CLIP_BAR
    tonne = {}                                                 # D438-d (2): per variant, the tonne gate
    for vname, Tc in TC_VARIANTS.items():
        by_line = np.zeros((K, n, MONTHS))
        by_line_ces = np.zeros((K, n, MONTHS))
        miss = np.zeros((K, n, MONTHS))
        stage_s1 = np.zeros((K, n, MONTHS), bool) if keep_stage else None
        tg = dict(max_abs=0.0, max_rel=0.0, passed=True, mixed_draw_months=0)
        for t in range(MONTHS):
            sh = short[:, t]
            relb = t - so_blk                                  # D438-x: the BLOCK clock for every line (waterfall_v2's rel = t - so)
            rel = np.broadcast_to(relb[None, :], (K, n))       # (K, n): months since the block's stock-out, every line
            stage1 = rel < Tc                                  # every line of the block in the same stage this month
            if window_cap:                                     # D438-x5: the window cap (a firm line also while it holds own stock)
                stage1 = stage1 | (isf_L[:, None] & (t < so_L))
            s2 = ~stage1
            # stage 1: each buyer's lines bear its own shortfall fraction (base, before the split / indirect adjustments)
            fp_base = np.clip(sh_L[:, :, t] / den_L, 0, 1)
            charged1 = np.where(stage1, fp_base * U_L, 0.0).sum(axis=0)
            sh2 = np.maximum(sh - charged1, 0.0)               # D438-d (2): stage 2 shares the block shortfall net of stage 1
            #                                                    (D438-x: no mixed month, so sh2 = sh in every stage-2 month)
            # stage 2 (D438-d (1)): v2's allocator over the user keys (v2's own sigma, windows and block clock), each key's use =
            # its stage-2 lines' use (all of the key's use when every line is in stage 2: v2's exactly), then the key's cut share
            # to every stage-2 line of the key (pro rata to use: the same fraction)
            ramp_b = np.clip((relb - 6) / 6, 0, 1)
            sig_tb = sigma6 + (sigma12 - sigma6) * ramp_b
            sig_tK = sig6K + (sig12K - sig6K) * ramp_b[None, :] if line_mode else None
            win_all = np.stack([crit_flag[k] & (relb >= 0) & (relb <= qualK[k]) for k in range(K0)])
            sig_alloc, leon_alloc = alloc_sigma_leon(sig_tb, sig_tK, win_all)
            all2 = np.stack([s2[m_].all(axis=0) for m_ in members])
            U2 = np.where(all2, Uk, np.stack([(U_L[m_] * s2[m_]).sum(axis=0) for m_ in members]))
            VA2 = np.where(all2, 1.0, np.stack([(va_L[m_] * s2[m_]).sum(axis=0) for m_ in members]))
            sc2 = np.where(Uk > 0, U2 / np.where(Uk > 0, Uk, 1.0), 1.0) / np.where(VA2 > 0, VA2, 1.0)
            raw2 = cs * np.where(VA2 > 0, sc2, 1.0)
            cs2 = np.where(all2, cs, np.clip(raw2, 1e-6, 0.95))
            mixed2 = ~all2 & (U2 > 0)                          # D438-o (3): the stage-2 clip gate (cost conserved per key)
            if mixed2.any():
                tgt2 = cs * U2 / np.where(Uk > 0, Uk, 1.0)
                dv2 = np.where(mixed2, np.abs(cs2 * VA2 - tgt2) / np.maximum(np.abs(tgt2), 1e-300), 0.0)
                cl["stage2_max_rel"] = max(cl["stage2_max_rel"], float(dv2.max()))
                cl["stage2_clipped"] += int((mixed2 & (cs2 != raw2)).sum())
                cl["stage2_mixed"] += int(mixed2.sum())
                cl["passed"] = cl["passed"] and bool((dv2 <= CLIP_BAR).all())
            frac_val = stage2_allocation(sh2, U2, tau * vam[:, None] * VA2, cs2, sig_alloc, leon_alloc)
            fv_base = frac_val[kidx]
            # the tonne gate: tonnes charged to lines vs the block shortfall (bar 1e-9 relative + v2's own 1e-12 t allocator floor)
            charged = np.where(stage1, fp_base, fv_base) * U_L
            target = np.minimum(sh, Utot)
            dif = np.abs(charged.sum(axis=0) - target)
            tg["max_abs"] = max(tg["max_abs"], float(dif.max()))
            tg["max_rel"] = max(tg["max_rel"], float((dif / np.maximum(target, 1e-300)).max()))
            tg["passed"] = tg["passed"] and bool((dif <= 1e-9 * target + 1e-12).all())
            tg["mixed_draw_months"] += int((stage1.any(axis=0) & s2.any(axis=0)).sum())
            # valuation per line: its own sigma path and window. D438-x: the clock is the block's in both stages (D438-o (2) had a
            # stage-1 line on its buyer's clock); rel_v = rel = relb
            fp, fv = fp_base, fv_base
            if ind_all is not None and t < tcc["months"]:
                fp, fv = np.minimum(fp + ind_all[None, :], 1.0), np.minimum(fv + ind_all[None, :], 1.0)
            fp, fv = fp * (1 - rq_L[:, :, t]), fv * (1 - rq_L[:, :, t])
            rel_v = rel
            ramp_w = np.clip((rel_v - 6) / 6, 0, 1)
            sig_t = s6_L + (s12_L - s6_L) * ramp_w
            win = crit_L[:, None] & (rel_v >= 0) & (rel_v <= qual_L)
            sg = np.where(win, 0.0, sig_t)
            lf = np.where(stage1, tau_L * ces_loss(fp.copy(), cs_L, sg), tau_L * ces_loss(fv.copy(), cs_L, sg))
            fr = np.where(stage1, fp, fv)
            by_line[:, :, t] = lf * vam_L[:, None] * va_L
            by_line_ces[:, :, t] = tau_L * ces_loss(fr.copy(), cs_L, sig_t) * vam_L[:, None] * va_L
            miss[:, :, t] = fr * U0[None, :] * ush_L          # v2's order: (fr x U0) x use share
            if keep_stage:
                stage_s1[:, :, t] = stage1
        tonne[vname] = tg
        capped = np.where(ess_L[:, None, None], by_line, np.minimum(by_line, by_line_ces))
        agg = lambda X: np.stack([X[m_].sum(axis=0) for m_ in members])   # noqa: E731  per v2 user key
        by_user, cap_user, miss_user = agg(by_line), agg(capped), agg(miss)
        va_y1 = by_user[:, :, :12].sum(axis=2)
        miss_y1 = miss_user[:, :, :12].sum(axis=2)
        mult = va_y1 * 1e6 / np.maximum(miss_y1 * price[None, :], 1e-9) if price is not None else np.full_like(va_y1, np.nan)
        excl = (by_user[:, :, :12].sum(axis=2) - cap_user[:, :, :12].sum(axis=2)) > 1e-9
        direct = by_user.sum(axis=0)
        headline = cap_user.sum(axis=0)
        loss[vname] = dict(direct=direct, headline=headline, excluded=direct - headline, with_propagation=direct * prop[:, None],
                           headline_with_propagation=headline * prop[:, None],
                           by_user={names[k]: by_user[k] for k in range(K0)},
                           by_user_headline={names[k]: cap_user[k] for k in range(K0)},
                           mult={names[k]: mult[k] for k in range(K0)},
                           excl_share={names[k]: float(excl[k].mean()) for k in range(K0)},
                           price_applied=price is not None, by_line=by_line, by_line_headline=capped,
                           **({"miss_line": miss, "stage1_line": stage_s1} if keep_stage else {}))
    # ---- the price branch (unchanged, block level)
    price = None
    if pb:
        Q = float(pb["Q_annual"])
        r_, np_ = np.zeros(n), np.zeros(n)
        cut = (G0[:, :12] - L0[:, :12]).sum(axis=1) / max(Q, 1e-12)
        eS, eD = float(pb["eS"]), float(pb["eD"])
        kap = float(pb.get("kappa_share", np.inf))
        rbar = None
        if "kappa_ramp" in sens:
            r_m = draw([6, 24], n, srng)
            rbar = np.minimum((np.arange(12)[None, :] + 0.5) / r_m[:, None], 1.0).mean(axis=1)
            info.append(f"kappa_ramp applied (kappa_share {kap}; year-1 ramp mean {rbar.mean():.3f})")
        for i in range(n):
            if rbar is None:
                r_[i], np_[i] = stage2(cut[i], eS, eD, kap)
            else:
                r_free = stage2(cut[i], eS, eD)[0]
                r_[i], np_[i] = stage2(cut[i], eS, eD, rbar[i] * min(kap, r_free ** eS - 1))
        PM = float(pb["PM_musd"])
        price_comp = (r_ - 1) * PM * (1 - np_)
        qty_comp = float(pb["k_musd_per_pp"]) * 100 * np_
        m = draw(pb.get("precaution_m", {"dist": "lognormal", "p05": 0.5, "p95": 3.5}), n, rng)
        price = dict(r=r_, n_prime=np_, price_musd=price_comp, qty_musd=qty_comp,
                     precaution_line_musd=(np.maximum(r_ - 1, 0) * m) * PM * (1 - np_))
    buyers = [dict(buyer="firm", firm=f["firm"], cls=f["cls"], grade=f["grade"],
                   gross=sum(g for _, _, g in g_firm[f["firm"]]), short=short_firm[f["firm"]], so=f["_so"]) for f in firms]
    buyers += [dict(buyer="remainder_class", firm=REMAINDER, cls=cnames[b], grade="", gross=g_rem[b], short=short_rem_cls[b],
                    so=clock(short_rem_cls[b])) for b in range(len(cls))]
    buyers.append(dict(buyer="remainder", firm=REMAINDER, cls="", grade="", gross=sum(g_rem), short=short_rem, so=so_rem))
    phys_gap = float(np.abs(sum(b["short"] for b in buyers if b["buyer"] in ("firm", "remainder_class")) - short).max())
    phys_gap = max(phys_gap, float(np.abs(short_rem - sum(short_rem_cls)).max()))
    def _sec_cols(f):                                          # D438-j: the basis of the fit (ranges and draws: sector shares)
        return dict(basis="sector", sector_lines=";".join(f["sector"]["lines"]), sector_use_central=f["sector"]["s_c"],
                    block_usum=f["sector"]["usum"], per_line_by_construction=f["sector"]["by_construction"])

    fit = [dict(firm=f["firm"], licence_class=f["cls"], grade=f["grade"], range_lo=f["sec_range"][0], range_hi=f["sec_range"][1],
                block_range_lo=f["req"][0], block_range_hi=f["req"][1],
                mean=f["fit"]["mean"], concentration=f["fit"]["conc"], beta_q05=f["fit"]["q05"], beta_q95=f["fit"]["q95"],
                drawn_q05=float(np.percentile(fd[f["firm"]]["sec"], 5)), drawn_q50=float(np.percentile(fd[f["firm"]]["sec"], 50)),
                drawn_q95=float(np.percentile(fd[f["firm"]]["sec"], 95)), objective=f["fit"]["objective"],
                fit_quality=f["fit"]["quality"], grid_edge=f["fit"]["edge"], sum_rule_max_dev=fd["__sumdev__"],
                fitted_concentration=f["fit"]["fitted_conc"], unimodal_floor=f["fit"]["floor"], floor_flag=f["fit"]["floor_flag"],
                input_question=f["input_question"], **_sec_cols(f))
           for f in firms]
    if firms:
        rm = fd["__remainder__"]
        fit.append(dict(firm=REMAINDER, licence_class="", grade="", range_lo=np.nan, range_hi=np.nan, mean=firms[0]["fit"]["remainder_mean"],
                        concentration=firms[0]["fit"]["conc"], beta_q05=np.nan, beta_q95=np.nan,
                        drawn_q05=float(np.percentile(rm, 5)), drawn_q50=float(np.percentile(rm, 50)),
                        drawn_q95=float(np.percentile(rm, 95)), objective=firms[0]["fit"]["objective"], fit_quality="",
                        grid_edge=firms[0]["fit"]["edge"], sum_rule_max_dev=fd["__sumdev__"],
                        fitted_concentration=firms[0]["fit"]["fitted_conc"], unimodal_floor=firms[0]["fit"]["floor"],
                        floor_flag=firms[0]["fit"]["floor_flag"], input_question="", **_sec_cols(firms[0])))
    return dict(Osum=Osum, G=G, L=L, N=N, A=A, S_rel=S_rel, short=short, identity_max=float(ident), loss=loss, price=price, info=info,
                restock=None, firm=dict(meta=meta, kidx=kidx, buyers=buyers, phys_gap=phys_gap, fit=fit, tonne=tonne, va=va_L, U=U_L,
                                          va_exposure=vexp_L, cost_clip=cl, clock_fallback=int(fallback.sum()), cs_line=cs_L, value_per_t=tau * vam[:, None] / np.where(Uk > 0, Uk, np.inf),
                                          Uline=Uk, sector_idx=(firms[0]["sector"]["idx"] if firms else [])))


# ------------------------------------------------------------------------------------------------------------ the run
def build_parser():
    """waterfall_v2's arguments, plus --firms."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("state")
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dummy", action="store_true")
    ap.add_argument("--bound", choices=("none", "all_ces", "all_leontief", "magnets_leontief"), default="none")
    ap.add_argument("--sens", action="append", choices=SENS, default=[])
    ap.add_argument("--off", action="append", default=[])
    ap.add_argument("--fabtool", choices=("D423",), default=None)
    ap.add_argument("--line-sub", default=None)
    ap.add_argument("--line-sigma", default=None)
    ap.add_argument("--line-sigma-map", default=str(SIGMA_D435_MAP))
    ap.add_argument("--unresolved-as", choices=("sub", "nosub"), default=None)
    ap.add_argument("--measure-tags", default=str(MEASURE_TAGS))
    ap.add_argument("--firms", default=None, help="D438: FIRMS.csv (blank / empty: the run is waterfall_v2's, byte-identical)")
    ap.add_argument("--firm-path", action="store_true",
                    help="D438-d (7) (R2): run the adapted firm path even with no firm row (an explicit empty firm set); its v2 files "
                         "must equal waterfall_v2's byte for byte")
    ap.add_argument("--window-cap", action="store_true",
                    help="D438-x5: the window cap (KW, a Tc0 sensitivity; default off). Also env D438_WINDOW_CAP=1")
    ap.add_argument("--save-firm-draws", action="store_true",
                    help="D438-z5 (2): also write V2_FIRM_DRAWS<tag>.npz (per firm x block per-draw loss and tonnes; default off). "
                         "Also env D438_FIRM_DRAWS=1")
    return ap


def _strip_firms(argv):
    out, skip = [], False
    for x in argv:
        if skip:
            skip = False
            continue
        if x == "--firms":
            skip = True
            continue
        if x.startswith("--firms=") or x == "--save-firm-draws":     # D438-z5 (2): no firm file on the v2 path
            continue
        out.append(x)
    return out


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    a = build_parser().parse_args(argv)
    firm_rows = load_firms(a.firms) if a.firms else []
    if not firm_rows and not a.firm_path:                      # D438 (R): the v2 run itself
        print(f"D438: no firm rows ({'no --firms' if not a.firms else a.firms + ' is empty'}); waterfall_v2.main runs unchanged")
        return V.main(_strip_firms([x for x in argv if x != "--firm-path"]))
    try:
        return main_firms(a, firm_rows)
    except FirmScopeError as e:
        print(f"STOP: {e}", file=sys.stderr)
        return 4
    except FirmConflictError as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 5


def main_firms(a, firm_rows) -> int:
    """waterfall_v2.main with firms (copy; v2's draw order, generators, tags and files)."""
    sens = sorted(set(a.sens))
    if "restock" in sens:
        raise SystemExit("D438: --sens restock is not defined for the firm engine (refused)")
    env_wc = window_cap_from_env()
    wc = bool(a.window_cap or env_wc)                          # D438-x5
    wc_src = ("--window-cap" if a.window_cap else "") + (" env D438_WINDOW_CAP=1" if env_wc else "")
    env_fd = firm_draws_from_env()                             # D438-z5 (2)
    save_fd = bool(a.save_firm_draws or env_fd)
    fd_src = " ".join(x for x in ("--save-firm-draws" if a.save_firm_draws else "", "env D438_FIRM_DRAWS=1" if env_fd else "") if x)
    fd_loss, fd_phys = [], []                                  # D438-z5 (2): firm-block loss records, buyer tonne records
    if wc:
        print(f"D438-x5: window cap ON ({wc_src.strip()}): firm lines in stage 1 while t < own stock-out or t - so_block < Tc; "
              "mixed months reported, not gated")
    sens_defaults = yaml.safe_load(open(V.SENS_DEFAULTS)) if "switching_nonchina" in sens else None
    if "china_share" in sens:
        sens_defaults = (sens_defaults or {}) | yaml.safe_load(open(V.SENS_DEFAULTS_D381))
    tcc_spec = yaml.safe_load(open(V.SENS_DEFAULTS_D410)) if "third_country_components" in sens else None
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    st = yaml.safe_load(open(a.state))
    stem = Path(a.state).stem
    off = sorted(set(a.off))
    ft = None
    if a.fabtool:
        from pipeline.retal.fabtool_layer import layer as fabtool_layer
        ft_over, ft_sha = fabtool_layer(a.fabtool, "rc.")
        hit = sorted(f"{c}.{k}" for c, inputs in st["countries"].items() for k in inputs if "tool_parts" in k or "fabtool" in k)
        if hit:
            raise SystemExit(f"--fabtool {a.fabtool}: state inputs {hit} carry tool parts; the layer defines no waterfall mapping for them")
        ft = dict(layer=a.fabtool, sha256=ft_sha, rows=ft_over, applied_to="none: the state has no tool_parts input")
    off_changes = apply_off(st, off, load_measure_tags(a.measure_tags), stem) if off else []
    sector_names = load_sector_names()
    line_sub, line_log = {}, []
    if a.line_sigma and not a.line_sub:
        raise SystemExit("--line-sigma needs --line-sub")
    if a.unresolved_as and not a.line_sub:
        raise SystemExit("--unresolved-as needs --line-sub")
    if a.line_sub:
        if a.bound != "none":
            raise SystemExit("--line-sub is the D435 headline mode; the SPEC 2 bounds (--bound) are run without it")
        line_sub, line_log = load_line_sub(a.line_sub, a.line_sigma, stem, st, a.unresolved_as, a.line_sigma_map)
    if a.bound != "none":
        for inputs in st["countries"].values():
            for key, inp in inputs.items():
                is_mag = ("magnet" in key) or ("dy_tb" in key)
                leon = a.bound == "all_leontief" or (a.bound == "magnets_leontief" and is_mag)
                for u in inp["users"].values():
                    u["critical"] = leon
                    if leon:
                        u["qual_m"] = 24
    firms_by_block, firm_log, refused = resolve_firms(firm_rows, st, stem)
    named = bool(firms_by_block) or bool(refused)              # D438-d (7): with no firm named or refused in this state, V2_CHECKS
    for r_ in refused:                                         # carries no D438 row (the v2 files stay v2's to the byte)
        print(f"D438-j REFUSED {r_['country']}.{r_['input']} ({', '.join(r_['firms'])}): {r_['note']}")
    rng = np.random.default_rng(a.seed)
    srng = np.random.default_rng(a.seed + 7919)
    tcc_ind = tcc_draws(tcc_spec, a.draws, srng)[0] if tcc_spec is not None else None
    lsrng = np.random.default_rng(a.seed + V.LINE_SUB_SEED_OFFSET) if a.line_sub else None
    # D438-k (1): firm-only draws on one generator per block (firm_rng), made in the block loop
    rows, lrows, prows, checks = [], [], [], []
    checks += [dict(country="ALL", input="ALL", check=f"D435 {m}", value=float("nan"), bar="info") for m in line_log]
    if named:
        checks += [dict(country="ALL", input="ALL", check=f"D438 {m}", value=float("nan"), bar="info") for m in firm_log]
    totals = {}
    sec_recs, sec_blocks = [], []
    firm_recs, frows, gates = [], [], []                       # D438
    firm_tot = {}                                              # firm -> {(variant, line, window): (n,)}
    fit_rows = []                                              # D438-b
    tonne_rows = []                                            # D438-d (2)
    clip_rows = []                                             # D438-o (3): the cost-share clip gate per block
    fb_rows = []                                               # D438-x1: the block-clock fallback count per named block
    quality = {}                                               # (country, input, firm) -> fit quality
    flags = {}                                                 # D438-k: (country, input, firm) -> (floor_flag, input_question)
    firm_grade = {}
    for c, inputs in st["countries"].items():
        for name, inp in inputs.items():
            tcc = (dict(ind=tcc_ind, months=int(tcc_spec["months_m"])) if tcc_spec is not None and f"{c}.{name}" in tcc_spec["blocks"]
                   else None)
            firms = [dict(f) for f in firms_by_block.get((c, name), [])]
            frng = firm_rng(a.seed, c, name)                   # D438-k (1): the block's own firm generator
            r = run_input_firms(name, inp, c, a.draws, rng, firms, frng, a.dummy, sens=sens, srng=srng, sens_defaults=sens_defaults,
                                tcc=tcc, window_cap=wc, **({"lines": line_sub.get((c, name), {}), "lsrng": lsrng} if a.line_sub else {}))
            idn = "identity G = L + N + A + S_rel + Short" if "switching_nonchina" in sens else "identity G = L + A + S_rel + Short"
            checks.append(dict(country=c, input=name, check=idn, value=r["identity_max"], bar="< 1e-6"))
            for msg in r["info"]:
                checks.append(dict(country=c, input=name, check=f"{'D381' if msg.startswith(('china_share', 'kappa_ramp')) else 'D410' if msg.startswith('third_country') else 'D380'} {msg}", value=float("nan"), bar="info"))
            steps = [("gross", r["G"]), ("after_rerouting", r["G"] - r["L"])]
            if "switching_nonchina" in sens:
                steps.append(("after_switching", r["G"] - r["L"] - r["N"]))
            steps += [("after_substitution", r["G"] - r["L"] - r["N"] - r["A"]), ("after_stocks", r["short"])]
            for step, X in steps:
                for h, sl in (("months_0_3", slice(0, 3)), ("months_0_6", slice(0, 6)), ("year_1", slice(0, 12)), ("year_2", slice(12, 24))):
                    rows.append(dict(country=c, input=name, step=step, window=h, unit="t", **q(X[:, sl].sum(axis=1))))
            bt, ut = {}, {}
            for vname, L in r["loss"].items():
                for ln, src in (("direct", "by_user"), ("headline", "by_user_headline")):
                    for w, sl in SECTOR_WINDOWS:
                        bt[(vname, ln, w)] = L[ln][:, sl].sum(axis=1)
                        for j, X in L[src].items():
                            ut.setdefault(j, {})[(vname, ln, w)] = X[:, sl].sum(axis=1)
            sec_blocks.append((c, name, bt))
            sec_recs += [(c, name, j, d) for j, d in ut.items()]
            # ---- D438: firm lines (per draw), the (A) gate per block, V2_FIRMS rows
            fm = r["firm"]
            for vname_, tg in fm["tonne"].items():
                tonne_rows.append(dict(country=c, input=name, variant=vname_, **tg))
            clip_rows.append(dict(country=c, input=name, **fm["cost_clip"]))
            if (c, name) in firms_by_block:
                fb_rows.append(dict(country=c, input=name, draws=fm["clock_fallback"]))
            for fr_ in fm["fit"]:
                quality[(c, name, fr_["firm"])] = fr_["fit_quality"]
                flags[(c, name, fr_["firm"])] = (fr_["floor_flag"], fr_["input_question"])
                fit_rows.append(dict(country=c, input=name, **fr_))
                frows.append(dict(level="fit", firm=fr_["firm"], country=c, input=name, user="ALL", sector="ALL",
                                  licence_class=fr_["licence_class"], variant="-", line="req_share", window="-", grade=fr_["grade"],
                                  **{k: fr_[k] for k in ("range_lo", "range_hi", "concentration", "beta_q05", "beta_q95", "drawn_q05",
                                                         "drawn_q50", "drawn_q95", "sum_rule_max_dev", "fit_quality",
                                                         "grid_edge", "basis", "sector_lines", "sector_use_central",
                                                         "block_range_lo", "block_range_hi", "fitted_concentration",
                                                         "unimodal_floor", "floor_flag", "input_question") if k in fr_},
                                  mean=fr_["mean"]))
            fl = {}
            for vname, L in r["loss"].items():
                for ln, src in (("direct", "by_line"), ("headline", "by_line_headline")):
                    for w, sl in (("months_0_6", slice(0, 6)),) + SECTOR_WINDOWS:
                        X = L[src][:, :, sl].sum(axis=2)       # (K, n)
                        for li in range(len(fm["meta"])):
                            fl.setdefault(li, {})[(vname, ln, w)] = X[li]
                        if w != "months_0_6":
                            gates.append(dict(country=c, input=name, variant=vname, line=f"{ln}_va_musd", window=w,
                                              level="block: firm + remainder lines - block total",
                                              max_abs_diff=float(np.abs(X.sum(axis=0) - bt[(vname, ln, w)]).max())))
                            uk = np.stack([ut[j][(vname, ln, w)] for j in ut])
                            gates.append(dict(country=c, input=name, variant=vname, line=f"{ln}_va_musd", window=w,
                                              level="block: firm + remainder lines - user lines",
                                              max_abs_diff=float(np.abs(X.sum(axis=0) - uk.sum(axis=0)).max())))
            gates.append(dict(country=c, input=name, variant="-", line="shortfall_t", window="months_0_23",
                              level="block: firm + remainder class shortfall - block shortfall", max_abs_diff=fm["phys_gap"]))
            for li, mt in enumerate(fm["meta"]):
                firm_recs.append((c, name, mt, fl[li]))
                for key, x in fl[li].items():
                    v, ln, w = key
                    frows.append(dict(level="firm_line" if mt["buyer"] == "firm" else "remainder_line", firm=mt["firm"], country=c,
                                      input=name, user=mt["user"], sector=sector_names.get(mt["user"], ""),
                                      licence_class=mt["licence_class"], variant=v, line=f"{ln}_va_musd", window=w,
                                      grade=mt["grade"], fit_quality=quality.get((c, name, mt["firm"]), ""),
                                      floor_flag=flags.get((c, name, mt["firm"]), ("", ""))[0] if mt["buyer"] == "firm" else "",
                                      input_question=flags.get((c, name, mt["firm"]), ("", ""))[1] if mt["buyer"] == "firm" else "",
                                      **({"va_exposure": mt["va_exposure"]} if mt.get("va_exposure") is not None else {}),
                                      **q(x)))
            for f in sorted({mt["firm"] for mt in fm["meta"] if mt["buyer"] == "firm"}):
                lis = [li for li, mt in enumerate(fm["meta"]) if mt["firm"] == f]
                g = max(fm["meta"][li]["grade"] for li in lis)
                firm_grade[f] = max(firm_grade.get(f, "A"), g)
                for key in fl[lis[0]]:
                    v, ln, w = key
                    x = sum(fl[li][key] for li in lis)
                    firm_tot.setdefault(f, {}).setdefault(key, np.zeros(a.draws))
                    firm_tot[f][key] = firm_tot[f][key] + x
                    frows.append(dict(level="firm_block", firm=f, country=c, input=name, user="ALL", sector="ALL",
                                      licence_class=fm["meta"][lis[0]]["licence_class"], variant=v, line=f"{ln}_va_musd", window=w,
                                      grade=g, fit_quality=quality.get((c, name, f), ""),
                                      floor_flag=flags.get((c, name, f), ("", ""))[0],
                                      input_question=flags.get((c, name, f), ("", ""))[1], **q(x)))
            if save_fd and (c, name) in firms_by_block:       # D438-z5 (2): as V2_FIRMS firm_block (same sums), plus the remainder
                for f in list(dict.fromkeys(mt["firm"] for mt in fm["meta"])):
                    lis = [li for li, mt in enumerate(fm["meta"]) if mt["firm"] == f]
                    fd_loss.append((c, name, f, fm["meta"][lis[0]]["buyer"], {key: sum(fl[li][key] for li in lis) for key in fl[lis[0]]}))
                for b in fm["buyers"]:
                    d_ = {(item, h): X[:, sl].sum(axis=1) for item, X in (("gross_t", b["gross"]), ("shortfall_t", b["short"]))
                          for h, sl in (("months_0_6", slice(0, 6)), ("year_1", slice(0, 12)), ("year_2", slice(12, 24)))}
                    fd_phys.append((c, name, b["firm"], b["buyer"], b["cls"], d_ | {("stockout_month", ""): np.asarray(b["so"])}))
            for b in fm["buyers"]:
                lvl = {"firm": "firm_physical", "remainder_class": "remainder_class_physical", "remainder": "remainder_physical"}[b["buyer"]]
                for item, X in (("gross_t", b["gross"]), ("shortfall_t", b["short"])):
                    for h, sl in (("months_0_6", slice(0, 6)), ("year_1", slice(0, 12)), ("year_2", slice(12, 24))):
                        frows.append(dict(level=lvl, firm=b["firm"], country=c, input=name, user="ALL", sector="ALL",
                                          licence_class=b["cls"], variant="-", line=item, window=h, grade=b["grade"],
                                          **q(X[:, sl].sum(axis=1))))
                frows.append(dict(level=lvl, firm=b["firm"], country=c, input=name, user="ALL", sector="ALL", licence_class=b["cls"],
                                  variant="-", line="stockout_month", window="months_0_23", grade=b["grade"], **q(b["so"])))
            for vname, L in r["loss"].items():
                for ln in ("direct", "headline", "excluded", "with_propagation", "headline_with_propagation"):
                    for w, sl in (("year_1", slice(0, 12)), ("year_2", slice(12, 24))):
                        totals.setdefault((vname, ln, w), np.zeros(a.draws))
                        totals[(vname, ln, w)] += L[ln][:, sl].sum(axis=1)
                for h, sl in (("months_0_6", slice(0, 6)), ("year_1", slice(0, 12)), ("year_2", slice(12, 24))):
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
    # ---- D438 (A): country and ALL levels (firm + remainder lines against the block sums and the totals)
    for (v, ln, w), tot in totals.items():
        if ln not in ("direct", "headline"):
            continue
        key = (v, ln, w)
        X = np.stack([d[key] for _, _, _, d in firm_recs], axis=1) if firm_recs else np.zeros((a.draws, 0))
        lc = np.array([cc for cc, _, _, _ in firm_recs])
        for cc in sorted(set(lc)):
            bsum = sum(bt_[key] for c_, _, bt_ in sec_blocks if c_ == cc)
            gates.append(dict(country=cc, input="ALL", variant=v, line=f"{ln}_va_musd", window=w,
                              level="country: firm + remainder lines - sum of blocks",
                              max_abs_diff=float(np.abs(X[:, lc == cc].sum(axis=1) - bsum).max())))
        gates.append(dict(country="ALL", input="ALL", variant=v, line=f"{ln}_va_musd", window=w, level="all: firm + remainder lines - total",
                          max_abs_diff=float(np.abs(X.sum(axis=1) - tot).max())))
    order = {"covered": 0, "partly": 1, "poor": 2}

    def worst_q(f):                                            # a firm total carries the worst fit quality of its blocks
        qs = [v for (_, _, ff), v in quality.items() if ff == f and v]
        return max(qs, key=order.get) if qs else ""

    def flag_blocks(f, i):                                     # D438-k: a firm total names the blocks carrying a flag
        return "; ".join(f"{c_}.{n_}: {v[i]}" for (c_, n_, ff), v in sorted(flags.items()) if ff == f and v[i])

    for f, d in sorted(firm_tot.items()):
        for (v, ln, w), x in d.items():
            frows.append(dict(level="firm_total", firm=f, country="ALL", input="ALL", user="ALL", sector="ALL", licence_class="",
                              variant=v, line=f"{ln}_va_musd", window=w, grade=firm_grade[f], fit_quality=worst_q(f),
                              floor_flag=flag_blocks(f, 0), input_question=flag_blocks(f, 1), **q(x)))
    gate_max = max((g["max_abs_diff"] for g in gates), default=0.0)
    tonne_ok = all(t_["passed"] for t_ in tonne_rows)
    tonne_rel = max((t_["max_rel"] for t_ in tonne_rows), default=0.0)
    clip_ok = all(r_["passed"] for r_ in clip_rows)             # D438-o (3)
    clip_max = max((max(r_["line_max_rel"], r_["stage2_max_rel"]) for r_ in clip_rows), default=0.0)
    clip_n = sum(r_["stage2_clipped"] for r_ in clip_rows)
    gate_ok = gate_max < GATE_BAR and tonne_ok and clip_ok
    mixed_tot = sum(int(t_["mixed_draw_months"]) for t_ in tonne_rows)   # D438-x5: reported (0 by construction with the cap off)
    if named:
        checks.append(dict(country="ALL", input="ALL", check="D438 (A) additivity: max |firm + remainder - block / country / total| "
                           "(V2_FIRMS level=gate rows)", value=gate_max, bar=f"< {GATE_BAR:g}"))
        for t_ in tonne_rows:
            checks.append(dict(country=t_["country"], input=t_["input"], check=f"D438-d (2) tonne gate {t_['variant']}: max relative "
                               f"|tonnes charged to lines - block shortfall| per draw and month (mixed-clock draw-months "
                               f"{t_['mixed_draw_months']}; {'pass' if t_['passed'] else 'FAIL'})", value=t_["max_rel"],
                               bar="<= 1e-9 relative + 1e-12 t"))
        for r_ in clip_rows:
            if (r_["country"], r_["input"]) in firms_by_block:
                checks.append(dict(country=r_["country"], input=r_["input"], check=f"D438-o (3) cost-share clip gate: max relative "
                                   f"|sum cs_L x va_L - key cost share| per key x draw ({r_['line_max_rel']:.3g}) and |cs2 x VA2 - "
                                   f"cs x U2 / Uk| per key x draw x month x variant in mixed-clock months ({r_['stage2_mixed']} "
                                   f"key-draw-months; clip bound on {r_['stage2_clipped']}); {'pass' if r_['passed'] else 'FAIL'}",
                                   value=max(r_["line_max_rel"], r_["stage2_max_rel"]), bar=f"<= {CLIP_BAR:g} relative"))
        if wc:                                                 # D438-x5: mixed months reported, not gated (only when ON)
            checks.append(dict(country="ALL", input="ALL", check="D438-x5 window cap ON: mixed stage-1 / stage-2 draw-months "
                               "(all blocks and variants; reported, not gated)", value=float(mixed_tot), bar="info"))
        for (c_, i_, f_), (fl_, iq_) in sorted(flags.items()):
            if fl_:
                checks.append(dict(country=c_, input=i_, check=f"D438-k (2) {f_}: {fl_}", value=float("nan"), bar="info"))
            if iq_:
                checks.append(dict(country=c_, input=i_, check=f"D438-k (3) {f_}: {iq_} (input question for Quinn)",
                                   value=float("nan"), bar="info"))
        for r_ in refused:
            checks.append(dict(country=r_["country"], input=r_["input"], check=f"D438-j REFUSED (firms {', '.join(r_['firms'])} "
                               f"stay in the remainder; value = firm need at the midpoints / the sector's central use): {r_['note']}",
                               value=r_["need_over_sector_use"], bar="< 1 (and every firm's sector-relative low end <= 1)"))
    for t_ in tonne_rows:
        frows.append(dict(level="tonne_gate", firm="", country=t_["country"], input=t_["input"], user="", sector="", licence_class="",
                          variant=t_["variant"], line="shortfall_t", window="each draw x month", grade="", max_abs_diff=t_["max_abs"],
                          max_rel=t_["max_rel"], mixed_draw_months=t_["mixed_draw_months"], bar="<= 1e-9 relative + 1e-12 t",
                          **{"pass": t_["passed"]}))
    for r_ in clip_rows:                                       # D438-o (3)
        if (r_["country"], r_["input"]) in firms_by_block:
            frows.append(dict(level="cost_clip_gate", firm="", country=r_["country"], input=r_["input"], user="", sector="",
                              licence_class="", variant="all", line="cost_share", window="each key x draw (x month)", grade="",
                              max_rel=max(r_["line_max_rel"], r_["stage2_max_rel"]), line_max_rel=r_["line_max_rel"],
                              line_va_sum_max_dev=r_["line_va_sum_max_dev"], stage2_max_rel=r_["stage2_max_rel"],
                              stage2_mixed=r_["stage2_mixed"], stage2_clipped=r_["stage2_clipped"], bar=f"<= {CLIP_BAR:g} relative",
                              **{"pass": r_["passed"]}))
    for r_ in fb_rows:                                         # D438-x1: draws on the fallback clock (existing columns only)
        frows.append(dict(level="clock_fallback", firm="", country=r_["country"], input=r_["input"], user="", sector="",
                          licence_class="", variant="all", line="block_clock", window="draws", grade="", value=r_["draws"],
                          bar="reported: draws where the remainder is never short while a named firm is (the D438-x clock used)"))
    for r_ in refused:
        frows.append(dict(level="refused_block", firm=", ".join(r_["firms"]), country=r_["country"], input=r_["input"],
                          user=";".join(r_["sector_lines"]), sector="", licence_class="", variant="-", line="-", window="-", grade="",
                          check=r_["note"], firm_need_mid=r_["firm_need_mid"], sector_use_central=r_["sector_use_central"],
                          need_over_sector_use=r_["need_over_sector_use"]))
    for g in gates:
        frows.append(dict(level="gate", firm="", country=g["country"], input=g["input"], user="", sector="", check=g["level"],
                          licence_class="", variant=g["variant"], line=g["line"], window=g["window"], grade="",
                          max_abs_diff=g["max_abs_diff"], bar=f"< {GATE_BAR:g}", **{"pass": g["max_abs_diff"] < GATE_BAR}))
    tag = ("_DUMMY" if a.dummy else "") + ("" if a.bound == "none" else f"_{a.bound.upper()}") + "".join(f"_SENS-{x}" for x in sens)
    _off = "".join(f"_OFF-{x}" for x in off)
    if len(_off) > 150:
        _off = "_OFF-h" + hashlib.sha1(",".join(sorted(off)).encode()).hexdigest()[:10]
    tag += _off
    if a.line_sub:
        tag += "_LINESUB" + (f"-{a.unresolved_as}" if a.unresolved_as else "")
    pd.DataFrame(rows).to_csv(out / f"V2_STEPS{tag}.csv", index=False, float_format="%.6g")
    for (vname, ln, w), x in totals.items():
        lrows.append(dict(country="ALL", input="ALL", variant=vname, line=f"{ln}_musd" if "propagation" in ln else f"{ln}_va_musd",
                          window=w, **q(x)))
    pd.DataFrame(lrows).to_csv(out / f"V2_LOSSES{tag}.csv", index=False, float_format="%.6g")
    pd.DataFrame(prows).to_csv(out / f"V2_PRICE_BRANCH{tag}.csv", index=False, float_format="%.6g")
    C = pd.DataFrame(checks)
    C.to_csv(out / f"V2_CHECKS{tag}.csv", index=False)
    sec_gate = write_sectors(out, tag, sec_recs, sec_blocks, totals, a.draws, sector_names)
    # D438: the firm-resolution arrays, added to the v2 .npz
    npz = out / f"V2_SECTORS_DRAWS{tag}.npz"
    with np.load(npz) as z:
        arrs = {k: z[k] for k in z.files}
    bidx = {(c_, i_): k for k, (c_, i_, _) in enumerate(sec_blocks)}
    arrs |= {"firmline_firm": np.array([m["firm"] for _, _, m, _ in firm_recs]),
             "firmline_country": np.array([c_ for c_, _, _, _ in firm_recs]),
             "firmline_input": np.array([i_ for _, i_, _, _ in firm_recs]),
             "firmline_user": np.array([m["user"] for _, _, m, _ in firm_recs]),
             "firmline_sector": np.array([sector_names[m["user"]] for _, _, m, _ in firm_recs]),
             "firmline_block": np.array([bidx[(c_, i_)] for c_, i_, _, _ in firm_recs], dtype=int),
             "firmline_licence_class": np.array([m["licence_class"] for _, _, m, _ in firm_recs]),
             "firmline_grade": np.array([m["grade"] for _, _, m, _ in firm_recs])}
    for key in (firm_recs[0][3] if firm_recs else {}):
        v, ln, w = key
        if w != "months_0_6":
            arrs[f"firmline/{v}/{ln}/{w}"] = np.stack([d[key] for _, _, _, d in firm_recs], axis=1)
    np.savez_compressed(npz, **arrs)
    fd_man = {}
    if save_fd:                                                # D438-z5 (2)
        fz = {"case": np.array(tag.lstrip("_") or "HEADLINE"),
              "fb_firm": np.array([r[2] for r in fd_loss]), "fb_country": np.array([r[0] for r in fd_loss]),
              "fb_input": np.array([r[1] for r in fd_loss]), "fb_buyer": np.array([r[3] for r in fd_loss]),
              "fb_block": np.array([bidx[(r[0], r[1])] for r in fd_loss], dtype=int),
              "phys_firm": np.array([r[2] for r in fd_phys]), "phys_country": np.array([r[0] for r in fd_phys]),
              "phys_input": np.array([r[1] for r in fd_phys]), "phys_buyer": np.array([r[3] for r in fd_phys]),
              "phys_class": np.array([r[4] for r in fd_phys])}
        for key in (fd_loss[0][4] if fd_loss else {}):
            fz["loss/" + "/".join(key)] = np.stack([r[4][key] for r in fd_loss], axis=1).astype(np.float64)
        for key in (fd_phys[0][5] if fd_phys else {}):
            fz["phys/" + "/".join(k for k in key if k)] = np.stack([r[5][key] for r in fd_phys], axis=1).astype(np.float64)
        fdf = out / f"V2_FIRM_DRAWS{tag}.npz"
        np.savez_compressed(fdf, **fz)
        fd_man = {"firm_draws": dict(on=True, source=fd_src, file=fdf.name, dtype="float64", firm_blocks=len(fd_loss),
                                     buyers=len(fd_phys), draws=a.draws, bytes=fdf.stat().st_size,
                                     arrays=sorted(k for k in fz if k.startswith(("loss/", "phys/"))))}
    pd.DataFrame(frows).to_csv(out / f"V2_FIRMS{tag}.csv", index=False, float_format="%.6g")
    pd.DataFrame(fit_rows).to_csv(out / f"V2_FIRMS_FIT{tag}.csv", index=False, float_format="%.8g")   # D438-b (2)
    git = lambda *x: subprocess.run(["git", *x], capture_output=True, text=True).stdout   # noqa: E731
    (out / f"MANIFEST{tag}.json").write_text(json.dumps(dict(
        engine="waterfall_firms (D438)", state=a.state, state_sha256=_sha(a.state), draws=a.draws, seed=a.seed,
        commit=git("rev-parse", "HEAD").strip(), diff_sha256=hashlib.sha256(git("diff", "HEAD").encode()).hexdigest(),
        module_sha256=_sha(__file__), waterfall_v2_sha256=_sha(V.__file__), wall_s=round(time.time() - t0, 1), dummy=a.dummy,
        bound=a.bound, sens=sens, sector_names_sha256=_sha(V.SECTOR_NAMES),
        sens_defaults_sha256=(_sha(V.SENS_DEFAULTS) if "switching_nonchina" in sens else None),
        sens_defaults_d381_sha256=(_sha(V.SENS_DEFAULTS_D381) if "china_share" in sens else None),
        **({"sens_defaults_d410_sha256": _sha(V.SENS_DEFAULTS_D410)} if tcc_spec is not None else {}),
        sector_gate_max_abs_diff=float(sec_gate["max_abs_diff"].max()) if len(sec_gate) else 0.0,
        firms=dict(path=a.firms, sha256=(_sha(a.firms) if a.firms else None), firm_path_forced=a.firm_path,
                   seed_offset=FIRM_SEED_OFFSET,
                   seed_rule="D438-k (1): per block, seed + seed_offset + int(sha256('country.input')[:8], 16)",
                   block_hash={f"{c_}.{i_}": block_hash(c_, i_) for c_, i_ in sorted(firms_by_block)},
                   input_questions=[dict(block=f"{c_}.{i_}", firm=f["firm"], flag=f["input_question"],
                                         sector_lines=f["sector"]["lines"], sector_use_central=f["sector"]["s_c"],
                                         block_usum=f["sector"]["usum"], req_lo_hi=list(f["req"]),
                                         firm_need_lo_hi_share_u0=[f["req"][0] * f["sector"]["usum"], f["req"][1] * f["sector"]["usum"]],
                                         sector_relative_lo_hi=list(f["sec_range"]))
                                    for (c_, i_), fs in sorted(firms_by_block.items()) for f in fs if f["input_question"]],
                   unimodal_floor=[dict(block=f"{c_}.{i_}", fitted_concentration=fs[0]["fit"]["fitted_conc"],
                                        floor=fs[0]["fit"]["floor"], firms=[f["firm"] for f in fs])
                                   for (c_, i_), fs in sorted(firms_by_block.items()) if fs[0]["fit"]["floor_flag"]],
                   rows=len(firm_rows), blocks=sorted(f"{c_}.{i_}" for c_, i_ in firms_by_block),
                   firms=sorted(firm_grade), refused=refused, log=firm_log,
                   d438j_sectors={f"{c_}.{i_}": dict(lines=fs[0]["sector"]["lines"], sector_use_central=fs[0]["sector"]["s_c"],
                                                      block_usum=fs[0]["sector"]["usum"],
                                                      per_line_by_construction=fs[0]["sector"]["by_construction"])
                                  for (c_, i_), fs in sorted(firms_by_block.items())}),
        tonne_gate=dict(max_rel=tonne_rel, passed=bool(tonne_ok), bar="<= 1e-9 relative + 1e-12 t"),
        cost_clip_gate=dict(passed=bool(clip_ok), max_rel=clip_max, stage2_clipped=clip_n, bar=f"<= {CLIP_BAR:g} relative",
                            rule="D438-o (3) / D438-n (2): sum_L cs_L x va_L = the key's cost share per key x draw; in mixed-clock "
                                 "months cs2 x VA2 = cs x U2 / Uk per key x draw x month x variant; a clip that breaks either stops "
                                 "the run (exit 3)",
                            blocks={f"{r_['country']}.{r_['input']}": dict(line_max_rel=r_["line_max_rel"],
                                                                         stage2_max_rel=r_["stage2_max_rel"],
                                                                         stage2_mixed=r_["stage2_mixed"],
                                                                         stage2_clipped=r_["stage2_clipped"], passed=r_["passed"])
                                    for r_ in clip_rows if (r_["country"], r_["input"]) in firms_by_block}),
        window_cap=dict(on=wc, source=wc_src.strip() or "default (off)",
                        rule="D438-x5: ON = a firm line is in stage 1 while t < its own stock-out or t - so_block < Tc (remainder "
                             "lines on the block clock; valuation and the stage-2 allocator on the block clock); OFF = the D438-x1 "
                             "engine (ad0afcd1) byte for byte",
                        mixed_draw_months=mixed_tot, mixed_gate="reported, not gated" if wc else "none (0 by construction)",
                        mixed_by_block={f"{t_['country']}.{t_['input']}/{t_['variant']}": int(t_["mixed_draw_months"])
                                        for t_ in tonne_rows if t_["mixed_draw_months"]}),
        valuation="D438-o: loss = own tonnes short x the key's value per tonne (line VA share = its use share of the key; a filled "
                  "va_share is printed as va_exposure, never used); D438-x / D438-x1: every line valued on the block clock",
        block_clock=dict(rule="D438-x1: the remainder's stock-out (short_rem > 1e-12 x (1 - sum req_f)); fallback where the remainder "
                              "is never short while a named firm is: the D438-x clock (first month with a block shortfall)",
                         fallback_draws={f"{r_['country']}.{r_['input']}": r_["draws"] for r_ in fb_rows},
                         fallback_draws_total=sum(r_["draws"] for r_ in fb_rows)),
        dirichlet=dict(conc_grid="logspace(0, 6, 601); inf only when every range is a point; D438-k (2) floor max 1 / min(m, 1 - m)",
                       sum_bar=SUM_BAR,
                       fit_quality_bars=dict(covered=FIT_COVERED, partly=FIT_PARTLY),
                       sum_rule_max_dev=max((x["sum_rule_max_dev"] for x in fit_rows), default=0.0)),
        additivity_gate_max_abs_diff=gate_max, additivity_gate_pass=bool(gate_ok),
        off=off, measure_tags=(a.measure_tags if off else None),
        measure_tags_sha256=(_sha(a.measure_tags) if off else None), off_changes=off_changes, **({"fabtool": ft} if ft is not None else {}),
        **({"line_sub": dict(path=a.line_sub, sha256=_sha(a.line_sub), sigma_path=a.line_sigma,
                             sigma_sha256=(_sha(a.line_sigma) if a.line_sigma else None),
                             sigma_map=(a.line_sigma_map if a.line_sigma else None),
                             sigma_map_sha256=(_sha(a.line_sigma_map) if a.line_sigma else None),
                             sigma_no_match=[m for m in line_log if m.startswith("SIGMA no match")],
                             unresolved_as=a.unresolved_as, seed_offset=V.LINE_SUB_SEED_OFFSET,
                             generic_q_m=list(V.LINE_SUB_GENERIC_Q_M), generic_q_label=V.LINE_SUB_GENERIC_Q_LABEL,
                             lines=sum(len(v) for v in line_sub.values()))} if a.line_sub else {}), **fd_man), indent=1, default=str))
    print(C.to_string(index=False))
    if a.dummy:
        L = pd.read_csv(out / f"V2_LOSSES{tag}.csv")
        S = pd.read_csv(out / f"V2_STEPS{tag}.csv")
        print("DUMMY max |loss|", float(L[["q95", "mean"]].abs().max().max()), "max |steps|", float(S[["q95", "mean"]].abs().max().max()))
    print("D382 sector gate max |sum - total|", float(sec_gate["max_abs_diff"].max()) if len(sec_gate) else 0.0)
    print(f"D438 (A) additivity gate max |diff| {gate_max:.3g}; D438-d tonne gate max rel {tonne_rel:.3g}; D438-o cost-share clip "
          f"gate max rel {clip_max:.3g} (clip bound on {clip_n}) ({'pass' if gate_ok else 'FAIL'})")
    if not gate_ok:
        print("STOP: a D438 gate failed ((A) additivity, the tonne gate or the D438-o (3) cost-share clip); no firm number may be "
              "reported", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
