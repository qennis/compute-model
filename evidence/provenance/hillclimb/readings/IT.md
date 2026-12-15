# Block IT: China's idle and warehoused tools (AR4 A1): mechanism audit and evidence

**Scope.** AR4 (A1) found that the default (model.idle_tools false) gives China's AI fabs no idle or warehoused tools, and that
turning idle_tools on moves the median at 16 q from about 11 to 3.4 months. This block asked three things: what the idle rows mean in
the code, whether the pool double counts slack the model already holds, and what the record says about each row. The default is not
changed: whether idle_tools becomes the default is the lead's decision.

This reading is the second round. The first round's fix (as FIX-055 / D233) was checked by an independent verifier, block VX
(docs/hillclimb/readings/VX.md, on branch worktree-agent-a447dfada96ccbae9). VX confirmed the double count but found two errors in
the fix, and they are corrected here (section 1.4). Renumbered at the merge, because block MC took FIX-054 to FIX-059 and D233:
the fix is now **FIX-060**, the deviation **D234**.

**Verdict**
- **The double count is real.** A group that does not bind already holds 1 - util(t=0) of its fleet idle, and those tools absorb a
  cut's first losses. idle.logic.share is defined as that same slack. The old pool (now idle_tools_gross) added it a second time.
- **The fix, model.idle_pool net** (the rule under idle_tools), keeps the handoff's scope and removes the double counts.
  - The scope is every idle tool at the AI fabs, under any policy.
  - The AI subfleet's share is net of its slack in the running baseline at t=0.
  - The share on the same fabs' other lines is net of the rest's headroom h/(1 + h).
- **The headline under idle_tools is not settled by the fix.** M, TC at 16 q, 200 draws, the same draws for every rule:

  | Rule | Median (months) | P(> 3) |
  |---|---|---|
  | default (idle_tools off) | 10.75 | 0.950 |
  | net (handoff scope) | 5.47 | 0.715 |
  | net_ai (AI-subfleet scope, a live variant) | 9.93 | 0.925 |
  | gross (the old rule) | 3.35 | 0.535 |

  The gap between net and net_ai is one question: do the AI fabs' phone-chip and DRAM lines (90% of those fabs' tools at the
  centrals) hold idle tools beyond the rest's 4-8% headroom, free to move to AI lines with no policy, no lag and no compatibility
  limit? The handoff specified that they do; the record does not measure it.
- **No row moves.** The record behind every idle row is grade C at best, so the range rule allows no narrowing and no central move.
  AR4's "0-15% of scanners uninstalled" misreads CTS: 249 / 270 / 294 is CTS's cumulative NXT:1980i imports inside its 343
  immersion total, not an installed count. VX confirmed this.

## 1. Mechanism audit

### 1.1 What each idle row means in the code

Code:
- model/china.py `allocate`, inside `simulate`, about lines 1023-1068;
- model/bchina.py `_run`: the idle set-up at about 1390-1400 and `allocate` at about 1460-1485;
- model/bchina_jit.py `_alloc_block`, about 602-680.

Fleet split (china.fleet_shares):
- `fab`: the AI-relevant fabs' share of a group's tools (fleet.logic.ai_fab_share 0.18 | 0.33 | 0.53);
- `s`: the AI subfleet, fab x fleet.logic.ai_use_share (0.05 | 0.1 | 0.33), growing in the baseline;
- `near`: fab - s, the same fabs' phone-chip and commodity DRAM lines;
- `far`: 1 - fab, the rest of China's fleet.

allocate fills the AI subfleet's gap against the baseline's raw throughput for each group, in working tools. It takes from these
sources in order: the idle pool; then, under a policy with lam > 0, mix from `near`, parts and consumables, the rest's idle tools,
and whole tools from `far`.

The rows:
- idle.logic.share 0 | 0.2 | 0.55 is read by litho and track. Its note says "scanner and track slack behind the etch constraint".
- idle.etch.share 0 | 0.05 | 0.25 is read by etch, which also stands for deposition.
- idle.hbm.share 0 | 0 | 0.1 is read by the five HBM groups.
- idle.warehoused.share 0 | 0 | 0.1 is added to each group's share under idle_kinds (the default).

Each is a share of the group's working tools (`work`). Each pool tops up only its own group, never above the baseline's raw
throughput. Output is then the min across groups. So scanner idle covers only a litho shortfall, and adds output only where every
other group also has room.

### 1.2 The double count

Capacity is calibrated on the whole acquired fleet: litho.N_W0 is CTS's acquired count, and the other groups are set through their
headroom (china._groups). A group that does not bind holds 1 - util(t=0) of its tools idle in the running baseline, and they absorb a
cut's first losses under the min rule. With loss L, slack S and pool P, the shortfall is max(0, L - P - S): the pool and the slack
add (VX section 1). idle.logic.share's own definition is that slack. The old pool therefore counted it twice.

The one-draw check (scratchpad it/mech.py, the old rule, table centrals, MIRROR cut, policy none) shows the effect. With
etch.headroom 1.3, the old pool at idle.logic.share 0.2 lifted C at 16 q from 0.825 to 0.9995 of the baseline's.

The slack the code now nets, 1 - utilisation in the running baseline at t=0 (with the memory tiers), over 200 canonical draws
(scratchpad it/slack.py):

| Group | p05 | p25 | p50 | p75 | p95 | Share binding |
|---|---|---|---|---|---|---|
| litho | 0.035 | 0.20 | 0.317 | 0.418 | 0.533 | 0.04 |
| etch | 0 | 0 | 0.101 | 0.264 | 0.404 | 0.315 |
| track | 0.122 | 0.259 | 0.399 | 0.494 | 0.597 | 0.005 |
| hbm_tsv | 0 | 0 | 0 | 0.251 | 0.528 | 0.54 |

The model's litho slack (median 0.32, 0.04-0.53) matches the record's slack at SMIC SN (0.24-0.53). The AI subfleet's own idle
scanners are therefore already in the model.

### 1.3 The rest's headroom

fleet.rest.headroom (h, 0.044-0.081; rest_headroom true) makes the rest's output min(1, (1 + h) x its raw-capacity ratio). That is
spare that cushions the rest's own losses. The rest is near plus far, and both are donors whose costs fall on raw_rest. A free idle
pool on those lines therefore overlaps h/(1 + h) of it. Both rows rest on B14's idle-scanner arithmetic.

On those lines the model's chain slack (the same S, by calibration) is used by nothing: the rest's output measure does not read it,
and nothing moves it to the AI lines. So the near and far pools are netted against h/(1 + h) only.

VX's "handoff scope netted" figure (7.92) nets the whole fab pool against S instead. That removes near-line tools the model does not
otherwise use, which is why it is higher than net here.

### 1.4 What VX found in the first fix, and the correction

- **The wrong slack (a defect).**
  - The first fix netted against the utilisation of the t=0 call made before the memory tiers exist: china.py's `_chain_output(...,
    0)` without `mem`, and bchina's `chain_output(..., None)`. Its median litho slack is about 0.55.
  - The running chain, baseline included, carries the memory tiers from t=0 and holds about 0.3.
  - idle.<group>.share is a stock of idle tools observed at t=0, so the double count is with the slack the running baseline holds
    at t=0.
  - The pools now net against `1 - base["util"][g][0]` (china). In bchina they net against the baseline's new `out["util0"]`, which
    the numpy loop and the kernel record at t=0, with draws first.
  - My first-round slack table (median 0.32) was already the running slack. The first-round text described a quantity the code did
    not net, and it now does.
- **Scope (a re-specification, not a defect).**
  - research/Q3/model_handoff.md section 2 describes and keeps "idle.<group>.share x fab x work at the AI fabs under any policy"
    (A0b.3).
  - The default net keeps that scope with the double counts removed.
  - The first fix's AI-subfleet scope is kept as the variant **idle_tools_net_ai**, live in the robustness set. Its other lines'
    idle tools move only under a reallocation policy, through the mix channel (lam x realloc.mix.reach x the mix lag and ramp, at the
    mix yield, no cost).
- **The other lines' pool against h (VX point 3).** It is now netted against h/(1 + h) under both net rules.
- **Results seen.** VX computed the effect of these corrections before they were written. FIX-060's addendum says so; they are not
  pre-registered.

Process record:
- FIX-060 (as FIX-055) was committed (ef842d1) before the first fix (1ec732e). The first headline came after both.
- mech.py looked only at the old rule.

### 1.5 The rule now (model.idle_pool, D234; read only under idle_tools)

Terms:
- I = idle.<group>.share, plus warehoused under idle_kinds;
- S = 1 - the running baseline's utilisation at t=0;
- h' = h/(1 + h) when rest_headroom is true, else 0.

The three settings:
- **net** (default): (max(0, I - S) x s + max(0, I - h') x near) x work, under any policy, at no cost. The far pool is
  lam x max(0, I - h') x realloc.tools.reach x reached x far x work.
- **net_ai** (variant idle_tools_net_ai, live): max(0, I - S) x s x work under any policy. The near pool is
  lam x realloc.mix.reach x reached(mix) x max(0, I - h') x near x work, at the mix yield. The far pool is as in net.
- **gross** (variant idle_tools_gross; also any config without the key): I x fab x work, and the far pool not netted. It is
  superseded on evidence because it carries the double count. chain7_phase6 carries it, for the phase-6 reproduction.

mechanisms_all and idle_one_pool take net. Their old values are not kept as variants: no chain step or reproduced run reads them with
idle_tools on.

The same rule is implemented in china.simulate, bchina's numpy path and the bchina_jit kernel.

**Tests**
- tests/test_idle_pool.py (5 tests):
  - the flag, the variants and the robustness set;
  - a config without the key equals gross;
  - every idle row at 0 equals no mechanism, under every policy and both net rules;
  - net_ai's litho and track pools are empty with idle.logic.share at or below the running t=0 slack, and add output just above it,
    which pins the reading point;
  - the order net_ai <= net <= gross under no reallocation, with net adding output; net_ai's other lines move under mix.
- tests/test_batch_china.py: FAST and the kernel test (jit against numpy, 40 draws, full output) carry idle_tools,
  idle_tools_gross and idle_tools_net_ai. All pass.
- Scratch check it/eq.py (main guard, one process): batch against per-draw, exact, both numpy and jit, 12 draws (seed 7), MIRROR
  under none, mix, floor and full, for the three rules, on sampled rows and on high rows (0.8 / 0.6 / 0.5 / 0.1). It found
  **0 differences**.

**Left as is.** The free near and far takes stay inside the paid mix and tools pools. This binds only if a paid take would exhaust
its pool, which the ceilings and pool sizes prevent today.

### 1.6 Warehoused tools against the parts stock

There is no double count. idle.warehoused.share counts whole tools (kind 1). The stock.* rows count spare parts, drawn by failing
running tools, and no rule cannibalises a warehoused tool for parts.

The overlap for warehoused tools is with the fleet: N_W0 is the acquired count, and the import_qual pipeline (kind 2) carries tools
not yet producing. Under net, warehoused tools join I before the slack is netted, so they are not added on top of the calibrated fleet.

## 2. Evidence on each row

No new records were needed and nothing was ingested.

| Row (now) | What the record observes | How it maps | Range the record supports |
|---|---|---|---|
| idle.logic.share 0 \| 0.2 \| 0.55 (C) | Scanner capacity used at SMIC SN is 0.47 / 0.60 / 0.76, so slack is 0.24-0.53 (CSIS via B14 and B20, C, dates mixed). B14-029 gives 0.05 / 0.3 / 0.55 (C) and B18-007 0 / 0.2 / 0.4 (C). Wafer-level slack is small: SMIC 95.7% in 4Q25 (Q3-D-009 C, Q3-I-040 A); CXMT 87-96% in FY2025 (Q3-D-072 A); CXMT's auditors report no significant temporarily idle fixed assets (EVK32-Q3-I-035 A). | On the AI subfleet, net subtracts the running slack (median 0.32), which matches SN's record. On the other lines nothing measures scanner slack: the wafer-level 0.04-0.13 is the nearest observable, and h' (0.04-0.075) sits inside it. | The current range covers the record. AR4's 0 \| 0.07 \| 0.15 is a narrowing on C, so it is not allowed, and it rests on the misread CTS gap. |
| idle.etch.share 0 \| 0.05 \| 0.25 (C) | 1 - utilisation at the disclosing producers is 0.04-0.13. The one documented idle etch pool (SiEn, Pensun and Huawei Dongguan stock, EVK32-Q3-D-053 C) was sold to SMIC SN2 in 2025Q1. YMTC's broken tools (Q3-D-047 C) are not capacity. | Where etch binds (32% of draws), wafer slack is about etch slack. | Covered. No change. |
| idle.hbm.share 0 \| 0 \| 0.1 (unsourced) | Nothing. TC bonders delivered and under test (Q7-B-077, Q7-C-130 C) are kind 2. | | No change. |
| idle.warehoused.share 0 \| 0 \| 0.1 (C bounding) | Hua Hong Fab 7: 0 (Q3-I-008 A). CR Micro Chongqing: 10% (Q3-I-017 A). CXMT: no idle assets (A). CXMT's construction in progress fell from RMB 51.5bn (2023) to 41.2bn (2024) and 31.8bn (2025) (Q3-I-034 A): the 2023-24 buying is being drawn into production, which is the import_qual pipeline. | | Covered. No change. |

**AR4's CTS reading** (VX section 4 confirms). research/DUVi/assumptions.csv E01-E05, checked against the report's p.87 and Table 25:
- 249 / 270 / 294 is NXT:1980i, and 270 + 22 (2050i) + 6 (2100i) + 45 (1970i and older) = 343;
- the source says "cumulative imports rather than operational scanners".

E01's label in research/DUVi/assumptions.csv and build_assumptions.py now reads "imported for Chinese-owned fabs (cumulative imports
to 2026Q1; not an installed count)". research/DUVi/appendixE_audit.md (a dated audit record) still says "installed" and is left as
written.

"CXMT stockpiled years of tools in 2024" (SemiAnalysis, not in the record) maps to kind 2, which the A-grade filings measure.

## 3. The headline under each setting

Lead slice (p central, op litho), 200 draws, seed from configs/toy.yaml. Every setting uses the same draws: the idle rows are drawn in
every spec. One process (morris.workers 1); the script is scratchpad it/head3.py and the output it/head3.txt. Relative installed
compute, months at 16 q.

| Setting | M, TC: p05 / p50 / p95 | P(> 3) | P(> 1) | M-mix, TC: p50 (P(> 3)) | M-full, TC: p50 |
|---|---|---|---|---|---|
| default (idle_tools false) | 3.34 / **10.75** / 17.54 | **0.950** | 0.975 | 1.64 (0.315) | 0.00 |
| gross (old rule, superseded) | -2.96 / 3.35 / 11.13 | 0.535 | 0.690 | 0.32 (0.180) | 0.00 |
| **net** (idle_tools: handoff scope, netted) | -0.76 / **5.47** / 13.25 | **0.715** | 0.850 | 0.68 (0.230) | 0.00 |
| **net_ai** (idle_tools_net_ai) | 2.61 / **9.93** / 16.96 | **0.925** | 0.970 | 0.78 (0.240) | 0.00 |
| net, evidence rows | -1.73 / 4.34 / 11.63 | 0.675 | 0.855 | 0.55 (0.200) | 0.00 |
| net_ai, evidence rows | 2.03 / 9.04 / 16.11 | 0.915 | 0.975 | 0.58 (0.220) | 0.00 |
| gross, evidence rows | -3.53 / 2.59 / 9.89 | 0.470 | 0.670 | 0.27 (0.170) | 0.00 |
| net, AR4's idle.logic 0 \| 0.07 \| 0.15 | 0.56 / 8.47 / 15.87 | 0.875 | 0.935 | 0.85 (0.265) | 0.00 |
| idle_one_pool (net) | -0.68 / 6.05 / 13.90 | 0.765 | 0.885 | 0.89 (0.245) | 0.00 |
| mechanisms_all (net) | -1.89 / 4.17 / 12.22 | 0.600 | 0.785 | -0.00 (0.155) | -0.10 |

The evidence rows put idle.logic at SN's recorded slack, 0.24 | 0.40 | 0.53, and idle.etch at the wafer-level slack, 0.04 | 0.05 |
0.13.

Reading the table:
- **Checks against round 1 and VX.**
  - default and gross reproduce round 1 and VX to the digit.
  - net_ai is VX's "net, running t=0 slack": 9.93 (2.61-16.96), 0.925, the same.
  - The first fix's 10.49 / 0.930 is superseded: it read the no-memory-tier slack.
- **What drives net against net_ai.** The AI subfleet's own pool adds little: 10.75 to 9.93 as ranged. Almost all of net's further
  -4.5 months is the other lines' idle share, I - h', at about 0.14 at the centrals, on lines nine times the AI subfleet's size,
  free and immediate.
  - Under net the scanner row, defined and measured at SMIC SN's AI line, stands for those lines. Their only observable is the
    wafer-level slack (0.04-0.13), which h' already roughly matches.
  - So net carries an extrapolation of the AI line's scanner slack to the phone and DRAM lines. That is the handoff's
    specification, but no record measures it.
  - This is the one quantity that decides the idle-tools story: a row of its own for the AI fabs' other lines' idle share.
- **net under AR4's narrower idle.logic** (0 | 0.07 | 0.15) gives 8.47 / 0.875.
- **M-mix** falls from 1.64 to 0.68 (net) and 0.78 (net_ai). **M-full** is 0 in every setting.

## 4. What the lead must do at merge

1. **IDs:** FIX-060 and D234. D234's new_plan_sha256 is the plan on this branch after merging main 47ee3a2; `pipeline.plan check`
   reports 0 problems.
2. **Robustness set:** it gains idle_tools_gross (superseded on evidence) and idle_tools_net_ai (live); spec_classes.csv is
   regenerated.
3. **Values that will change at the next canonical run:** idle_tools, idle_one_pool and mechanisms_all.
   - At 16 q on the lead slice expect about 5.5 / 0.72, 6.1 / 0.77 and 4.2 / 0.60 (median / P(> 3)).
   - The gate's binding specs in tests/test_verdicts.py and the brief and card figures will move. mechanisms_all is lower than in
     round 1's estimate.
4. **No default number, chain step or parameter value moves.**
   - The notes of idle.logic.share, idle.etch.share and idle.warehoused.share are rewritten for the corrected rule, so the
     parameter-table version moves (340dd8186642).
   - research/DUVi E01's label is corrected.
5. **AR4's decision on idle_tools as the default.** It is decision-relevant again under the handoff's scope (net 5.47 / 0.715), and
   not under the AI-subfleet scope (net_ai 9.93 / 0.925). The difference is the idle share on the AI fabs' other lines.
   - Before promoting either, the brief's "none" row should name the assumption (no idle tools beyond the model's own t=0 slack)
     and give net and net_ai beside it.
   - The research that would settle it: the scanner and etch idle share on SMIC's and CXMT's non-AI lines, and whether idle tools
     move between product lines without a state push.
6. **Optional:** netting the free takes out of the paid mix and tools pools (non-binding today).

## Checks

- ruff is clean.
- `pipeline.derivations.generate --write`: 1265 derivations, values unchanged.
- `pipeline.checks --only lint types secrets raw params plan` and `pipeline.plan check` pass.
- tests/test_idle_pool.py: 5 passed.
- tests/test_batch_china.py -k "idle or mechanisms_all or edges": 17 passed. The kernel tests for the three idle specs: 3 passed.
- Full fast suite (-n 2, not snapshot and not slow): 904 passed, 13 skipped, 0 failed.
