# Hill-climb, block HB: the HBM chain's binding headroom as its own row (HH.md option (a))

Brief: implement docs/hillclimb/readings/HH.md's option (a), following block CS's pattern. Deviations D231 (structure) and D232
(robustness set). D230 was left to block FX4, as the brief says.

## 1. What changed

- **The setting.** `model.hbm_headroom: binding` (new default) | `common` (variant `hbm_headroom_common`, the rule before). A config
  without the key reads `common` (the backtests).
- **The code.** One helper, `model.core.headroom_scale(p, cfg, gc)`, called by both `china._groups` and `bchina._group_static` in
  place of the old inline `p[gc["headroom_scale"]]`.
  - Under `common` it returns the group's scale row (hbm.headroom), as before.
  - Under `binding`, for a scale row with an own binding row (`BINDING_HEADROOM = {"hbm.headroom": "hbm.backend_headroom"}`), it
    returns B / the smallest `<step>.headroom` over the groups that share the scale row. The five HBM steps are read from
    `configs/toy.yaml china.groups`. So each step's capacity at t=0 is B x its multiplier / the smallest multiplier. The tightest
    step sits at B; the multipliers keep only their ratios.
  - The helper works on a draw (floats) or a batch (arrays, `np.minimum`).
- **The row.** hbm.backend_headroom 0.12 | 0.44 | 1.6 (`params/china_hillclimb_hb.csv`), through derivations.csv.
  - It is a judgement, grade C (the generator's grade for a judgement with evidence ids; it cites hbm.headroom's evidence).
  - The reason gives HH.md's numbers, D-HC-27's fit (0.133 | 0.462 | 1.423) and the outward widening, and campaign c9's two
    rejected packets.
  - No evidence moved; hbm.headroom's own row is unchanged (0.15 | 0.6 | 1.6).
- **Unread rows** (`model.core.unread_rows`; documented in `pipeline/reports/unread.py`):
  - under binding, hbm.headroom is unread when the table has hbm.backend_headroom;
  - under common (and a config without the key), hbm.backend_headroom is unread.
  - The step multipliers are read under both.
- **Config.**
  - The flag and the variant (anchor `&hb_old`).
  - The variant joins `phase6.specs` and the plan's `robustness_rule.specs`. new_plan_sha256 is 268752861aa0c676… (D231 and D232).
  - Every chain7_/chain8_/chain8b_ variant merges `*hb_old`.
  - A new variant `chain8b_cs: {<<: [*hb_old]}`. The steps "consumable cover", "D-HC-26 values" and "D-HC-30 evidence" now run on
    it, not on `default`.
  - A last step `{step: hbm binding headroom, variant: default, changes: [hbm binding headroom]}`.
  - `configs/phase8b_changes.yaml` lists `hbm binding headroom: [hbm.backend_headroom]`. A new row must belong to a change, or
    `p7out.step_tables` reports it unattributed; the phase-7, phase-8 and phase-8b chain tests check this. The earlier steps run
    common and do not read the row. No old_rows entry is needed: the row enters at its own values with its step.
- **Spec classes** regenerated: `hbm_headroom_common` is "superseded on judgement" (live).
  - On the first draft D231's text cited the D-HC re-expression decisions by id. The mechanical classifier then read the spec as
    superseded on evidence, which it is not (no evidence moved).
  - The text now says "the hill-climb's re-expression rule(s)" instead of the ids. The classification is right: a choice of what
    the row means, not a finding.
- **Questionnaire.** T64 is written with HH.md's question (equipment module, log scale, current_range 0.12 | 0.44 | 1.6), with
  HH.md's selector notes as comments.
  - It sits under a new top-level key `pending_targets`, not `target_questions`.
  - Why: the questionnaire's targets are chosen by its selection rule on the canonical run's ranking, which predates the row.
    tests/test_phase8_voi.py requires the target questions to be exactly the ranked targets. tests/test_validation.py requires every
    target question to be in the experts' copies and keys.
  - Putting T64 under target_questions failed both tests. It would also have put an unranked question to experts outside the rule.
  - The next QV block, on a canonical run with the row, moves T64 into target_questions (same id and text) if the rule selects it.
  - tests/test_questionnaire_ranges.py now also checks pending_targets' ranges, and T64's matches params.
  - hbm.headroom's not_observable entry now ends: read only under hbm_headroom_common, and the default reads the observable product
    hbm.backend_headroom (T64, written ahead under pending_targets), "which replaces this entry".
- **Research lists.** `pipeline/evidence/research_lists.py` Q7_7, Q7_8 and Q7_9 now name hbm.backend_headroom in place of
  hbm.headroom.
  - The generator does not run on main today: it asserts on 13 rows that are both new and existing, unrelated to this block.
  - So the same substitution was made by hand in the param cells of the tables it wrote: `evidence/tables/open_questions.csv`
    OQ-131 to OQ-133 and `interview_targets.csv` (5 rows).

## 2. The row against the old product on the canonical sampler

`model.core.sample` with configs/toy.yaml's sampling_args, 200,000 draws, seed 1. "Old B" is hbm.headroom x min of the five step
multipliers.

| | p0.1 | p1 | p5 | p25 | p50 | p75 | p95 | p99 | p99.9 | mean | P(< 1) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| old B | 0.132 | 0.170 | 0.234 | 0.391 | 0.543 | 0.720 | 0.991 | 1.185 | 1.402 | 0.569 | 0.953 |
| row 0.12 / 0.44 / 1.6 | 0.131 | 0.159 | 0.215 | 0.376 | 0.548 | 0.752 | 1.058 | 1.240 | 1.398 | 0.580 | 0.927 |

- **The brief's check.** At the 1st, 5th, 50th, 95th and 99th percentiles the row is at or outside the old product: low quantiles
  below, high quantiles above, median +0.9%. No widening beyond HH.md's values was needed.
- **p99.9.** The row's 1.398 is 0.3% inside the product's 1.402: about 200 draws beyond that quantile, within sampling noise (HH.md:
  1.399 against 1.400 on 400,000 draws). It is the top end of hbm.headroom's own range, 1.6, so it cannot widen without moving past
  the old row's ceiling.
- **Mean and binding share.** The mean is +2%. P(B < 1) is 0.953 -> 0.927: HBM binds at baseline in about the same share of draws.

The joint distribution on the same 200,000 draws:

| | before | after |
|---|---|---|
| implied hbm.headroom (B / min step), 5/50/95% | 0.295 / 0.671 / 1.163 | 0.259 / 0.670 / 1.345 |
| one step's capacity (hbm_tsv), 5/50/95% | 0.290 / 0.691 / 1.348 | 0.261 / 0.693 / 1.488 |
| corr(B, the steps' spread max/min) | -0.227 | -0.001 |

The steps' spread is independent of B under binding. That is the one dependence the structure drops (HH.md).

## 3. B before and after on the canonical run's draws, and the decision pairs

The pairs script is ad hoc, not a run: `scratchpad/hb/pairs.py`, CS's script adapted.

B at 400 and 1,000 draws (seed 1, the canonical sampler):

| draws | | mean | p1 | p5 | p25 | p50 | p75 | p95 | p99 | P(< 1) |
|---|---|---|---|---|---|---|---|---|---|---|
| 400 | before (hbm.headroom x min step) | 0.576 | 0.171 | 0.227 | 0.399 | 0.547 | 0.752 | 0.998 | 1.211 | 0.950 |
| 400 | after (own row) | 0.585 | 0.164 | 0.227 | 0.370 | 0.537 | 0.779 | 1.068 | 1.233 | 0.920 |
| 1,000 | before | 0.579 | 0.173 | 0.234 | 0.398 | 0.548 | 0.745 | 1.022 | 1.222 | 0.943 |
| 1,000 | after | 0.578 | 0.169 | 0.219 | 0.373 | 0.538 | 0.760 | 1.064 | 1.212 | 0.928 |

The 1,000-draw "before" row reproduces HH.md's canonical-run figures exactly (0.173 / 0.234 / 0.398 / 0.548 / 0.745 / 1.022 /
1.222).

The decision pairs: 300 draws at the lead slice, on the canonical sampler (seed 1). Every draw is identical under both settings (checked). Before is hbm_headroom_common (today's main); after is the default. The figures are the relative delay on installed compute, in months.

| pair | q | before: mean / p50 / P(>3) | after: mean / p50 / P(>3) | mean change | draws moved | largest move |
|---|---|---|---|---|---|---|
| M, TC | 8 | 1.968 / 1.930 / 0.307 | 1.920 / 1.948 / 0.297 | -0.048 | 93.0% | 3.05 |
| M, TC | 16 | 10.495 / 10.691 / 0.953 | 10.499 / 10.615 / 0.957 | +0.004 | 93.3% | 3.73 |
| M, TC | 28 | 28.459 / 28.674 / 1.000 | 28.395 / 27.645 / 1.000 | -0.064 | 93.3% | 10.53 |
| M-full, TC | 8 | -0.403 / -0.191 / 0.037 | -0.416 / -0.152 / 0.033 | -0.013 | 89.3% | 4.71 |
| M-full, TC | 16 | -0.097 / 0.000 / 0.113 | -0.080 / 0.000 / 0.100 | +0.016 | 90.0% | 5.82 |
| M-full, TC | 28 | 1.915 / 0.015 / 0.240 | 1.987 / 0.055 / 0.253 | +0.072 | 91.0% | 8.92 |
| M-fold, TCf | 8 | 1.814 / 1.500 / 0.243 | 1.781 / 1.477 / 0.247 | -0.033 | 93.0% | 3.05 |
| M-fold, TCf | 16 | 10.271 / 10.491 / 0.963 | 10.276 / 10.305 / 0.960 | +0.005 | 93.3% | 4.66 |
| M-fold, TCf | 28 | 27.993 / 27.843 / 1.000 | 27.921 / 27.543 / 1.000 | -0.072 | 93.3% | 10.57 |
| M-full-fold, TCf | 8 | -0.095 / 0.001 / 0.033 | -0.078 / 0.001 / 0.033 | +0.018 | 88.3% | 4.71 |
| M-full-fold, TCf | 16 | 0.453 / 0.002 / 0.120 | 0.459 / 0.002 / 0.107 | +0.006 | 90.0% | 6.54 |
| M-full-fold, TCf | 28 | 2.260 / 0.095 / 0.257 | 2.336 / 0.229 / 0.267 | +0.076 | 91.0% | 8.89 |

Reading:
- **Nearly every draw moves.** The scale of the HBM chain is now drawn from a different row, so the draws move (88-93%), by up to
  about 10 months at 28 quarters. They move both ways and largely cancel in the means:
  - the means change by at most 0.08 months;
  - the shares above 3 months change by at most 0.013.
- **The S. 4281 choice at 16 quarters** (enact if the mean exceeds 0) is unchanged for every pair on these draws:
  - M, TC: enact (10.50).
  - M-full, TC: no bill (-0.10 -> -0.08).
  - M-fold, TCf: enact (10.28).
  - M-full-fold, TCf: enact (0.45 -> 0.46).
- **The canonical run's 1,000 draws** are the reading that counts: M-full, TC's mean sits near 0.


## 4. Tests

- **tests/test_hbm_headroom.py** (new), checking:
  - the switch, the variant, the robustness set, the row's values, the chain's last step and chain8b_cs;
  - `headroom_scale` on a draw and a batch, and under a config without the key;
  - common never reads the row;
  - binding with B set to hbm.headroom x min step reproduces common, baseline and M-full, to rtol 1e-12. It is not bit for bit:
    (H x m) / m can differ from H in the last bit;
  - a doubled B doubles the five HBM steps' scale and leaves litho, etch and track alone;
  - bchina equals china draw for draw, bit for bit on C and N_Z, under both settings, with the row spread over 0.12 to 1.6;
  - the unread rows.
- **Chain positions shifted by one**, and chain8b_cs excluded from the "every earlier step" loops where it holds the default's later
  rules: test_phase8b_chain, test_consumable_cover, test_fix051, test_dy_magnet_split, test_nd_magnet_split,
  test_nd_magnet_supply, test_fix050, test_import_rate, test_leak_runoff.
- **Tests that hold the HBM chain at a set level.** Some tests set hbm.headroom, which binding no longer reads. They now also set
  hbm.backend_headroom:
  - test_model's memory-tiers test: 0.4 and 50, the same as before at the multipliers' centrals of 1;
  - test_model's chip-imports test and test_phase7_q3's DEEP: 0.6, the old product at the centrals. These two read the centrals,
    where B's mode is now 0.44 against the old product's 0.6.
  - The central draw of B is the one place the new row's PERT differs visibly from the old rule: the mode is 0.44, while the
    median, 0.55, matches. Central-value runs (maps, Morris anchors) see a tighter HBM chain.
- **The reproduction tests' old-rule lists** gain hbm_headroom_common: test_phase8_stb OLD_VARIANTS and test_phase8b_svc. The batch
  fast set (test_batch_china FAST) gains "robustness hbm_headroom_common min".
- **The snapshot moves** through the intended change only. The default's HBM chain now reads hbm.backend_headroom; the snapshot
  tests were not run (marker snapshot excluded), as the common brief says.

Fast suite (`-m 'not snapshot and not slow'`, after merging main a285b91): 877 passed, 13 skipped. pipeline.checks lint types secrets raw params plan: pass. The snapshot tests were not run; the snapshot moves through the intended change only (expected).

## 5. For the lead at merge

- **Deviation ids.** D231 and D232. On a renumber, the D-id appears in model/core.py, configs/toy.yaml (flag comment, specs
  comment), analysis_plan.yaml (specs comment), configs/phase8b_changes.yaml, the derivation's reason and parameter_rows' note
  (regenerate params), the questionnaire's T64 comment and hbm.headroom's entry, and validation/robustness/spec_classes.csv
  (regenerate). new_plan_sha256 must be recomputed if the plan changes in the merge.
- **The run and the chain.**
  - Canonical run: hbm.headroom becomes an unread row (scores 0), and hbm.backend_headroom should take its value of information
    (HH.md: about 0.104).
  - Chain: the new last step "hbm binding headroom"; the three steps before it run on chain8b_cs.
- **Questionnaire.** T64 is under pending_targets; the next QV block re-ranks with it. The targets table, the
  experts' copies and the database's elicitation_targets are untouched (T64 is pending, not a target).
- **research_lists.py** fails its own assertion on main (13 rows new and existing), unrelated to this block. Its two tables were
  edited by hand to match.

---

# Re-derivation from the corpus, block HB (2026-10-26 night; docs/hillclimb/briefs/REDERIVE_COMMON.md)

Scope: `docs/hillclimb/rederive/HB/params_in_scope.csv`, 206 rows (China's HBM chain: the five back-end tool groups, their parts,
service rows, the svc.bond / svc.hbm_other tables, hbm.*, mem.*, realloc reach rows). Files:
`docs/hillclimb/rederive/HB/claims.csv` (22 claims RHB-001 to RHB-022, all grade A; dry run: 22 valid, 0 errors, warnings only for
text units) and `docs/hillclimb/rederive/HB/proposals.csv` (206 rows: 2 re-base, 10 flag, 194 keep; no narrowing, no widening).
Captures made (plain fetch): C-1e93b37ba6e15843, C-f8c2377df7168168, C-aae78976d26e0c9d (Guangli IR records), C-806f02367ce6287c,
C-4584c68d58134f37, C-f73cec72c0749afc (SinoMach IR records), C-79829de4b16dd5b1 (Jingsheng IR record), C-72501e0fe27f8626 and
C-1811bd61c1c6c1d6 (fetched, not relevant: Sinocera, Sifangda).

## 1. Mechanism finding first: this block's value of information is the copula factor and noise

- **Every top row of the block is a member of copula group `china_soften`** (configs/toy.yaml `sample.copula.china_soften`:
  `*.alpha`, `*.alpha_tool`, `*.r_keep`, `*.service_tau_q`, `svc.*.recal` up; `*.delta_q`, `*.delta_tool_q`, `*.service_loss` down).
  `validation/results/voi_conditional.csv`: the factor's EVPPI is 0.236 on M-full, TC; the members' conditional EVPPIs (the
  `evppi` column of params_in_scope) are 0.004-0.052, **all below that decision's noise floor (0.055)**.
- **Unread rows score as high as read ones.** `hbm_*.service_loss` and `hbm_*.service_tau_q` are not read under the default
  (section 3), yet their marginal EVPPI on M-full, TC is 0.16-0.23, beside wheel_blade.delta_q's 0.29 and alpha_tool's 0.15-0.23.
  So within this group the ranking says nothing about which row matters; only the shared factor (and hbm.backend_headroom, 0.30,
  outside the group) carries decision value.
- **Consequences.** (a) Re-deriving these rows one by one cannot move a decision unless it moves many of them together; the
  defensibility gain is real, the decision gain is not. (b) The rows that decide are `sample.china_soften.factor` / `.corr` (not in
  this block). (c) `model.core.unread_rows` should list `<group>.service_loss` and `<group>.service_tau_q` for every group with a
  `subsystems` table when `model.service_fade` is subsystems (litho, etch, track and the five HBM groups): today it lists neither,
  so the VOI and the questionnaire treat 16 unread rows as live. Code change for the lead; not made here.

## 2. Changes (each with its evidence in one line)

- `hbm_thin.wheel_blade.delta_q` 2 | 6 | 16, **re-base** (judgement with cited rows, values kept): China-made soft blades in batch
  supply and hard blades in customer validation from at least 2026-03-19 to 2026-07-10 (RHB-001, RHB-002); SinoMach makes thinning
  wheels and blades (RHB-006), grew its semiconductor line about 40% in H1 2026 (RHB-022), but trails the overseas leaders and sells
  mainly to packaging houses (RHB-020, RHB-021); a new blade maker took about 8 quarters from finished R&D to pilot output (RHB-008).
- `hbm_thin.wheel_blade.alpha` 0 | 0.3 | 1.0, **re-base**: the same record plus scale (SinoMach's whole superhard-tool revenue RMB
  0.67bn in 2025, RHB-005, against USD 163m of 68042110 imports, 74% Japanese, B12-075) and grade (China's 68042110 exports
  USD 7/kg against imports USD 211/kg; trade_data/clean_v2/china_monthly_spliced.parquet). Domestic base exists; no share stated.
- Ten `hbm_*.service_loss` / `service_tau_q` rows: **flag** (unread under the default; section 3).
- Keeps with new evidence ids and a written reason (proposals.csv): hbm_depo.alpha_tool and delta_tool_q (Piotech backlog 1.7 years
  of revenue, RHB-010/011/013; 325 tools awaiting acceptance against 188 accepted in 2024, RHB-012), hbm_thin.alpha_tool and
  delta_tool_q (Hwatsing queue of 0.5-1.4 years at capacity, Q7-C-096; Guangli grinder in validation and capacity full, RHB-003/004;
  Jingsheng thinning tools in batch sales, RHB-009), hbm_tsv/bond/metro alpha_tool and delta_tool_q, svc.hbm_other.process.recal and
  svc.bond.alignment.recal (YMTC record, RHB-014/015), hbm.growth_q and hbm.backend_headroom (CXMT's silence, RHB-016/017; Tongfu,
  RHB-018), the N_W0 rows, hbm.thin.share_jp (customs recheck: Japan 0.72-0.86 of 84861020 by value 2022-25, every reading inside).

## 3. The reviewer's three points (FE1 F5, F7, finding 7; FE4)

- **(1) hbm.growth_q is SemiAnalysis's plan, one-sided.** The primary record cannot test it: CXMT's final prospectus (sha
  0bba7cfa28f5) and its 2026 half-year report (sha 541033c23712) contain the string "HBM" nowhere (every passage checked); at the
  IPO roadshow and the H1 briefing CXMT declined to give HBM volume, customers or capacity (RHB-016, RHB-017). The three producers'
  compound rates (0.16, 0.21, 0.19 a quarter) lie inside 0 | 0.16 | 0.22; slippage means slower growth, which the low end 0 covers.
  FE1's -0.05 would put a shrinking chain in the range with no record behind it: not adopted. Keep.
- **(2) The HBM back-end tool counts decide the binding step while the real constraint is CXMT's front end and yield.** The record
  confirms the structure (Tongfu: HBM packaging is done by the memory IDMs, RHB-018; SinoMach's tool customers are OSATs, RHB-021)
  but gives no count, capacity or yield. Structural notes for the lead: under integer_tools false the counts cancel out of capacity
  (FE4), so N_W0 is inert and the binding step is set by `<step>.headroom` ratios and hbm.backend_headroom; front-end capacity
  enters only through hbm.growth_q and the litho group's ai_hbm_share, and stack yield is not a separate quantity anywhere (it is
  folded into hbm.backend_headroom at t=0 and hbm.growth_q after). A yield row would need a record CXMT does not publish.
- **(3) HBM service_loss rows did not get etch's YMTC cap.** Under the default (`model.service_fade: subsystems`), every HBM group
  has a subsystems table, and `china._groups` / `bchina` take the table branch (`if table: ... continue`) before the only line that
  reads `service_loss` and `service_tau_q`. The same holds for etch, litho and track: **etch.service_loss's 0.6 cap is itself
  unread in the default**. The quantities that the default reads are `svc.<table>.<sub>.drift_q / recal / node_x / dev` and
  `service.<cover>.*`. Two consequences:
  - Capping hbm_*.service_loss would change only the fade_single variant; and the cap would rest on B13-003-c1 / B5-003-c1, both
    grade C since the census, so the range rule does not allow it. etch.service_loss now has the same C basis (lead's call whether to
    widen etch back for consistency rather than narrow HBM).
  - The YMTC record is grade A in the corpus now: YMTC's prospectus gives NAND utilisation 94.42% (2023), 95.43% (2024), 97.91%
    (2025), 98.02% (2026Q1) after US OEM service ended in late 2022 (RHB-014), with spares bought largely through traders (RHB-015).
    A check against the subsystems tables, 13 quarters without service (2023Q1-2026Q1), cover growing from service.<x>.cover:
    hbm_other at centrals loses 10% per unserviced tool, bond 16%, etch about 9%; at the high drift / low recal / no-growth corner
    hbm_other loses 51% and bond 61%. With roughly half of a fleet's tools cut, the centrals give a 5-8% fab-level loss, consistent
    with YMTC; the corners give 25-30%, which YMTC's record contradicts **if** YMTC is an analogue (front-end NAND tools, a US-only cut,
    allied service and grey spares kept, utilisation over a capacity the firm restates). That is a pattern test the lead could add
    (like the SMIC backtest), which would bound the drift and recal rows jointly; it is not a per-row narrowing under the range rule.

## 4. What the record does not state (and what would settle it)

- A share of an HBM-grade wheel/blade shortfall that China-made supply could replace, and the qualification time of HBM back-grinding
  wheels at CXMT: SinoMach / Sanchao semiconductor revenue split and dated HBM-wheel validations; DISCO consumables lead times for
  China (not in any DISCO deck or note in the corpus).
- Replacement shares and lags for any HBM tool group after a cut: no domestic maker states them; the Q7 handoff's judgements stand
  under the phase-8 union.
- Where bond heads, metrology sensor modules and TSV/deposition chamber kits are refurbished, and whether Chinese shops can do it
  (r_keep rows): KLA/Onto/Hanmi/ASMPT filings say nothing at that level.
- CXMT's HBM capacity, yield and back-end tool counts (above).
- China's stock of wheels and blades (cover_months): customs flows cannot separate a stock build (Japan-origin 68042110 imports USD
  58m in 2023, 98m in 2024, 121m in 2025, 106m in January-September 2026) from DISCO's record consumables demand.

## 5. Not done

- No row narrowed: no grade-A record states any in-scope quantity in the model's own unit; two-B corroboration not found either.
- The 170 rows with zero VOI were checked against the corpus only by class (no HBM-step figures exist for headroom, beta, M0_rel,
  tau_D_rel, kappa0, A_* rows; mem.* and realloc.* are outside the HBM-tool record) and kept with a one-line reason each.
- Customs claims were not written as claims (no quotable payload); the figures are cited with their data path in the reasons.
