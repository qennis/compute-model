# Block CU: tool import paces and fleets from China's customs counts (D-HC-07)

Branch `worktree-agent-a6ba90c0c6af6d67e`, from main at be0f234. No model code, config, plan or deviation changes; no FIX entry.
The parameter-table version is unchanged (9123261098f9): no parameter value moved, so no snapshot or run is affected.

## What was done

1. **Script** `pipeline/evidence/customs_cu1.py` reads the raw layer only (nothing fetched): the Comtrade tariff-line copies of
   China's imports (`raw/trade/comtrade_tl/tl_[AM]-HS_156_*_8486+841410+848180+90261_M_true_*.json`: years 2019-2025, months
   2019-01 to 2024-12) and the GACC portal exports (`raw/trade/gacc/gacc_import_A_*.csv` for the lithography lines 2024-01 to
   2026-08; `gacc_import_D_*.csv` for every other 8486.20 line, 2025-01 to 2025-11 and 2026-01 to 2026-08). It sums units over
   partners, leaving out partner China (re-imports). 2025Q4 for the D lines is Comtrade's 2025 total less GACC's January-September.
   GACC's 2025 lithography totals match Comtrade's (745 vs 743 machines). Tests: `tests/test_customs_cu1.py` (the arithmetic on
   synthetic data; the counts and the CU1 rows reproduce from the raw layer, skipped where `raw/trade` is absent).
2. **Evidence**, collection CU1 (13 rows, `evidence/hillclimb/cu1_claims.csv`, ingested with `--no-fetch`: the source is the raw
   layer's copy, `local:raw/trade/comtrade_tl`, as Q7's customs rows did). CU1-001..010: the counts by line (grade A; quote = the
   largest-units 2025 Comtrade record exactly as the raw JSON writes it, plus the first GACC row of 2026-01). CU1-011..013: M0_rel
   readings (grade C, computed, `depends_on` the count rows).
3. **Derivations**: `etch.M0_rel` moved from judgement to bounding (`range_of_values`, measures CU1-011); `litho.N_W0`
   cites CU1-010 as a check; `litho.M0` is checked here only (its row is phase 7's link, whose check, `tests/test_evidence.py`,
   pins its evidence ids and reason, so the row is left as it is); `track.M0_rel` and the five HBM `M0_rel` rows record in their reasons why the customs lines
   cannot reach them (no CU1 id added to those, so their database grade does not change).

## 1. What the model's rows mean

`model/china.py` `_groups`: `m0 = M0_rel x litho.M0 / litho.N_W0 x <group>.N_W0`. So `<group>.M0_rel` is the group's import pace
relative to its own acquired fleet (`N_W0`, "acquired, not installed", as a customs import is), divided by lithography's.
Lithography's rate is ArFi at Chinese-owned fabs: 16 a quarter over 390, 0.164 a year. `etch.N_W0` (1000) is a normalisation:
capacity is calibrated on it, so only the rate `m0 / N_W0` matters.

## 2. Groups and customs lines

| Model group | Customs line | Relation |
|---|---|---|
| litho (ArFi, Chinese-owned fabs) | 84862031 + 84862039 | contains it; the Netherlands' share (ASML) is the front-end scanner subset, still a superset (dry DUV, i-line, foreign-owned fabs) |
| etch (plasma chambers, RF) | 84862041 plasma dry etch | measures the tool type China-wide; the group is the subset serving the ArFi fleet |
| (none) | 84862049 other etch and strip | wet etch and strip: not the model's etch group |
| track (coater/developers) | 84862090 other | contains it with every unnamed 8486.20 machine (no line of its own) |
| hbm_tsv (TSV etch) | 84862041 | contains it; unidentifiable subset |
| hbm_depo (liner, barrier/seed, Cu fill) | 84862021 / 22 / 29 | contain it |
| hbm_bond (TC bonders) | 84864029 (Q7-A-019) | contains it; not an 8486.20 line |
| hbm_thin (grinders) | 84861020 (Q7-A-012) | contains it |
| hbm_metro | 9031 (not pulled) | does not reach it |
| thermal, implant, CVD, PVD | 84862010 / 50 / 21 / 22 | no model group of their own (filed as context) |

## 3. The counts (machines; partner China left out)

| Line | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 Jan-Aug | Cum. 2019-25 | Row |
|---|---|---|---|---|---|---|---|---|---|---|
| Lithography (all) | 607 | 842 | 1,325 | 1,211 | 1,086 | 958 | 743 | 389 | 6,772 | CU1-001 |
| Lithography from NL | 67 | 121 | 168 | 147 | 225 | 275 | 207 | 117 | 1,210 | CU1-010 |
| Plasma dry etch | 1,094 | 1,273 | 1,940 | 1,598 | 1,471 | 1,547 | 1,613 | 1,052 | 10,536 | CU1-002 |
| Other etch and strip | 689 | 640 | 970 | 765 | 500 | 506 | 466 | 277 | | CU1-003 |
| CVD | 30,328* | 1,204 | 1,963 | 1,664 | 1,761 | 1,833 | 1,771 | 1,182 | | CU1-004 |
| PVD | 643 | 583 | 771 | 771 | 637 | 622 | 528 | 391 | | CU1-005 |
| Other deposition | 129 | 122 | 211 | 181 | 185 | 165 | 181 | 105 | | CU1-006 |
| Thermal | 1,200 | 1,373 | 1,918 | 1,827 | 1,685 | 1,662 | 1,215 | 828 | | CU1-007 |
| Implant | 170 | 230 | 384 | 2,423* | 425 | 553 | 449 | 269 | | CU1-008 |
| Other 8486.20 | 3,849 | 4,318 | 6,012 | 6,012 | 3,833 | 3,510 | 3,713 | 2,355 | | CU1-009 |

\* Quantity errors in the statistic (CVD 2019 at $64k a machine; implant 2022 ten times its neighbours); those lines'
cumulative counts are not used.

Quarterly paces (CU1 rows carry 2023Q1-2026Q2): dry etch 386 a quarter on average in 2023-2025 (234 to 514), 293 and 410 in
2026Q1-Q2: flat. All lithography rose to 297 in 2024Q4, then fell to 145-203 a quarter in 2025 and 128-138 in 2026; Dutch
lithography 82 in 2024Q4, 44-62 in 2025, 41 and 33 in 2026Q1-Q2. [Corrected by FIX-052 (block FX1): this read 594 and 164, with
lithography's 2024 months counted from both Comtrade and GACC; CU1-001-c1 and CU1-010-c1 supersede the rows.] Dry etch machines per lithography machine imported: 1.35 (2023),
1.61, 2.17, 2.70 (2026) over all lithography; 6.5, 5.6, 7.8, 9.0 over Dutch. The lithography count is mostly not front-end
scanners: in 2025 the Netherlands sent 207 at $47m each, Japan 279 at $2.4m, Germany 116 at $0.6m.

Fleets: cumulative imports since 2019 are an upper bound on the survivors of those imports and say nothing of imports before
2019 (Comtrade's tariff-line data for China in the raw layer start in 2019; earlier years need the premium key, which is not in this
environment) or of domestic tools. Retirements are not observed.

## 4. M0_rel readings (CU1-011..013, grade C)

Rate = a window's annual pace over the imports since 2019 to the window's end (2026 January-August annualised, over 2019-2025).
Reading = rate over a lithography rate: the model's (0.164 a year), Dutch lithography's, or all lithography's.

| Group (line) | over model | over Dutch litho | over all litho | value / low / high |
|---|---|---|---|---|
| dry etch (etch) | 2023 1.22, 2024 1.06, 2025 0.93, 2024-25 0.91, 2026 0.91 | 0.65, 0.63, 0.89, 0.75, 1.03 | 0.93, 1.09, 1.40, 1.19, 1.74 | 0.91 / 0.63 / 1.74 |
| other etch (context) | 0.85, 0.76, 0.63, 0.65, 0.56 | 0.45, 0.45, 0.60, 0.54, 0.63 | 0.66, 0.78, 0.94, 0.85, 1.06 | 0.65 / 0.45 / 1.06 |
| other 8486.20 (track, context) | 0.97, 0.78, 0.72, 0.70, 0.69 | 0.52, 0.46, 0.69, 0.58, 0.78 | 0.75, 0.80, 1.08, 0.92, 1.31 | 0.70 / 0.46 / 1.31 |

Dry etch's own rate is 0.150-0.199 a year; the model's lithography rate (0.164) matches the Dutch count's own rate in 2025 (0.171)
and 2026 (0.145), a check on `litho.M0 / litho.N_W0`. Why grade C: the counts are A, but each reading assumes the fleet is the
imports since 2019 and covers every fab and node in China. The three denominators bracket the group's scope.

## 5. Parameters

| Parameter | Before | After | Change |
|---|---|---|---|
| etch.M0_rel | 0.3 / 1 / 2, judgement (B20-004-c1) | 0.3 / 1 / 2, bounding on CU1-011 | method and evidence; values unchanged. Every reading (0.63-1.74) lies inside; the central lies between the model-rate reading (0.91) and the like-for-like one (1.19). No narrowing on grade C; B20-004-c1 (SMIC advanced lines, 0.8 / 2 / 5) cited, not checked |
| litho.M0 | 8 / 16 / 30 | unchanged | checked against CU1-010 (row left untouched, see above): Dutch lithography (every ASML scanner, every fab) 41 and 33 a quarter in 2026Q1-Q2, above the range's top |
| litho.N_W0 | 330 / 390 / 420 | unchanged | CU1-010: 1,210 Dutch machines 2019-2025 + 117 in 2026, an upper bound well above |
| track.M0_rel | 0.5 / 1 / 1.5 | unchanged | superset line only; its readings 0.46-1.31 do not measure tracks (one reading falls just under the low; not a widening, as it is not the group's) |
| hbm_tsv / depo / bond / thin / metro.M0_rel | 0.3 / 1 / 2 | unchanged | cannot be reached (below) |
| etch.N_W0 | 1000 (normalisation) | unchanged | China-wide dry etch since 2019 is 10,536; the group's own count is not observable, and the row only normalises |

No central moved; none by more than 25%.

## 6. What the data cannot reach, and why

- **HBM groups.** Each sits inside a broader line with no 10-digit split public (China's 10-digit suffixes are not in Comtrade or
  the portal). A superset bounds the group's pace only from above, and here far above the range: TSV etch inside dry etch (about
  400 a quarter) bounds `hbm_tsv.M0_rel` at about 650 (N_W0 = 15) to 9,800 (N_W0 = 1); CVD + PVD + other deposition (about 600 a
  quarter) bound `hbm_depo.M0_rel` above 700. Bonders (84864029) and grinders (84861020) are whole-economy assembly and wafer lines;
  HBM metrology has no line. The two values of information D-HC-07 names (hbm_tsv 0.033, etch 0.019): etch is now bounded by data;
  hbm_tsv is not reachable from customs. What would reach it: CXMT's (or China's) HBM capacity path and a tools-per-wafer-start
  ratio (Q7's N = W x r), i.e. the growth of the HBM fleet itself, not customs.
- **Fleets.** No retirements, nothing before 2019, no domestic tools, no split by fab owner.

## 7. For the lead: a restructure the data would support

`M0_rel` ties every group's import pace to lithography's rate. The counts show the two decoupled in 2025-2026: lithography (all,
and Dutch) fell from 2024Q4, its 2025 quarters 32-51% below it (Dutch 24-46%) and the year about a fifth below 2024 (958 to 743;
Dutch 275 to 207), while dry etch stayed at about 400 a quarter [FIX-052: this read "fell by two thirds", on 2024 quarters counted
twice], so the like-for-like reading rose from 0.93
(2023) to 1.74 (2026). A change to `litho.M0` (an ArFi control, a revised CTS count) moves etch's pace with it in the model, which
the data do not show. A restructure would give each process group its own rate, `<group>.rate_q` (imports a quarter over its
acquired fleet), with `m0 = rate_q x N_W0`: for etch, 0.150 a year China-wide (0.0375 a quarter; 0.150-0.199 over the windows),
grade-C for the group's scope. The code already reads an absolute `<group>.M0` where the row exists; a rate row would need a
flag in `model/china.py` and the batch layer (bchina), the old rule kept as a variant, and a deviation. Not done here (no model
code in this block).

## 8. At merge

- Evidence ids CU1-001..CU1-013 (collection CU1), one new source (title id, `local:raw/trade/comtrade_tl`). No deviation, no FIX.
- `evidence/tables/derivations.csv`: etch.M0_rel, litho.N_W0, track.M0_rel, hbm_{tsv,depo,bond,thin,metro}.M0_rel;
  `parameter_grades.csv`: etch.M0_rel's method judgement -> bounding (grade C as before). Regenerate: `python -m
  pipeline.derivations.generate --write` (parameter-table version unchanged).
- `tests/test_customs_cu1.py::test_counts_and_cu1_rows_reproduce` needs `raw/trade` (symlink from the main checkout in a worktree).
- Rebuild the database after merging (`python -m pipeline.evidence.build_db`).
