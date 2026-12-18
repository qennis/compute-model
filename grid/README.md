# grid/

The results grid (restructure SPEC_v1 §3). `GRID.csv` is a long-format table with one row per cell (every entry × every
cell). Lanes write partial grids, and integration merges them (`merge_grids`; a cell has exactly one producer).

**Headline cell.** The headline is combo `match_s4281+retal_tc`, months `delay_installed` q16, side `relative`. On the canonical
grid run grid-20261218-4b99f683 (registered 18 Dec 2026, run_roles seq 53; commit 4b99f683, the 1.1.0 model: all-chips stock, mirrored US,
smuggling as a share of world volume with the bounded response, H200 Hong Kong stock, drawn remote-access migration) it is a median of
5.1 months (5-95%: 1.0 to 11.9; seeds 1-5 x 2,000). At q28 it is 10.8; China's own delay at q16 is 5.2 (1.3 to 12.0).

The manifest's `headline.why_it_moved` gives the drift step by step (`validation/restructure/waterfall/WATERFALL.csv`;
D-RS-GRID-41, -41a), starting from p6-c9e2eca0895e's 8.20. That 8.20 was a high 1,000-draw median: its code on these draws gives
7.98.

## Columns

The columns, exactly and in this order:

`entry, combo, side, axis, level, line, country, sector, firm, horizon, p05, p50, p95, mean, share_over_1m, share_over_3m, grade, status, run_id, module_sha`

## Rules

`grid/writer.py` holds the rules, and `validate_grid` enforces them.

**Dimensions and lines.**

| Field | Allowed values |
|---|---|
| side | `china`, `west`, `relative` |
| axis | `months`, `compute_pct`, `h100e`, `gw`, `usd` |
| level | `baseline`, `shocked`, `diff` |

- `months`, `compute_pct` and `usd` are `diff` only.
- A built `h100e` or `gw` cell has all three levels: absolute numbers, not only differences.
- **Sign: `diff` = shocked − baseline, per draw.** A loss is negative on the level axes (h100e, gw: fewer H100e or GW than the
  baseline). On months, a delay is positive (the shocked path reaches the baseline's level later).
- **One sign rule per axis.** months: a delay, positive. compute_pct: the percent of compute lost, positive (relative: China loses
  more than the West). h100e, gw: shocked − baseline, a loss negative. usd: the dollars LOST, positive for a loss, a gain negative
  (SPEC_v1 §3a defines the usd lines as losses, "lost H100e × price", "value added lost", and D-RS-A0-04 writes them as diff =
  the loss); a usd cell is therefore not shocked − baseline but its negative where the module states levels.
- **Price bases differ by line** and lines are never summed: replacement_cost at market rent / buy prices (USD, B2's path);
  output_va, gross_output, supplier_va at the v2 engine's VA basis (GDP-deflator restated); toolmaker_revenue and firm_loss at the
  firms' latest fiscal years, 2025 exchange rates; realloc_cost, fade_loss at the rest of China's fleet's drawn fab-gate value
  (the rest's output is the fleet-wear default's single rest output, D-RS-B4A-05);
  idle_stockpile_cost at customs import values; export_revenue at China's FOB unit values. All in USD million.
- `relative` exists for `months` (China − West months), `compute_pct` (100 (1 − (C_china^S/C_china^0)/(C_west^S/C_west^0)))
  and `h100e`. For `h100e` the relative lines are `<line>_ratio` (China ÷ West) and `<line>_gap` (China − West), each at the
  three levels.
- The West core is the default (D-RS-C2-14); `west_core_buildout` is the named variant (the rule before).
  The West h100e lines also include `power_capacity` and `supply_capacity`, the two paths of the West core (lane C2: the core is
  their per-draw minimum), and `powered`, **the core's compute**: min(installed, power_capacity) per draw and quarter (D-RS-GRID-17).
  The West `installed` line is the supply path, chips installed whether powered or not. Power binds in most draws from 2027Q4 on (binding_power_share on the candidate grid: 0.26 at 2027Q1 (supply binds in about three quarters of draws), 0.65 at 2027Q4, 0.84 at 2028Q4, 0.92 at 2030Q4), so `installed`
  runs well above `powered`; read `powered` for the West's compute and `installed` for chip stocks (the CTS comparison uses it). `binding_power_share` is the share of draws in which power binds. It is written with `add_share` from
  per-draw 0/1 indicators at baseline, shocked and diff. Only `mean` is filled: the share, or for diff the change in the share,
  in [-1, 1]. `p05`, `p50` and `p95` are left empty because they mean nothing for a share. A file that gives them is accepted only
  if they are the 0/1 indicator's quantiles.
- `validate_grid(df, library_ids=...)` and `merge_grids(frames, library_ids=...)` check that every entry and combo part is a
  library id or one of the provisional ids `chain_cowos30` and `chain_cowos60` (until A1 adds chain-cut policies). Without
  `library_ids`, ids are not checked, as before.
- The lines for each (side, axis) are in `LINES`. China gw is derived (H100e × facility W per H100e), so its line is
  `installed_power_derived`.
- The `usd` lines are those of §3a (`USD_LINES`), each on its own side, with `country`, `sector` and `firm` where the module has
  them (blank = total). Lines are never summed.

**Horizon.** For months, compute_pct, h100e and gw, the horizon is `q<k>` (k = 4, 8, 12, 16, 28 only) or a calendar quarter
`YYYYQn`. For usd it is a year, `YYYY`. `country`, `sector` and `firm` apply to usd lines only. What q<k> means depends on the axis
(D-RS-GRID-36, kept by D-RS-GRID-43 AN-01): China months and compute_pct at q<k> are k quarters after the cut starts (index cut + k);
every LEVEL cell (h100e, gw; China, West, relative) and the West's months at q<k> are the END of quarter cut + k, k + 1 quarters after
the cut quarter starts. So a q<k> H100e or GW figure is one quarter later than the q<k> months or per cent of the same combo: never
quote them as the same date (on the headline the China installed diff at q8 / q16 / q28 is about 91% / 19% / 9% larger than at
cut + k). Relative months pair China at cut + k with the West at its own index (under 0.01 months at q16 and q28). GRID_NOTES carries
this on every combo's China and relative h100e / gw lines and relative months.

**Status.** The status is `ok`, `provisional` or `not_built`, and is never blank.

- **A built cell** has `p05`, `p50`, `p95` and `mean` from its per-draw array, a grade A–E (the weakest input on its path), a
  `run_id` and a `module_sha`.
- **A `not_built` cell** is written explicitly, with every number empty and never zero (`fill_not_built` adds one for every
  catalogue cell a combo lacks).

**Share columns.** `share_over_1m` and `share_over_3m` are the share of draws above 1 and 3 months, with ties within 1e-9 not
counting (`model.ties`). They apply to months cells only.

## Files written by `python -m grid.build`

- `GRID.csv`: the grid (columns above).
- `GRID_NOTES.csv`: notes keyed on entry, combo, side, axis, line ('*' = every value): the reason for every `not_built` cell, and
  the labels that travel with cells (takeover, fade slice, fleet-wear slice, lower bounds).
- Fleet wear (`model.fleet_wear: consistent`, the default since D-RS-B4A-05, ruled by main (D-RS-B4A-05a); against anchored_v1 it moves the headline -0.07 / -0.40 months (q16 / q28, paired median)):
  - **The default.** The AI subfleet's part pools wear at its own utilisation. The rest of the fleet has one output per run, used for
    both its wear and its cost. That output is anchored on reported fab utilisation (`fleet.rest.headroom`, 1/u - 1, central 0.062).
  - **Named slices** (provisional, never the headline):
    - `fleet_wear_anchored_v1`, the default before;
    - `fleet_wear_by_group`;
    - `fleet_wear_shared`, known wrong in mechanism (D-RS-B4W-01).

    Every China / relative cell of a `fleet_wear_*` combo is provisional (D-RS-GRID-43 AN-02).
  - **Slice sizes** on S. 4281 x TC, no reallocation: the median paired change against the default, relative months, q16 / q28
    (`validation/restructure/b4a/CONSISTENT_SLICE_SIZES.csv`):
    - shared: +0.53 / +0.93;
    - anchored_v1: +0.07 / +0.40;
    - by_group: -0.26 / -0.35.
  - **The bu gap: closed as resolved (main, D-RS-BU-01d).** The reported fab utilisation of about 94% is SMIC's "total wafers out
    divided by estimated total quarterly capacity" (Q3-I-038 / Q3-I-040): a wafer-level rate, read here as the binding step's (our
    reading; the release does not define capacity). The model's binder meets it in the median draw (etch, p50 0.97 at t=0, 1.0 at
    q16; etch is the top logic group in 79% / 71.5% of draws, and the logic chain's most-utilised group has p05 0.78 / 0.69). The about 0.77 is litho's utilisation, slack behind the etch / HBM
    bottleneck and below the wafer rate by construction (D-RS-BU-01c). Calibrating the binder to the reported rate (model.bu_calib
    reported, off) moves the relative headline by -0.02 / -0.02 months (q16 / q28, paired median; validation/restructure/bu/BU_EFFECT.csv).
- Service fade on the headline (D-RS-GRID-43 AN-08, D-RS-INT-FADE-a):
  - The default fade is continuous (`model.service_mode: decay`) and uncalibrated where it matters.
  - It is 38-47% of the q16 headline median and 37-40% at q28: 38% / 37% is the paired median (seed 1 x 300, relative only; D-RS-GRID-43a); 47% / 40% is the difference of medians on the grid (fade_none twin).
  - The discrete form is a floor only early: +0.14 months at q16 and +1.45 at q28 against no fade (S. 4281 x TC, no reallocation;
    the manifest's `fade_gaps`).
- `GRID_TIERS.csv`: one row per grid cell, keyed like the grid, with `tier` (1-5, the review priority; rule in
  `grid/build.py` TIER_RULE and the manifest), `status` and `reason` (the provisional reason codes, ' | '-separated; empty for ok
  and not_built).
- `CTS_COMPARISON.csv`: the tier-4 comparison points (US and West stock at end-2026 / end-2027 from the West core's installed
  chips; China's stock in Q4's scope at end-2026 (step 0), end-2027Q1 (step 1) and end-2027 (step 4); growth over 2027), each per
  draw on the grid's draws, against CTS's (or Q4's) p10-p90 ranges, with the timing convention in the `ref` column; and the
  end-2026 diagnostics against CTS and IFP (D-RS-GRID-35).
- Timing: every calendar horizon (YYYYQn) is the END of that quarter on every side. The West core's level at label L is end-of-L;
  China's levels (D1) are start-of-quarter since D-RS-D1T-01, so a China cell at label L reads the level at step L + 1, and a
  China / relative cell whose step L + 1 is past the run's last step is not_built (D-RS-GRID-36). q<k> horizons read the same way.
- CTS dependence (D-RS-GRID-38, -42, `grid/cts_dep.py`): nine trailing columns of GRID.csv. A parameter is *tagged* when CTS /
  IFP sets it: its status is cts_only_no_primary_found (kind `cts_only`), or its lane's `cts_ifp_sets` column names an end CTS /
  IFP sets (kind `cts_sets_<ends>`, e.g. `cts_sets_central`, `cts_sets_low+high`), whatever its status; the token `interpretation`
  (kind `cts_sets_interpretation`, D-RS-GRID-42a) marks a row whose value is CTS-free but whose reading is CTS's inference (PX2's
  litho_cn.vintage.2022-24: 'sold to the PRC' read as Chinese-owned). `cts_dependent` is true
  when the cell's computation path runs through a tagged parameter; `cts_dependent_params` lists them (';'-joined, sorted) and
  `cts_dependent_kinds` gives each one's kind, aligned one to one. Statuses, sets and the lanes' own centrals come, at build time,
  from validation/restructure/px/CTS_INDEPENDENCE*.csv (columns param or param_id, status, optional cts_ifp_sets, our_central,
  date; the latest row wins, a tie with different statuses stops the build), else from grid/inputs/cts_ifp_dependent_rows.csv
  (sole == True as cts_only; no sets). Paths: grid/cts_read_paths.csv, then the block rule (west_core.* / west.* the West core;
  other drawn rows the China core; rows not drawn by the grid, none). The manifest's `cts_dependent` gives the source, each tagged
  param's kind and path and the share of built cells tagged by tier. "open" lane rows do not override the coordinator's list.
  There is no variance-share column (dropped by D-RS-GRID-42: the only table was the pre-restructure phase-6 run, China months only,
  and lacked most tagged params); the probe below is the measure.
- `GRID_CTS_PROBE.csv` (D-RS-GRID-39, -40, -42): every build pins each tagged param on a path, on the headline combos
  (match_s4281+retal_tc+realloc_none, match_fold+retal_tcf+realloc_none), seed 1, and records the p50 swing of months
  delay_installed (China / West / relative, q8 / q16 / q28), h100e installed (end-2026, 2027Q4; China and West) and West gw
  (2027Q4), with the swing as a share of the unpinned p05-p95 width. Two kinds of pin, one row each (`pin_kind`; `dep_kind` is the
  param's tag kind):
  - range-type (`range`: its low and high; `slice`: a slice row's p_low / p_high; `pm25`: central x 0.75 / 1.25, a 25% error, not
    an uncertainty range): swing = high pin minus low pin. This is how far the cell moves across the range, which overstates CTS's
    part where CTS sets only the central and the ends are ours.
  - `own_central` (D-RS-GRID-42): for a param whose sets include the central and whose lane file records our_central, the kept
    central (low) against the lane's own derived central (high): swing = ours minus kept, the like-for-like move if the model took
    the lane's own number. Where the two are equal the swing is 0, written without a run (reason own_central_equals_kept).
  - `interpretation` (D-RS-GRID-42a): for a `cts_sets_interpretation` row, the kept value (low) against the CTS-relayed cross-check
    its lane file states in diff_and_why ('Chinese-owned <x>'): swing = cross-check minus kept. It feeds the like-for-like columns
    below with own_central.
  The default-config twins match_s4281+retal_tc and match_fold+retal_tcf take their +realloc_none pair's rows where every unpinned
  metric is bit-identical (checked in every probe job; the result is in the manifest under probe.twins). Cells take
  `cts_dependent_swing` / `cts_swing_param` / `cts_swing_reason` from the range-type pins (the largest |swing| among their tagged
  params for their combo and metric, signed; reasons probe_not_covering_combo, probe_not_covering_metric, no_range, not_dependent,
  not_built) and `cts_own_central_swing` / `cts_own_central_param` / `cts_own_central_reason` from the like-for-like pins (own_central, interpretation) (the same,
  plus no_own_central: no tagged param of the cell has one). Neither is a share of the cell's value: quote them as "the largest
  single-parameter swing among the CTS / IFP-set rows", naming the kind.
  Sizes on the headline (S. 4281 x TC, no reallocation, relative months, q16 / q28):
  - range pins: the largest swing is `litho.M0` (CTS sets the central), -3.32 / -5.90; next is `nonfab.rented.share`, -2.18 / -4.67;
  - like-for-like (`own_central`): `litho.M0` +0.31 / +0.50; `litho.N_W0` -0.13 / -0.29.
- `GRID_MANIFEST.json`: run id, commit, module shas, inputs, row counts by status and by tier x status, the provisional reason
  codes of tiers 1-4, the headline by side beside the canonical runs, the fade gaps, and the governing decisions. Two fields say what
  the run is:
  - `canonical_role` says whether the run is canonical. grid-20261218-4b99f683, the run this release ships, is canonical (evidence/tables/run_roles.csv seq 53).
  - `pending` lists the combos not built: `pol_immersion_sales_ban_all+takeover_no_unlock` and `pol_roadmap_nodes`.

## API (import from `grid`)

```python
from grid import GridWriter, read_grid, validate_grid, merge_grids, weakest, horizon_q

w = GridWriter(run_id, module_sha, n_draws=len(draws.draw_ids()))
w.add(entry, combo, side, axis, line, horizon, values, level="diff", grade="C", status="ok", country="", sector="", firm="")
w.add_levels(entry, combo, side, "h100e", "installed", "q8", baseline=b, shocked=s, grade="B")  # baseline, shocked, diff per draw
w.add_relative(entry, combo, "months", "delay_installed", "q8", china=m_cn, west=m_w, grade="C")
w.add_relative(entry, combo, "h100e", "installed", "q8", china=(b_cn, s_cn), west=(b_w, s_w), grade="C")
w.not_built(entry, combo, side, axis, line, horizon, level="diff")
w.fill_not_built(entry, combo, horizons=(4, 8, 12, 16, 28), years=(2026, 2027, 2028))
w.write(
    "grid/parts/<lane>.csv"
)  # NB: in a lane, call fill_not_built only with sides=/axes= limited to your own cells (else merge collides)        # validated; integration: merge_grids([read_grid(p) for p in parts]) -> grid/GRID.csv
```

- Read a grid with `read_grid`: a plain `pd.read_csv` turns the country `NA` into NaN and loses float precision.
- An integer horizon passed to `add` becomes `q<k>`, or a year on usd. h100e and gw go through `add_levels`, never a single `add`.
- A per-draw array with NaN or inf is refused. Use status `not_built`, or fix the module.

Tests: `tests/test_grid_writer.py`, `tests/test_library_roundtrip.py`.
