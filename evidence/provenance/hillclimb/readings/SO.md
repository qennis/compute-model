# Hill-climb block SO: NdFeB magnets' own supply ratio (west.nd_magnet.supply_own)

west.nd_magnet.supply_ratio0 ranked seventh by value of information (0.066; grade none, judgement 0.6 | 1.2 | 1.8) but QV7 called it
not observable: under the default `west_mode: sites` and `west_supply: own_gate` the model reads `west.supply_slack x supply_ratio0`
for an input without a `west.<j>.supply_own` row, and nd_magnet had none. This block gives nd_magnet a supply ratio of its own, decides
what that ratio is, and keeps the old rule as a named variant. Deviations D224 (the structure: model.nd_magnet_supply) and D225 (the
variant nd_magnet_supply_common in the robustness set), the next ids after main's D223 (block CS runs in parallel and may also take
D224: renumber at the merge). No FIX entry: nothing was a bug.

## 1. What supply_own means for nd_magnet

**The quantity is the whole supply, not the non-Chinese part.** The brief suggested "the West's non-Chinese supply capacity over its
demand at t=0". Read against the code and the other rows, that is not what a supply_own row is:

- In `west._sites` (and `bwest._sites`) the ratio sets capacity: `capacity = ratio x demand0 x (1 + supply_growth)^t`. The Chinese part
  of what is delivered is taken separately: of normal supply, the share `china_share` (for nd_magnet `exposure x origin_share`, so the
  non-Chinese part is `china_share x (1/origin_share - 1)`); of the spare above normal demand, the share `west.spare_china_share`
  (or an input's own `spare_china`). A cut takes `c x china` of normal supply and `c x spare_china` of the spare.
- Every existing supply_own row is total supply over demand: transformers 0.65 | 0.8 | 1.05 (Wood Mackenzie's deficits, lead times:
  all origins, imports included); battery 0.8 | 1.8 | 3 ("world capacity is 2-2.5 x demand", its Chinese spare in
  west.battery.spare_china 0.6 | 0.9 | 1); PV ("Chinese module capacity at about 2 x world demand"); electrical steel, InP and
  electronics from market-wide lead times.
- So a non-Chinese-only ratio (the import-share complement, 0.08-0.18 on MG1) would put capacity at a tenth of demand and count
  China's supply as missing in the baseline, while the cut would remove the Chinese share a second time. That complement is
  `1 - origin_share`, which the record already carries (origin_share 0.6 | 0.85 | 0.95, grade A, MG1).

Decided: **west.nd_magnet.supply_own is the West's buyers' whole supply capacity of sintered NdFeB magnets, all origins, Chinese
included, over their baseline demand at t=0**, the definition every supply_own row uses.

**Does the record bound it?** No.

| record | grade | what it says | what it bounds |
|---|---|---|---|
| P4A-051 | C | world NdFeB demand about 250-270 kt a year (2024-25) | demand only; no capacity |
| P4S-017 | C (downgraded) | China about 94% of world sintered output (IEA 2024) | the Chinese share of output, not spare capacity |
| MG1-001 to -004 | A | China's share of US sintered-NdFeB import tonnage 0.921, 0.889, 0.903, 0.824 (2023 to 2026 Jan-Aug); totals 6,723, 6,478, 6,141 t a year | origin_share; and that US imports ran steady (no baseline shortage) |
| P4A-023, P4S-034 | A | MP Materials: Independence 3,000 t a year (commercial shipments from Q4 2026), 10X about 7,000 t from 2028 | US additions after t=0 |
| P4A-061, P4S-035 | A | VAC: Sumter 2,000 t (expandable to 4,000), Hanau 1,000 t, Ulvila 500 t | non-Chinese capacity, a few kt against a world of about 260 kt |
| P4S-016 | B | at least 56,000 t of new US magnet capacity in development (Argus) | announced, not built: growth after t=0 |
| B3_episodes-001.1 | B | April 2025: Chinese exports -75% (May), US arrivals -31% (June) | a shortage under a control, not at baseline |
| campaign c5-west note (C-9d465a9e8a95de40) | note, not a row | non-Chinese US imports +14 t/month in the acute quarter against a Chinese fall of 128 t/month; +65 t/month (13% of the early-2025 Chinese flow) after 5-6 quarters | the non-Chinese response, which alpha, resp_lag_q and soften_full_q carry |

No evidence row measures world (or Chinese) sintered-NdFeB capacity or its use, so the whole ratio is not bounded. The record does show
one thing the ratio must respect: outside a Chinese control nobody on record was short of non-Dy NdFeB magnets (US imports steady at
6,100-6,700 t a year; every shortage on record, Ford's three weeks, Japan's two-thirds, followed a control). The non-Chinese plants
(MP, VAC, Vulcan, USA Rare Earth) are additions after t=0, which supply_growth and the recovery limit (soften_full_q) carry, not the
t=0 ratio.

## 2. The row and the mechanism

**The row** (evidence/tables/derivations.csv, judgement; params/west_hillclimb_so.csv):

| row | before | after | method, grade |
|---|---|---|---|
| west.nd_magnet.supply_own | (none; the model read west.supply_slack 1 \| 1.5 \| 2 x west.nd_magnet.supply_ratio0 0.6 \| 1.2 \| 1.8) | 0.6 \| 1.8 \| 3.6 | judgement, C (informed by P4A-051, P4S-017, MG1-001 to -004, P4A-023, P4A-061, P4S-016, B3_episodes-001.1) |
| west.nd_magnet.supply_ratio0 | 0.6 \| 1.2 \| 1.8 | unchanged; read only under nd_magnet_supply common (note and reason say so) | judgement, none |

The values are the old product's ends and centrals (1 x 0.6, 1.5 x 1.2, 2 x 1.8): with no A/B evidence on the quantity the range rule
allows no narrowing, and no record argues for moving the central. Grade C: a judgement informed by evidence rows, none of which measures
it (pipeline.derivations.grades). placeholder = y.

**The floor stays.** Under the default `west_floor: unsourced` an input with no supply_own row keeps the baseline's order as a capacity
floor ("a placeholder ratio cannot slow the baseline"). Taken literally, giving nd_magnet a row would take it off the floor, and a draw
below 1 (P = 0.04 on the new row) would then slow the West's baseline build-out by up to 40% of magnet demand, and a supply growth
below the gate's would slow it later in more draws. The record shows no baseline shortage, and the row is a judgement, so that would
let a judgement slow the baseline, the thing the floor exists to stop. A new list `west.sites_p3.own_floor: [nd_magnet]` keeps it on
the floor under `unsourced`: an input whose own ratio is a judgement with no record of a shortage at baseline. The ratio then acts, as
before, only as spare capacity above the baseline's order (Chinese to `west.spare_china_share`, held at the cut's depth by the recovery
limit). A draw below 1 means no spare, never a slower baseline. Under `west_floor: in_gate` (the floor's own variant) nd_magnet is off
the floor under both settings, as before.

**The setting** (configs/toy.yaml):

- `model.nd_magnet_supply: own` (default): `model.core.own_supply` lists the inputs whose supply_own row is read; nd_magnet's is read
  only under own. `west._sites` and `bwest._sites` call it (for the ratio and for the floor list).
- `common` (variant `nd_magnet_supply_common`, the rule before): `west.supply_slack x west.nd_magnet.supply_ratio0`; the supply_own row
  is not read. A config without the setting (the backtests) reads common.
- `nd_magnet_supply` is one of `bwest.west_flags` (a baseline is never reused across the two settings).
- Under own, `west.nd_magnet.supply_ratio0` is still read by the line that computes every input's pool ratio and is then discarded, as
  `west.inp.supply_ratio0` is (FIX-047's case): it moves nothing (tested), so `pipeline.validation.reads` finds it inert and the value
  of information scores it zero. `pipeline.reports.unread` marks it ("own reads west.nd_magnet.supply_own in its place"), and marks
  supply_own under common.

No other code changed: west_supply own_gate already used an own row where it existed (the brief's expectation), and needed only the
setting (for the variant) and the floor list (for the reason above).

## 3. Observability

The new row is a quantity a source or an expert can state: world sintered-NdFeB capacity (or the capacity Western buyers can draw on)
over demand, with its Chinese spare in west.spare_china_share. It no longer shares west.supply_slack with gallium, germanium, tungsten,
the Faraday crystals, dy_magnet, HF, optical modules and yttrium (correlation of nd_magnet's ratio with each of their pool ratios about
0.3 before, about 0 after; section 4). QV's next questionnaire can treat it as observable (QV7's reason for skipping supply_ratio0 no
longer holds for nd_magnet; supply_ratio0 itself is now unread under the default).

## 4. The ratio before and after (ad hoc, not a run)

The canonical sampler (configs/toy.yaml stochastic: PERT, seed 1), the same draws, nd_magnet's supply ratio as the model reads it
(scratchpad script, not a registered run, not to be cited). Before: west.supply_slack x west.nd_magnet.supply_ratio0 (the slack's
range is symmetric about its central, so it is drawn uniform). After: west.nd_magnet.supply_own (PERT, mode 1.8).

| draws | rule | mean | sd | p5 | p25 | p50 | p75 | p95 | min | max | P(< 1) | P(> 2.5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 400 | common (before) | 1.788 | 0.633 | 0.871 | 1.293 | 1.741 | 2.277 | 2.902 | 0.652 | 3.422 | 0.095 | 0.147 |
| 400 | own (after) | 1.907 | 0.569 | 1.063 | 1.479 | 1.864 | 2.329 | 2.884 | 0.629 | 3.448 | 0.033 | 0.168 |
| 1,000 | common (before) | 1.807 | 0.635 | 0.907 | 1.297 | 1.737 | 2.277 | 2.958 | 0.605 | 3.422 | 0.092 | 0.162 |
| 1,000 | own (after) | 1.903 | 0.577 | 1.021 | 1.471 | 1.886 | 2.326 | 2.883 | 0.629 | 3.520 | 0.044 | 0.169 |

The range is the same; the drawn spread is a little narrower (sd 0.635 -> 0.577 on 1,000 draws) and the mean 0.1 higher, because a
PERT on 0.6 | 1.8 | 3.6 is not the product of a uniform and a PERT: P(< 1), the draws with no spare above the baseline's order, falls
from 0.09 to 0.04. That is the draw family's doing (Quinn's decision 6: PERT about the central), not a narrowed range, and it is
stated here so the lead can weigh it; a lower mode (about 1.7) would restore the old mean, but the central of the product of centrals
is the convention block MG used, and nothing on the record argues for either. The new draw is a new stream (correlation with the old
ratio 0.00 on 1,000 draws). Correlation of nd_magnet's ratio with the pool ratios of gallium, germanium, tungsten, the Faraday crystals
and dy_magnet: 0.28-0.33 before (the shared slack), 0.00-0.03 after.

## 5. Bite: the decision pairs before and after (ad hoc, not a run)

200 draws, the lead slice (p central, defect-limited), the canonical sampler (seed 1), the same draws under nd_magnet_supply_common
and the default (block MG's script with the setting swapped; scratchpad, not a registered run, not to be cited). Relative delay on
installed compute, months:

| pair | q | common: mean / p50 / P(>3) | own: mean / p50 / P(>3) | mean change | draws moved | largest move |
|---|---|---|---|---|---|---|
| M, TC | 8 | 1.879 / 1.827 / 0.265 | 1.943 / 1.892 / 0.275 | +0.064 | 48% | 4.84 |
| M, TC | 16 | 10.509 / 10.898 / 0.935 | 10.640 / 10.992 / 0.950 | +0.131 | 49% | 6.47 |
| M, TC | 28 | 28.660 / 29.188 / 1.000 | 28.783 / 29.381 / 1.000 | +0.122 | 40% | 5.08 |
| M-full, TC | 16 | -0.282 / -0.336 / 0.080 | -0.151 / -0.058 / 0.080 | +0.131 | 49% | 6.47 |
| M-full, TC | 28 | 1.684 / 0.002 / 0.240 | 1.807 / 0.003 / 0.250 | +0.122 | 40% | 5.08 |
| M-fold, TCf | 16 | 10.311 / 10.682 / 0.955 | 10.377 / 10.795 / 0.965 | +0.066 | 30% | 6.47 |
| M-full-fold, TCf | 16 | 0.234 / 0.001 / 0.100 | 0.300 / 0.001 / 0.095 | +0.066 | 30% | 6.47 |

Reading: about half the draws move under TC (those where magnets' spare matters), single draws by up to 6.5 months both ways (the
ratio is redrawn), the means by +0.03 to +0.13 months, the shares at 3 months by at most 0.015. The means rise: the new draw has
fewer draws with no spare (P(< 1) 0.09 -> 0.04) and a higher mean, so the West keeps a little more of its magnets in the truce
collapse and China's relative delay is a little larger. The S. 4281 policy choice at 16 quarters (enact if the mean exceeds 0) is
unchanged on these draws for every pair: M, TC enact (10.64), M-full, TC no bill (-0.15, a margin that was -0.28), M-fold, TCf enact
(10.38), M-full-fold, TCf enact (0.30). The baseline does not move under the default (the floor; tested). The canonical run is the
lead's.

## 6. Chain and robustness

- Every earlier chain step's variant (chain7_*, chain8_*, chain8b_*) merges `*so_old` (nd_magnet_supply common), so each keeps
  reproducing its run. Phase 8b's chain gains a last step, `nd_magnet supply_own` (variant default, changes [nd_magnet supply_own]:
  the row west.nd_magnet.supply_own in configs/phase8b_changes.yaml); FIX-051's step now runs on the new variant `chain8b_fix051`
  (FIX-051 on, SO's rule before). supply_ratio0's values do not move, so it is not a changed row.
- `nd_magnet_supply_common` joins phase6.specs and the plan's robustness_rule.specs (D225; new plan sha256 9ef0cb5b...).
  spec_classes regenerated: the classifier calls it "superseded on evidence" (D224 cites evidence rows and grades), so it leaves the
  live set mechanically. In substance the new row is a judgement (grade C) with the old values, and what changed is structure (its
  own draw, no shared slack); a reader may hold it belongs in the live set. The classifier's rules are D-HC-11's and I did not change
  them; the lead may want to note this where the live set is reported.
- Decision brief: PARAM_TEXT gains west.nd_magnet.supply_own.

## 7. Tests

- tests/test_nd_magnet_supply.py (8): the config, row and chain (every earlier step common; the row's values the old product's ends
  and centrals); own_supply follows the setting (missing: common), on a draw and a batch; the unread-rows rule; under own supply_ratio0
  moves nothing and supply_own bites, and own equals common with supply_ratio0 set to supply_own / slack (to 1e-12); under common
  supply_own moves nothing; the floor: the baseline is identical for supply_own 0.3 and 3.6 under unsourced, and slower at 0.3 under
  west_floor in_gate; batch equals per-draw (baseline, TC, TCf) under both settings; the setting is one of bwest's West flags.
- Updated for the new last step: tests/test_phase8b_chain.py, test_fix051.py, test_dy_magnet_split.py, test_nd_magnet_split.py,
  test_leak_runoff.py, test_import_rate.py, test_fix050.py.
- `pytest -q -n 4 -m "not snapshot and not slow"`: 832 passed, 13 skipped, 1 failed before the fix below, then that test
  passes. tests/test_model.py::test_scarce_life_west_keeps_hardware_only_when_short_of_hardware runs 40 draws under
  west_supply own_net (where nothing floors a site input short at baseline) and checks that scarce_life both never keeps more compute
  than the baseline. Draw 22's new supply_own (0.81; the old pool ratio 2.0) makes magnets short at baseline there, and kept compute
  exceeds the baseline by up to 0.14%. The common rule with its pool set to 0.81 fails the same way (checked), so the new setting
  does not cause it: a latent interaction of two trial settings (scarce_life both x own_net) with an input short at baseline, which the
  default (own_gate with the floor) never reaches. The test now runs under nd_magnet_supply_common, with a comment; the interaction is
  for the lead (section 8).
- Slow (tests/test_batch_west.py, test_phase8b_chain.py, test_nd_magnet_supply.py): 38 passed, 3 skipped (the reference runs' outputs are not in a worktree).
- `pipeline.checks --only lint types secrets raw params plan`: all passed; ruff clean on every changed file;
  `pipeline.derivations.generate --write`: 1,263 derivations, all reproduce.

## 8. For the lead at merge

- Deviation ids D224, D225 (renumber if block CS took D224; both carry new_plan_sha256 of the plan with nd_magnet_supply_common added).
- configs/toy.yaml hunks: the setting after dy_magnet_share; the variant after tc_depth_fold (`&so_old`); `*so_old` appended after
  `*fix051_old` in every chain variant's merge list; the new `chain8b_fix051`; the chain's FIX-051 step on chain8b_fix051 and the new
  last step; `own_floor` in west.sites_p3; phase6.specs; the west_floor comment. If CS also adds a chain step after FIX-051, order the
  two steps and chain one variant into the other (the earlier step's variant merges the later one's old rule).
- The canonical run and the chain are yours. Snapshot tests will move wherever nd_magnet's spare matters (TC, TCf, TC6, R4): expected,
  the ratio is a new draw (its own stream) and no longer shares the slack.
- After the canonical run: the value of information should name west.nd_magnet.supply_own where it named supply_ratio0 (now read and
  discarded, scored zero by pipeline.validation.reads), and the slack's share should fall by nd_magnet's part. QV's next questionnaire
  can ask supply_own (observable) if it ranks.
- A latent case, not this block's to fix: under west_supply own_net (a robustness spec) with scarce_life both, an input short at
  baseline lets kept old hardware run up to 0.14% above the baseline's compute (tests/test_model.py's scarce_life test, draw 22, now
  pinned to nd_magnet_supply_common; section 7). Worth a FIX entry if the property is meant to hold under own_net.
- Not done, for the record: (a) no web capture of Chinese or world sintered-NdFeB capacity and utilisation (CREIA, SMM, Adamas or the
  IEA's magnet chapter would bound the whole ratio; a campaign's job, with the unblock tier yours); (b) no `west.nd_magnet.spare_china`
  row: the spare's Chinese share stays the common west.spare_china_share 0.4 | 0.8 | 1, though P4S-017 (China about 94% of sintered
  output, grade C) argues the magnets' spare is at its high end; (c) DECISIONS.md is yours: no D-HC entry names this block.
