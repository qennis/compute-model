# Hill-climb round 3, block MG: west.nd_magnet.china_share split into exposure and origin share

west.nd_magnet.china_share led the value of information after round 3 (0.099; grade C, judgement, 0.05 | 0.35 | 0.8). QV6 asked it as
the share of new US AI data-centre cooling capacity that uses Chinese-made NdFeB magnets: (a) the share of that capacity whose motors
use sintered NdFeB (exposure) x (b) the share of those magnets that are Chinese-made (origin). This block draws the two factors apart,
puts the measured one on the US Census record and leaves the judged one a judgement. Deviations D219 (the structure:
model.nd_magnet_share) and D220 (the variant nd_magnet_joint in the robustness set), the next ids after main's D218. No FIX entry:
nothing was a bug.

## 1. What the row is in the code

The row already acts as that product, and the second factor already had a row of its own:

- `west.nd_magnet.origin_share` (0.6 | 0.85 | 0.95, bounding, grade A; FIX-012 in phase 7) exists and is read. In `west._sites` (and
  `bwest._sites`) the non-Chinese supply of an input with an origin_share row is `china_share x (1 / origin_share - 1)`: china_share is
  taken as (sites that need the input) x (Chinese share of its supply), so the non-Chinese part is (sites that need it) x (1 - origin).
  Under the trial flag west_stock_dep the stock is `stock_months x china_share / origin_share`, the stock of the sites that need it.
- Everywhere else `china_share` is the Chinese share of the whole market's supply of the input: the cut takes `c x china` of it
  (`keep = 1 - c x china - nl`), after `sub_cover`'s ramp and `pre_cut`.
- The row's own note says the same: "Share of sites whose cooling needs NdFeB magnets without dysprosium (EC fans, pump and chiller
  motors) x the Chinese share of those magnets. The second factor is west.nd_magnet.origin_share; the first is unsourced".

So nothing in the mechanism changes. What changed is how the product is drawn: under joint it is one PERT draw of a judgement,
independent of origin_share's draw (so a draw could pair china_share 0.75 with origin_share 0.62, an exposure above 1); under split it
is the product of the two draws.

## 2. The setting

`model.nd_magnet_share` (configs/toy.yaml):

- **split** (new default): `west.nd_magnet.china_share = west.nd_magnet.exposure x west.nd_magnet.origin_share`, computed per draw by
  `model.core.share_rows`, which `west.simulate` and `bwest.simulate` both call right after `core.derived`. The drawn china_share row is
  not read.
- **joint** (variant `nd_magnet_joint`, the rule before): the row as drawn; the exposure row is not read. A config without the setting
  (the backtest configs carry their own model block) reads joint.

`nd_magnet_share` is one of `bwest.west_flags`, so a baseline is never reused across the two settings. `share_rows` is not in
`core.derived` because `derived(p, old)` must return p itself for the phase-6 reference table (tests/test_phase7_q5.py), which has no
exposure row; it is a separate step of the West block only (no other block reads a west.nd_magnet row).

## 3. The rows

| row | before | after | method, grade | evidence |
|---|---|---|---|---|
| west.nd_magnet.exposure | (none) | 0.05 \| 0.41 \| 0.95 | judgement, C | informed by P4A-052 (B), P4S-055 (A), B10-035 (C), P4A-051 (C); campaign c5-west's notes |
| west.nd_magnet.origin_share | 0.6 \| 0.85 \| 0.95 | unchanged | bounding (covers_evidence), A | B10-032, TD-017, now MG1-001 to -004 and B10-046 |
| west.nd_magnet.china_share | 0.05 \| 0.35 \| 0.8 | unchanged (read only under joint) | judgement, C | B10-032 |

### 3.1 origin_share: the Census record (new evidence MG1)

Collection MG1 (4 rows, grade A; `pipeline/evidence/census_mg1.py`, tests/test_census_mg1.py; claims evidence/hillclimb/mg1_claims.csv,
ingested with `pipeline.evidence.ingest`). Source: the raw layer's copies of the US Census international trade API, general imports
by country, HS10 8505.11.0070 (sintered NdFeB permanent magnets), one file a year (raw/trade/census/...850511*.json, hashes in
raw/manifests/trade.csv; the local-file route `local:raw/trade/census`, as CU1). Formulas declared over the files' rows:
share(y) = sum of the year's GEN_QY2_MO (kg) for CTY_CODE 5700 (CHINA) / the same for CTY_CODE '-' (TOTAL FOR ALL COUNTRIES). The
monthly tonnes equal the project's own table trade_data/out/C1_census_ndfeb_tonnes_monthly.csv to the kilogram (tested). The quote of
each row is the China and all-countries records of the year's last month, as the raw file writes them.

| row | period | from China, t | all countries, t | China's share | least month | greatest month |
|---|---|---|---|---|---|---|
| MG1-001 | 2023 | 6,193.2 | 6,722.7 | 0.921 | 2023-12, 0.809 | 2023-08, 0.962 |
| MG1-002 | 2024 | 5,760.5 | 6,477.9 | 0.889 | 2024-04, 0.720 | 2024-02, 0.947 |
| MG1-003 | 2025 | 5,547.5 | 6,141.3 | 0.903 | 2025-06, 0.857 | 2025-01, 0.947 |
| MG1-004 | 2026 January-August | 3,604.9 | 4,376.5 | 0.824 | 2026-03, 0.765 | 2026-01, 0.890 |

They agree with TD-017 (89% in 2024, 82% in 2026) and B2-005 (0.889, 0.903, 0.824), which read the same series.

**How US imports stand for the magnets in US data-centre cooling equipment.** The line counts bare magnets imported as such. Most of
the magnets in data-centre cooling arrive inside motors, fans, pumps and compressors (B10-032: about 60% of US magnet use arrives inside
goods). Their makers are mostly outside China (B10-046, grade A: China is 6-20% of US cooling-equipment imports, falling; B10-048: the
makers are US, European and Japanese with Mexican plants), and those countries take 24-91% of their magnets from China (B10-032:
Japan 24%, Malaysia 43%, Thailand 46%, Mexico 78%, Germany 85%, Korea 91%), mostly below the bare-magnet share. Motors assembled in
China (all-Chinese magnets) push the other way, but they are the small part. So the bare-magnet share is **mostly an upper proxy** for
the embedded share, and the range must reach well below it. The row's range already does: its low end 0.6 is 0.22 below the least
year (0.824) and covers a mix weighted toward Japanese and South-East Asian motors; its high 0.95 is above every year (the greatest
months, 0.96 in 2023, are single months). The central 0.85 lies inside the four years (0.824-0.921) and is B10-032's (direct and
embedded). The range rule would allow narrowing on this grade-A record, but the record measures the bare-magnet share, not the
embedded one, so I narrowed nothing and moved nothing: values 0.6 | 0.85 | 0.95 unchanged, every MG1 year inside (checked by
covers_evidence), the proxy direction written into the row's reason and note. Keeping the values also keeps the joint variant
exactly today's model (origin_share is read under both settings).

The brief described origin_share as a new parameter; it is not (phase 7's FIX-012 made it, citing B10-032 and TD-017). Its range was
already set by the range rule on that evidence; MG1 adds the year-by-year record and the formulas.

### 3.2 exposure: the judgement divided out

exposure = old china_share / origin_share's central, end by end: 0.05 / 0.85 = 0.059, 0.35 / 0.85 = 0.412, 0.8 / 0.85 = 0.941, written
0.05 | 0.41 | 0.95 (each end rounded outward). Nothing narrows: the product's range under split is 0.6 x 0.05 = 0.03 to 0.95 x 0.95 =
0.90, which contains the old 0.05-0.8; its central 0.41 x 0.85 = 0.349, the old 0.35. Grade C (a judgement informed by evidence rows;
none measures the quantity). Reason, in the row: the records point both ways.

- Toward the low end: ebm-papst's external-rotor EC motors, used in energy-saving fans, run on ferrite at over 90% efficiency (P4A-052,
  grade B; campaign c5-west's note on capture C-70e9d3f0f5af235f: CRAH and fan-wall fans of that design are outside the exposed share).
- Toward the high end: Moog's MOU with a US magnet maker makes data-centre cooling pumps an NdFeB demand node (P4S-055, grade A);
  magnetic-bearing (permanent-magnet) centrifugal chillers are spreading in data-centre cooling (c5-west's recorded absence: launches by
  SKF and LG, IIR/JARN's "expanding sharply", none stating a magnet material or a share of sites).
- B10-035 (grade C) lists the mechanisms; P4A-051 (grade C) puts AC units at about 10% of world NdFeB demand.
- Campaign c5-west found no count or share of cooling motors by magnet type (its recorded absence); the old row's note: "magnet mass
  per MW of cooling not found".

placeholder = y, as the old row.

## 4. The product before and after (ad hoc, not a run)

The canonical sampler (configs/toy.yaml stochastic: PERT, seed 1), the same draws, west.nd_magnet.china_share as the model reads it
(a scratchpad script; not a registered run, not to be cited):

| draws | setting | mean | sd | p5 | p25 | p50 | p75 | p95 | min | max | P(< 0.1) | P(> 0.6) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 400 | joint (before) | 0.377 | 0.140 | 0.151 | 0.267 | 0.372 | 0.482 | 0.621 | 0.077 | 0.747 | 0.010 | 0.080 |
| 400 | split (after) | 0.360 | 0.143 | 0.142 | 0.247 | 0.357 | 0.462 | 0.593 | 0.099 | 0.728 | 0.003 | 0.045 |
| 1,000 | joint (before) | 0.380 | 0.139 | 0.152 | 0.274 | 0.381 | 0.482 | 0.616 | 0.066 | 0.747 | 0.008 | 0.065 |
| 1,000 | split (after) | 0.353 | 0.144 | 0.138 | 0.241 | 0.343 | 0.455 | 0.604 | 0.040 | 0.749 | 0.012 | 0.053 |

On 1,000 draws the factors: exposure mean 0.429 (p5 0.166, p95 0.727), origin_share mean 0.824 (p5 0.708, p95 0.917). The product's
spread is the old row's (sd 0.144 against 0.139); its mean is 0.03 lower (the PERT mean of a product of independent PERTs with these
modes, 0.429 x 0.824, against the old PERT's 0.380). The split draw is almost uncorrelated with the old one (0.04: the exposure draw
is a new stream), and almost all of its variation is exposure's (correlation of the product with exposure 0.98, about 96% of its
variance; with origin_share 0.16): the value of information on this input should move to exposure, the factor nobody has measured, and leave
origin_share low.

## 5. Bite: the decision pairs before and after (ad hoc, not a run)

200 draws, the lead slice (p central, defect-limited), the canonical sampler (seed 1), the same draws under nd_magnet_joint and split
(TS's script with the setting swapped; scratchpad, not a registered run, not to be cited). Relative delay on installed compute, months:

| pair | q | joint: mean / p50 / P(>3) | split: mean / p50 / P(>3) | mean change | draws moved | largest move |
|---|---|---|---|---|---|---|
| M, TC | 8 | 1.849 / 1.770 / 0.235 | 1.883 / 1.800 / 0.270 | +0.034 | 50% | 7.88 |
| M, TC | 16 | 10.502 / 11.088 / 0.955 | 10.531 / 11.003 / 0.950 | +0.030 | 50% | 8.57 |
| M, TC | 28 | 28.689 / 29.147 / 1.000 | 28.677 / 29.101 / 1.000 | -0.012 | 40% | 4.29 |
| M-full, TC | 16 | -0.289 / -0.310 / 0.095 | -0.259 / -0.261 / 0.080 | +0.030 | 50% | 8.57 |
| M-full, TC | 28 | 1.713 / 0.001 / 0.240 | 1.701 / 0.002 / 0.240 | -0.012 | 40% | 4.29 |
| M-fold, TCf | 16 | 10.262 / 10.744 / 0.970 | 10.341 / 10.763 / 0.965 | +0.079 | 30% | 8.57 |
| M-full-fold, TCf | 16 | 0.185 / 0.001 / 0.115 | 0.264 / 0.001 / 0.100 | +0.079 | 30% | 8.57 |

(The joint column reproduces block TS's split column: the same model and draws.) Reading: half the draws move (those where magnets
bind the West), single draws by up to 8.6 months both ways (china_share is redrawn), but the means move by 0.01-0.08 months and the
shares at 3 months by at most 0.035 (M, TC at 8 quarters). The means rise slightly: the product's mean is 0.03 lower, so the West
loses a little less of its magnets in the truce collapse and China's relative delay is a little larger. The S. 4281 policy choice at
16 quarters (enact if the mean exceeds 0) is unchanged on these draws for every pair: M, TC enact (10.53), M-full, TC no bill
(-0.26), M-fold, TCf enact (10.34), M-full-fold, TCf enact (0.26, a margin that was 0.19). The canonical run is the lead's.

## 6. Chain and robustness

- Every earlier chain step's variant (chain7_*, chain8_*, chain8b_*) merges `*mg_old` (nd_magnet_share joint), so each keeps
  reproducing its run. Phase 8b's chain gains a last step, `nd_magnet split` (variant default, changes [nd_magnet split]: the row
  west.nd_magnet.exposure in configs/phase8b_changes.yaml); block TS's step `TC depth split` now runs on `chain8b_ts` (TS's split on,
  MG's at its rule before). origin_share's values do not move, so it is not a changed row.
- `nd_magnet_joint` joins phase6.specs and the plan's robustness_rule.specs (D220; new plan sha256 ed4ee592...). spec_classes
  regenerated: nd_magnet_joint is "superseded on evidence" (D219 cites grade-A evidence, MG1), so it leaves the live set
  mechanically. A reader may hold that the split rests on evidence for one factor and a re-expressed judgement for the other; the
  classifier's rules are D-HC-11's and I did not change them.
- Decision brief: PARAM_TEXT gains west.nd_magnet.exposure.

## 7. Tests

- tests/test_nd_magnet_split.py (6): the config, rows, variant, robustness set and chain (every earlier step joint; the last step the
  default); `share_rows` multiplies under split on a draw and on a batch, returns p itself under joint and when the setting is missing,
  keeps a recording dict's type; under joint the exposure row is never read (the West's compute bit for bit with exposure replaced) and
  split equals joint with china_share set to the product (bit for bit on TC); the exposure row bites under split; batch equals
  per-draw on TC and TCf under both settings; the setting is one of bwest's West flags.
- tests/test_census_mg1.py (2): tonnes over tonnes, not a mean of months; the raw months equal trade_data/out/C1 to the kilogram, the
  four shares, and each quote verbatim in its raw file.
- Updated: tests/test_phase8b_chain.py (the new step; every earlier step names nd_magnet_share joint; chain8b_rs, chain8b_ts),
  tests/test_fix050.py, tests/test_import_rate.py, tests/test_leak_runoff.py (chain8b_ts is a later step, so it runs the new rules).
- `pytest -q -n 4 -m "not snapshot and not slow"`: 785 passed, 9 skipped, 1 failed: tests/test_phase8_voi.py::
  test_every_elicitation_target_has_a_question_and_every_question_asks_a_target, which fails on main as it stands (the round-3
  canonical run's elicitation targets have no questions yet: hbm_thin.wheel_blade.cover_scale, west.nd_magnet.supply_ratio0,
  hbm.headroom, ...; QV7's business; this block touches neither file). After merging main (QV7's questionnaire version 7) it passes,
  with tests/test_nd_magnet_split.py, test_census_mg1.py, test_phase8b_chain.py and test_tc_depth.py (22 passed).
- Slow: tests/test_batch_west.py, test_phase8b_chain.py, test_depthslices.py: 37 passed, 5 skipped (the reference run's outputs are not
  in a worktree).
- `pipeline.checks --only lint types secrets raw params plan`: all passed; ruff clean on every changed file.

## 8. For the lead at merge

- Deviation ids D219, D220 (renumber if another block took them; both carry new_plan_sha256 of the plan with nd_magnet_joint added).
- The canonical run and the chain are yours. The snapshot tests will move wherever nd_magnet binds under TC, TCf and TC6 (expected:
  west.nd_magnet.china_share is now a product of two draws, and the exposure row is a new stream).
- configs/toy.yaml (the flag after tc_depth, the variant after tc_depth_shared, the chain anchors, phase6.specs, the phase8b chain)
  and deviations.yaml are edited in small local hunks; `*mg_old` is appended after `*ts_old` in every chain variant's merge list.
- After the canonical run: the value of information should name west.nd_magnet.exposure where it named china_share (china_share is
  drawn but unread under split, so its EVPPI should fall to noise). The elicitation questionnaire's T42 asks the product (QV6); under
  split the target is exposure, so the questionnaire block should re-word T42 to the exposure factor (the share of new US AI
  data-centre cooling capacity whose fan, pump and chiller motors use sintered NdFeB) or keep the product and divide by origin_share
  when it is answered. Not done here (questionnaire files are QV's).
- DECISIONS.md is yours: no D-HC entry names this split; a line recording it (the measured factor on MG1, the judged one unchanged)
  would close QV6's note that the product's first factor is unsourced.
- west.dy_magnet.china_share is the same kind of product (its note and B2-001-c1: "product of origin_share and an unmeasured number",
  grade D) with its own origin_share row (B2-005: 0.80 | 0.92 | 0.97 on the same Census series). `core.SPLIT_SHARES` takes it by
  adding "dy_magnet" and an exposure row; not done (not in the brief, and dy_magnet's origin_share and nd_magnet's disagree on the same
  series, 0.92 against 0.85, which is its own question).
