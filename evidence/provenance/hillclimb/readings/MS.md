# Block MS: the sensitivity screens honour ties and unread rows (AR M4, AR2 M8; deviation D229)

Branch worktree-agent-a0638263189236574, from main 9aa6858. Ids used: deviation **D229**. No FIX entry: no model value changes.
No run was registered and no snapshot file was edited.

## What changed
- **Which rows are screened out** (`model.core.screened(cfg, ranged)`), with the reason for each:
  - A row the config draws but does not read is "unread under <setting>". The rule is `unread_rows`, now in `model.core` so the
    model's screens can use it. `pipeline.reports.unread` re-exports it, so FX2's and FX3's readers are unchanged.
  - A row drawn at an anchor's quantile is "tied to <anchor>" (`tied_rows`, FIX-051). If a row is both unread and tied, it is
    listed as unread.
- **Morris** (`phase2.morris`, which is the plan's S1 / p6_morris; and `scenarios.morris`):
  - Only the remaining rows are factors.
  - A tied row moves with its anchor in the design. `core.screen_columns` puts it at the anchor's quantile within its own range,
    as `core.sample` and the Sobol designs' `tie` already did.
  - Unread rows stay at their centrals.
  - The screened rows are appended once per output, or per scenario and metric, with the reason in a new column `screened_out` and
    empty measures. Factor rows have `screened_out` "".
- **Sobol** (`phase2.sobol`, `scenarios.sobol`):
  - A screened row is never a factor, whether it was asked for or added as a copula factor or correlation.
  - Tied rows still follow their anchor through `tie`.
  - The screened rows are listed as for Morris.
- **model/run.py:** `factors_only` drops the listed rows before every ranking and plot: morris_rank, the Sobol top set, stress's
  mu, narrow_next.csv, and the p2/p4/p5/p6 sensitivity steps. The CSV files keep the listed rows.
- **Value of information** (`pipeline.validation.voi`):
  - voi_decisions.csv and worth_learning.csv gain a column `unread` that gives the reason. An unread row scores 0 in the ranking
    and the ranked lists, as D228 does for tied rows. Its own estimates are kept.
  - The rank-stage pickle now carries `not_read`.
  - FIX-047's run-derived `moves_decisions` usually zeroes these rows already. The new column names the setting.
- **Variance shares** (`pipeline.validation.evppi`): variance_share.csv gains the same `unread` column, with the shares set to 0.
- **Gap list** (`pipeline.reports.gap_list`):
  - docs/gap_list.csv keeps unread and tied rows, with voi_score 0, `gap` False and the reason in a new column `not_scored`.
  - The reason is "unread: <why>" or FX3's "scored with <anchor>: ...". It is read from the canonical run's config.yaml, or from
    configs/toy.yaml when the run has none.
  - These rows were previously dropped by the `voi_score > 0` filter, or listed if their score was stale.
  - GAP_LIST.md does not rank them and states how many there are.
  - The Sobol cross-check reads only rows that have an index.

## Rows screened out on the current config
Of 1,022 ranged rows, 8 are screened out:

| Row | Reason |
|---|---|
| west.nd_magnet.china_share | unread under model.nd_magnet_share: split |
| west.dy_magnet.china_share | unread under model.dy_magnet_share: split |
| west.nd_magnet.supply_ratio0 | unread under model.nd_magnet_supply: own |
| etch.M0_rel | unread under model.import_rate: own |
| hbm_thin.wheel_blade.cover_scale | unread under model.consumable_cover: own |
| ally.leakage.decay_q | unread under model.leak_runoff: step |
| retal.TC.depth.metals | tied to retal.TC.depth |
| retal.TC.depth.ree | tied to retal.TC.depth |

That leaves 1,014 Morris factors.

## The screen, old rule against new
**Setup:**
- Plan-size: 150 trajectories, 4 levels, seed 1, giving 152,250 and 153,450 points. Sobol uses 1,024 base samples.
- Run in a scratch harness from the worktree's current tables. The old rule is main's model/ code; the new rule is this branch.
- **Check:** the old-rule run reproduces the canonical run p6-430f212b9155's p6_morris.csv and p6_sobol.csv exactly (6,132 and 282
  rows, maximum difference 0). The comparison below is therefore against the canonical run.

**Caveat:** SALib's Morris design depends on the number of factors. Dropping 8 rows redraws every trajectory, so every row's mu* moves
by design noise as well as by the rule. Spearman correlation between the old and new ranks of the rows common to both:

| Output | Spearman |
|---|---|
| relative delay hold/none | 0.979 |
| relative delay hold/full priority | 0.976 |
| US fold | 0.936 |
| China's delay | 0.973 |
| Dutch solo fold | 0.922 |
| Japanese lever less Dutch lever | 0.975 |

The six unread rows had mu* = 0 in every output (ranks 400-1000), so dropping them moves nothing but the design.

### Morris: the tied rows (the real change)
retal.TC.depth's effect, which the old screen split three ways, now lands on the anchor:

| Output | Old .ree | Old .metals | Old anchor | New anchor |
|---|---|---|---|---|
| relative delay, hold, none | #5, mu* 4.34 | #207, 0.16 | #37, 1.18 | **#5, 3.85** |
| relative delay, hold, full priority | **#1**, 4.34 | #196, 0.16 | #24, 1.18 | **#1, 3.85** |
| relative delay, US fold, none | #11, 2.35 | #350 | #80, 0.57 | **#11, 2.27** |

China's delay, Dutch solo and Japanese lever less Dutch lever do not read the truce collapse: every depth row has mu* ≈ 0, both
before and after.

### Morris: top-10 changes per output
| Output | In | Out |
|---|---|---|
| relative delay, hold, none | retal.TC.depth (replaces .ree), conv.fu.N_Z0_quarters.T2k (#14 to #7) | nonfab.rented.share (#8 to #12) |
| hold, full priority | retal.TC.depth (#1, replaces .ree), nonfab.rented.growth_q_late | west.perf_growth_q (#10 to #13) |
| US fold | conv.fu.N_Z0_quarters.T2k (#17 to #6), reach.cb.ally_home (#16 to #10) | nonfab.rented.share (#9 to #12), nonfab.smuggled.growth_q_late (#10 to #16) |
| China's delay | conv.fu.N_Z0_quarters.T2k (#11 to #5), reach.cb.ally_home (#15 to #9) | hbm.growth_q, nonfab.smuggled.growth_q_late (#9 to #13) |
| Dutch solo | nonfab.rented.growth_q_late (#24 to #5), reach.cb.ally_home (#21 to #8) | hbm.headroom (#9 to #15), nonfab.rented.termination_yr (#10 to #45) |
| Japanese lever less Dutch lever | hbm.growth_q (#15 to #6), reach.cb.ally_home (#12 to #8), litho.gen_spares.cover_scale (#14 to #10) | etch.sic_ring.cover_scale (#10 to #17), litho.gen_spares.r (#6 to #12), nonfab.rented.growth_q_late (#9 to #13) |

Apart from the anchor, these moves are swaps near the cut, and none involves a screened row's partner. I read them as the redrawn
design, not as a consequence of the rule. The top 3 to 4 of every output are unchanged except where retal.TC.depth replaces .ree.

### Sobol: the factor set and the top 10
The Sobol set (the union over outputs of the Morris top 15, plus the copula factors) changes from 47 to 44 rows:

| Out of the set | Into the set |
|---|---|
| retal.TC.depth.ree (now a tied row) | retal.TC.depth |
| ally.leakage.window_q | conv.fu.share_new.T2k |
| etch.sic_ring.cover_scale | etch.rate_q |
| etch.sic_ring.jp_share | litho.A_scale |
| litho.gen_spares.pi | realloc.tools.derate |
| **litho.light_src.cover_scale** | **stock.cover_months** |
| nonfab.rented.termination_yr | |
| realloc.consumables.ceiling | |
| west.nd_magnet.design_out | |

Top-10 changes by ST:
- **retal.TC.depth enters the top 10** in hold/none (ST 0.045, #9) and in hold/full priority (0.078, #8).
- **stock.cover_months enters the top 10** in five of six outputs (ST 0.036-0.123). It was not in the old set.
- **litho.light_src.cover_scale leaves.** It was #3-#5 in four outputs (ST 0.10-0.30, #2 in Japanese lever less Dutch lever) and is
  no longer in the set. Its Morris rank moved from 12-49 to 16-46 by output, so it now misses the top 15 everywhere.
- **west.nd_magnet.exposure** falls in the two hold outputs (0.122 to 0.065, 0.213 to 0.114). The set changed, and the china_soften
  factor's share rose.

**For the lead.** The Sobol top 10 is fragile at the Morris cut. litho.light_src.cover_scale and stock.cover_months both sit at Morris
ranks 11-33, and each carries ST 0.1-0.3 when it is in the set. Which one gets in decides a top-3 Sobol row. This fragility predates
this block: it is in the canonical run too, which simply happened to draw light_src in. A remedy would be a wider Morris cut (top_west
15 to 20 or 25), or always including rows above a mu* share. That is a plan parameter (S1), so I did not change it here. Suggested
as a follow-up decision.

## What the lead must do at merge
- **Deviation id:** D229. Renumber if another block took it.
- **Re-runs needed:** the canonical run's p6sens step, which rewrites p6_morris.csv, p6_sobol.csv and narrow_next.csv with the new
  column; then voi and evppi; then the evidence database; then `python -m pipeline.reports.gap_list`. docs/gap_list.csv and
  docs/GAP_LIST.md were not regenerated here because the worktree has no evidence database. No model output changes, so no chain
  step is needed.
- **Downstream readers:**
  - The p6_morris and p6_sobol DB views pick up the new column through read_csv_auto.
  - The perf `compare_runs` ranking check will see the new rows with empty mu*. Compare a new run against a new-rule reference.
- **Snapshot tests:** none read p6_morris or p6_sobol to my knowledge. If one does, a failure is this intended change.
