# Hill-climb, block DY: west.dy_magnet.china_share split into exposure and origin share

Block MG split west.nd_magnet.china_share into exposure x origin_share and left west.dy_magnet.china_share (grade D, 0 | 0.1 | 0.6), the
same kind of product, undone because its origin_share row (0.8 | 0.92 | 0.97) and nd_magnet's (0.6 | 0.85 | 0.95) read the same Census
series differently. This block decides what dy_magnet's origin share measures, sets its derivation, and draws the product as its two
factors, as MG did. Deviations D221 (the structure: model.dy_magnet_share, and origin_share's reading and values) and D222 (the variant
dy_magnet_joint in the robustness set), the next ids after main's D220. New evidence collection DY1. No FIX entry: nothing was a bug.

## 1. What the rows are in the code

As for nd_magnet (MG.md section 1): in `west._sites` and `bwest._sites` the non-Chinese supply to the sites that need an input with an
origin_share row is `china_share x (1 / origin_share - 1)`, and under the trial flag west_stock_dep its stock is
`stock_months x china_share / origin_share`. So the model reads china_share as (sites that need the input) x (China's share of that
input's supply), and origin_share as the second factor. The row's own note and its source agree: "product of origin_share and an
unmeasured number" (B2-001, census-corrected to grade D as B2-001-c1).

What the second factor is not: the dysprosium and terbium inside non-Chinese magnets. The model carries that dependence in the allied
nodes (model.west_nodes, on by default): node.JP.dy_magnet.share (Japanese-owned plants' share of the West's non-Chinese magnets, 0.37 |
0.6 | 0.75) and node.JP.dy_magnet.upstream (the share of Japan's Dy/Tb that was Chinese, 0.6 | 0.75 | 0.95), node.EU.dy_magnet.*; a cut
takes `nfrac x nonchina` of the non-Chinese supply through them. china_share's note reads its second factor as "China's share of Dy/Tb
(Tb imports 100% Chinese, P4S-050)"; if origin_share meant that, the Dy/Tb dependence of the Japanese and European makers would be
counted twice (once as Chinese supply, again as their node loss). So the second factor is China's share of the magnets by maker.

## 2. The decision: what dy_magnet's origin share measures

**China's share, by maker, of the dysprosium-grade (high-coercivity) sintered NdFeB magnets that reach the West's data-centre equipment,
direct and embedded.** The same quantity as west.nd_magnet.origin_share, for the Dy grades.

Is the US sintered-NdFeB import series the right observable, or is China's share of Dy-doped magnets higher? The record:

| record | what it measures | China's share | bears on the Dy-grade share |
|---|---|---|---|
| DOE 2022 (2020), IEA 2025 (2024), in B2-005 | world sintered NdFeB output | 0.92, 0.94 | upper reference: includes China's own use, which is most of its output |
| MG1-001 to -004 (A) | US imports of bare sintered NdFeB, by weight, 2023 / 2024 / 2025 / 2026 Jan-Aug | 0.921 / 0.889 / 0.903 / 0.824 | all grades; a proxy |
| DY1-001 to -004 (A, new) | the same line by customs value | 0.868 / 0.840 / 0.812 / 0.734 | leans toward the costlier grades: a proxy |
| DY1, same files | unit value, non-Chinese over Chinese | 1.79 / 1.53 / 2.16 / 1.70 times | the non-Chinese magnets are the dearer ones |
| B11-001 (A) | Japanese-owned plants' share of the non-Chinese US imports | 0.37 / 0.57 / 0.67 (2024-26) | the high-coercivity makers outside China are mostly Japanese (Shin-Etsu, Proterial, TDK) |
| B10-032 (A) | the West's supply, direct and embedded | 0.67 \| 0.85 \| 0.95 | embedded mostly lower: the makers' countries take 24-91% of their magnets from China |
| sourcing/B11.md (IEA GCMO 2026, opened) | grain-boundary-diffusion equipment | one supplier outside China, at over ten times the cost | toward the high end: Dy-efficient high grades are easier to make in China |

No Census line splits sintered NdFeB by grade, and no record found gives China's share of the Dy grades as such. The records that bear
on the grade mix point to a Dy-grade share **at or below** the tonnage share, not above it: a share by value weights each kilogram by
its price, Dy- and Tb-bearing grades cost more a kilogram, and the value share is 0.05-0.09 below the weight share in every year; the
non-Chinese magnets cost 1.5-2.2 times China's a kilogram and come mostly from the Japanese high-grade makers. (Price also follows size,
shape, coating and tolerance, so DY1 is a proxy, not a measurement.) The case for a higher Dy-grade share is China's control of the
heavy rare earths (P4S-050, P4S-011, B11-005) and of diffusion equipment. The first belongs in the node rows (section 1); the second is
real and is why the high end is kept.

So the series is the right observable for the quantity's level, read as a proxy in both of its forms, and the old central 0.92 (world
output) was not a reading of the West's supply. This also answers MG's open point: the two origin rows disagreed because dy_magnet's
central was the world-output share and nd_magnet's the West's supply (B10-032); they now read the same quantity.

## 3. The rows

| row | before | after | method, grade | evidence |
|---|---|---|---|---|
| west.dy_magnet.origin_share | 0.8 \| 0.92 \| 0.97 (adopt_range of B2-005) | 0.6 \| 0.85 \| 0.97 | bounding (covers_evidence), A | B2-005, B10-032, TD-017, MG1-001 to -004, DY1-001 to -004 |
| west.dy_magnet.exposure | (none) | 0 \| 0.12 \| 0.71 | judgement, C | informed by B2-001-c1 (D), B2-002 (C), B2-003 (C), P4A-063 (B), P4A-052 (B), B10-034 (A) |
| west.dy_magnet.china_share | 0 \| 0.1 \| 0.6 | unchanged (read only under joint) | transformation, D | B2-001-c1, P4S-050 |

**origin_share.** Central 0.92 -> 0.85: moved on grade-A records of the quantity (B10-032's central for the West's supply direct and
embedded; MG1 by weight averages 0.890 over 2023-2026 and DY1 by value 0.82, both above and below it); the range rule allows a moved
central on a primary source. Low end 0.8 -> 0.6, widened: the value shares reach 0.734 (2026) and the embedded share is lower, and every
record is a proxy for the Dy-grade share, so widen only. High end kept at 0.97: above every year (the greatest single months are
0.96) and the world-output share; not narrowed on a proxy, and the diffusion-equipment record leans that way. covers_evidence checks
every number it cites (B2-005's 0.889, 0.903, 0.824, 0.92, 0.94; B10-032's 0.67, 0.85, 0.95; TD-017's 0.89, 0.82; MG1's and DY1's years)
lies in 0.6-0.97. The high end differs from nd_magnet's 0.95 for that reason, and because widen-only keeps it.

**exposure.** The old product's judgement divided by origin_share's (new) central, end by end: 0 / 0.85 = 0, 0.1 / 0.85 = 0.118,
0.6 / 0.85 = 0.706, written 0 | 0.12 | 0.71 (ends rounded outward). Under split the product's range is 0 to 0.71 x 0.97 = 0.69, which
contains the old 0-0.6; its central 0.12 x 0.85 = 0.102, the old 0.1. It is the share of new US AI data-centre cooling capacity whose
motors use Dy-grade sintered NdFeB (0 when Dy-free or ferrite motors suffice). The records that inform it: only SH-grade cooling motors
need dysprosium (about 4%, about 2% with diffusion) and Dy-free 150 C grades are sold (B2-002: an essential share of 0 | 0.05 | 0.3
under the Dy/Tb licence alone; B2-003: 0 | 0.2 | 0.8 under a ban on all NdFeB); data-centre magnets are low-to-mid temperature grades,
mostly 0.5-2.8% Dy (P4A-063); external-rotor EC fans run on ferrite (P4A-052); Dy- and Tb-bearing grades are under licence since April
2025 (B10-034). None measures the share. Grade C by the project's rule for a judgement informed by evidence (pipeline.derivations.grades),
the same as nd_magnet's exposure; the census's D on B2-001-c1 was for adopting an unsourced value as if it were sourced, and stays on
the china_share row, which joint still reads.

## 4. Evidence DY1 (new)

Collection DY1 (4 rows, grade A; `pipeline/evidence/census_dy1.py`, tests/test_census_dy1.py; claims evidence/hillclimb/dy1_claims.csv,
ingested with `pipeline.evidence.ingest --no-fetch`, url `local:raw/trade/census`). The same raw Census files as MG1 (raw/trade/census/
...850511*.json, hashes in raw/manifests/trade.csv), HTS10 8505.11.0070, general imports value GEN_VAL_MO and second quantity GEN_QY2_MO.
Formulas declared over the files' rows: share(y) = sum of GEN_VAL_MO for CTY_CODE 5700 / the same for '-' (all countries); unit values
the value sums over the kg sums for China and for all less China. The kilograms equal MG1's to the gram (tested).

| row | period | from China, $m | all, $m | share by value | share by weight (MG1) | $/kg China | $/kg others | ratio |
|---|---|---|---|---|---|---|---|---|
| DY1-001 | 2023 | 275.4 | 317.4 | 0.868 | 0.921 | 44.5 | 79.4 | 1.79 |
| DY1-002 | 2024 | 207.1 | 246.7 | 0.840 | 0.889 | 36.0 | 55.1 | 1.53 |
| DY1-003 | 2025 | 182.9 | 225.1 | 0.812 | 0.903 | 33.0 | 71.1 | 2.16 |
| DY1-004 | 2026 Jan-Aug | 136.2 | 185.7 | 0.734 | 0.824 | 37.8 | 64.1 | 1.70 |

B10-032's value shares (75.2%, 72.4%, 67.5%) are for HS6 850511, a wider line (all metal permanent magnets).

## 5. The product before and after (ad hoc, not a run)

The canonical sampler (PERT, seed 1), the same draws; before = joint with origin_share 0.8 | 0.92 | 0.97, after = split with 0.6 | 0.85
| 0.97 (scratchpad script; not a registered run, not to be cited). west.dy_magnet.china_share as the model reads it:

| draws | setting | mean | sd | p5 | p25 | p50 | p75 | p95 | min | max | P(< 0.05) | P(> 0.3) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 400 | before | 0.162 | 0.101 | 0.027 | 0.084 | 0.143 | 0.221 | 0.355 | 0.005 | 0.468 | 0.128 | 0.113 |
| 400 | after | 0.169 | 0.103 | 0.034 | 0.088 | 0.154 | 0.235 | 0.372 | 0.004 | 0.478 | 0.113 | 0.115 |
| 1,000 | before | 0.167 | 0.101 | 0.029 | 0.090 | 0.152 | 0.229 | 0.355 | 0.003 | 0.549 | 0.113 | 0.118 |
| 1,000 | after | 0.167 | 0.101 | 0.032 | 0.088 | 0.151 | 0.231 | 0.352 | 0.002 | 0.559 | 0.109 | 0.107 |

On 1,000 draws: exposure mean 0.201 (p5 0.039, p95 0.426); origin_share mean 0.908 before (p5 0.854, p95 0.955), 0.828 after (p5 0.710,
p95 0.934). The product's distribution is the old row's (mean 0.167 both, sd 0.101 both); the split draw is uncorrelated with the old
(-0.004: exposure is a new stream) and almost all its variation is exposure's (correlation 0.987; with origin_share 0.125). What does
move is the non-Chinese supply to the exposed sites, china_share x (1 / origin_share - 1): mean 0.017 -> 0.035 (p95 0.042 -> 0.084),
because origin_share is lower. That is the supply the allied nodes can lose (Japan's Dy/Tb dependence), and the supply that still
arrives in a cut on China alone.

## 6. Bite: the decision pairs before and after (ad hoc, not a run)

200 draws, the lead slice, the canonical sampler (seed 1), the same draws; MG's script with three settings: before (dy_magnet_share
joint, origin_share 0.8 | 0.92 | 0.97: today's main), joint on the new origin values (the variant dy_magnet_joint), and split (the
default). Relative delay on installed compute, months:

| pair | q | before: mean / p50 / P(>3) | joint, new origin: mean | split: mean / p50 / P(>3) | mean change | draws moved | largest move |
|---|---|---|---|---|---|---|---|
| M, TC | 8 | 1.883 / 1.800 / 0.270 | 1.881 | 1.889 / 1.782 / 0.270 | +0.005 | 5.0% | 0.81 |
| M, TC | 16 | 10.531 / 11.003 / 0.950 | 10.529 | 10.509 / 10.958 / 0.950 | -0.022 | 6.5% | 1.62 |
| M, TC | 28 | 28.677 / 29.101 / 1.000 | 28.675 | 28.653 / 29.101 / 1.000 | -0.024 | 5.5% | 1.99 |
| M-full, TC | 16 | -0.259 / -0.261 / 0.080 | -0.261 | -0.282 / -0.261 / 0.080 | -0.022 | 6.5% | 1.62 |
| M-full, TC | 28 | 1.701 / 0.002 / 0.240 | 1.699 | 1.677 / 0.002 / 0.235 | -0.024 | 5.5% | 1.99 |
| M-fold, TCf | 16 | 10.341 / 10.763 / 0.965 | 10.339 | 10.318 / 10.740 / 0.965 | -0.022 | 6.5% | 1.62 |
| M-full-fold, TCf | 16 | 0.264 / 0.001 / 0.100 | 0.262 | 0.241 / 0.001 / 0.100 | -0.022 | 6.5% | 1.62 |

(The before column reproduces MG's split column: the same model and draws.) Reading: dy_magnet binds the West in few draws (5-7% move),
by up to 2 months; the means move by at most 0.025 months and the shares above 3 months by at most 0.005. The new origin values alone
move the means by 0.002 (joint, new origin); the rest is the redrawn product. The S. 4281 choice at 16 quarters (enact if the mean
exceeds 0) is unchanged for every pair on these draws: M, TC enact (10.51), M-full, TC no bill (-0.28), M-fold, TCf enact (10.32),
M-full-fold, TCf enact (0.24, a margin that was 0.26). The canonical run is the lead's.

## 7. Structure, chain and robustness

- `model.core.SPLIT_SHARES` is now a map from input to its own setting ({nd_magnet: nd_magnet_share, dy_magnet: dy_magnet_share});
  `share_rows` splits each input whose setting is split and returns p itself when none is. A config without the setting reads joint
  (the backtest configs). `dy_magnet_share` joins bwest.west_flags, so a baseline is never reused across the two settings.
- configs/toy.yaml: `model.dy_magnet_share: split` after nd_magnet_share; the variant `dy_magnet_joint: &dy_old` after nd_magnet_joint;
  `*dy_old` appended after `*mg_old` in every chain variant's merge list (chain7_*, chain8_*, chain8b_*); a new `chain8b_mg: {<<:
  [*dy_old]}`; phase 8b's chain: block MG's step `nd_magnet split` now runs on chain8b_mg, and a last step `dy_magnet split` on the
  default (configs/phase8b_changes.yaml: west.dy_magnet.exposure and west.dy_magnet.origin_share). origin_share is listed because its
  values moved and the model reads it under both settings: every earlier step keeps the reference run's 0.8 | 0.92 | 0.97 (tested), so
  each keeps reproducing its run.
- `dy_magnet_joint` joins phase6.specs and the plan's robustness_rule.specs (D222; new plan sha256 4f9d0bcf...). spec_classes
  regenerated: dy_magnet_joint is "superseded on evidence" (D221 cites grade-A evidence, DY1 and MG1). Note the variant is joint on
  the *new* origin values, not today's main exactly; the chain's earlier steps are today's main.
- Decision brief: PARAM_TEXT gains west.dy_magnet.exposure.

## 8. Tests

- tests/test_dy_magnet_split.py (7): the config, rows, variant, robustness set and chain (every earlier step joint; the last step the
  default; MG's step on chain8b_mg); every earlier chain step reads origin_share's old values; `share_rows` reads each input's own
  setting (both, either, neither; on a draw and a batch); under joint the exposure row is never read and split equals joint with
  china_share set to the product (bit for bit on TC); the exposure row bites under split; batch equals per-draw on TC and TCf under both
  settings; the setting is one of bwest's West flags.
- tests/test_census_dy1.py (2): dollars over dollars and unit values as sums over sums; the raw kilograms equal MG1's, the four value
  shares, value below weight and the unit-value ratio above 1.5 every year, each quote verbatim in its raw file.
- Updated: tests/test_nd_magnet_split.py (MG's step is now second to last, on chain8b_mg; its share_rows test runs with dy at joint),
  tests/test_phase8b_chain.py (the new step; every earlier step names dy_magnet_share joint; chain8b_mg), tests/test_fix050.py,
  tests/test_import_rate.py, tests/test_leak_runoff.py (chain8b_mg is a later step), tests/test_model.py (four tests that fix
  dy_magnet's Chinese share now set the exposure that gives it at origin_share's central, `_dy_share`; the two west_stock_dep tests,
  which are stated over a drawn china_share and origin_share, run under dy_magnet_joint).
- `pytest -q -n 4 -m "not snapshot and not slow"`: 795 passed, 9 skipped, 0 failed. Slow: tests/test_batch_west.py, test_phase8b_chain.py,
  test_depthslices.py, test_dy_magnet_split.py, test_nd_magnet_split.py: 65 passed, 4 skipped (the reference run's outputs are not in a
  worktree). `pipeline.checks --only lint types secrets raw params plan`: all passed; ruff clean on every changed file.

## 9. For the lead at merge

- Deviation ids D221, D222 (renumber if another block took them; both carry new_plan_sha256 4f9d0bcf26471b1049a5bfc8c54a3c1f06ec902ea70838b3a9a1258d3fe34968, the plan with dy_magnet_joint added).
- The canonical run and the chain are yours. The snapshot tests will move wherever dy_magnet binds (expected: china_share is a product
  of two draws, exposure is a new stream, and origin_share's values moved, which also moves the non-Chinese supply and its node loss).
- configs/toy.yaml, configs/phase8b_changes.yaml and deviations.yaml are edited in small local hunks; `*dy_old` follows `*mg_old` in
  every chain variant's merge list.
- After the canonical run: the value of information should name west.dy_magnet.exposure where it named china_share. If the
  elicitation questionnaire asks west.dy_magnet.china_share (or the Dy-grade share of cooling motors), the questionnaire block should
  word it as the exposure factor (the share of new US AI data-centre cooling capacity whose motors use dysprosium-grade NdFeB) or divide
  a product answer by origin_share. Not done here (QV's files).
- pipeline/validation/episodes.py's magnet episode runs configs/toy.yaml, so under split it now reads exposure x origin_share; its
  results (validation/, the episode files) are a run, the lead's.
- DECISIONS.md is yours: a line recording that both magnet origin rows read the West's supply by maker (the Dy/Tb dependence of
  non-Chinese makers being the node rows) would close MG's open point.
- Not done: a Census or customs series by magnet grade (none exists at HTS10; a Japanese export series by grade or a maker's
  disclosure of its Dy-grade output would be the research that narrows origin_share's low end).
