# Fix log (reorganisation)

Bug fixes made during the reorganisation. Each entry is written **before** the fix's effect on any result is looked at
(ORGANIZER_PROMPT.md, ground rules: "log the fix, the change and the reason before looking at whether the change is good").
Structural changes are not fixes; they go to the analysis plan's deviation log (`analysis_plan/deviations.yaml`).

## FIX-001: tie-breaking in `model.phase2.west_stage` depended on the process's string-hash seed

- **Found:** 2026-10-15, 23:40, reproducing the canonical run `runs/20261015-162419` with the code at commit 7ff820b
  (`python -m model.run --steps audit,p6,p6robust,p6sens`, same config and seeds). In the first two slices every file
  was byte-identical except `p5_draw_info.csv`, where the column `west_stage|R4` differs in 3 of 1,000 draws
  (`site`/`optics` against `chips`/`site`).
- **Cause:** `west_stage` returns `max(set(stages), key=stages.count)`. When two stages bind equally often, `max` keeps the
  first maximal element in the iteration order of a `set` of strings, which depends on `PYTHONHASHSEED`. Python randomises
  that seed per process, so tied draws get a random stage on every run. The canonical run's values for tied draws are
  therefore not reproducible by any code; they were a coin toss.
- **Reach:** `west_stage|<retaliation>` columns of `p5_draw_info.csv` and `p4_draw_info.csv`-type files, and the
  `binds_*` shares derived from them (`west_delay5.csv`, `west_delay.csv` in p2/p4 outputs). Diagnostics only: no delay,
  claim, robustness share or sensitivity index reads them.
- **Fix:** break ties by the stage that binds first after the cut (`max(dict.fromkeys(stages), key=stages.count)`;
  `stages` is in time order). Deterministic, and the earliest binding stage is the more meaningful of the tied ones.
- **Expected change:** only draws with a tie change, in the columns above. Applied after the baseline reproduction run
  finished, because spawned worker processes re-import the model from disk.
- **Reach observed before the fix** (reproduction of the p6 step, 2026-10-16 00:10): of 118 files in the run folder, 111 are
  byte-identical; the 7 that differ are `p5_draw_info.csv` in all six slices and `p5_draws.csv` in the lead slice, and in
  every one of them the only differing columns are `west_stage|TC`, `|TCf`, `|R2w`, `|TC6` and `|R4` (1 to 7 draws of 1,000 per
  column). All 4,562 numeric columns of `p5_draws.csv` are identical in every draw. `west_delay5.csv` is identical.
- **Reach observed in the robustness step** (reproduction stopped after p6robust, 2026-10-16 01:08): `ROBUSTNESS.csv`,
  `p6_robustness_draws.csv` (2.8 GB) and `mechanism_effects6.csv` are byte-identical to the canonical run's. Full comparison
  (audit, p6, p6robust: 122 files, 114 identical, 7 explained by this fix, 1 by the run folder setting): `docs/reorg/reproduction/baseline_venv_7ff820b.md`.
- **Applied:** 2026-10-16, after the reproduction stopped, in the commit that adds `--run-id` to `model/run.py`. Its observed
  effect is in the pipeline run's comparison with the canonical run (`build/reproduction/<run id>.md`, summarised in REORG_STATUS.md).

## Not fixes: lint and type changes to the model (2026-10-16)

Made with the fix above, none changing what the code computes: import order and blank lines (ruff I001); two unused imports
removed from `model/run.py` (`MaxNLocator`, `scenario_cuts`); dead assignments removed from `model/p6out.py` (`H`, `rel`, `china`, never
read) and an unused loop variable renamed (`_a`); a type annotation on `model.phase2._CUT_HIGH`. 23 lines carry `# noqa: B023`:
closures that read a loop variable, each checked to be called only within the iteration that defines it (`get` and `g`, the
part and group row readers; `rest_of`, `drift` and `kept` in the service fade; `resolve` in `phase2.specs`; `grid_of` in the map
plot); the one closure kept beyond its iteration (`rest`, stored in each group's constants) binds its loop variables as default
arguments. Two elementwise pandas comparisons with `== True`/`== False` keep `# noqa: E712` (the columns may hold NaN). The
tests' unused variables and a %-format were tidied likewise. The test suite (210 tests) passes, and the SMIC backtest, the
replication snapshot and the registered forecasts reproduce byte for byte with the changed code.

## FIX-002: the group EVPPI counted the regressions' own noise as value of information (validation code, not the model)

- **Found:** 2026-10-16 01:25, reading the first group results (`validation/results/evppi_groups.csv`): the boosting estimate gives
  nearly every group, whatever its size, 25-29% of the headline's variance, including the four-parameter chip-stock group.
- **Cause:** `pipeline/validation/evppi.py` estimated a group's EVPPI as the variance of the cross-fitted predictions, Var(g_hat).
  Out-of-fold predictions carry estimation noise, and Var(g_hat) counts that noise as explained variance; a lightly
  regularised model (gradient boosting) has much of it. The code had a placeholder for a correction (`np.var(gbm) - 0`) that
  was never filled. The single-parameter estimates use the same quantity but are compared with a permutation noise floor;
  the group estimates had no floor.
- **Fix:** for both group estimators (additive splines and boosting), the cross-validated explained variance:
  EVPPI = max(0, Var(Y) - mean((Y - g_hat)^2)). Noise in g_hat now lowers the estimate instead of raising it, so no floor is
  needed; a group of noise has an estimate near 0. The single-parameter estimates are unchanged (variance of the fitted values
  against a 40-permutation floor, as in Strong, Oakley and Brennan 2014).
- **Expected change:** lower group estimates, most for boosting and for large groups. Logged before the rerun.

## FIX-003: the run comparison passed a run with missing files, and compared files the pipeline writes (pipeline code, not the model)

- **Found:** 2026-10-16 03:51, reading the pipeline's comparison of `runs/p6-c87fc8013f24` with the canonical run
  (`build/reproduction/p6-c87fc8013f24.md`): four reference files listed as "missing in the new run" (`outputs/*.parquet`), and the
  comparison passed all the same; the pipeline's `.complete` marker listed as a new file.
- **Cause:** `pipeline/runs/compare.py` failed only on a file that differs with no logged explanation; a reference file absent
  from the new run was listed but did not fail. And it compared every file in the two folders, including the ones the pipeline
  writes after the model has finished (`outputs/*.parquet`, made by `pipeline.runs.outputs`, and `.complete`), whose presence at
  comparison time depends on the order in which Snakemake runs the rules: the reference's `outputs/` had been made earlier,
  the new run's was being made while the comparison ran.
- **Fix:** files the pipeline writes into a run folder (`outputs/`, `.complete`) are left out of the comparison; they are derived
  from the model's own files, which are compared. A reference file missing from the new run fails the comparison, as an
  unexplained difference does (with `--steps`, only the files of those steps count).
- **Expected change:** the canonical run's comparison loses the four "missing" rows and the `.complete` row; nothing else changes.
  Logged before the rerun.

## FIX-004: the database was built without waiting for the validation results it loads (pipeline code, not the model)

- **Found:** 2026-10-16 04:12, in the pipeline's first full pass after the canonical run: `gap_list` and `model_card` failed with
  "Table with name worth_learning does not exist". Snakemake had started `evppi` (which deletes its old outputs before it runs) and
  `build_db` at the same time; `build_db` loads `validation/results/worth_learning.csv` only when present, found none, and built
  the database without it.
- **Cause:** `workflow/Snakefile` gave `build_db` the evidence tables as inputs but not the validation and audit results that
  `pipeline/evidence/build_db.py` loads (calibration, prior predictive, reconciliation, EVPPI, the audit score, forecast scores,
  the SMIC backtest's scores), and two files written by those steps (`evppi_groups.csv`, `constrained_parameters.csv`) were not
  declared as outputs. Run on its own, each step had found the previous results in place, so the gap went unnoticed.
- **Fix:** `build_db` waits for every result it loads; `evppi` and `calibrate` declare the files they write; the forecast scores
  get their own rule (`pipeline.validation.score_forecasts`).
- **Expected change:** the database and the documents built from it are made after the validation steps, as intended; no result
  changes. Logged before the rerun.

## FIX-005: the quote check read gzip-encoded payloads without decompressing them (pipeline code, not the model)

- **Found:** 2026-10-16 07:20, reading the quote check after the third Wayback pass: 9 of the 11 quotes checked against Wayback
  copies were mismatches, and the copies' extracted text was binary. 15 payloads were served with `Content-Encoding: gzip` (8 of
  the 15 Wayback copies, 7 of the 1,220 live captures; their WARCs record the header, and no payload has another encoding). The raw
  layer stores payloads as served, without decoding, so that each hash is of the bytes received.
- **Cause:** `extract()` in `pipeline/evidence/quote_check.py` parsed the stored bytes as they are; it did not undo the content
  encoding. The garbled texts were cached in `build/source_text/`.
- **Reach:** 18 quotes on 12 of those sources (Q3-D-061 Q3-I-021 Q4-3-028 Q4-3-029 Q5-R1-012 Q5-R3-023 Q6-1-039 Q7-A-026 Q7-B-115
  Q7-B-118 Q7-C-120 Q7-C-121 W2-017 W2-035 W2-038 W2-047 W2-067 W4-033): 10 mismatches against the archived source (9 Wayback
  copies, 1 live capture); 8 exact against the research agent's saved excerpt, the better of the two texts. Statuses before the
  fix: `build/quote_checks.csv` of 07:17 (1,833 quotes: exact 1,072, normalised 244, fuzzy 106, mismatch 147, not checkable 258,
  not a verbatim quote 6).
- **Fix:** `extract()` decompresses a payload that starts with the gzip magic bytes; the text cache's file names carry an extractor
  version, so texts cached before the fix are not reused. The payloads are not touched.
- **Expected change:** those 18 quotes are checked against their sources' real text; no other quote changes. Logged before the rerun.
- **Observed** (rerun 07:23, confirmed after FIX-006): 16 of the 18 changed and no other quote did. Of the 10 mismatches, 3 are now
  exact (Q5-R1-012, W2-017, W4-033), 2 normalised (W2-047, W2-067), 2 fuzzy (Q5-R3-023, W2-035) and 3 still mismatches (Q3-D-061,
  similarity 0.14; Q3-I-021, 0.25; W2-038, 0.83); 6 of the 8 quotes found exact in the excerpt are also exact in the archived
  source. Totals: exact 1,075, normalised 246, fuzzy 108, mismatch 140, not checkable 258, not a verbatim quote 6.

## FIX-006: a quote's character offsets depended on whether its source's text was cached (pipeline code, not the model)

- **Found:** 2026-10-16 07:24, checking that FIX-005 changed only the quotes it reached: the rerun after FIX-005 (which re-extracted
  every text, since the cache's names changed) changed 16 of those 18 and one more, Q3-I-001, whose status stayed exact but whose
  offsets moved by one character (11258-11299 to 11259-11300).
- **Cause:** `source_text()` in `pipeline/evidence/quote_check.py` returns a freshly extracted text as it is, but reads a cached one
  with Python's universal newlines, which turn "\r\n" and "\r" into "\n". The text of Q3-I-001's source (S-905ab8f464, a PDF) has
  a carriage return before the quote. So a run with a cold cache and a run with a warm one could disagree on offsets, and in
  principle on a quote that spans a carriage return.
- **Fix:** `extract()` turns "\r\n" and "\r" into "\n", so a text is the same fresh or cached; the extractor version goes to 3.
- **Expected change:** none against the runs before FIX-005, which read cached texts: Q3-I-001's offsets return to 11258-11299, and
  a cold-cache run and a warm-cache run give identical results. Logged before the rerun.
- **Observed** (07:27): as expected. Q3-I-001's offsets are 11258-11299 again; a cold-cache run and a warm-cache run wrote
  byte-identical `build/quote_checks.csv`; against the run before FIX-005, only 16 of FIX-005's 18 quotes differ.

# Phase 7 (TOY_MODEL_PHASE7.md)

Fixes found in phase 7 continue the numbering. Each is logged here before its effect is looked at.

## FIX-007: a judgement row took the grade its note cites for a source (pipeline code, not the model)

- **Found:** 2026-10-16, implementing Quinn's decision 11 (the evidence database's grade is authoritative) and the fix it asks for:
  `ally.cert_q` is graded A with no evidence row behind its derivation.
- **Cause:** `grade_of()` in `pipeline/evidence/parameters_table.py` gives a parameter whose derivation is not a computation the lowest
  grade its note states ("grade A", "grade B"), before it looks at the derivation's evidence rows. The notes state the grade of the
  source they cite ("B17, grade A: the Netherlands and Japan took 1.3 to 4.9 quarters"), not of the row's own value, which is a
  judgement. The same function caps a judgement informed by evidence rows at C ("informed by evidence, but a judgement: C at best"),
  so the two paths disagree: a judgement that cites its source in the note is graded A or B, one that links the source as an
  evidence row is graded C.
- **Reach:** 30 parameter rows whose derivation is a judgement and whose note states grade A or B (among them `ally.cert_q`, the nine
  `litho_cn.vintage.*` rows, `service.etch.cover`, `nonfab.licensed.share_ration`, `smic.nl_eff`). Grades only: no parameter value, run
  or model result reads this grade (the model's own audit read the ledger grade until decision 11, below).
- **Fix:** a judgement is graded C at best, whatever its note states; a stated grade can only lower it (C or D). Where such a row's
  value is in fact adopted from an evidence row, the remedy is to link the row and make the derivation a transformation (phase 7, B.4),
  not to read the grade from the note.
- **Expected change:** those 30 rows go from A or B to C; no other grade changes. Logged before the rerun.

## FIX-008: the etch group's own reallocation lag for whole tools was never read (model)

- **Found:** 2026-10-16, while mapping the Q3 handoff's proposals onto the model (its row `realloc.tools.lag_q.etch` 1 | 2 | 4 ->
  1 | 2 | 8), then confirmed by an audit of which parameter rows the model reads (every phase-6 and phase-2 spec, every named variant,
  every slice and bottleneck rule, one draw at the central values with every probabilistic event triggered; a session script, 144
  runs): of the 1,106 rows in `params/`, 69 are never read, and all but this one are explained (fallback `default.*` rows; rows read
  only by the phase-2 scenario family, the brick scenarios or a combination of variants; the sampling factors, which the sampler
  reads; part shapes of flow consumables).
- **Cause:** `realloc.tools.lag_q.etch` (phase 4, B15 grade C: "the one documented relocation (etch, deposition and metrology tools
  from SiEn, Pensun and Huawei Dongguan to SMIC SN2) was negotiated in 2024Q4 and done in 2025Q1") is a group row, like
  `realloc.tools.reach.etch`, but `china._reached()` reads only the common `realloc.<channel>.lag_q` and `.ramp_q`, while the reach,
  ceiling and derate rows are read through `get_r()`, which tries the group's row, then the chain's, then the common one. So whole
  etch tools moved under the far policies with the scanners' lag (1 | 3 | 8), not their own (1 | 2 | 4). The row has been drawn in
  every run since phase 4 and changed nothing.
- **Reach:** reallocation of whole etch tools under the policies that reach the rest of the fleet (floor, full, drawn) and only
  there; no other channel or group has a row of its own for lag or ramp.
- **Fix:** `_reached()` reads lag and ramp through the same lookup as reach (group, then chain, then the common row).
- **Expected change:** under floor and full priority, etch tools arrive about a quarter earlier at the central (lag 2 instead of
  3), so where etch binds the AI subfleet's gap fills sooner; nothing changes under no reallocation or mix. Logged before the rerun.
- **Observed** (registered run `runs/p7chain-20261016-1211-fix008`, the chain of effects: phase 6, then FIX-008, 1,000 paired draws at
  the lead slice; its first step reproduces `runs/p6-c87fc8013f24` to 1.4e-14): as expected, only the floor and full-priority pairs
  move, and only a little. The paired median change is 0.00 months at every quarter for every pair; under full priority the mean
  change is -0.03 months at 8 quarters and -0.02 at 16 (5-95%: -0.18 to +0.01 at 8 quarters), the sign the earlier etch tools give.
  The headline's medians are unchanged at one decimal (hold, full priority, 16 quarters: 1.75 months before and after).

## FIX-009: allied node shares read a share of all supply where they define a share of the non-Chinese supply (parameters)

- **Found:** 2026-10-16, in the phase-7 review of the judgement derivations against the evidence table (B.4), and checked here
  against the evidence rows themselves. `node.<n>.<j>.share` is node n's share of the West's non-Chinese supply of input j
  (`model.west`, west_nodes: the loss through a node is share x upstream x cut, of the non-Chinese part of the market). Phase 3 made
  three Japanese node rows from the phase-2 rows `west.<j>.japan_share` or their sources, which measure Japan's share of all supply,
  Chinese supply included.
- **Cause:** a denominator mismatch. Japan's share of all supply is its share of the non-Chinese part times the non-Chinese share;
  the rows took the first for the second.
  - `node.JP.tungsten.share` 0.1 | 0.25 | 0.4 copies `west.tungsten.japan_share`, whose 0.25 is Japan's share of world high-end WF6
    (B3-021, B; B10-140, B: 24% of world output). The row that measures the defined quantity, B18-027 (C, filed as
    `node.JP.wf6.share`), puts Japan at 0.35 | 0.5 | 0.6 of the WF6 made outside China (about 2,200 of 4,000-4,500 t), above the
    row's high end.
  - `node.JP.inp.share` 0.2 | 0.5 | 0.8 copies `west.inp.japan_share`, Japan's share of world InP substrates (B3-022, C: about
    half). AXT makes all its substrates in China (B4-002); at the model's own `west.inp.china_share` central (0.4, B4-002), Japan's
    half of all supply is 0.5 / 0.6 = 0.83 of the non-Chinese part. The census check of B4-002 (validation/census, verdicts_19)
    found the same split in its Reuters source: AXT and Sumitomo almost 80% of world output, JX about 10%.
  - `node.JP.gallium.share` 0.1 | 0.22 | 0.35 adopts B3-020 (A): Japan's 22% of US gallium metal imports in 2021-24, of which
    China's share was 18%. Of the non-Chinese imports Japan's share is 0.22 / 0.82 = 0.27.
  - `west.tungsten.japan_share` (phase 2, R3: "Japan's share of tungsten hexafluoride supply to Western fabs") reads the same world
    share, 0.25. B18 reads the West's WF6 as the supply outside China (Japan about half), and B3-021's own source has Samsung and
    SK hynix buying about 80% of their WF6 from Japan. No code or config has read this row since phase 3, when R3 became a cut on
    the Japanese node (`node:JP`).
- **Reach:** the West block wherever the Japanese node is cut or a cut cascades to allied suppliers: R3 (aimed at Japan), TC and TCf
  (the headline's hold and fold, cascade 1), R2w (cascade drawn) and R4, through tungsten (chips), InP (optics) and gallium (power
  electronics). Checked and not reached: `node.JP.hf.share` (a placeholder, 0.3 | 0.6 | 0.9, whose central agrees with the one
  measure of its own quantity, Japan's 15% of the 24% of Korea's HF imports not from China, B10-119, A: 0.63; B10-130's world share
  has the same central); `node.JP.faraday.share` (B3-023: US and Japanese firms hold most of world supply, so the world and
  non-Chinese shares nearly coincide); `node.JP.germanium.share` (no figure to compare); `node.JP.dy_magnet.share` (already a
  non-Chinese share, B11); `west.inp.japan_share` and `west.gallium.japan_share` (shares of all supply, what B3-022 and B3-020
  measure; not read since phase 3).
- **Fix:** each row re-derived from the evidence for the quantity it defines (a bounding, `covers_evidence`), the before-range in
  its note:
  - `node.JP.tungsten.share` 0.2 | 0.5 | 0.8: central B18-027's 0.5; low at the world share (B10-140: 0.2-0.25), the floor of a
    share of the non-Chinese part; high Korea's 80% (B18-027's note). B18-027 is grade C, so its range is contained, not adopted.
  - `west.tungsten.japan_share` 0.2 | 0.5 | 0.8, on the same evidence (B18 reads the West's WF6 as the supply outside China).
  - `node.JP.inp.share` 0.2 | 0.8 | 1: central 0.5 / (1 - 0.4) = 0.83, rounded to the one decimal of "about half"; low kept (B3-022's
    world share, 0.35-0.6, lies inside; grade C only widens); high 1 (Sumitomo and JX make most of what is made outside China).
  - `node.JP.gallium.share` 0.1 | 0.27 | 0.43: B3-020's central and high over 0.82 (0.22 / 0.82, 0.35 / 0.82); low kept.
- **Expected change:** the share of the non-Chinese supply lost through Japan when its upstream is cut rises in proportion to the
  share (tungsten x2, InP x1.6, gallium x1.2), so the West's delay rises under TC and TCf, R2w, R3 and R4, most where tungsten or
  InP binds the chip and optics layers; China's side, and every pair without retaliation, unchanged. `west.tungsten.japan_share`
  changes no result. Logged before the rerun.

## FIX-010: substitution rows cite another material's evidence (parameters: citations only)

- **Found:** 2026-10-16, same review: `west.inp.sub_cover` (InP, the share of the Chinese supply replaced at the end of the ramp)
  cites P4A-009 and P4A-048, a gallium row (Metlen, Stade and Padvolar additions) and a germanium, antimony and gallium row (Teck
  Trail).
- **Cause:** one note written for three minerals' rows, "Non-China additions mostly 2027 or later (P4A-009, P4A-048; JX InP 7-10x
  over years)", on `west.inp.sub_cover`, `west.gallium.sub_cover` and `west.germanium.sub_cover`; the bootstrap linked P4A-009 and
  P4A-048 to all three. The InP row is P4A-018 (JX Advanced Metals' programme to expand InP capacity 7-10x), named in the note by
  its content, not its id.
- **Reach:** citations and notes only. `west.inp.sub_cover` cites two rows on other materials and not its own;
  `west.germanium.sub_cover` cites P4A-009, a gallium row; `west.gallium.sub_cover` cites the right rows but its note names the InP
  programme. The values (0 | 0.5 | 1, placeholders) do not change, and no grade does (each stays a judgement informed by grade-B
  rows: C).
- **Fix:** `west.inp.sub_cover` cites P4A-018; `west.germanium.sub_cover` cites P4A-048 alone; `west.gallium.sub_cover` keeps
  P4A-009 and P4A-048; each note names only its own material's rows.
- **Expected change:** none in any value or result. Logged before the fix.

## FIX-011: ranges that exclude A-grade evidence of their own quantity (parameters, widened)

- **Found:** 2026-10-16, same review; each checked against its evidence rows.
- **Cause:** a range end set inside the A-grade evidence of the row's own quantity:
  - `node.JP.hf.upstream` 0.8 | 0.95 | 1 (the share of Japan's HF output that needs Chinese upstream): B10-118 (A, UN Comtrade) has
    0.75 | 0.97 | 0.97: 97% of Japan's HF imports are Chinese, and Japanese HF made from imported fluorspar is 75% Chinese-fed. The
    low of 0.8 excludes the fluorspar route.
  - `west.hf.china_share` 0.5 | 0.8 | 0.95 (the Chinese share of the HF that Korean and Taiwanese fabs depend on): B10-119 (A) has
    Korea at 0.48 | 0.76 | 0.9, the low being the fluorspar route (47.5% of Korea's fluorite from China in 2023).
  - `smic.nl_eff` 0.05 | 0.1 | 0.2 (SMIC backtest: the share of the Dutch cut that bit from September 2024): the share of Dutch
    lithography that still went through was 0.85 | 0.88 | 1.0 over the four quarters after the licence rule (B17-029, A) and
    0.86 | 0.92 | 1.0 over eight (B17-030, A), so the share that bit is 0.15 | 0.12 | 0 and 0.14 | 0.08 | 0. The low of 0.05
    excludes the A-grade reading that the cut did not bite at all.
- **Reach:** the two HF rows are read where HF supply is lost: R3 (the Japanese node) and R4 (a direct HF cut, cascading); not TC or
  TCf, which leave HF alone. `smic.nl_eff`: the SMIC backtest's draws only.
- **Fix:** widen only, centrals kept (the range rule always allows it): `node.JP.hf.upstream` 0.75 | 0.95 | 1 (bounding,
  `covers_evidence` on B10-118); `west.hf.china_share` 0.48 | 0.8 | 0.95 (bounding, covering B10-119, with B10-122 for Taiwan);
  `smic.nl_eff` 0 | 0.1 | 0.2 (a judgement on B17-029 and B17-030: the share that bit is their complement, a number those rows do
  not state).
- **Expected change:** draws a little lower at the low end: a smaller loss through the Japanese node's HF in some R3 and R4 draws,
  a smaller direct HF loss in some R4 draws, and SMIC backtest draws in which the Dutch cut does not bite. Logged before the rerun.

## FIX-012: centrals that A-grade evidence of their own quantity contradicts (parameters, centrals moved)

- **Found:** 2026-10-16, same review; each checked against its evidence rows.
- **Cause:**
  - `west.nd_magnet.origin_share` 0.6 | 0.75 | 0.9, "Chinese share of NdFeB magnet supply, direct and embedded", citing B10's import
    shares. The row that measures this quantity, B10-032 (A: US Census and UN Comtrade), puts it at 0.67 | 0.85 | 0.95: 0.82-0.90 by
    weight for sintered NdFeB, and the embedded share at least as high (about 60% of US magnet use arrives inside goods whose makers
    take 43-91% of their magnets from China). TD-017 (A): 89% of US sintered-NdFeB import tonnage in 2024, 82% in 2026. The central
    0.75 is the share by value (75.2% in 2024, 72.4% in 2025), which understates the physical share: Chinese magnets cost less per
    kilogram.
  - `west.battery.china_share` 0.25 | 0.65 | 0.9, "China's share of US cell *supply*": its own note derives 0.665 x 2/3 = 0.45,
    China's 66.5% of US lithium-ion import tonnage in 2026Q2 (TD-013, A, US Census; P3S-016) times imports' share of US cell supply,
    about two thirds in 2025 (P3S-066, B; consistent with P3S-054, B: 57.6 GWh installed in 2025 against about 20 GWh of US cell
    capacity in March 2026). The row was given that central on 9 October (loop cycle 23); overnight cycle 0, widening ranges for
    the robustness phase the same evening, put back the import share (0.65), another quantity: it leaves out US-made cells. B10-057
    (A), cited by the review, is also an import share (by value, all lithium-ion: 0.39-0.69), not the row's quantity, so the move
    does not rest on it.
- **Reach:** `west.battery.china_share`: the West block under every retaliation that cuts cells (TC and TCf, the headline's hold and
  fold; R2w; R4), directly and, through the non-Chinese part it leaves (1 - china_share), in the loss through the Korean node when a
  cut cascades. `west.nd_magnet.origin_share` sets the non-Chinese part of NdFeB supply (china_share x (1/origin_share - 1)), which
  no node carries, so under the default model it is read but changes nothing; under the robustness variant west_magnet_stock it sets
  the magnet stock held for the sites that need magnets (stock months x china_share / origin_share).
- **Fix:** centrals moved on the A and B evidence of the rows' own quantities (the range rule allows it), an end widened where the
  A-grade range lies outside, nothing narrowed: `west.nd_magnet.origin_share` 0.6 | 0.85 | 0.95 (bounding, `covers_evidence` on
  B10-032 and TD-017); `west.battery.china_share` 0.25 | 0.45 | 0.9 (bounding, `covers_evidence` on TD-013 and B10-057; the central
  the note's own computation).
- **Expected change:** a cut on cells takes less of the West's cell supply directly (a Chinese share of 0.45 at the central, not
  0.65) and more through the Korean node where it cascades (a non-Chinese part of 0.55, not 0.35); net, less is lost, so the West's
  delay falls under TC and TCf, R2w and R4 where cells bind storage. Under west_magnet_stock, magnet stocks run out a little sooner.
  Logged before the rerun.

## FIX-013: a value fixed at a point that C-grade evidence of its own quantity lies outside (parameters, widened)

- **Found:** 2026-10-16, same review.
- **Cause:** `west.optics_module.design_out` (the share of the use of Chinese-made optical modules designed out once a full cut has
  lasted design_lag_q) is fixed at 0, "co-packaged optics needs the same lasers", with no evidence linked. B10-010 (C, filed as
  `west.optics_module.redesign_ceiling`) puts 0.1 | 0.3 | 0.5 of pluggable demand on co-packaged or linear-drive optics or copper
  by 2030, assembly moving to TSMC, ASE and Fabrinet flows (B10-009); the lasers are a separate input (InP), mostly non-Chinese
  already (B10-008). The point excludes the only evidence on the quantity.
- **Reach:** a cut on optical modules after design_lag_q: R4 only (no other retaliation cuts them, and no node carries them).
- **Fix:** widen only: 0 | 0 | 0.5 (bounding, `covers_evidence` on B10-010), the central kept at 0 (grade C only widens), the high
  covering the evidence.
- **Expected change:** under R4, draws in which part of the optical-module cut is designed out after the redesign lag, so the
  West's delay under R4 falls a little in those draws; nothing else. Logged before the rerun.

## FIX-014: the fold's certification delay applied in every draw, not only where the executive concedes (model)

- **Found:** 2026-10-16, by the lead, reading the fold scenarios against their documentation; confirmed here in the code. The design
  since phase 4: RUNLOG.md (phase 4: "where the executive concedes (`fold.u < fold.prob`) implementation is softened ... and
  retaliation eased ... from `fold.q` ..., with certification delayed (`fold.cert_extra_q`)"), ASSUMPTIONS.md ("certification
  timing (`ally.cert_q`, plus `fold.cert_extra_q` when the executive folds)"), the row's note ("extra quarters before allied
  controls begin when the executive is folding") and the comment on the phase4 block of configs/toy.yaml.
- **Cause:** the fold scenarios (M-fold in the phase4, phase5 and phase6 blocks, and every scenario built on it: the policies'
  -fold, Mb-fold, -fold-allies, -fold-NLsolo, -fold-p4) give the allies' certification lag as the sum
  `"lag:NL": ally.cert_q+fold.cert_extra_q` (and `lag:JP`), which `china.simulate` evaluates in every draw: `certified`
  (model/china.py) never consults the concession draw (`concession_u` < `concession_prob`), which gates only the US relief
  (`eased`). So where the executive did not concede, the Dutch and Japanese controls still began fold.cert_extra_q quarters late.
  The phase-4 test that a draw without a concession equals hold sets fold.cert_extra_q to 0, which hid it.
- **Reach:** every pair on a fold scenario (M-fold under TCf or R0, the policies' fold pairs, Mb-fold, -fold-allies, -fold-NLsolo,
  -fold-p4; headline, robustness and chain), in the draws without a concession (1 - fold.prob of them) where fold.cert_extra_q > 0
  (0 | 1 | 4 quarters). Under late_cert deadline (phase 6) a late ally counts as imposed from the deadline until certified, so there
  the slip made its controls leakier (imposed leakage) for those quarters rather than absent. Not hold, not the West block (TCf's
  relief already reads relief_u / relief_prob), not any scenario without the fold's keys.
- **Fix:** a scenario key `cert_extra:<lever>`, quarters added to `lag:<lever>` only in the draws where the scenario's concession
  happens (the test `eased` uses: concession_q given, and p[concession_u] < concession_prob where those are given). M-fold carries
  `"cert_extra:NL": fold.cert_extra_q` and `"cert_extra:JP"` in place of the sums and keeps M's `lag:<lever>` (ally.cert_q). The
  value is read by name, so under the Q5 block's fold_ceiling text (`model.core.derived`) it is whichever row supplies
  fold.cert_extra_q. The rule before is the flag `model.fold_cert: always` (variant fold_cert_always: the extra in every draw of a
  fold scenario, as phases 4-6 ran), which the chain's earlier steps carry.
- **Expected change:** in the fold scenarios' draws without a concession, NL and JP controls begin at ally.cert_q, as under hold, so
  those draws equal hold: China's delay under fold rises toward hold's (the fold pairs' medians move up a little), the draws with a
  concession are unchanged, and hold, the West block and every other scenario are unchanged. Logged before the rerun.

## FIX-015: the reduced-draw replication's comparison failed on the per-draw table's text columns (pipeline code, not the model)

- **Found:** 2026-10-17, by the replication agent (E.1, E.2): `make replication` ran the model and then failed in rule
  replication_compare on every platform with `ValueError: could not convert string to float: 'hbm'`.
- **Cause:** `compare()` in `pipeline/runs/replication.py` reads every column of `p5_draws.csv` as a number, but the table has ten
  text columns (`regime`, `west_stage|<retaliation>`). No test covered the module.
- **Reach:** the comparison step of `make replication` only; the run itself and its registration are unaffected (the agent compared
  the numeric columns with the module's own code from a wrapper, and checked the text columns for equality by hand).
- **Fix:** the numeric columns are compared as before; the text columns must be equal draw for draw, and their count is reported. A
  test runs the comparison on the canonical run against itself.
- **Expected change:** `make replication` completes; no comparison result changes. Logged before the rerun.
- **Observed** (17 October, 01:05-01:19 EDT, `make replication` on macOS at a53e2ae with the comparison step forced): the rule
  completes (3 of 3 steps). Forcing the comparison also remade the 200-draw run, whose completion marker is not committed; every
  file of the remade run equals the committed replication's (made in the fresh clone at 4aee44c) byte for byte. The comparison through
  the rule gives the workaround's counts (13,881 of 13,881 percentiles within 0.05 months, largest difference 0, 13,531 of 13,881
  within the Monte Carlo interval; its CSV byte-identical) and the 10 text columns equal draw for draw; the run was not registered
  again. The committed report is kept as the fresh clone made it. tests/test_replication.py passes.

## FIX-016: the pipeline could not set aside a run folder inside a container (pipeline code, not the model)

- **Found:** 2026-10-17, by the replication agent: the full `make reproduce` in Docker failed after four minutes with `OSError: [Errno
  18] Invalid cross-device link` when `set_aside` in `workflow/Snakefile` renamed the committed run folder into `build/replaced_runs/`.
- **Cause:** `Path.rename` cannot move a directory across file systems; in a container the image's directories sit on another layer
  (overlayfs).
- **Reach:** any run whose folder already holds files (a fresh clone's committed copy) when made inside a container; never on the
  host's file system.
- **Fix:** `shutil.move` (a rename where possible, a copy and delete otherwise).
- **Expected change:** none on the host; in a container the run folder is set aside as intended. Logged before the rerun.
- **Observed** (17 October, 05:05 UTC, a container of the image match:arm64 with the fixed Snakefile mounted): `Path.rename` of the
  image's own `runs/p6-2c20f5afd7eb` fails there as reported (EXDEV, errno 18); the fixed `set_aside` moves the folder to
  `build/replaced_runs/` with all 130 entries and leaves none behind. On the host, the remade replication (FIX-015) was set aside as
  before.

## FIX-017: a test compared floating-point results bit for bit across platforms (tests, not the model)

- **Found:** 2026-10-17, by the replication agent: on linux/aarch64 `tests/test_phase7_q4q6.py::
  test_old_flags_reproduce_the_phase6_china_block_bit_for_bit` fails: 148 of its 44,064 values differ from the snapshot (made on
  macOS) by at most 5.7e-14 (relative 3.6e-16).
- **Cause:** platform dependence in SciPy: `scipy.stats.beta.ppf`, which the PERT draws use (decision 6), differs between the
  platforms in 43% of evaluations by up to 12 ulps; `norm.ppf`, `exp`, `log` and `power` by 1-3 ulps in under 0.2%. The random numbers
  themselves are identical. The Dockerfile's header (quantiles bit-identical on linux/aarch64) predates the PERT draws.
- **Reach:** that test, and the byte-for-byte comparison of a run made on another platform (`pipeline.runs.compare` reports such last-
  digit differences as unexplained); no result beyond the twelfth significant digit.
- **Fix:** the test compares to a tolerance of 1e-12 (relative) instead of bit for bit; the Dockerfile's header states the measured
  difference (4.6e-13 months at most on the replication's draws).
- **Expected change:** the test passes on both platforms; no result changes. Logged before the rerun.
- **Observed** (17 October, about 05:02 UTC, linux/aarch64 in the image match:arm64 with the fixed test file mounted): the test
  passes; unfixed, in the same image, it fails at the same assertion as reported. On macOS it passes in the check of every commit
  since. The full Linux run (E.1; stopped in its robustness step, so its headline step only) shows the same cause reaching one
  statistic beyond the twelfth significant digit, against this entry's Reach: `share_at_least_the_other` in ally_levers5.csv,
  `((mine >= theirs) & (mine > 1)).mean()` over 1,000 draws (model/p5out.py), differs by 0.001 in four values at three slices, one
  draw falling on the other side of a comparison's threshold; every other numeric difference is at most 7.1e-13
  (validation/reproduction/docker-linux-aarch64-p6-2c20f5afd7eb.md). That is within the tolerance (a share's Monte Carlo error at
  1,000 draws is about 0.01). Not fixed: a tolerance in the comparison changes the model's code, and so the canonical run (a question
  for Quinn).

## FIX-018: in a fresh clone, make check rewrote a tracked Parquet export (pipeline code, not the model)

- **Found:** 2026-10-17, by the replication agent (E.2): after `make check` in a fresh clone, `evidence/parquet/reproduction.parquet`
  differs from the committed file (249 rows instead of 376).
- **Cause:** `build_db`, which `tests/test_database.py` runs, loads every comparison report under `build/reproduction/` (gitignored:
  a clone has only the committed copies under `docs/`), so the database's reproduction table depends on what a machine has run.
- **Reach:** the reproduction table and its export.
- **Fix:** `build_db` reads the committed comparison reports only (`docs/reorg/reproduction/`, `validation/reproduction/`, `.csv` beside
  each `.md`); the pipeline's comparison rules write their reports there (`validation/reproduction/`, and the replication's to
  `validation/replication/`), committed like the other validation results, instead of to the uncommitted `build/`; phase 7's reports
  moved there.
- **Expected change:** the reproduction table holds the committed comparisons only, the same in every clone; no model result changes.
  Logged before the rerun.
- **Observed** (17 October, 01:47 EDT, a clone at 8e5cb4c holding only the restored raw layer and the environment from uv.lock, with
  no build/ folder and no database): `make check` passes (299 tests passed, 5 skipped) and leaves every tracked file as committed, with
  no untracked file.

## FIX-019: the report's reproduction table did not count the files a compared run is missing (report code, not the model)

- **Found:** 2026-10-17, rebuilding the report with the comparison of the full Linux run (E.1): its row shows 125 files, 4 identical
  and 115 differing, and nothing for the 6 files the run never wrote (status "missing in the new run").
- **Cause:** `docs/report/report.qmd` counts identical, differing (explained or not) and new files only; every comparison before was
  of a complete run.
- **Reach:** the report's reproduction table.
- **Fix:** a column for the files missing in the compared run.
- **Expected change:** the Linux run's row shows 6 missing files, every other row none. Logged before the rebuild.
- **Observed** (17 October, 03:30 EDT, the documents rebuilt at a2eeef7): the Linux run's row shows 6 missing files, every other
  row none.

## FIX-020: tables of counts listed tied rows in any order (report code, not the model)

- **Found:** 2026-10-17, by two rebuilds of the documents (00:58 and 03:28) whose inputs did not change those tables: in
  docs/GAP_LIST.md and the report, rows with equal counts in the archive's access-status table changed places.
- **Cause:** the queries order by the count alone (`GROUP BY ... ORDER BY n DESC`); DuckDB returns groups in no fixed order, so tied
  rows come out in any order.
- **Reach:** the order of tied rows, never a number: the grade counts in docs/MODEL_CARD.md; the archive's access statuses and the
  quote checks in docs/GAP_LIST.md; the evidence by origin, the derivations by method, the quote checks and the access statuses in
  the report.
- **Fix:** each of these queries orders by the count, then by its label.
- **Expected change:** tied rows in alphabetical order, the same at every rebuild; no number changes. Logged before the rebuild.
- **Observed** (17 October, 03:30 EDT, two rebuilds at a2eeef7): docs/GAP_LIST.md, docs/MODEL_CARD.md and
  docs/ASSUMPTION_REGISTER.md are byte for byte the same across the two; the report differs only in its build time and in Quarto's
  cell ids, which Quarto draws afresh at each render. No number changed.

## FIX-025: comparisons at a threshold that decide a share of draws were exact, so float ties fell either way by platform (phase 8, Q100)

- **Found:** 2026-10-17 by the Linux replication (FIX-017's cause; phase 7 question 100): one draw in 1,000 falls on the other side of
  `share_at_least_the_other` (`(mine >= theirs) & (mine > 1)`, model/p5out.py and model/p4out.py) on linux/aarch64, moving four values
  at three slices by 0.001. Quinn's answer to Q100 (TOY_MODEL_PHASE8.md, section 3): compare with a tolerance of 1e-9 months wherever a
  comparison at a threshold decides a share.
- **Cause:** a delay in months, or a difference of two delays, compared exactly (`>=`, `>`, `<`, `<=`) with a threshold or with another
  delay. Where two delays tie in exact arithmetic (a lever that carries nothing; a delay at a whole number of quarters), the last-digit
  differences between platforms (FIX-017: up to 12 ulps in `beta.ppf`) decide the side.
- **Reach:** every share of draws decided by a comparison of months: the `share_*` columns of the phase 2 to 6 output tables
  (model/phase2.py: exceedance, paired, divergence, bands' share_unbounded, attribution, ally comparison, robustness claims;
  model/p2out.py, p4out.py, p5out.py), the database's `headline_summary` shares over 1/3/6/12 months (pipeline/evidence/build_db.py)
  and the claim probabilities of the value-of-information step (pipeline/validation/voi.py). Shares decided by quantities that are not
  months (growth ratios, shares of a gap, PIT values, event draws `u < prob`) are left as they are.
- **Fix:** a tolerance `model.share_tie_tol` (configs/toy.yaml, 1e-9 months) through model/ties.py: `a > b` becomes `a > b + tol`,
  `a >= b` becomes `a >= b - tol`, `a < b` becomes `a < b - tol`, `a <= b` becomes `a <= b + tol`, so a difference within the tolerance
  counts as a tie, the same on every platform. `share_tie_tol: 0` (variant `share_tie_exact`) is the exact comparison before.
- **Expected change:** no share moves by more than the draws that tie within 1e-9 months; on macOS at most a few draws in 1,000 at any
  value, and the Linux replication's four values agree with macOS. Logged before the fix's effect on any result was looked at.
- **Observed** (22 October, the phase 8 chain run p8chain-20261021-1847-all, step Q100 against step phase 7 on the same 1,000 draws at
  the lead slice): every delay series (2,170 paired statistics in chain8.csv) is unchanged to the last digit, as expected: the tolerance
  touches only comparisons, never a delay. The chain does not report shares decided at a month threshold, so the shares' effect on
  macOS is not isolated there; it is inside the new canonical run p6-66109b1a0114 together with every other phase 8 change. The
  Linux check (the four values of FIX-017) waits on the 16 GB Linux rerun (docs/phase8/open_items.yaml, Q99).

## FIX-033: the group noise floors of the value of information depended on the process's string-hash seed (analysis code, not the model)

- **Found:** 2026-10-21, phase 8 (block VOI), reading `pipeline/validation/voi.py` to add the conditional EVPPI of Q96: the
  permutation behind a group's noise floor is seeded with `abs(hash(name)) % 2**32`, the hash of the group's name.
- **Cause:** Python randomises the string-hash seed per process (`PYTHONHASHSEED` is set nowhere in the pipeline), and the groups
  are computed in worker processes, so each run (and each worker) permutes the group's rows differently: the module's docstring
  promises results identical from run to run, and the floors are not.
- **Reach:** the `floor` and `floor_share` columns of `validation/results/voi_groups.csv` and the `above_noise` flags built on them,
  and through them the floors quoted in docs/GAP_LIST.md, section 3. Not the ranking (`voi_score`, `worth_learning.csv`), whose floors
  are seeded by number, nor any model output.
- **Fix:** seed the permutation with a stable hash of the name (`zlib.crc32`), the same in every process and run.
- **Expected change:** the group floors move by permutation noise (one permutation against another) and are the same at every
  rerun; no group value (the unpermuted estimate) changes. Logged before the fix's effect was looked at.
- **Observed** (21 October, the module rerun on p6-2c20f5afd7eb with `--ranking unconditional`, the phase-7 measure, into the
  scratchpad): `worth_learning.csv`, `voi_decisions.csv`, `voi_structural.csv` and the two `*_by_voi.csv` tables are byte for byte the
  committed ones, and every group value (`evppi`) in `voi_groups.csv` is unchanged; the floors moved by up to 0.084 in a decision's
  EVPI share (up to 0.062 on the compounds' mean), and 52 of 616 `above_noise` flags changed (31 additive, 21 boosting; 4 on the
  compounds' mean: chip stock, non-fab compute and fold additive now at or below their floors, reallocation boosting now above its
  floor). As expected: the floors were one random permutation and are now a fixed one.

## FIX-037: the surge is taken off a cut's lost imports before the domestic response reads them (logged, not fixed: for the normal process)

- **Found:** 2026-10-22, the performance work (docs/perf; the batch China block's author), reading `model/china.py` `_groups`: the
  comment says the surge is "taken off after the response below", but `lost[max(first - 1, 0)] -= surge * ...` comes before
  `deliveries = a0 + a_tool * lagged(np.maximum(lost, 0.0), ...)`.
- **Reach:** the variants `surge` and `mechanisms_all` only, and only draws whose cut starts at step 0 (`scenario.cut_start_q` < 0.5):
  there `max(first - 1, 0)` is step 0, the same step the response reads, so the surge lowers the loss the domestic tool response sees
  and the response is understated. Where the cut starts at step 1 or later the subtraction falls on a step before the cut and changes
  nothing. No headline claim's default reads it.
- **Fix (not applied in the performance task, whose rule 6 forbids changing outputs):** subtract the surge after `deliveries` is
  computed, as the comment says. The batch twin (model/bchina.py) reproduces the current behaviour and would change with it.
- **Expected change:** the two variants' delays in the draws with a cut at step 0; nothing else.

## FIX-038: the binding part slot (`limit`) among exactly tied slots depends on the process's string-hash seed (logged, not fixed)

- **Found:** 2026-10-22, the performance work: `model/china.py` builds the slots of a group as `{s["slot"] for s in mine}`, a set
  of strings, whose iteration order depends on PYTHONHASHSEED; `min(up, key=up.get)` then picks the first of exactly tied slots in
  that order.
- **Reach:** the per-step `limit` label (and model.run's `bind_part` diagnostic) in steps where two slots of a group keep exactly the
  same number of tools running; no number the model reports. The batch twin keeps the per-draw order of its own process.
- **Fix (not applied):** iterate the slots in a fixed order (`dict.fromkeys`, as FIX-001 did for the West stage).
- **Expected change:** none to any reported number; the label is the same in every process.

## FIX-039: the raw layer could hold only one capture per source (evkit adoption, section 1.5; a structural change to the raw layer, not to the model)

- **Found:** 2026-10-22, bringing the evidence kit in (`~/Projects/MATCH_ingest/docs/CLAUDE_CODE_PROMPT.md`, item 1.5). The raw
  layer keeps one capture per source (`raw/sources/<S-id>/payload.*`, `fetch.json`, never overwritten), so a page that has changed,
  or a capture found truncated (28 HTML captures, including 7 of the 9 Wayback copies of SEC filings: the kit's trial T2b), cannot
  be captured again under its source id, and an evidence row cannot say which bytes its quote was read from.
- **Change:** later captures go beside the first, never over it: `raw/sources/<S-id>/captures/<C-id>/` (payload, WARC and the
  capture record, copied byte for byte from evkit's content-addressed store by `pipeline.evkit.project.export_to_raw_layer`), each
  listed with the SHA-256 of its payload and of its WARC in a new manifest, `raw/manifests/captures.csv`. `pipeline.raw.manifest`
  rebuilds it from the capture records, `pipeline.raw.verify` checks its hashes and that each capture sits in its own source's
  folder under its own id, and the backup bundles it (it reads the same manifests). `pipeline.evidence.ingest --capture-id` (or
  a `capture_id` column, or the `evkit capture C-...` note that evkit's claims.csv writes) checks a claim's URL and quote against
  that capture's bytes before anything is written, copies the capture into the raw layer, records the capture id in the row's
  `legacy_fields` and notes, and fetches nothing for it. `pipeline.evidence.quote_check` reads a row that names a capture
  against that capture instead of the source's first copy.
- **Reach:** the raw layer's layout and its checks; no evidence row, derivation, parameter or model output. No existing row names
  a capture, so the quote check's results are unchanged, and the first capture of every source is untouched.
- **Expected change:** none to any table or result; `raw/manifests/captures.csv` starts with its header only.

## FIX-044: the batch China block's part age bins take numpy's general power where the per-draw code takes its fast path (a Weibull shape of exactly 2, 1, 0.5, ...)

- **Found:** 2026-10-22, phase 8b (block SVC): adding 32 parameter rows moved the points of the Morris design that
  tests/test_batch_china.py::test_batch_china_morris_points takes, and the batch baseline then differed from the per-draw one
  (etch parts esc and rf_gen, up to 5e-13 in their imports). Narrowed to two values of one point: etch.rf_gen.k = 2.0 (a Morris level)
  and its mean life; the difference appears with two or more draws in a batch, in both the numpy path and the kernels.
- **Cause:** `core.weibull_bins` computes the cumulative hazard as `(age / lam) ** k` with k a number, which numpy computes through its
  fast paths for an exponent of 2, 0.5, 1, -1 or 0 (a square, a square root, ... rounded differently from pow); `bchina._bins` computes
  it for every draw at once with an array of exponents, which takes the general pow. With one draw in the batch the two agree; with more,
  a draw whose shape is exactly one of those values differs in the last bits of its bins' failure probabilities.
- **Reach:** only draws whose Weibull shape (`<part>.k`) is exactly one of those values: the Morris design's levels (p6sens; a shape
  of 1 or 2 at the levels of [1, 4]) and fixed shape rows (none is fixed at such a value today). Sampled draws (PERT, uniform) never hit
  them. A difference in the last bits, propagated: the Morris elementary effects of p6sens; no headline number.
- **Fix:** `_bins` computes the cumulative hazard draw by draw, `(age / lam_i) ** k_i` with draw i's numbers, the per-draw code's
  operation (it is computed once per parameter set and cached).
- **Expected change:** the batch block equals the per-draw block at the Morris levels as it already did elsewhere; the canonical run's
  p6sens Morris and Sobol results move in their last digits at most; nothing else. Logged before the fix's effect was looked at.

## FIX-046: the import qualification pipeline counts the tools already in it at the start twice

- **Found:** 2026-10-22, the CTS comparison's verifier (research/DUVi/verification_R2.md), confirmed by the lead against the parameter
  notes: `litho.N_W0` (and every group's `<g>.N_W0`, sized from it) is the fleet **acquired** by 2027Q1, including the 2026 imports
  ("343 ... ('acquired' is not installed) plus three more quarters of 2026 imports"), and the model counts all of it as working from t=0;
  under `model.import_qual: pipeline` (the default since phase 7, Q3) `china._groups` also releases into the working fleet, over the first
  `fleet.import_qual_lag_q` steps, "the imports already in the pipeline at t=0, at the t=0 rate" (`_pipeline(..., fill=m0[0], ...)`):
  the same tools, imported in the quarters before the start, counted a second time as they arrive.
- **Reach:** every run under import_qual pipeline: the working fleet over the first 2-8 quarters is too large by up to
  lag x the t=0 import rate (about 30-120 scanners at litho's central rate), in the baseline and every scenario alike (the backlog is not
  cut), and the groups whose fleets are sized from litho's. The relative delays move only through the larger fleet; the absolute
  outputs more.
- **Fix:** keep N_W0's meaning (acquired) and the pipeline; the working fleet at t=0 is N_W0 less the backlog the pipeline will release
  (the t=0 import rate x the lag's steps, on the share the pipeline applies to: `ai_import_share`), so each tool enters production once.
  In both implementations (model/china.py and its batch twin model/bchina.py with the kernels), with the old count as a named variant for
  the chain. Applied in phase 8b as a chain step of its own.
  Done (phase 8b, FIX046): `model.import_backlog` once (default) | twice (variant `fix046_old`, the rule before, in every phase-7 and
  phase-8 chain step). Under once `china.import_backlog` (and `bchina._import_backlog`) takes the backlog, `ai_import_share` x the t=0
  import rate x dt x min(lag steps, horizon), off `<g>.N_W0` for every group under the pipeline; the working fleet at t=0 then sizes the
  per-tool throughput, the vendors' fleets (service_vendors share) and the parts' slots, pools and age bins; the import rates
  (`M0_rel` x litho.M0 / litho.N_W0 x N_W0) and the fleet shares' growth stay on the acquired fleet. A guard (`china.BACKLOG_CAP`, 0.9 of
  N_W0) scales the release rate down where the ranges' joint corner would put the whole fleet in the pipeline (in 2,000 sampled
  draws: none under the default, one HBM group in one draw under import_qual_all). The kernels take the fleets as inputs and are unchanged. The SMIC backtest keeps twice explicitly (its litho.N_W0 is
  the scanners *working* at 2022Q4, B20-001); YMTC and the light-source backtest have no pipeline. docs/phase8b/readings/FIX046.md.
- **Expected change:** the working fleet over the first quarters falls by the backlog; the baselines' outputs early in the run fall;
  the relative delays move a little either way. Logged before the fix's effect on any result was looked at.
- **Observed** (22 October, the phase 8b chain run p8bchain-20261022-1530-all, step FIX-046 against step Q5 supersessions on the same
  1,000 draws at the lead slice; docs/phase8b/CHAIN_OF_EFFECTS.md): the relative delays move a little either way, as expected. Installed
  compute, M with TC: median +0.02 / +0.05 / +0.03 months at 8 / 16 / 28 quarters (5th to 95th percentile -0.28 to +0.41 at 28), the
  other policy pairs alike and under full priority about 0; compute in use (trend) +0.06 at 16 and 28. The chain carries relative
  delays, not the baselines' absolute outputs, so the expected fall of early baseline output is not measured there; by construction
  (docs/phase8b/readings/FIX046.md) capacity at t=0 does not fall, because the per-tool throughput is calibrated on the working fleet, and
  later baseline capacity comes out slightly higher than under the old count, against this entry's expectation.

## FIX-047: the value of information ranks parameters the canonical model does not read

- **Found:** 2026-10-22, re-selecting the elicitation targets on phase 8b's canonical run p6-8b51de7f305a (QV4,
  docs/evkit/readings/QV4.md): two of the ten targets, west.inp.supply_ratio0 (rank 10, T31) and west.germanium.design_out (rank 14,
  T33), change no output at the canonical settings. Under the default `west_supply: own_gate` InP reads west.inp.supply_own, not
  supply_ratio0 (model/bwest.py `_sites`); moving either parameter from its low to its high under four retaliation cuts on 500 draws of
  the batch West block changed the West's compute in 0 of 2,000 cases each.
- **Reach:** pipeline.validation.voi's ranking (worth_learning.csv), and through it the gap list, the elicitation targets and evkit's
  campaign selection. A parameter the model never reads has a value of information of exactly zero; its score above the permutation
  noise floor (40 permutations, ~969 learnable parameters) is noise.
- **Fix:** give a parameter that the canonical configuration does not read (detected from the model, with a test, not listed by hand)
  a value of information of zero and mark it in worth_learning.csv, so the ranking, the gap list and the targets skip it. To be made
  with evkit section 5's re-run of the value of information.
- **Further reach** (same day, the definition cards, docs/evkit/readings/EVKIT4.md): of the 27 top-60 targets evkit preflight flags,
  13 (21% of the top 60's value of information) cannot affect the plan's decisions. Never read at the canonical settings:
  west.inp.supply_ratio0, west.yttrium.sub_cover and .alpha (yttrium off, in no retaliation set), etch.service_loss (etch fades by its
  subsystem table), conv.ces_sigma (bottleneck_mode min). Read only outside the decisions' pairs (TC, TCf, R0):
  west.optics_module.sub_end_yr and .resp_lag_q (R4 only); no effect anywhere: west.electronics.resp_lag_q, .sub_end_yr, .dc_share,
  west.pv.resp_lag_q. No effect in 300 draws under TC: west.germanium.design_out, west.faraday.resp_lag_q. Likely cause: the West rows
  sit in the copula group west_adjust (|rank correlation| with its factor 0.64-0.68), and the plan's conditional_on_factor holds only
  china_soften fixed, so they inherit the factor's value; the rest look like false positives of the noise floor. The fix therefore has
  two parts: zero for a row no decision pair reads (detected from the model, under the decisions' own pairs), and west_adjust held
  fixed like china_soften (a change to the plan's measure: a deviation, as D186 was for china_soften).
- **Expected change:** the parameters above leave the ranking or fall below the noise floor and those below move up; West's block,
  first in evkit targets with the cards (0.348), falls. Logged before the fix's effect was looked at.
- **Made** (29de0ef; deviation D201; written before the new canonical run's ranking was seen): pipeline/validation/reads.py, in two
  stages on the canonical configuration's lead slice, the run's own first 50 draws and the decisions' four pairs. (1) Rows never
  read: a parameter dict that records its reads (rows read through p["_rows"] count). (2) Rows read but moving nothing: each read row
  moved to its farther bound, draw by draw, against the draw's own output (every pair's relative installed delay, every quarter).
  Reads alone did not catch the first case: model/west.py reads every input's supply_ratio0 and then replaces it with supply_own,
  so west.inp.supply_ratio0 is read and inert. On the canonical parameters: 297 learnable rows never read, 186 read and inert
  (among them west.inp.supply_ratio0, west.germanium.design_out, every west.electronics.* and west.optics_module.* row,
  west.pv.resp_lag_q). conv.ces_sigma and etch.service_loss are never read; west.faraday.resp_lag_q moved an output, so it stays.
  voi scores the rows zero and marks them (moves_decisions); west_adjust joins conditional_on_factor. Tests: tests/test_reads.py.
## FIX-048: the census-correction rule stopped short on a correction of a correction, a stated rule and a missing decision (evkit section 3.2; evidence-layer machinery, not the model)
- **What:** `pipeline.validation.census_rule apply` had five gaps:
  - (a) It treated a derivation it had rewritten for an earlier correction as done for good. A later correction of a row the
    derivation reads was therefore never carried, including a correction of the correcting row itself (B10-002 -> B10-002-c1 ->
    EVK32-B10-002-c1). The derivation kept reading the superseded row, and `check` reported it as stale.
  - (b) It reported the decision on a chain's first link (Q3-D-051, Q6-2-036) as "not reached".
  - (c) It had no rule for repointing a `stated_rule` derivation (t.us_rule, t.NL_measure, t.apa_overlay), whose values live in its own
    args, so it stopped there.
  - (d) It carried only the collections CEN7, AUD7, AUD8 and Q8, not evkit's repairs.
  - (e) It could not run at all after phase 8b: Q8-LC-01's correction of Q5-P11 reaches t.apa_overlay, and
    validation/census/rule_phase8.yaml had no decision for it. `check`, which the tests run, does not look for missing decisions.
  - (f) The phase-7 links (`pipeline.derivations.links`, checked by tests/test_evidence.py) did not know about later corrections:
    - A link held because the census corrected its evidence lost its hold once the census row was corrected again.
    - An "informed" link added its original row back beside the correction the derivation now reads.
    - It cut off everything the census rule had appended to the reason after the link's sentence.
- **Fix** (commits 1fde3b1, 3ded91b, 399e748, each with tests in tests/test_phase8_ev.py):
  - (a) A derivation counts as done only if it carries the rule's mark **and** reads no corrected row (`applied_already`). Its reason is
    then told only of the new corrections.
  - (b) A decision on an earlier link stays reached when its chain ends at a correction the rule reaches (`unreached`).
  - (c) `stated_rule` is repointed like a judgement.
  - (d) Any collection named EVK* is carried.
  - (e) The decision for Q5-P11 is the lead's commit 41077dd on main (found by R3), cherry-picked here.
  - (f) The links follow chains of corrections (`_corrected_from`, `_corrections`) and keep a reason that already holds their sentence.
    This is in the next commit, with a test in tests/test_evidence.py.
- **Expected change:** no parameter value moves. The EVK32 corrections change no value (each `corrections:` decision says so), and
  `apply` checks that every parameter it does not plan to move keeps its values.
- **Observed:** as expected. This entry was written after the fix was applied, in the same step, not before. No parameter value
  changed, the parameter-table version is unchanged (9123261098f9), and `census_rule check` holds.

## FIX-049 (EVKIT 3.1; numbered FIX-047 on its branch, renumbered at the merge: FIX-047 and FIX-048 were taken): evkit's browser tier failed on a page that navigates away from its first document (evkit capture code, not the model)

- **Found:** 2026-10-22, evkit prompt item 3.1 (re-capturing truncated sources). cloud.tencent.com and bidcenter.com.cn serve a bot
  check that sets a cookie and replaces itself with the real page; `pipeline.evkit.browser.browser_capture` read the body of the
  response `page.goto` returned only after the page had settled, and the browser had dropped it ("Response body is not available for
  a response that was navigated away from"): the capture failed with an exception.
- **Fix:** the response handler reads each main-frame document's body on arrival; the capture keeps the last document response of
  the URL the page ended on (its status, headers and served bytes in the WARC), falling back to goto's response as before.
  tests/evkit/test_pipeline.py::test_browser_capture_page_that_navigates_away (run with EVKIT_BROWSER=1).
- **Reach:** captures made with the browser tier only; no evidence row, derivation, parameter or model output.
- **Expected change:** none to any table; pages behind such a check can be captured.

## FIX-050: hbm.growth_q counts the HBM fleet's growth twice (hill-climb block HG; DECISIONS.md D-HC-04)

- **Found:** 2026-10-23, the hill-climb decision log (docs/hillclimb/DECISIONS.md, D-HC-04), confirmed by block HG on the code, the
  derivation, the evidence row and the Q7 handoff (no run looked at): `hbm.growth_q` (0 | 0.16 | 0.22 a quarter) is adopted from
  Q7-P27 (research/Q7/model_handoff.md section 4) as the growth of the SemiAnalysis path of CXMT's DRAM wafer starts allocated to HBM
  (Q7-A-094: ~30k, ~55k and ~100k wafers a month at end-2026, 2027 and 2028; (55/30)^(1/4) - 1 = 0.164, (100/55)^(1/4) - 1 = 0.161).
  That is the chain's **total** capacity, whatever mix of new lines, wafers moved to HBM and yield it comes from. The model applies it
  as a throughput gain **per tool** (`china._groups`, `gain`; `bchina._group_static`), and its parameter note says "on top of the
  fleet growth from hbm_*.M0_rel". The gain multiplies the whole fleet's throughput every step (`china._raw`: (U_W tau_W fade + U_D
  tau_D) x gain; under fleet_split the AI subfleet at its even share is the whole fleet's throughput scaled, so it is the same), the
  baseline fleet included. In the baseline each HBM group's fleet grows separately: Western imports m0 = M0_rel x litho.M0 /
  litho.N_W0 x N_W0 a quarter (central about 4% of N_W0 a quarter, linear) through the qualification pipeline, plus domestic deliveries
  a0 (A_rel_start -> A_rel_end x m0), qualified after qual_lag_q, at tau_D_rel of a Western tool's throughput; the model retires no
  tools (a tool is down only while a part is missing). So the baseline's HBM capacity grows by the fleet's growth times the total
  path: the fleet's growth is counted twice. Confirmed.
- **Reach:** every run with baseline_growth true or chain (true is the default) and hbm.growth_q above 0: the five HBM groups'
  throughput in the baseline and every scenario (the gain is the same under a cut), hence the HBM chain's capacity, whether and when
  it binds, memory_tiers' shortfall, and through them chip output and every relative delay that runs through the HBM chain. The
  logic chain has no `growth` prefix and is not reached.
- **Fix:** the row means the chain's total capacity growth G(t) (`_grown`, growth_phase two included). The per-tool gain becomes
  G(t) / F(t), where F(t) is the baseline fleet's own capacity relative to t=0, as the model builds it with no cut: the working fleet
  n0, plus the imports m0 through the qualification pipeline, plus the domestic deliveries a0 after their qualification lag at
  tau_D_rel, summed up to the step before (the run's own order), with no retirement because the model retires none. Each group's
  baseline capacity then follows the path (up to the tools down for parts). Floored at 1: where the fleet alone outgrows the path
  the per-tool throughput stays at its t=0 calibration rather than falling, because nothing in the evidence says a tool's throughput
  falls, and a gain below 1 would also make every tool a cut takes away cost less than the throughput it had at t=0; the chain's
  capacity then follows its fleet (above the path). The gain does not depend on the scenario. A flag `model.growth_basis`: total
  (new default) | per_tool (the rule before, variant `growth_per_tool`, in the robustness set), in the per-draw and batch code.
  The chip chain (`conv.chip_growth_q`, baseline_growth chip) is checked under the same reasoning in the same block: its row is compute
  per chip made (yield, per-die design; B9-001-c1: Goldman's unit counts were set aside as units, not per-chip growth), a quantity per
  wafer that the fleet's growth does not contain, so it is not expected to have the fault.
- **Expected change:** the baseline's HBM capacity is lower by the fleet's growth factor, by about F(t) (central about 1.1 after 2
  quarters, rising toward 2 at the horizon), so the HBM chain binds earlier and more often in the baseline; memory_tiers fills more.
  A lost HBM tool costs less absolute throughput than before (smaller per-tool gain), against a smaller baseline: relative delays of
  the HBM-reaching policy pairs move a little, either way; draws at hbm.growth_q 0 do not change. Logged before the fix's effect on
  any result was looked at.
- **Made** (7438bc6; deviations D205, D206; docs/hillclimb/readings/HG.md): `model.growth_basis` total (default) | per_tool (variant
  growth_per_tool, in the robustness set and every earlier chain step; phase 8b's chain gains a last step FIX-050). `china.fleet_growth`
  and `china.per_tool_gain` (batch twin in `bchina._group_static`); floored at 1 as above. The chip chain is unchanged (not the same
  fault: compute per chip made is a per-wafer quantity; B9-001-c1 set Goldman's unit counts aside as units). Tests: tests/test_fix050.py.
- **Seen after the fix** (baseline only, not the decisions' pairs; the readings section 4): the direction as expected, the size larger.
  At the centrals the fleet alone grows 1.2x in 4 quarters and 2.9-3.9x by the horizon (35 quarters), not "toward 2". The HBM chain's
  baseline capacity at 16 quarters is 6.4 chips' worth against 11.9 before, while the logic chain is 1.5. On 400 sampled draws the HBM
  chain binds in the baseline in 52% / 31% / 13% / 9% of draws at 4 / 8 / 16 / 35 quarters, against 40% / 14% / 3% / 1% before. The
  baseline chip rate is unchanged at the median and 5-14% lower at the 5th percentile. The relative delays are left to the lead's chain
  step FIX-050.
- **Observed** (23 October, the phase 8b chain run p8bchain-20261023-hc1, step FIX-050 against step FIX-046 on the same 1,000 draws;
  relative delay on installed compute, medians at 8 / 16 / 28 quarters): the median paired difference is 0.00 months at every
  quarter in every pair. The level medians move a little: M, TC 8.99 to 8.93 months at 16 q (27.12 to 26.85 at 28 q); M-fold, TCf
  8.64 to 8.41. The canonical run p6-6fa8548e7d22, with round 1's other changes, gives 8.9 months at 16 q (was 9.0). As logged, the
  decisions barely move. The baseline level is now right, and hbm.growth_q's value of information rises to 6% (fourth): it now
  measures something the decisions read.

## FIX-051: the truce collapse's split depth rows lost their common draw (hill-climb block FX1; DECISIONS.md D-HC-23, AR.md M1)

- **Found:** 2026-10-23, the adversarial review (docs/hillclimb/readings/AR.md, finding M1), confirmed by block FX1 on the code and
  configs/toy.yaml (no run looked at). Block TS (D217) split the truce collapse's depth into retal.TC.depth (tungsten, inp, battery),
  retal.TC.depth.metals (gallium, germanium) and retal.TC.depth.ree (dy_magnet, nd_magnet, faraday), and put the two group rows in the
  copula group `fold` beside the shared row (pattern "retal.TC.depth.*"). `model.core.sample` gives every ranged row its own random
  stream, keyed by its name, and moves a group member only through the one-factor Gaussian copula (`couple`) with the fold factor at
  sample.fold.corr (0 | 0.5 | 0.9, a placeholder). So the three rows are drawn as three partly independent quantiles. Before the split
  all eight truce-collapse inputs read one draw of one row: perfect co-movement. A truce collapse is one decision, and the split was
  meant to give the input groups their own ranges, not to change how they move together; TS.md gives no evidence for the decoupling
  and D217 does not state it as a change of its own.
- **Reach:** runs with model.tc_depth split (the default since TS) and a truce-collapse text (TC, TCf, TC6): the West-side delay under
  those texts (the joint tail where every input is cut deep at once is thinned), hence every pair with TC or TCf, the headline's
  relative delays, the decisions, the robustness specs and the chain step "TC depth split". The rows' draws enter no other text.
  Under tc_depth shared (variant tc_depth_shared and every chain step before TS) the group rows are drawn but not read: no output moves.
  Morris's one-at-a-time design draws every row independently by construction and is not reached; the Sobol designs move a group
  member with its factor and are reached.
- **Fix:** the three rows are comonotonic: retal.TC.depth's quantile (its own stream, moved with the fold factor as the single depth
  was) is shared by retal.TC.depth.metals and retal.TC.depth.ree, each mapping it through its own range and family (PERT). One depth
  quantile, three ranges. A flag `model.tc_depth_draw`: comonotonic (new default) | fold (TS's rule, variant tc_depth_fold, in the
  robustness set and every earlier chain step), applied in `model.core.sample` (which the per-draw and batch blocks both read) and in
  the Sobol designs (model.scenarios.sobol, model.phase2.sobol). Where the shared row is fixed (an override, as in model.depthslices'
  held settings) a group row takes the quantile the shared row's draw would have had, so holding the depth moves no other row's
  draw (amended in the block before any run: the first wording, "keeps its own draw", broke depthslices' common random numbers).
- **Expected change:** under split, the three depths move together: the draws where every TC input is cut shallow (or deep) at once
  are restored, so the West-side delay's spread under TC and TCf widens a little and its centre barely moves; the medians of the TC
  and TCf pairs' relative delays move little (each input's own marginal is unchanged). Under tc_depth shared nothing moves: the shared
  row's draws are unchanged and the group rows are not read. Logged before the fix's effect on any result was looked at.
- **Made** (fedf7a4; docs/hillclimb/readings/FX1.md): `model.tc_depth_draw` comonotonic (default) | fold (variant tc_depth_fold, every
  earlier chain step; not in the robustness set, and phase2.robustness refuses a spec whose tie differs from the base's);
  `core.tied_rows`, `core.sample(tied=)`, `core.tie` (the Sobol designs). The phase-8b chain gains a last step FIX-051, with D-HC-23's
  retal.TC.depth.metals 0.79 -> 0.6 (phase8b.old_rows keeps 0.79 before it). Tests: tests/test_fix051.py.
- **Seen after the fix** (draws only, 1,000 at seed 1; outputs left to the lead's chain step): Spearman correlation of the shared row
  with the metals and rare-earth rows 0.52 / 0.50 -> 1; P(all three depths below 0.75) 0.020 -> 0.069; means unchanged (0.854 /
  0.868 -> 0.870 / 0.849 -> 0.854).

## FIX-052: customs_cu1 counts lithography's 2024 months twice (hill-climb block FX1; DECISIONS.md D-HC-23, AR.md D1)

- **Found:** 2026-10-23, the adversarial review (AR.md, finding D1), confirmed by block FX1 on the code. pipeline/evidence/customs_cu1.py
  `quarterly` concatenates Comtrade's monthly records before 2025-01 with every GACC record. GACC's "A" export
  (raw/trade/gacc/gacc_import_A_*.csv, lines 84862031/39) starts at 2024-01, so for the two lithography groups (litho, litho_nl) each
  2024 month is counted from both sources. Every other group's GACC export ("D") starts at 2025-01 and is not affected. The annual
  counts read Comtrade's annual records (2019-2025) and GACC's 2026 months only, so they are right.
- **Reach:** evidence rows CU1-001 (litho) and CU1-010 (litho_nl): their 2024 quarters and their "mean 2023-2025 a quarter" (the
  quantity text; their values, the 2025 annual counts, are right); the text built on them: "lithography fell by two thirds from 2024Q4"
  in docs/hillclimb/readings/CU.md, GR.md, FC.md and D212's reason (analysis_plan/deviations.yaml, a record: corrected here, not edited).
  No derivation reads these quarters (etch.rate_q reads the annual counts; the F8-F14 forecasts and block BX read their own series),
  so no parameter value is expected to move.
- **Fix:** one source per month: GACC where it has the line's month, else Comtrade (never both); a test that each group's quarters of
  a calendar year sum to its annual total where both are complete. CU1-001 and CU1-010 (and any other CU1 row whose quarters or means
  change) get superseding rows through `pipeline.evidence.ingest` with `supersedes`, carried by `pipeline.validation.census_rule apply`.
- **Expected change:** lithography's 2024 quarters halve (the review's figures: 2024Q4 297, Dutch 82; the year 958, Dutch 275); its
  2023-2025 quarterly means fall (about 312 -> 232, Dutch about 82 -> 59). Lithography's 2025 quarters stand 32-51% below 2024Q4
  (Dutch 24-46%) and the year fell 958 -> 743: "fell by two thirds" becomes "fell by about a fifth to two fifths". No parameter value
  and no model output moves.
- **Made** (block FX1; docs/hillclimb/readings/FX1.md): `customs_cu1.quarterly` takes each line's month from GACC where its export has
  it, else from Comtrade (tests/test_customs_cu1.py: a month both sources hold is GACC's alone; every group's quarters of 2023-2025 sum
  to its annual count within Comtrade's revisions of up to five machines in 2023). The two sources agree on every 2024 lithography
  month, so either would do. CU1-001-c1 and CU1-010-c1 (collection AR1, evidence/hillclimb/cu1_fix052_claims.csv) supersede the two
  rows, with only the 2024 quarters, the 2023-2025 means and the source text changed: lithography 2024Q1-Q4 386/448/488/594 ->
  193/224/244/297, mean 312.3 -> 232.5 a quarter; Dutch 108/132/146/164 -> 54/66/73/82, mean 81.8 -> 58.9. No other CU1 row changes.
  `census_rule apply` (it now carries collection AR1: a machinery commit before use) repoints etch.M0_rel, etch.rate_q and
  litho.N_W0 to the new rows with decisions in validation/census/rule_phase8.yaml; no value and no grade moves. The sentence is
  corrected in CU.md, GR.md and FC.md. D212's reason (analysis_plan/deviations.yaml), a record, is not edited; its "lithography's
  [count] fell by two thirds from 2024Q4" should read: lithography's 2025 quarters stood 32-51% below 2024Q4 (Dutch 24-46%) and its
  year 22% below 2024 (958 to 743). D212's argument stands on etch's steady pace; the fall it sets against is smaller.

## FIX-053: scarce_life both can keep more West compute than the baseline when an input is short at baseline (hill-climb block FX3; DECISIONS.md D-HC-26, AR2.md M6)

- **Found:** 2026-10-23 by block SO (docs/hillclimb/readings/SO.md section 9): tests/test_model.py's
  test_scarce_life_west_keeps_hardware_only_when_short_of_hardware checks, over 40 draws under west_supply own_net and the sweeping
  retaliation text, that scarce_life both never keeps more West compute than max(the baseline, the same scenario without kept
  hardware). Under SO's new west.nd_magnet.supply_own (draw 22: 0.81, magnets short at baseline, which own_net does not floor) it
  keeps up to 0.14% more than both; the common pool set to the same ratio fails the same way, so the bug predates SO. SO pinned the
  test to nd_magnet_supply_common, and the second review (AR2 M6) asked for a FIX entry instead.
- **Reach:** West runs with model.scarce_life both (the variant scarce_life_both; the default is china) under a west_supply that lets
  an input be short at baseline (own_net; own_gate floors in-gate and tracked inputs at the baseline's orders). scarce_life both is
  not a robustness spec and not in the chain: no reported number is reached. Neither the default nor any reported spec.
- **Why the invariant should hold:** scarce_life both keeps old hardware in service for the share west.hw_keep_share of what a layer
  is short of the baseline's hardware at the same date (west.py, `gap`). It is meant to fill a gap a cut opens, never to run more
  than the baseline does; the kept hardware is old stock, not new supply, so it cannot add capacity the baseline would not have had.
  The scenario's own fixed-life result can exceed the baseline (a cut that slows site building frees an input short at baseline for
  power sources), and the test allows that; the kept hardware should add nothing on top of a scenario already at or above the
  baseline's compute.
- **Fix (planned, before its effect is looked at):** diagnose which quantity the kept hardware lifts past the baseline (the layer gap
  is taken against the baseline's hardware, which caps each layer, but compute also reads the scenario's own power); if the cause is
  local to the keep rule, cap the kept hardware so that the hardware it adds does not take compute past max(the baseline's, the
  scenario's without it) at that date, in west.py and bwest.py alike, and unpin the test (it runs under the default again, with an
  own_net case). Otherwise keep the pin as an explicit xfail(strict=True) naming this entry.
- **Expected change:** none to any reported number (the spec is not reported); under scarce_life both x own_net with an input short
  at baseline, at most 0.14% of West compute at the dates it binds. Logged before the fix's effect on any result was looked at.
- **Cause** (found after the entry above, on draw 22 of the test's 40 under own_net and the sweeping text): each kept layer is capped
  at the baseline's layer, but the West's hardware in service mixes the layers, (1 - essential) x the layer furthest ahead +
  essential x the layer's own, and the furthest-ahead layer (chips) is higher in the scenario than in the baseline (a cut that slows
  building frees magnets for chips' power): kept optics, capped at the baseline's optics, then lift the mix 0.04% above the
  baseline's at quarter 26 (C 3.9406 against 3.9392; without kept hardware 3.8772). The cause is local to the keep rule.
- **Made** (block FX3): model/west.py: with scarce_life both and a base, the hardware in service is capped at the baseline's
  hardware in use at that date (its compute / west.eta_W), never below what the scenario has without kept hardware, so kept
  hardware fills a gap and never adds compute past the baseline. model/bwest.py does not support scarce_life both (supports() is
  False and the caller falls back to west.simulate), so it needs no change. tests/test_model.py's scarce_life West test is unpinned
  (nd_magnet's supply at the default) and runs its 40 draws under the default west_supply and under own_net.
- **Seen after the fix:** the 40 draws under both settings: no step where kept compute exceeds max(baseline, scenario without kept
  hardware) (before: draw 22, up to 0.04% above at quarter 26 under the test's setup; SO reported up to 0.14% under its own). No reported spec or chain step uses scarce_life both, so
  no reported number moves and no chain step is added.
- **Follow-up** (block FX4; AR3 M10): the cap above was on the combined hardware in service only, so the per-layer diagnostic
  out["hw"] could show more kept hardware than the capped total uses. It now gets the same cap (each layer at most the baseline's
  hardware in use, never below the layer without kept hardware). Nothing reads out["hw"] for C (the baseline's own out["hw"], read
  for the layer gap, is uncapped since a baseline has no base), so no C, no reported number and no chain step moves. The test's 40-draw
  bound held by construction of the cap, and since D-HC-27 none of the 40 draws has magnets short at baseline (draw 22's
  west.nd_magnet.supply_own is now 0.87): the test now adds draw 22 with SO's 0.81 under own_net and requires the bound to fail
  for it with the cap lifted (0.11% above max(baseline, scenario without kept hardware); 0 with the cap), so it can fail.

## FIX-054: the reports state Monte Carlo estimates as categorical findings without their Monte Carlo error (hill-climb block MC)

- **Found:** 2026-10-23 16:20 by the lead, on the canonical run p6-10a81535e424 (1,000 draws): docs/DECISION_BRIEF.md section 2 reads
  the policy choice for M-full, TC at 16 quarters as "-0.03 (no bill)" and the depth sweep's crossing as 0.87. From the run's
  draws.parquet (relative_installed, lead slice) the mean is -0.029 with a Monte Carlo standard error of 0.084 (sd / sqrt(n)); the
  run cannot tell the sign of the mean, so "no bill" is a coin toss stated as a decision. Shares of draws compared with the
  robustness lines (0.9, 0.7, 0.1) and the headline medians and 5/95% bands also carry Monte Carlo error that no report states.
- **Reach:** reporting only. docs/DECISION_BRIEF.md (pipeline.reports.decision_brief: the depth table's choices and crossing, the
  robust readings of the headline and scenario tables, the binding specifications' shares, the EVPI lines), docs/MODEL_CARD.md
  (pipeline.reports.model_card: the headline medians and bands, the robustness counts), and model.depthslices' output files (which
  carry no standard error). No model number, verdict, gate or decision rule changes; no chain step.
- **Fix (planned, before its effect on the brief or the card is looked at):** one helper, model/mcerror.py: (a) a mean against a
  decision threshold: SE = sd / sqrt(n) of the per-draw values (each already a paired difference of China's and the West's delay on
  common random numbers); |mean - c| < 2 SE is reported as "too close to call at n draws (mean x, MC s.e. y)" in place of
  "enact" / "no bill"; the depth sweep's crossing is reported as within Monte Carlo error when the mean at either grid depth beside
  it is within 2 SE of c; (b) a share of draws against a line (robust 0.9, fragile 0.7, robust false 0.1, the 0.5 split): binomial
  SE at the line, sqrt(t (1 - t) / n); a share within 2 SE of its line is marked "within Monte Carlo error" beside the unchanged
  verdict; (c) a quantile (median, 5%, 95%): the distribution-free order-statistic 95% interval, X_(l) to X_(u) with l and u the
  binomial(n, q) 2.5% and 97.5% points, shown once in the model card's headline. model.depthslices writes each policy row's
  standard error (and the flip table's margins' standard errors) from the next canonical run on; for runs before it the brief takes
  the drawn column's error from draws.parquet and, for the held-depth columns, the drawn column's error as a stated stand-in. The
  plan's policy-choice text gains the reporting rule (deviation D233); the rule "enact if expected delay > c" stays.
- **Expected change:** labels only. The M-full, TC policy cell and the depth sweep's crossing read "too close to call"; other cells
  within 2 SE of 0 likewise; some robust readings gain a "within Monte Carlo error" mark; the model card's headline gains its
  quantiles' intervals. Logged before the change's effect on any report was looked at.
- **Made** (block MC; docs/hillclimb/readings/MC.md): model/mcerror.py; pipeline.reports.decision_brief (policy_cell, flip_text,
  reading_mc, share_mc, indifferent_note), pipeline.reports.model_card (mc_band, mc_verdict_count); model.depthslices writes `se`,
  `n_draws` and `margins_se`; analysis_plan.yaml's two monte_carlo_error texts (D233). Tests: tests/test_mcerror.py.
- **Seen after the fix** (canonical run p6-10a81535e424): the M-full, TC drawn cell reads too close to call (mean -0.03, s.e.
  0.08); the crossing at 0.87 is within Monte Carlo error with the stand-in s.e. (the mean at 0.85, +0.16, against 2 x 0.084); every
  other policy cell is decided. Eight scenario-table readings and one binding share (idle_tools 0.68 against 70%) are marked. 13
  full-set verdicts (5 at the 0.9 line, 8 at the 0.7 line) and 102 robust-false readings rest on a share within 2 s.e. of their
  line. A 200-draw check of the stand-in (held depths 0.85 and 0.9, M-full, TC, the canonical draws' first 200) puts the held-depth
  sd at 0.94 and 1.01 times the drawn sd, so at 0.85 the exact s.e. is about 0.079 and the mean is about 2.05 s.e. from 0: on the
  edge, which the next canonical run's own margins_se settles. Amended after the first look: the "split" line (0.5) is counted
  only where the 70% line does not already decide the verdict (with 0.7 > 0.5 it never does), which took the first count's 58
  split cases out (none could change a verdict).

## FIX-055: the brief and the card omit the compute-in-use outcomes the plan requires beside the headline (hill-climb block MC, from AR4 A2)

- **Found:** 2026-10-23, the fourth adversarial review (docs/hillclimb/readings/AR4.md, A2), passed to block MC by the lead.
  analysis_plan.yaml lists relative_used_trend and relative_used_flat under outcomes_beside and in H1's `beside:`; neither
  docs/DECISION_BRIEF.md nor docs/MODEL_CARD.md shows them.
- **Reach:** reporting only (pipeline.reports.decision_brief section 1, pipeline.reports.model_card's headline). No model number moves.
- **Fix (planned, before its effect on the documents is looked at):** the brief's section 1 gains a table of the three measures
  (installed, which leads by the plan; compute in use, share rising; compute in use, share flat) for the three responses, each with
  median (5-95%) and the share of draws over 1 and 3 months from headline_grid6.csv, the share over 3 marked where it is within
  Monte Carlo error of the plan's 90% line (FIX-054); the card's headline gains the two used rows with their quantiles' Monte Carlo
  intervals, and one sentence that installed compute leads and the used readings show how much of the delay falls on compute China
  was using.
- **Expected change:** new rows only; every existing number unchanged.

## FIX-056: the card's "claim to watch" does not name the certification scenario it is conditional on (hill-climb block MC, from AR4 A3)

- **Found:** AR4 A3: the card's sentence on '> 3 months at 16 quarters, US holds, no reallocation' (0.957) holds under the default
  scenario C-B-fast, the strongest filing; it does not say so.
- **Fix (planned, before its effect is looked at):** the sentence names C-B-fast and gives the same claim's share under C-A and
  C-none (headline_grid6.csv, lead slice) in the same sentence, as conditions, never averaged.
- **Expected change:** wording and two shares added to one sentence.

## FIX-057: the months are reported without the share of China's compute the bill removes (hill-climb block MC, from AR4 D1)

- **Found:** AR4 D1: the delay is measured on China's own baseline growth path, so the months depend on the growth path used; the
  share of China's no-cut compute kept at 16 quarters (AR4's 100-draw script: 0.675) is reported nowhere.
- **Reach:** reporting, and one more per-draw series written by model.p5out (the lead slice's p5_draws.csv, hence draws.parquet):
  d_china, the log ratio of China's installed (frontier-usable) compute to its no-cut baseline, which phase2.series and the batch
  layer already compute for every draw. No model number changes.
- **Fix (planned):** model.p5out keeps d_china; the brief's section 1 says the months are on China's own growth path and gives the
  share kept, exp(d_china) (median and 5-95%), at 16 quarters for the three responses, where the run's draws carry it; a run before
  this fix says the share is not in its outputs and comes with the next canonical run. The card's headline gives the same line.
- **Expected change:** none in the canonical run's documents beyond the sentence; the next canonical run's draws.parquet gains a
  series and the documents its value.

## FIX-058: the brief names the specifications that lower a claim but not those that raise the delay past its band (hill-climb block MC, from AR4 B1)

- **Found:** AR4 B1: service_reach_broad gives a median of 18.65 months at 16 quarters (US holds, no reallocation), above the
  default band's 95th percentile (18.14); a spec that raises the delay never binds a '> X' claim, so the robustness floors and the
  binding lists never show it.
- **Fix (planned):** the brief's section 2 gains a line per headline pair at 16 quarters naming each spec whose median (lowest of
  the bottleneck rules' medians, as the binding lists take the lowest share) exceeds the default's 95th percentile, with its median
  and its class (validation/robustness/spec_classes.csv), from the run's robustness_draws.parquet where it is here.
- **Expected change:** a new line; nothing else.
- **Amended after the first look** (said so here, not hidden): the first build took each spec's lowest median over the
  bottleneck rules, as planned above; that compares a spec under ces or yield with a band drawn under min, and dropped
  service_reach_broad (17.16 under ces) though its median under the band's own rule is 18.65. The line now compares each spec's
  median under the run's default bottleneck rule (min) with the default band under the same rule: like with like.

## FIX-059: the card prints the first-order variance index as a "variance share" though the indices sum to about 9.4 (hill-climb block MC, from AR4)

- **Found:** AR4 ("Other fixed choices"): validation/results/variance_share.csv sums to 9.53 over 995 rows (worth_learning.csv's
  column: 9.36 over 980) because under the copula each member of a group picks up the group's common factor; the card prints
  "variance share 12%" as if a share of a whole.
- **Decision:** label, not normalise. Each value is the first-order index Var(E[Y | X_i]) / Var(Y) of one row, which is correct as
  that row's own index; with correlated inputs the indices overlap and no rescaling makes them a partition (dividing by 9.4 would
  understate every row by the same arbitrary factor). The value of information already conditions copula members on their factor
  (Q96) and remains the ranking measure.
- **Fix (planned):** the card calls the column "first-order index" and states once that the indices overlap under the copula and
  sum to the printed total, not to 1.
- **Expected change:** wording only.

## FIX-060 (numbered FIX-055 on its branch; renumbered at the merge, block MC took FIX-054 to FIX-059): idle_tools counts the slack the model already holds twice (hill-climb block IT; AR4.md A1; verifier VX)

- **Found:** 2026-10-23 by block IT (docs/hillclimb/readings/IT.md section 1), auditing the idle pool AR4 A1 asked about. Code:
  model/china.py allocate (the `idle_tools` takes), model/bchina.py allocate and realloc_static, model/bchina_jit.py _alloc_block.
  A deterministic check on the table's centrals (MIRROR, policy none, idle.etch, idle.hbm and idle.warehoused set to 0) gives the
  logic groups' t=0 utilisation litho 0.627, etch 0.836, track 0.57 (the HBM chain binds); at quarter 16 the litho group's chips
  fall to 0.633 of the baseline's without the pool, and idle.logic.share 0.2 restores them to 1.000 of the baseline's.
- **What is wrong (three things, one rule):**
  1. *Double count with the headroom structure.* Each group's capacity at t=0 is calibrated on its whole acquired fleet (litho.N_W0
     is CTS's acquired count, "'acquired' is not installed"; the others through <group>.headroom), and the chain's output is the
     weakest group's. A group that does not bind already holds the share 1 - util_g(t=0) of its tools idle in the baseline, and they
     already absorb a cut's first losses (the min rule). idle.logic.share's own definition is that slack ("scanner and track slack
     behind the etch constraint", SMIC SN's 0.47-0.76 of scanner capacity used), and the pool adds it again, on top.
  2. *Scope and unit.* The pool at the AI fabs is idle.<group>.share x fab_t x the working fleet, a share of every tool at the AI-
     relevant fabs, while the gap it fills is the AI subfleet's, s_t = fab_t x fleet.<chain>.ai_use_share (0.05 | 0.1 | 0.33 for
     logic). At the centrals the pool is twice the AI subfleet's whole fleet, so any loss is covered. Of it, the share (fab_t - s_t)
     sits on the same fabs' phone-chip and DRAM lines ("near"), and moves to AI lines with no reach, no lag, no ramp, no cost and
     under every policy, including none; the mix channel moves the same lines' busy capacity only under a reallocation policy, at
     its reach, lag and ramp.
  3. *Double count with the rest's headroom.* The far pool (the rest's idle tools, moved at no cost to the rest's output) is not net
     of fleet.rest.headroom, the rest's spare capacity over its baseline use (rest_headroom true), which already cushions the rest's
     own losses and is drawn from the same evidence (B14's 0.05-0.55 of China's scanners idle).
- **Reach:** only runs with model.idle_tools true: the variants idle_tools, idle_one_pool and mechanisms_all (robustness set and the
  gate; DECISION_BRIEF and MODEL_CARD figures for them), and AR4's A1 figures. The default (idle_tools false) reads none of it: no
  default number and no chain step moves.
- **Fix (planned, before its effect on any outcome is looked at):** a flag model.idle_pool. net (new default, read only under
  idle_tools): with I_g = idle.<group>.share (+ idle.warehoused.share under idle_kinds) and slack0_g = 1 - util_g(t=0),
  - the AI lines' own pool, under any policy: max(0, I_g - slack0_g) x s_t x work (the idle tools beyond the slack the model has);
  - the AI fabs' other lines (near): I_g x (fab_t - s_t) x work, moved under a reallocation policy as the mix channel moves that
    capacity: x lam x realloc.mix.reach x reached(mix), effect the mix yield, at no cost;
  - the rest's pool (far): as before but with max(0, I_g - h/(1 + h)) for I_g, h = fleet.rest.headroom when rest_headroom is true
    (0 otherwise).
  gross (variant idle_tools_gross: idle_tools true, idle_pool gross): the rule before. Per-draw and batch code (python and jit)
  alike, tested draw for draw; idle_tools_gross joins the robustness set (a deviation).
- **Expected change:** idle_tools, idle_one_pool and mechanisms_all move toward the default, by an amount not yet looked at; no
  default number moves. Logged before the fix's effect on any result was looked at.
- **Made** (block IT, 1ec732e): as planned above, flag model.idle_pool (net / gross), D234 (numbered D233 on its branch).
- **Addendum (2026-10-23, after the independent verifier, block VX, docs/hillclimb/readings/VX.md; results seen):** two parts of the
  fix above were wrong, and are corrected here. This correction is not pre-registered: VX had computed its effect before it was
  written (VX's 200-draw per-draw figures for M, TC at 16 q: net against the running t=0 slack 9.93, P(> 3) 0.925; the handoff's
  scope netted 7.92, 0.83; net as first made 10.49, 0.930). The rule as finally made (net, with the other lines netted against
  h / (1 + h) rather than S) was computed by block IT itself (5.47 months, P(> 3) 0.715; its head3.txt, 17:47) before this
  addendum and the code were committed (18:01); VX never computed that rule (VX round 2). The choice of h / (1 + h) rests on the
  model's representation of the rest (its groups are just enough at baseline plus h), which VX round 2 confirmed independently.
  1. *Which slack.* The netting read each group's utilisation from the t=0 call made before the memory tiers exist (china.py's
     `_chain_output(..., 0)` without `mem`; bchina's `chain_output(..., None)`), median litho slack about 0.55, while the running
     chain (memory tiers on from t=0, baseline included) holds about 0.3. idle.<group>.share is a stock of idle tools observed at
     t=0, so the double count is with the slack the model already holds at t=0 in the running baseline: the pools now net against
     1 - the running baseline's utilisation at t=0 (china: base["util"][g][0]; bchina: the baseline's new out["util0"], recorded at
     t=0 by the numpy loop and the kernel).
  2. *Scope.* The pool's scope (idle x fab x work under any policy) was the handoff's specification (A0b.3; research/Q3/
     model_handoff.md section 2 describes it and keeps it), so narrowing it to the AI subfleet is a re-specification, not a defect.
     net (default under idle_tools) now keeps the handoff's scope with the double counts removed: the AI subfleet's share of the pool
     net of its running t=0 slack, the AI fabs' other lines' share net of fleet.rest.headroom's h / (1 + h) (those lines are part of
     the rest, whose output carries h; the chain's slack on them is used by nothing else), under any policy. The AI-subfleet scope
     becomes the variant idle_tools_net_ai (idle_pool net_ai), live; its other lines' pool, moved through the mix channel, is also
     net of h / (1 + h) (VX point 3). gross stays as idle_tools_gross (superseded: it carries the double count).
  The variants mechanisms_all and idle_one_pool take the new net rule; their old values are not kept (no chain step or reproduced run
  reads them with idle_tools on; chain7_phase6 carries idle_pool gross for the phase-6 reproduction).

## FIX-061: unused (reserved for block IT, which took FIX-060 only; recorded by hill-climb block FX7 from AR5 section 5)

## FIX-062: the model card states robust floors and binding shares within Monte Carlo error without the mark the brief gives them (hill-climb block FX6, from VM 1c, 1d, 1b)

- **Found:** 2026-10-23 by block VM (docs/hillclimb/readings/VM.md 1c), on the canonical run p6-10a81535e424 (1,000 draws): the
  card's "Robust floors" table (pipeline.reports.verdicts_md) prints every column (full set, each certification scenario, live set)
  at 16 and 28 quarters with no Monte Carlo mark, though 17 cells rest on a deciding share within two binomial standard errors of
  its line; the worst is fold / none, 28 quarters, C-B-fast "> 1" on a smallest share of exactly 0.900, in the default scenario.
  The card's binding line prints idle_tools (0.68) unmarked (the brief marks it). VM 1d: the card's claim to watch uses its own rule
  ("within 0.02 of the line"), the brief's marginal claims likewise; the brief's upper tail compares a spec's median with the
  default's 95th percentile with no Monte Carlo error (service_reach_broad 18.65 inside that percentile's own interval
  [17.24, 18.78]). VM 1a: "within Monte Carlo error" is a per-share statement while a verdict reads a minimum over many shares,
  and no document says so. VM 1b: the two documents format the same shares differently (0.445 as 44% in the brief, 0.45 in the card;
  0.005 as 0% and 0.01).
- **Reach:** reporting only: pipeline.reports.verdicts_md (the card's floors table and binding line), pipeline.reports.model_card,
  pipeline.reports.decision_brief (the shared formatter, the marginal claims, the upper tail). No model number, verdict, gate or
  decision rule changes; no chain step; the plan's reporting rule (D233) unchanged.
- **Fix (planned, before its effect on the regenerated documents is looked at):** (a) the brief's per-cell check (reading_mc:
  the claim at the floor and the next threshold above, against the robust line by their smallest share; the claim at the ceiling
  and the next below, against the robust-false line by their largest share) is made callable on the verdict table, ROBUSTNESS.csv
  and the run's config (and the spec classes, for the live column), and the card's floors table applies it to every column at 16
  and 28 quarters: a cell resting on such a share is marked in the table and the shares are listed under it. (b) The card's
  binding line marks each listed share within 2 binomial s.e. of the fragile line (share_mc, as the brief). (c) The claim to watch
  and the brief's marginal claims use the 2 s.e. rule: the prior share against the binomial s.e. at the line, the calibrated share
  against its own printed s.e. (d) The brief's upper tail marks a spec whose median lies inside the default's 95th percentile's
  order-statistic 95% interval (model.mcerror.quantile_interval on the run's draws). (e) The card says once that the Monte Carlo
  check is per share, while a verdict reads the minimum over the run's specifications and bottleneck rules (counted from
  ROBUSTNESS.csv), so the minimum is biased slightly low and its error is not the single share's. (f) One formatter for shares of
  draws in both documents: decision_brief.pct, rounding the exact share half up (0.445 -> 45%, 0.005 -> 1%), used by the card
  for the shares it prints as percentages and for the compute-in-use shares the brief also prints.
- **Expected change:** marks and wording only: about 17 floor cells and the idle_tools share marked in the card; the claim to
  watch stays "not marginal" (0.957 and 0.948, each more than 2 s.e. from 0.9); service_reach_broad's upper-tail entry (both
  regimes) marked; compute-in-use shares in the card printed as percentages, and a share ending in exactly .5 percent rounds up in
  both documents. Logged before the regenerated documents are looked at.
- **Made** (block FX6; docs/hillclimb/readings/FX6.md): decision_brief.reading_mc_notes and share_range_of (the brief's check on
  the run's tables, the live set with the spec classes), verdicts_md.lines(mc=, n_draws=, fragile_share=), model_card
  (per_share_note, the claim to watch's 2 s.e. rule, DB.pct), decision_brief (pct half up, the marginal claims' 2 s.e. rule, the
  upper tail's interval). Tests: tests/test_reports_fx6.py.
- **Seen after the fix** (canonical run p6-10a81535e424): the card's floors table marks 17 cells "(MC)" and lists their shares
  under it, VM's 17 exactly (fold / none, 28 q, C-B-fast "> 1" on 0.900 among them); the binding line marks idle_tools (0.68). The
  claim to watch stays "not marginal" (0.957 against 2 s.e. 0.019; 0.948 against 2 x 0.0075 calibrated); the brief's marginal
  claims are unchanged (none). service_reach_broad's upper-tail entry is marked in both regimes (18.6 against the 95th
  percentile's interval up to 18.8; 17.8 against up to 18.3). The card says the check is per share against an extreme of 342
  shares (114 specifications by 3 rules). Half-up rounding moved five printed percentages by one point, each an exact .5: mix
  P(> 3) 30% -> 31%; flat, no reprioritisation, P(> 3) 44% -> 45%; full priority flat P(> 3) 0% -> 1%; fold / full '> 1 month'
  across specifications at 28 q 0%-100% -> 1%-100%; the SMIC backtest's share at or above its central 4% -> 5% (both documents).
  The card's compute-in-use shares now print as percentages, as the brief's. No other number moved.

## FIX-063: the brief and the card read "none" without its idle-tools assumption, and report neither the histories' diagnosis nor their weighted headline (hill-climb block RP; D-HC-36; SB, YM, IT)

- **Found:** 2026-10-23 by the lead (D-HC-36, after debate 6) and block SB (docs/hillclimb/readings/SB.md, "What the lead should do"
  1) and YM ("What the lead must do at merge"). (a) The brief's answer-by-response table gives the "none" row (no further
  reprioritisation) without saying it assumes no idle tools at the AI fabs beyond the model's own slack at t=0, and the two live
  idle-tools specifications (idle_tools, the handoff's pool net of that slack; idle_tools_net_ai, the AI lines' own idle tools)
  appear only as a binding share; the card does not give them at all. (b) Neither document reports YMTC's registered years 2-4
  test (D236), SB's diagnosis of the two histories' low readings, or the headline weighted by both histories' likelihoods (SB:
  9.30 months, P(> 3) 0.936, ESS 46 of 300; a figure in a reading, not in a scored file).
- **Reach:** reporting and one validation step: a new pipeline/validation/history_weighted.py (writes
  validation/results/history_weighted.csv; Snakefile rule after the canonical run, an input of the brief and the card), a new
  pipeline/reports/history_idle.py (the two idle rows and the history paragraph, read from the run's robustness draws, the
  scored files and the SMIC backtest's scores), small call sites in decision_brief.section1 / section4 and model_card's headline
  and validation lists. No model number, verdict, gate, default, parameter or decision rule changes; no chain step.
- **Fix (planned, before its effect on the regenerated documents is looked at):** (1) the "none" row's label says "assumes no idle
  tools beyond the model's own slack at t=0"; beside it two rows, "none, plus idle tools at the AI fabs (idle_tools: net)" and
  "none, plus the AI lines' own idle tools only (idle_tools_net_ai)", each median (5-95%) at 16 and 28 quarters and P(> 3) at 16 q,
  from the run's outputs/robustness_draws.parquet (spec rows, M, TC, installed, the run's default bottleneck rule), the median with
  its order-statistic 95% Monte Carlo interval and P(> 3) marked where within 2 binomial s.e. of the 0.9 line (model.mcerror); a
  run without a spec's draws says so (the canonical run before FIX-060 carries the old idle_tools and no idle_tools_net_ai). The
  table gains a "> 3 months in" column for every row. (2) A "what history says" paragraph in the brief's section 4 and the card's
  validation list: YMTC years 2-4 from validation/results/ymtc_y24_scores.csv (verdicts, flags, the record's percentile); the
  SMIC backtest's low reading; SB's diagnosis in fixed words (both histories' losses deepen through the service fade and parts
  depletion; most of the SMIC gap is baseline pace); the history-weighted headline from history_weighted.csv, labelled secondary
  (results seen, ESS stated), never in place of the prior's.
- **Expected change:** wording and two new table rows in the brief, three lines in the card; history_weighted.csv should
  reproduce SB's 9.30 / 0.936 / ESS 46 on the canonical run's first 300 draws before FIX-064 changes the YMTC replay (after it, a
  small move). Logged before the regenerated documents are looked at.
- **Made** (block RP; docs/hillclimb/readings/RP.md): pipeline/validation/history_weighted.py (with bootstrap intervals for the
  weighted median and its paired shift), Snakefile rule history_weighted (an input of model_card and decision_brief, beside
  ymtc_y24_scores.csv); pipeline/reports/history_idle.py (NONE_LABEL, idle_rows / idle_cells / idle_note / card_idle_line,
  history_lines); call sites decision_brief (import; idle_lines' wording and a gross-pool note for a pre-FIX-060 run; section1's
  table: label, "> 3 months in" column, the two rows after "none", the note; section4: the paragraph) and model_card (import; one
  line under the headline's first entry; the paragraph in Validation). Tests: tests/test_reports_rp.py,
  tests/test_history_weighted.py; tests/test_decision_brief.py reads the new column.
- **Seen after the fix** (regenerated against p6-10a81535e424 to test only; not committed): the run predates FIX-060 (its config has
  no model.idle_pool; its idle_tools is the gross pool, median 3.4), so both idle rows read "n/a ... from the next canonical run"
  in the brief and the card, and idle_lines notes the gross pool. "> 3 months in": none 96%, mix 31%, full 11%. The paragraph:
  YMTC all three PASS, O1 and O3 model low (the record above 99% of draws; above every draw), SMIC median 1.96x, and the
  weighted headline 9.3 months [MC 8.3, 10.5], P(> 3) 94% against 10.6 / 96% on the same 300 draws (shift -1.3, MC -2.4 to
  -0.1), ESS 48 of 300, labelled secondary. history_weighted reproduced SB's figures exactly before FIX-064 (9.30, 0.936, ESS
  46.2; SMIC 10.16 / 256; YMTC 9.69 / 73). No other number in either document moved.

## FIX-064: the YMTC replay's US service fade and US share fall on Japanese tools bought after the cut (hill-climb block RP; SB.md "Defect")

- **Found:** 2026-10-23 by block SB (docs/hillclimb/readings/SB.md section 3, "Defect"). configs/ymtc.yaml's etch group has
  `service_levers: {US: ymtc.us_share}` but no `vendors` key, and the replay runs with model.tool_vendors at its default (lever).
  So the fade (model/china.py, the service_levers branch) takes the weight ymtc.us_share times the cut on the whole Western fleet at
  every step, including the Japanese tools bought after the cut, which keep their OEM service; the toy and SMIC weight the fade by
  each vendor's share of the fleet as it evolves (the tool_vendors branch). SB's in-memory check: O1's median 1.258 -> 1.276, the
  cut ratio at 2026Q1 0.738 -> 0.747.
- **Reach:** the YMTC backtest only (configs/ymtc.yaml): history matching, the calibrated reading, the YMTC held-out scores and
  history_weighted. The main model, the SMIC backtest and the canonical run are untouched.
- **Fix (planned, before its effect is looked at):** configs/ymtc.yaml model.tool_vendors: share and the etch group's
  `vendors: {US: ymtc.us_share}` (the rest of the Western fleet on no lever, never cut, as SMIC's and the toy's split). The US
  lever (1.0 in US_only) then stops the US vendors' share of new etch tools exactly as US_TOOLS (= ymtc.us_share) did, and the fade
  is weighted by the US tools' share of the evolving fleet. The ESC parts keep their split at the t=0 fleet shares (esc_us,
  esc_jp), unchanged. Then pipeline.validation.ymtc_y24 is rerun (one process, 300 draws) and ymtc_y24_scores.csv /
  ymtc_y24_params.csv refreshed.
- **Expected change:** O1's median about +0.018 (SB); the verdicts (all PASS) and flags should not move. Logged before the rerun.
- **Made** (block RP; docs/hillclimb/readings/RP.md): configs/ymtc.yaml model.tool_vendors share, etch `vendors: {US:
  ymtc.us_share}`; test tests/test_history_weighted.py::test_ymtc_replay_splits_the_etch_fleet_by_vendor. The toy's variant
  tool_vendors_lever (which calibrated.py applies to the YMTC config) now restores the old rule there.
- **Seen after the fix** (pipeline.validation.ymtc_y24, 300 draws, one process): O1 (out_2026q1) median 1.258 -> 1.276 (+0.018, as
  SB), p5 0.755 -> 0.773, p95 1.796 -> 1.808, not ruled out 0.700 -> 0.707, median signed residual -2.23 -> -2.15, record's
  percentile 98.7th unchanged; O2 median 1.109 -> 1.116, not ruled out 0.953 -> 0.957; O3 unchanged (0.503; 0.973); joint 0.687 ->
  0.693; year-1 NROY 0.663 -> 0.673; cut ratio at 2026Q1 0.738 -> 0.747. Verdicts (all PASS) and flags (O1, O3 model low)
  unchanged. history_weighted (both histories) 9.30 months unchanged, P(> 3) 0.936 -> 0.937, ESS 46.2 -> 48.0.

## FIX-065: the YMTC years 2-4 held-out test is reported as registered though its scores are a re-score after FIX-064 (hill-climb block FX7, from AR5 section 3)

- **Found:** 2026-10-23 by block AR5 (docs/hillclimb/readings/AR5.md section 3). Block YM scored the registered test at c8e04da
  (O1 median 1.258, not ruled out 0.700; joint 0.687); block SB diagnosed the low reading from those results; FIX-064 then changed
  the replay's etch vendor split and validation/results/ymtc_y24_scores.csv was overwritten with the re-score (O1 1.276, 0.707;
  joint 0.693). The brief and the card print the re-score as "held out, registered before the run" (pipeline/reports/
  history_idle.py), and D236 still says the replay is unchanged and the test not yet executed. The as-registered scores survive
  only in git history and YM.md.
- **Reach:** reporting and records: a new fixed file validation/results/ymtc_y24_scores_registered.csv (c8e04da's scores, byte for
  byte), pipeline/reports/history_idle.py, D236's text and status. No model number, verdict, gate or default changes; the prereg
  file stays as registered.
- **Fix (planned, before its effect on the regenerated documents is looked at):** keep the registered scores in their own file,
  written by no code; the brief and the card print the registered result as the test (verdicts, flags, O1's median against the
  record) and the re-score beside it, labelled "re-scored after FIX-064 (results seen)", with O1's median and share not ruled out
  under each. D236: status_now executed; a note that FIX-064 changed the replay after the first scoring and moved history matching
  67% -> 68% and the calibrated ESS 869 -> 878.
- **Expected change:** wording in one paragraph of each document; verdicts and flags are the same under both scorings.

## FIX-066: the held-out scores have no pipeline rule, and the episode rules miss the replays' inputs (hill-climb block FX7, from AR5 sections 2 and 3)

- **Found:** 2026-10-23 by block AR5. validation/results/ymtc_y24_scores.csv is an input of the model_card and decision_brief rules
  but no rule makes it (pipeline.validation.ymtc_y24 is run by hand); the `episodes` rule lists only params.ok, and
  `history_weighted` misses pipeline/validation/episodes.py, model/*.py and the episodes' own parameter folders, so under mtime
  triggers a change to an observable, a replay config or the model code reruns neither.
- **Reach:** workflow/Snakefile only.
- **Fix (planned):** a rule ymtc_y24 (inputs params.ok, configs/ymtc.yaml, the YMTC parameter folder, model/*.py, episodes.py,
  ymtc_y24.py; outputs its scores, params and draws files), the registered scores a fixed input of it and of the two report rules;
  `episodes` and `history_weighted` gain configs/ymtc.yaml, configs/smic.yaml, the episodes' parameter folders, model/*.py and
  episodes.py (history_weighted also pipeline/validation/calibrated.py, whose PRE_YMTC it reads after FIX-068). Checked with
  `snakemake -n`, not run.
- **Expected change:** none in any number.

## FIX-067: the card's claim to watch grades 0.957 "not marginal" without naming the idle-tools assumption (hill-climb block FX7, from AR5 section 5)

- **Found:** 2026-10-23 by block AR5. pipeline/reports/model_card.py's claim to watch names the certification scenario (FIX-056)
  but not that the share assumes no idle tools beyond the model's slack; in the same scenario the live spec idle_tools gives 0.715
  and idle_tools_net_ai 0.934.
- **Reach:** the card's one sentence.
- **Fix (planned):** the sentence adds that the share assumes no idle tools at the AI fabs beyond the model's own slack at t=0, and
  the share under each live idle-tools specification (idle_tools, idle_tools_net_ai), read from the run by history_idle.idle_rows
  (the run's robustness draws, default bottleneck rule, default scenario), never hard-coded; omitted where the run lacks them.
- **Expected change:** wording; on p6-a158e9ac4d42 0.72 (idle_tools) and 0.93 (idle_tools_net_ai).

## FIX-068: history_weighted's likelihood leaves out the binary observables, treats O1 and O2 as independent and counts YMTC's year-1 record twice (hill-climb block FX7, from AR5 section 2)

- **Found:** 2026-10-23 by block AR5 (section 2, its f.py on 200 draws). (a) SMIC's stall and YMTC's collapse and dip, which the
  episodes score (implausibility 4 when the draw predicts the event), are left out; (b) O1 and O2 are one trajectory at two dates
  (residuals correlated 0.94 across draws) but enter as independent terms, so the ESS (48) overstates the information; (c)
  etch.service_loss's high end was cut on the YMTC record (D056); calibrated.py undoes that (PRE_YMTC, "the record counted once"),
  history_weighted multiplies by the year-1 likelihood again. AR5's variants all gave a median of 8.99-9.03 (200 draws).
- **Reach:** pipeline/validation/history_weighted.py and validation/results/history_weighted.csv (secondary, results seen; never
  the answer, never the gate), and the reports' sentence on it.
- **Fix (planned, before the rerun):** (a) each binary observable multiplies the weight by the indicator that the draw does not
  predict the event (the episodes' rule: a predicted event is ruled out); (b) O1 and O2 enter as one bivariate Gaussian term: each
  residual's variance sigma_obs^2 + discrepancy^2 as now, the two records' errors independent (different sources, YM-002 and
  YM-003), the model discrepancies correlated 0.8 (one trajectory five quarters apart; a stated assumption); (c) the YMTC replay
  of the rows that use year 1 draws etch.service_loss on its pre-D056 range (calibrated.PRE_YMTC and calibrated.draws_for; every
  other parameter's draw unchanged, checked in code; the canonical headline under the default subsystem fade does not read
  service_loss, so draw i stays aligned for what the headline reads); the years-2-4-only row keeps the replay as drawn (its prior
  holds the year-1 record and the row does not use it). Sensitivity rows beside the central: O1 and O2 independent; O2 dropped;
  year 1 counted twice (as drawn); the rule before FIX-068 (reproduces the file's earlier figures). The file states the remaining
  limits (draw alignment holds for the China rows the replays read; the bootstrap measures Monte Carlo error only; the SMIC and YMTC
  discrepancies, and year 1 against years 2-4, taken as independent).
- **Expected change:** the weighted median little moved (AR5: 8.99-9.03 on 200 draws, against 9.30 on 300 before), P(> 3) down by at
  most about 0.02, the ESS down (AR5: 25-39 on 200 draws, against 36.5).

## FIX-069: the binding lists name a superseded specification without its class, and "binding the next threshold" lists specifications that clear the line (hill-climb block FX7, from AR5 section 5)

- **Found:** 2026-10-23 by block AR5. (a) The brief's section 2 and the card's floors table and binding line list
  idle_tools_gross with no class, though FIX-060 superseded it on evidence (spec_classes.csv), while the brief's upper tail gives
  each spec's class. (b) model/verdicts.floors' binding_above takes the three lowest specs with no filter, so at 28 quarters hold /
  none lists idle_tools_gross (0.92) and fold / none cert_CA (0.93) and idle_tools_gross (0.93), above the 0.9 line they are said
  to hold back (since 2d3722b). (c) The brief's kept-share sentence lower-cases its labels ("ai fabs first").
- **Reach:** model/verdicts.floors (new runs), model/verdicts.from_run (a run's stored floors table gets binding_above re-derived
  from its ROBUSTNESS.csv with the filter, on exact shares, since a printed 0.90 can be under 0.9), pipeline/reports/
  decision_brief.py and verdicts_md.py (labels), the kept-share labels. No verdict, floor or gate changes.
- **Fix (planned):** binding_above lists, lowest first, at most three specs whose smallest share is under the robust line (empty
  when none); every binding list in both documents appends "superseded on evidence" to a spec of that class; a label lower-cases
  its first letter only when the second is not a capital.
- **Expected change:** the 28-quarter "binding the next threshold" cells for hold / none and fold / none lose the specs at
  0.92-0.93; idle_tools_gross labelled wherever listed; "AI fabs first" keeps its capitals.

## FIX-070: the brief's and card's "what history says" prints block SB's diagnosis in fixed words, as current on any run (hill-climb block FX8)

- **Found:** 2026-10-23 by the lead (brief FX8). pipeline/reports/history_idle.history_lines appends, on every run, fixed sentences
  from block SB (docs/hillclimb/readings/SB.md, 2026-10-23, on run p6-10a81535e424): the loss deepens over years 2-4 through the
  service fade and parts depletion; most of the SMIC gap is the baseline's pace; both histories still pass with the mechanism at
  full strength. SB's decomposition was never written to validation/results (its CSVs stayed in its scratchpad), so nothing ties
  the sentences to the document's run: a later run, or one where a history fails, would print them as current.
- **Reach:** the one paragraph in docs/DECISION_BRIEF.md and docs/MODEL_CARD.md; no number.
- **Fix (planned):** each clause is gated on the scored files it rests on. "Both histories point the same way" stays as it is (both
  low flags). "Both histories still pass" prints only when the YMTC scoring the paragraph reads has every observable PASS and the
  SMIC backtest's median growth lies inside the record's range (1.3x to 5x). The fade/parts and SMIC-pace clauses print as current
  only when validation/results/sb_decomposition.csv exists with a `run` column naming the document's run; otherwise they become a
  dated pointer: "Block SB's diagnosis (docs/hillclimb/readings/SB.md, 2026-10-23, on run p6-10a81535e424; not recomputed on this
  run)", followed by its finding in the past tense.
- **Expected change:** on p6-a158e9ac4d42 (no decomposition file): the SB sentences are labelled with SB's date and run and not
  recomputed; "both histories still pass" stays (YMTC registered: all three PASS; SMIC median 1.97x inside 1.3x to 5x); no number.

## FIX-071: block SB's headline decomposition has no pipeline step, so FIX-070's switch can never read "current" (hill-climb block SD)

- **Found:** 2026-10-23 by the lead (brief SD). FIX-070 prints SB's diagnosis as current only where
  validation/results/sb_decomposition.csv names the document's run; nothing writes that file. SB's knock-outs (no service fade; the
  parts the histories exercise switched off; both) were run once, on 200 draws of run p6-10a81535e424, by a scratch script
  (docs/hillclimb/readings/sb/headline_whatif.py).
- **Reach:** a new step pipeline/validation/sb_decomposition.py and its Snakefile rule (after the canonical run; the brief and card
  rules take its output); validation/results/sb_decomposition.csv. No model code, config, parameter or default changes: each
  knock-out is a model-config setting on a copy of the config built in memory (model.service_mode none; the diagnostic
  off:part:<name> keys on scenario M), exactly SB's definitions.
- **Fix (planned):** the step reruns the lead slice (p central, op defect; M, TC; relative_installed at 16 q) on the first 300 draws
  of the canonical stream, one process, no pool, under default / no fade / history-exercised parts off / both off; it checks that
  default reproduces the run's draws.parquet (else it stops); it writes, per what-if, the median, 5% and 95% with order-statistic
  95% MC intervals (model.mcerror), P(> 3) with its binomial SE, and the paired shift against default (difference of medians, median
  of per-draw differences, difference of P(> 3)) with paired bootstrap 95% intervals, plus `run` and `n_draws`.
- **Expected change:** with the file committed for p6-be5ef902dc85, FIX-070's switch prints SB's sentences in their "current" form
  (no dated pointer) on that run; no number in the brief or card moves (the reader prints no number from the file). The figures
  should match SB's: on 200 draws 10.74 / 7.96 / 8.21 / 4.70; on 300 draws default equals the canonical 10.61. Limit, for the lead
  and RP2: the file measures how much of the headline rests on the two channels; it does not recompute SB's history-side splits
  (the fade/parts share of the SMIC and YMTC losses, the SMIC baseline pace), which the "current" wording also states.

## FIX-072: the brief and the card leave a reader to infer more than the run supports (hill-climb block RP2, from AR6's M1-M14 and L1-L11)

- **Found:** 2026-10-23 by block AR6 (docs/hillclimb/readings/AR6.md): no printed number wrong; 14 medium and 11 low findings on
  what a reader would infer. The main ones: section 2's binding list shows only the full set's specifications under 70%, so the
  live specifications that keep the 16-quarter claims under 90% within the default scenario (mechanisms_all, idle_tools,
  power_stock) appear nowhere (M1); the floor policy is said to be "in the table below" and is in no table (M2); neither document
  says how much of the headline rests on the service fade and parts depletion, which both histories read as too strong (M3);
  section 3's value-of-information percentages are a mean of two shares and are blind to what decides between the response rows
  (M4); the scenario table sets robust readings over very different specification sets side by side (M5); the card's full-set and
  live-set fragile counts use different categories (M6); the filing condition and "no size claim is robust" come after the
  tables (M7, M8); stale or incomplete idle-tools wording against D-HC-36/38/39 (M9, M10); the prior predictive count mixes
  model outputs with inputs that reproduce their own evidence (M11); the audit prints only the unweighted error rate (M12); the
  rest of China's fleet's loss under full priority is not mentioned (M13); the card's "Not for" does not say every 16-quarter size
  claim is fragile (M14); and eleven wording items (L1-L11).
- **Reach:** pipeline/reports/decision_brief.py, model_card.py, verdicts_md.py, history_idle.py and the two documents they write.
  No model code, run, parameter, default, gate, robustness rule, plan or decision changes.
- **Fix (planned, before regenerating):**
  - an "In short" opening at the top of the brief (AR6 section C): the three response rows and the idle-tools pair, the default
    filing as the condition with the no-filing figure, that no size claim is robust with the lowest live share of '> 1 month' in
    the default scenario, and what the months mean with the compute-in-use range; every figure read from the run (M7, M8, C);
  - the answer table's lead-in states the filing; a line gives the first row's median under each weaker filing; the floor policy
    gets its row; every row of the table its median's MC interval; "> 1 month in" headed "share of draws > 1 month" (M2, M7, L11);
  - section 2 adds, beside the full-set list (the gate, unchanged), the specifications that keep '> 1 month' and '> 3 months'
    under the robust line within the default scenario on live specifications only, with a reading of each claim on that set
    (information, as the live set already is), and the certification paragraph says so (M1); the card's "Not for" says no
    16-quarter size claim is robust and names the binding live specifications (M14);
  - the scenario table prints medians only for the non-default scenarios, with a pointer to the card's per-scenario floors and the
    reason they are not comparable (M5);
  - the card counts the full set and the live set on the same reading column (robust, in between, fragile, robust false), beside
    the gate's verdict counts (M6);
  - "what history says" gains how much of the headline runs through the fade and parts: from validation/results/
    sb_decomposition.csv when it names the document's run (block SD's step), else SB's 200-draw figures as a dated pointer
    labelled SB's (as FIX-070); with D-HC-37's utilisation record in words; a known limitation in both documents (M3);
  - the full-priority paragraph adds the rest of the fleet's loss from the run's rest_cost6.csv, with the same caveat (M13);
  - section 3: the header says what the score is, the claims' and the choice's shares as their own columns, and a line on what the
    ranking cannot see, with the mix rows' ranks read from worth_learning.csv (M4); the exit-test paragraph and the idle paragraph
    take D-HC-36/38/39's wording, D-HC-39's lean in its own hedged words, both rows kept (M9, M10);
  - section 4: prior predictive counted by kind (outputs, inputs) (M11); the audit's stratum-weighted rate, the unweighted rate with
    its interval and the stratum with the highest error rate, from validation/audit/results.csv, in both documents (M12);
  - L1 define hold and fold; L2 the relative delay as China's minus the West's, with the run's two delays; L3 a plain meaning of
    hbm.backend_headroom; L4 an EVPI under the expected delay's own MC s.e. is settled for practical purposes; L5 the card's China
    delay sentence; L6 a spec whose class cites a FIX entry is labelled "superseded by a fix (FIX-nnn)"; L7 the calibration's
    promotion names the registered 2027 forecasts with the first resolution date (validation/forecasts.yaml); L8 a record
    percentile that rounds to 99% or more printed to one decimal; L9 section 4's weighted reading names section 1's calibrated one;
    L10 the depth table and EVPI lines use the section 1 labels.
- **Expected change:** wording and layout in both documents; numbers that are new to them (the floor row, MC intervals of the mix,
  full and floor medians, the live default-scenario shares, the rest-of-fleet loss, the audit's weighted rate, ranks) are read from
  the run's files or validation/results; no number already printed changes.
- **Renumbered:** written as FIX-071 (baa335e) before block SD's FIX-071 reached main; renumbered at the merge, text unchanged.
- **Added at the merge with block SD (FIX-071), before regenerating (the lead's instruction):** M3's figures are read only from
  validation/results/sb_decomposition.csv for the document's run (arms default, no_fade, no_parts_hist, no_hist_mech; the paired
  median change with its bootstrap interval); where the file does not name the run the sentence says the figures are not computed
  for it and prints none (SB.md's own 200-draw figures were mistyped, per its correction note, and are never printed). FIX-070's
  "current" wording for SB's diagnosis of the histories is withdrawn: the file recomputes only the headline's knock-outs, not
  SB's split of the SMIC and YMTC losses, so that diagnosis is always SB's dated finding. Expected change on p6-be5ef902dc85: the
  knock-outs printed as this run's (both off -4.99 months [-5.26, -4.53] against a default median of 10.62).

## FIX-073: the brief's opening omits what the headline rests on, and its C-A gloss misdescribes the model's scenario (hill-climb block RP3, from AR7's M1-M4, ML1-ML3, L1-L7)

- **Found:** 2026-10-23 by block AR7 (docs/hillclimb/readings/AR7.md), checked by block RP3 against the code, configs, decisions and
  run p6-be5ef902dc85's files (docs/hillclimb/readings/RP3.md). No printed number is wrong. The opening does not say that about half
  of the first figure runs through the service fade and parts depletion (M1), that nearly all of it is the allied layer (M4), or
  what is modelled: the text, the counterfactual and the cut's window (M3). The scenario gloss "C-A: the allies' own controls only,
  no US backstop" reads as genuine allied compliance, while the model's C-A (D-HC-02) is an ally certified under limb (A) that keeps
  its case-by-case licensing with no denial policy; an ally that adopts the denial policy itself is `cert_CA_mirror` (M2). The rest
  of the fleet's dollar range spans China's responses at the central fab-gate value only (ML1); the second-order effects of that
  loss (ML2) and stockpiling before the cut, which the bill names (ML3), are not mentioned; the opening's 37% and 74% are the least
  favourable bottleneck rule's without saying so (L1); smaller wording points (L2, L4-L7).
- **Fix (planned, before regenerating):**
  - the opening (kept to about eight sentences): the allied layer's share, the per-draw median of default minus `cert_none` at the
    default bottleneck rule from the run's robustness draws, with what the layer is (sec. 3(c)(3) on the allies' items) and the
    `cert_none` median; the C-A and `cert_CA_mirror` medians in one clause; the fade-and-parts share and the knock-out median from
    validation/results/sb_decomposition.csv (history_idle.sb_knockouts); a "What is modelled" line: the bill text the run's config
    names (model.bill_text) with its introduction date from raw/bills' bill-status record and the House committee's amended report
    date, the counterfactual (the controls in force on the date docs/ODD.md gives, held fixed) and the cut's window and the
    calendar of 16 and 28 quarters, from the run's params_used.csv (scenario.cut_start_q) and config (horizon); the 37% and 74%
    marked as the least favourable bottleneck rule's; the bullets say which response the record shows (L4); one phrase for the first
    row in the opening and the table (L6);
  - the scenario glosses (CERT_TEXT, SPEC_TEXT, CERT_SHORT) say what each scenario is in the model, C-A as D-HC-02 defines it, and
    the scenario note adds `cert_CA_mirror`'s median (M2, L5); the card gets the same glosses and the "What is modelled" line, and its
    "Not for" names the text and date (L7);
  - section 2: the rest of the fleet's dollars at the fab-gate value's low and high ends (rest_cost6.csv's low_value and high_value
    columns; ML1); one clause on what the model does not carry of that loss (ML2); `surge` and `pullforward`'s paired median changes
    from the robustness draws where the bill names stockpiling (ML3);
  - section 1's idle paragraph: c4 records the move, not its size (L2).
- **Expected change:** wording; new numbers (the allied layer's share, cert_CA_mirror's median, the dollar range, the paired surge
  and pullforward changes, the dates) read from the run's files, validation/results or raw/bills; no number already printed changes.

## FIX-074: the headline's split by lever rests on scratch scripts, not a pipeline product (hill-climb block LD)

- **Found:** 2026-10-23 by the lead (brief LD), from block RP3 (docs/hillclimb/readings/RP3.md, M4). RP3's split of the headline by
  lever (the Dutch layer alone with the US lever 7.4, the Japanese 6.5, both 10.8 on 200 draws) came from scratch scripts in a
  session scratchpad (uslayer.py, uslayer2.py); the brief states only the allied layer's share (from the run's robustness draws) and
  nothing on the levers' joint binding.
- **Reach:** a new step pipeline/validation/lever_decomposition.py and its Snakefile rule (after the canonical run; the brief and card
  rules take its output); validation/results/lever_decomposition.csv; one sentence in the brief's section 2 and the card (read from
  the file, nothing printed when the file does not name the run). No model code, config, parameter or default changes: each arm is the
  model's own settings on a copy of the config built in memory (model.cert_scenario NL / JP at C-B-fast or C-none, rest as_NL; the
  allied text M's lever key US at 1 or 0, as phase 2's USalone / NLalone texts and phase 6's M-noNL switch a lever).
- **Fix (planned):** the step reruns the lead slice (p central, op defect; M, TC; relative_installed at 16 q) on the first 300 draws of
  the canonical stream, one process, no pool, under the eight lever sets (US, NL, JP each on or off; US on with both allies off is
  the robustness spec cert_none); it checks that the default arm reproduces the run's draws.parquet to 1e-9 (else it stops); per arm
  the median, 5% and 95% with order-statistic MC intervals, P(> 3) with its SE, paired shifts against the default with bootstrap
  intervals (SD's columns); per contrast (the allied layer; each ally added to the US lever; the interaction, both minus the sum of
  each alone, with the US lever on and off; the US lever added to both allies; each lever alone) the median of the per-draw contrast
  and the contrast in P(> 3) with paired bootstrap intervals; `run`, `n_draws`.
- **Expected change:** with the file committed for p6-be5ef902dc85, section 2 of the brief and the card gain one sentence giving the
  lever split read from the file; no other printed number moves. The figures should be near RP3's (200 draws: US only 0.84, US + NL
  7.36, US + JP 6.46, default 10.76) and the allied layer near the robustness draws' 9.9 (a different draw set: the robustness draws
  are the run's own spec draws, this file the first 300 lead-slice draws).

## FIX-075: three wording defects in the brief's opening and its lever sentence (hill-climb block RP4)

- **Found:** 2026-10-23 by a read-only verification of the brief's opening after blocks RP3 and LD (the lead's brief RP4). Every
  figure is right; three sentences invite a wrong subtraction or omit a caveat:
  1. the opening's "About 47% of the first figure runs through the OEM service fade and the depletion of parts stocks ... with both
     switched off the model gives about 4.8 months": 47% is the median of the per-draw changes (4.99) over the 300-draw default
     median (10.6, validation/results/sb_decomposition.csv), while a reader subtracts 10.5 - 4.8 = 5.7 (54%) against the opening's
     1,000-draw 10.5. The card's and section 4's known-limitation line ("About 47% of the headline's median") has the same gap;
  2. section 2's "By lever" sentence (and the card's copy): medians of per-draw differences do not add (6.5 + 5.8 - 9.9 = 2.4, not
     the printed 2.6), "each adds alone" means "added to the US lever alone", and its 300-draw 1.0 / 10.6 sit beside the opening's
     1,000-draw 0.9 / 10.5 without saying the draw sets differ;
  3. the opening gives `cert_CA_mirror`'s 9.2 months as a plain limb (A) outcome, while validation/robustness/spec_classes.csv
     classes the spec "superseded on evidence" (D204, D-HC-02) as C-A's old mapping (the scenario note already says so).
  Also: the "What is modelled" line does not name where the baseline date comes from (docs/ODD.md section 3, via baseline_date()).
- **Fix (planned, before regenerating):** report code only (pipeline/reports/decision_brief.py, history_idle.py, model_card.py):
  1. the fade sentence states the share as the median of the per-draw differences on the run's first n draws of
     sb_decomposition.csv and puts the knock-out median beside that file's own default median; the known-limitation line names the
     same basis;
  2. the lever sentence gives each ally's layer as "added to the US lever alone", gives the overlap as its own measured contrast
     (the median of the per-draw interaction with its interval), says medians of per-draw differences do not add, and notes once
     that the opening's figures use all of the run's robustness draws (their count read from the draws) and this sentence the file's
     first n; the overlap / reinforce / neither wording still follows the interval's sign;
  3. the opening's `cert_CA_mirror` clause adds the spec's class from spec_classes.csv where it is superseded (nothing where it is
     live);
  4. "What is modelled" names docs/ODD.md as the baseline date's source in one parenthetical.
- **Expected change:** wording only; no printed number changes (the per-draw change 5.0 and the 300-draw default 10.6 are newly
  printed beside the 47% and 4.8; the interaction is printed as -2.6 [-3.0, -2.2] where it was "2.6 [2.2, 3.0] less").

## FIX-076: the unread-row rules miss rows no setting reads, and the conditional value-of-information file does not mark them (hill-climb block MT, from blocks ET, HB, LI, WM)

- **Found:** 2026-10-27 by blocks ET, HB and LI independently, checked by block MT. Under the default service_fade subsystems every
  China group has a subsystem table, so <g>.service_loss, <g>.service_tau_q, <g>.service_recover, <g>.service_learn_q and
  default.group.service_* are never read (only the single-multiplier branch reads them); under fade_single the reverse holds for svc.*;
  under drift_draws independent svc.severity.* and svc.*.dev are drawn and not read, under common the drift rows' own draws are not
  read; under scanner_table q1 the B13b scanner table's drift rows are not read; under setup_mode event the two set-up drift rows are
  not read; under leak_scope class scenario.cut_effectiveness is not read (under goods or all, its .tool/.part/.service rows);
  west.*.japan_share is read by no code since phase 3 (block WM). model.core.unread_rows had no rule for any of them, so the Morris and
  Sobol screens kept them as factors, voi_decisions.csv and worth_learning.csv carried no reason for them (FIX-047's no-effect test
  scored them zero), and voi_conditional.csv (china_soften members' conditional EVPPI) has no moves_decisions or unread column, so
  block ET ranked etch.service_tau_q first on the copula factor's signal and the questionnaire selected such rows.
- **Fix:** model.core.unread_rows gains those rules (canonical config: 7 -> 80 unread rows). pipeline.validation.voi:
  voi_conditional.csv gains moves_decisions and unread, with such members' counted set to 0.
- **Expected change:** worth_learning's ranking unchanged (FIX-047 already zeroed them); the unread column names the setting; the
  screens drop them as factors (other numbers move by trajectory noise); their variance shares should be zeroed the same way.

## FIX-077: a retaliation depth is applied to the Chinese supply left after the live control, while every depth row is a total share of the pre-control flow (hill-climb block MT, from the GA verifier)

- **Found:** 2026-10-27 by the GA verifier (docs/hillclimb/rederive/GA/), checked by block MT in model/west.py _sites and
  model/bwest.py _sites: china *= (1 - pre_cut), then the cut withholds depth x shape x china, so the total withheld is
  pre_cut + (1 - pre_cut) x depth, while retal.R1-R4.depth, retal.TC.depth and its group rows are totals of the pre-control flow.
  Double count wherever pre_cut > 0 and depth < 1 (gallium at the new centrals 0.2625 coded against 0.175 intended; germanium about
  1.8 times). The spare-capacity terms inherit the same base. The allied-node cascade applies depths to the nodes' own upstream (no
  pre_cut taken there) and the segments mode has no pre_cut: neither is affected.
- **Fix:** before the time shape, depth_eff = max(0, depth - pre_cut) / (1 - pre_cut) (0 where pre_cut >= 1), so the total withheld is
  max(depth, pre_cut); live and the spare-capacity terms keep their form; the node cascade reads the stated depth. Flag
  model.retal_depth total (default) | increment (variant retal_depth_increment, the rule before).
- **Expected change:** the West's losses under every retaliation text fall where pre_cut > 0; none at depth 1 or pre_cut 0; China's
  delay unchanged.
- **Measured after writing this entry:** relative delay +0.1 months at 16q (9.5 -> 9.6); the West's mean delay under TC 0.96 -> 0.93
  at 16q and 0.73 -> 0.68 at 28q (P(> 1 month) 0.30 -> 0.29).

## FIX-078: the West's effective, sub-tier-included Chinese shares are cut again through the allied nodes' Chinese upstream (hill-climb block MT2, from FE8-5 and block GA's flag)

- **Found:** 2026-10-27 by the fresh-eyes review FE8 (finding 5), flagged earlier by block GA in the derivation of
  node.JP.gallium.upstream; checked row by row by block MT2 (docs/hillclimb/readings/MT2.md). west.gallium, .inp, .germanium,
  .faraday and .tungsten.china_share are defined (params notes, derivations) as the effective share of new hardware that depends on
  Chinese supply, sub-tier included (gallium: ultimate origin, 0.7 against an 18% direct-import share; tungsten: chip-grade
  effective share against 26% of US imports; germanium: upper range for embedded and upstream; Faraday: terbium; InP: indium
  refining). Under west_nodes (default) model/west.py _sites (~lines 422, 532-548) and model/bwest.py take 1 - china_share as
  non-Chinese supply and, under a cascading cut (TC, TCf: cascade 1.0), remove a further sum_n node.<n>.<j>.share x upstream of it:
  the sub-tier counted twice. hf, battery, electronics (direct shares) and dy_magnet (origin_share by maker, the Dy/Tb in the nodes'
  rows) are defined consistently and unaffected.
- **Fix:** model.subtier_shares net (default; core.subtier_rows, called by west.simulate and bwest.simulate after share_rows; inputs
  listed in west.effective_shares): when the nodes are read (west_nodes, west_mode sites), the effective share E is split into the
  direct share D and the nodes' Chinese feed k = sum_n share x upstream with D + (1 - D) k = E, i.e. D = max(0, (E - k) / (1 - k)),
  and where k > E each node's upstream is scaled by E / k. A cascading cut then removes E, as the rows state; a cut without cascade
  only D. additive (variant subtier_additive): the rule before.
- **Expected change (central arithmetic, before any run):** the share of supply a full cascading cut removes: gallium 0.76 -> 0.70,
  germanium 0.42 -> 0.40, InP 0.50 -> 0.40, Faraday 0.77 -> 0.60, tungsten 0.66 -> 0.40. The West's losses under TC and TCf fall;
  under R1 and R2 (cascade retal.cascade < 1) the direct part falls too. China unchanged.
- **Measured after writing this entry (1,000 scratch draws, frozen parameters, paired):** immaterial. M, TC: 10.0 -> 10.1 months at
  16q; the West's mean delay 0.92 -> 0.91 at 16q, 0.66 -> 0.69 at 28q; M, R4: West mean 3.29 both; M, R2w: 0.44 -> 0.41. These five
  inputs do not bind the West's sites in most draws.

## FIX-079: scenario.cut_start_q is drawn PERT although its range was built to give every start quarter equal weight (hill-climb block MT2, from FE8-2)

- **Found:** 2026-10-27 by the fresh-eyes review FE8 (finding 2), checked by block MT2 in model/core.py sample: the row
  (-0.49 | 2 | 5.49) was widened in overnight cycle 3 "by half a quarter each side so that rounding gives every start quarter from
  2027Q1 to 2028Q2 equal weight", when every range was drawn uniform; Quinn's decision 6 (phase 7, PERT where the central is off the
  midpoint) then drew it PERT with its mode at 2027Q3 without anyone deciding so for this row: the six start quarters get 6.6%, 23.8%,
  31.3%, 25.0%, 11.6% and 1.7%.
- **Fix:** stochastic.uniform (patterns drawn uniform whatever the family), read under model.cut_start_draw uniform (default):
  scenario.cut_start_q. Every start quarter gets 1/6. The rule before is the variant cut_start_pert; its draws differ from the base's,
  so phase2.robustness refuses it as a spec (its check now covers every sampling argument after the family, not the ties alone).
- **Note on order:** unlike FIX-078, the effect was measured (block MT2's scratch comparison of distribution rules) before this entry
  was written: M, TC +0.1 months at 16q (10.1 -> 10.2), 28q 28.3 -> 28.4, 1,000 draws. It is logged as a FIX because the row's own note
  states the intended draw.

## FIX-080: the allied nodes' cascade withholds the stated retaliation depth from a feed the live control already cuts (hill-climb block MT3, from FE10-5)

- **Found:** 2026-10-27 by the fresh-eyes review FE10 (finding 5), checked by block MT3 in model/west.py `_sites` (`direct = c_Z[j]`,
  read before the `retal_depth: total` netting) and model/bwest.py (`cz_node = cz`, "the allied nodes' cascade reads the stated
  depth"). Under `retal_depth: total` (FIX-077, default) a retaliation's depth is the total share of the pre-control Chinese flow
  withheld, and the direct flow is netted: it loses max(0, depth - pre_cut) / (1 - pre_cut) of what the live control leaves. The
  nodes' channel lost the stated depth. The baseline does not cut the nodes' Chinese feed by pre_cut (the node loss is zero without a
  retaliation), and the node rows (`node.<n>.<j>.upstream`) and the non-Chinese supply (`nonchina`) are today's flows, i.e. the feed as
  the live control leaves it. The pre_cut rows with node rows (gallium, germanium: MOFCOM Ann. 46 licensing; tungsten, InP: Ann. 10;
  Faraday, dy_magnet: Ann. 18) are all-destination licensing regimes, so the same control bites the JP/EU refiners' feed (98.5% of
  China's 2025 gallium exports went to allied refiners, B4-005-c1). Withholding the stated total depth from today's node feed is the
  increment rule FIX-077 removed for the direct flow.
- **Fix:** the node channel reads the netted depth under `retal_depth: total` and `node_depth: net` (default; both twins). The rule
  before is the variant `node_depth_stated` (`model.node_depth: stated`). Inputs without a pre_cut row (hf, battery, electronics) are
  unchanged. A destination-specific control (one that leaves the nodes' feed uncut) would need its own node pre_cut; none of the six
  rows is one.
- **Expected change (before any run):** the West's loss under TC and TCf falls slightly (FE10: at gallium's centrals the node channel
  goes from 0.75 to 0.5 of the feed; germanium's from 0.75 to 0 at pre 0.8); the relative delay rises a little. China unchanged.
- **Measured after writing this entry (1,000 scratch draws, current parameters, lead slice, paired, on the fleet West perf of D252):**
  immaterial. M, TC median 7.52 -> 7.55 months at 16q, 22.28 -> 22.34 at 28q; the West's mean delay 0.46 -> 0.45 at 16q, 0.37 -> 0.32
  at 28q; M-fold, TCf 7.04 -> 7.05 at 16q; M-full, TC 16q mean -0.24 -> -0.23.

## FIX-081: the facility service scopes applied the fleet's covered share to the AI subfleet (block NDA, finding 1)

- **Found:** 2026-10-27 by block NDA (docs/hillclimb/readings/NDA.md section 8, finding 1; confirmed by its verifier in code):
  model/china.py `_groups` and model/bchina.py multiplied each group's servicing loss, and the pre-cut share's netting, by
  `covered` (`<group>.covered_share`) for the AI subfleet as for the rest under `service_scope: facility` / `facility_named`. Under
  both texts limb (A) names every advanced-node fab of an entity headquartered in China (S. 4281 sec. 3(g)(9)(A); SA 6691 6040(i)(8)(A)),
  and the model's AI subfleet is those fabs (SMIC's advanced lines, the Huawei-linked fabs, CXMT), so the AI subfleet's loss was
  understated by the covered share.
- **Fix:** `china.split_cover` (both paths): with the fleet split, the AI subfleet is covered in full, and the covered share stays the
  group fleet's: the rest keeps (covered - s0) / (1 - s0) of it (none where the AI subfleet alone exceeds it), and parts repair (one
  pool) reads the fleet's covered share s0 + (1 - s0) x rest. With covered 1 (service_scope fleet, the default) all three are 1, so
  the default model and every spec at the fleet scope are unchanged.
- **Expected change:** only the variants at a facility scope (`service_facility`, `service_facility_named`, `nda_rest_scope`, D258):
  their AI subfleet loses more service. No rule-before variant: the rule before was in variants only.
- **Applied:** 2026-10-28, with D258 (block NDA's `nda_rest_scope`).

## FIX-082: the quote check read a corpus claim's quote against its source's first copy, not the corpus payload it was read from

- **Found:** 2026-10-28, checking block PAP2's ingest: RPAP2-001..005 (and block PAP's RPAP-013..018, 024..026) showed as mismatches.
  Their sources (doi:10.1117/12.879055, 12.881606) were first registered by an earlier research agent, whose fetch stored the
  publisher's landing page; `ingest.register_corpus_source` keeps an existing fetch record, and `quote_check` read every row of a
  source against that first copy. Claims read from corpus documents record the payload (legacy_fields `corpus_sha256`).
- **Fix:** a row with a `corpus_sha256` the corpus manifests list is checked against that payload only, as FIX-039 does for an evkit
  capture; text basis "archived source (corpus payload)".
- **Observed change:** of 3,014 earlier rows, 24 mismatches become exact and 57 "not checkable" (corpus claims whose source's first
  copy was blocked) become exact or normalised; no row gets worse. Every PAP and PAP2 quote (44) matches.
- **Applied:** 2026-10-28 (pipeline/evidence/quote_check.py).

## FIX-083: imported HBM was counted in quarters of the HBM-limited output, not of the logic output its evidence counts

- **Found:** 2026-10-28 night, block HBM2 (Dan Kim's reply: "memory capacity"); confirmed in code by its verifier (Fable 5.1).
  china.simulate scales mem.import_stock_q and mem.import_flow by output0, the t=0 output of `_chain_output` called without the memory
  block, which is min(logic, HBM) and so the HBM chain's output in about 93% of draws (hbm.backend_headroom central 0.44). Their
  evidence (B6-007, B6-009) states them as shares of total accelerator output, so the stock and flow were about half what the rows say.
- **Fix:** model.mem_basis logic (default): both rows scale with the logic chain's t=0 output (the minimum over the logic groups'
  chips), per draw and batched. The rows keep 0|0.1|0.7 and 0|0.05|0.15 with block HBM2's evidence; the verifier refused the widening
  the block had proposed to compensate (it was right only under the old code). Variant mem_basis_output keeps the rule before
  (chain step "FIX-083 mem basis"; tests/test_measures.py checks the paths agree and that the logic basis gives no less compute).
- **Applied:** 2026-10-28 (model/china.py, model/bchina.py, configs/toy.yaml).

## FIX-084: the parts channel of the full-priority policy could take more running tools from the rest of the fleet than it had

- **Found:** 2026-10-29, `make check` after D-HC-55: tests/test_phase7_q3.py's invariant (the HBM mix yield never adds) failed under
  full priority for hbm_thin once scenario.cut_effectiveness.part's central moved to 0.7. The rest's raw output was negative (-5.6):
  the parts channel's take (price 1/realloc.parts.yield donor tools per tool restored) had no limit from the donors' own running tools.
- **Fix:** the parts take is limited to the donors' remaining running tools ((1 - s) x work less what earlier channels took), in the
  per-draw, batched and compiled paths alike; it binds only where the rest would otherwise go negative. Test: the donors never give
  more than they have (tests/test_phase7_q3.py); batch equivalence (tests/test_batch_china.py, test_batch_series.py) passes.
- **Rule before:** model.parts_room none (variant parts_room_none; D262), so the phase-7 and phase-8 runs still reproduce
  (chain anchors, chain step "FIX-084 parts room").
- **Applied:** 2026-10-29 (model/china.py, model/bchina.py, model/bchina_jit.py).

## FIX-085: unread_rows returned its rows in hash-seed order (review ADJ-52, METRIC_STATS-13)

- **Found:** 2026-11-17, fresh-eyes review (fix round 1, D-HC-74, D300). model/core.py unread_rows built its result while iterating a
  Python set of row names, so the order of the unread rows, and of the screened rows the sensitivity outputs list (core.screened,
  screened_rows), changed with PYTHONHASHSEED from run to run.
- **Fix:** the loops run over the rows in sorted order and the result is returned sorted by row name. Which rows are unread, and why,
  is unchanged; only their order is fixed.
- **Expected change:** none in any number; the run id changes (model/*.py is a run-hash input). Checked after the rebuild by comparing
  the new canonical run's outputs with the old one's for every number not moved by D298 or D299.
- **Applied:** 2026-11-17 (model/core.py).

## FIX-086: the logic chain's reallocation need was on the whole AI subfleet while its near donors were CXMT-free (ROUND2_QUEUE CODE CHECK)

- **Found:** 2026-11-17, a verifier's finding queued for fix round 2 (D-HC-75, D301). Under near_split split (block TIDY, D271) the logic
  chain's mix and idle-pool donors are near x (1 - h), h = fleet.logic.ai_hbm_share, CXMT's share; but allocate's need, gap x s / y, and
  the conversion of the tools moved back to output, got x y / s, stayed on the whole AI subfleet s, which holds CXMT's HBM front end in
  the same share h. TIDY's reading listed s at the pool's value as open for the lead; no record decided it.
- **Fix:** model.near_need logic (default): where near_cxmt_share applies, the split dict carries s_ai = s x (1 - h), and allocate reads
  it for the AI side (need, idle_own x s, the parts channel's AI terms, the output and D-tool conversions); 1 - s on the rest's side is
  unchanged, and so is the service channel.
- **Expected change:** the logic chain only, where a channel's pool, not its ceiling, binds: M-mix, M-floor and M-full through their
  channels, M only through the idle pool (idle_tools). Measured by a registered 200-draw toy comparison and the rebuild; reported as
  measured.
- **Rule before:** model.near_need pool (variant near_need_pool, in the robustness set; every old-rule set; chain step "R2 near need").
- **Applied:** 2026-11-17 (model/china.py, model/bchina.py, model/bchina_jit.py).

## FIX-086b: the gross idle pool was on the CXMT-inclusive base while near_need logic put the need on the CXMT-free one (FIX-086's verifier)

- **Found:** 2026-11-17, noted by FIX-086's verifier and left unchanged in fix round 2 (pre-existing, non-default); the round-2
  canonical run p6-5e7e03ec1de0 showed its effect: under idle_tools with idle_pool gross (variant idle_tools_gross) the pool idle x fab
  held CXMT's share h while the need it fills was gap x s x (1 - h) / y, so M's idle top-up was overstated by 1 / (1 - h) (M y6
  4.68 -> 1.59 on 1,000 side-run draws), and all 18 primary verdict changes of that run were claims newly bound by idle_tools_gross.
- **Fix:** the gross pool is idle x fab x s_ai / s (china.py, bchina.py, the kernel): fab x (1 - h) = s_ai + near x (1 - h), the base the
  need and the net pools are on. Where s_ai is not set (near_need pool, near_split pooled, the HBM chain) the factor is 1.
- **Expected change:** the variant idle_tools_gross only (idle_tools is off by default): its M returns to the rule before FIX-086's
  (tests/test_near_need.py test_idle_gross_on_one_base, exact), and the 18 verdict changes it bound in p6-5e7e03ec1de0 clear. No
  default number moves.
- **Rule before:** none kept (a units fix to a non-default variant; the canonical run p6-5e7e03ec1de0 holds it).
- **Applied:** 2026-11-17 (model/china.py, model/bchina.py, model/bchina_jit.py; fix round 3, D-HC-76, deviation D305).
