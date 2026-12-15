# Block FC: a second registration of forecasts that resolve sooner (D223)

Branch `worktree-agent-a4993f2b69b56542b`, from main at 88b3db1. No model, parameter, config or plan change; no FIX entry. Deviation
D223 (the next id after main's D220; renumber on conflict). Parameter-table version unchanged by this block.

## 1. Why

The first registration (F1-F7, 2026-10-16) resolves from 2027-06-15 to 2027-10-31, mostly on modelled or unofficial series (Epoch,
IDC, Nvidia's segment split). The hill-climb put several rows on official customs series whose next months publish soon (CU1: China's
tool imports; MG1: US magnet imports). A forecast of an input the model draws, on the canonical run's own draws, tests that row's range
out of sample with nothing new in the model.

## 2. What was registered (R2, run p6-02e25a9d3a50, its 1,000 draws)

| id | observable (official source) | model quantity | q05 | q25 | q50 | q75 | q95 | resolves |
|---|---|---|---|---|---|---|---|---|
| F8 | China's imports of plasma dry-etch machines, 84862041, calendar 2026 (GACC) | 1,052 observed Jan-Aug + 4/3 x etch.rate_q x 12,114 | 1,491 | 1,546 | 1,601 | 1,667 | 1,739 | 2027-02-28 |
| F9 | the same, 2027Q1 | etch.rate_q x 12,114 | 329 | 370 | 411 | 461 | 515 | 2027-05-31 |
| F10 | China's imports of lithography machines from the Netherlands, 84862031 + 39, calendar 2026 (GACC) | 117 observed Jan-Aug + 4/3 x litho.M0 / litho.N_W0 x 1,385.5 | 166 | 182 | 196 | 212 | 234 | 2027-02-28 |
| F11 | the same, 2027Q1 | litho.M0 / litho.N_W0 x 1,385.5 | 37.1 | 49.0 | 59.6 | 71.3 | 88.1 | 2027-05-31 |
| F12 | China's share of US sintered-NdFeB imports by weight, HTS 8505.11.0070, Sep-Dec 2026 (Census) | west.nd_magnet.origin_share | 0.708 | 0.780 | 0.829 | 0.874 | 0.917 | 2027-03-15 |
| F13 | the same, Jan-Jun 2027 | west.nd_magnet.origin_share | (as F12) | | | | | 2027-08-31 |
| F14 | China's share of US imports of transformers over 100 MVA by count, HTS 8504.23.0080, Jan-Jun 2027 (Census) | west.transformer.china_share | 0.023 | 0.038 | 0.056 | 0.081 | 0.123 | 2027-08-31 |

Each forecast's exact resolution (fields, partner codes, "as first published", counted as recorded), mapping and its own condition
are in validation/forecasts.yaml. Scoring: CRPS and PIT, as the first registration's continuous forecasts.

### Mappings, and why these

- **Dry etch (F8, F9).** `china.import_pace` gives etch `etch.rate_q x etch.N_W0` a quarter, constant in the baseline (pullforward
  off). etch.rate_q is "imports a quarter over the fleet acquired by 2027Q1", and its derivation measures that fleet on this very line:
  10,536 (2019-2025) + 1,052 x 12/8 = 12,114 (CU1-002; the test checks the constants against the derivation's inputs). So machines a
  quarter = rate_q x 12,114. etch.N_W0 (1000) is a normalisation and is not used. The 2026 total adds the observed January-August to
  four months at the model's 2027Q1 pace (the model has no 2026).
- **Dutch lithography (F10, F11).** litho.M0 is ArFi at Chinese-owned fabs; the Dutch lines are a superset (dry DUV, i-line,
  foreign-owned fabs). The direct mapping (litho.M0 itself) would be biased low by construction, so the mapping is block CU's check
  (CU.md section 4): the Dutch lines import at the group's rate, litho.M0 / litho.N_W0, over their own acquired fleet (1,210 + 117 x
  12/8 = 1,385.5, built as etch's). All-origin lithography (84862031 + 39 from every partner) was not used: it is mostly not front-end
  scanners (Japan 279 at $2.4m and Germany 116 at $0.6m in 2025) and fell from 2024Q4 (its 2025 quarters 32-51% below it, the year 958 to 743; FIX-052 corrected "by two thirds", which
  counted 2024's months twice), a decoupling the model's group does
  not contain. F3 already reads Dutch imports by value (Comext); F10/F11 read them by count from the Chinese side, sooner.
- **NdFeB share (F12, F13).** origin_share's range is a bounding on this Census share (MG1). MG reads the bare-magnet share as mostly
  an upper proxy for the direct-and-embedded share the row stands for, which the mapping states. The ensemble is the same draw for both
  periods. west.dy_magnet.origin_share (0.80 | 0.92 | 0.97) is adopted from the same Census series (B2-005), so it would make a second,
  contradicting forecast of the same observable; it was not registered (MG.md section 8 flags the disagreement as its own question).
- **Transformers (F14).** The row's range covers the unit shares of this line (P3S-001, TD-010). Shares are noisy (single entries:
  March 2026 holds 68 of China's 106 units in 2026H1, an entry TD-010 judges an error); the resolution counts as recorded, no
  exclusions, so no judgement is left for resolution day.

Not registered: conv.output_mh100e_q (China's domestic AI-chip output, 2027Q1) resolves on Epoch/IDC estimates, as F1 and F2 do, not
on official data; nothing else the baseline draws or produces for 2026-27 has an official series that measures it.

### Where recent observations sit in the ensembles (computed after registration, for the reader)

| forecast | recent observation | share of draws below |
|---|---|---|
| F9 | 2026Q1 293, 2026Q2 410, Jan-Aug pace 394.5 a quarter | 0.00, 0.49, 0.39 |
| F11 | 2026Q1 41, 2026Q2 33, Jan-Aug pace 43.9 a quarter | 0.10, 0.01, 0.15 |
| F12 | 2026 Jan-Aug 0.824; 2025 0.903 | 0.48, 0.89 |
| F14 | Census halves 2023H1-2026H1: 0.027, 0.026, 0.027, 0.039, 0.034, 0.013, 0.066 | about 0.1 to 0.62 (2025H2: 0.00) |

Read: etch's row sits on its 2026 pace; the Dutch-lithography forecast sits above the 2026 count (the model's rate 0.17 a year,
the count's 0.145), so F10/F11 test litho.M0 / litho.N_W0 where it is most likely to be wrong; the transformer row's lower tail
barely reaches 2025H2's 1.3%.

## 3. Machinery (commit 3662d91, before use)

- `pipeline/validation/forecasts.py`: `frozen_hash` hashes the first registration only (the document without `resolutions` and
  `registrations`, the forecasts listed under `registrations` left out), so F1-F7's frozen hash 0e1f53ae... is unchanged; `--check`
  also runs R2's check; `--freeze` keeps later registrations' records.
- `pipeline/validation/forecasts_r2.py` (new): the R2 generator. Draws are the run's own, regenerated from its committed
  `runs/p6-02e25a9d3a50/params_used.csv` and `config.yaml` with the model's sampler (seed 1), so the ensemble reproduces in any clone; where
  the run's outputs are present the check also compares with `outputs/draw_parameters.parquet` (largest difference 2e-13 on 990 common
  columns; under 1e-16 on the five inputs used). `--register` appends text to forecasts.yaml (F1-F7's lines untouched: the diff is 227
  insertions, 0 deletions), writes `validation/forecast_ensembles_r2.csv` and records R2's hash (its registration entry and its forecasts)
  under `registrations.R2` in forecasts.frozen.json; it refuses to run twice and refuses if F1-F7's hash would move.
- `pipeline/validation/score_forecasts.py`: `ensembles(doc)` joins each registration's ensemble file to the first's.
- `pipeline/evidence/build_db.py`: a forecast's `created` and `model_commit` come from its registration. `dictionary.py`:
  forecast_id "F1..F14".

## 4. Calibration promotion test

`pipeline/validation/calibrated.py` reads only `validation/forecast_ensembles.csv`, so F8-F14 are not items of D214's promotion test,
which stays as registered (D223 says so). It would make no difference now: every R2 ensemble's |Spearman| with
sample.china_soften.factor is under 0.03 (the test's informative threshold is 0.1), so they would all count as ties. If the lead wants
them in, it is a change to calibrated.py and its own deviation.

## 5. Tests and checks

- `tests/test_forecasts_r2.py` (5): the forecasts load with every field, monotone quantiles, conditions, resolution dates in
  2027-02-28..2027-08-31 and empty resolutions; both hashes frozen, and an edit to R2 moves R2's hash and not F1-F7's; the ensemble and
  quantiles reproduce from the run (`problems() == []`); the mappings use the derivation's fleet constants; scoring reads every
  registration's ensemble (scored, void, pending).
- `python -m pipeline.validation.forecasts --check`: passes (frozen hash matches; R2 reproduces; F1-F7 differ from the current model as
  before, which the check reports without failing).
- `pipeline.checks --only lint types secrets raw params plan`: all pass. ruff clean.
- Fast suite (`-m "not snapshot and not slow"`, -n 4): 791 passed, 9 skipped. The run rewrote evidence/parquet/*, evidence/dictionary.yaml
  and docs/DATA_DICTIONARY.md (the lead's outputs); reverted. The rebuilt forecasts table had F8-F14 with created 2026-10-23 and
  model_commit fa6fa66.

## 6. At merge

- D223 (renumber on conflict); new_plan_sha256 is the plan as it stands, the plan is not edited. At the merge the plan stood at
  4f9d0bcf... (the SHA in the merged D223 entry); ed4ee592..., written here first, was the plan on this block's branch.
- *Note (block FX2, D-HC-23, AR P4):* this block's deviation was renumbered D221 -> D223 at the merge. The frozen
  validation/forecasts.yaml (registration R2, `deviation: D221`) is hashed and stays as written: its D221 means D223. The code
  (pipeline/validation/forecasts_r2.py) and analysis_plan/deviations.yaml say D223; deviations.yaml's D221 is block DY's.
- Rebuild the database (`python -m pipeline.evidence.build_db`) so the forecasts table, dictionary.yaml and DATA_DICTIONARY.md carry
  F8-F14.
- `pipeline.validation.forecasts --check` needs `runs/p6-02e25a9d3a50/params_used.csv` and `config.yaml` (committed). If a later run
  replaces p6-02e25a9d3a50 as canonical, R2 stands as made (its run is named in the registration); nothing needs rerunning.
- Resolution: GACC's monthly data appear around the 20th of the next month; Census's around five weeks after the month. Fill
  `resolutions` by hand as each resolves, archiving the source in raw/ with the ingest script; F8 and F10 can resolve first (GACC's
  December 2026, around 2027-01-20), then F12 (Census's December 2026, early February 2027).
