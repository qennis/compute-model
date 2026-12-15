# Retaliation gaps: how to add optics, fab materials and yttrium to the model (design only)

Model designer's plan, 2026-11-12. Nothing in `model/`, `params/`, `configs/` or `tests/` was edited, no model was run, and git
was not touched. Inputs: `optics.md`, `fab.md`, `yttrium.md` (this folder) and their CSVs; `model/west.py`, `model/bwest.py`,
`configs/toy.yaml` (`model:` flags, `west.sites_p3`, retaliation texts, `tc_depth_groups`), `params/west.csv`, `CONVENTIONS.md`,
`../us_exposure/US_EXPOSURE.md`, `../us_cost/US_COST.md`, `../retaliation_holds/BRIEF_FOR_QUINN.md`.

Every delay figure below that is not the canonical run's is a **separate estimate, not a model output**. The canonical figures
are: West delay 0 at the median under TC; 0.9 months at year 2 and 1.4 at year 4 under R4 (`../us_cost/US_COST.md`, run p6-423ef162465e).

## 0. Three facts about the model that shape the plan

1. **Chips are not exogenous in the default run.** `model.west_hardware: true` (default since 2026-10-11) builds chips, optics
   and power electronics as a third layer (`west._sites`, `layers`). Each layer has its own gate, `(1 + west.chip_margin) x` the
   power gate, and its own inputs (`sites_p3.hardware`: chips `[tungsten, hf]`; optics `[inp, germanium, faraday,
   optics_module]`; power electronics `[gallium]`). `N_W` is the hardware built, and `C = min(N_W p_W, P_W eta_W)`. So a
   fab-materials cut **already** lowers the chip path, and the chip margin already decides whether that binds (the fab
   analyst's "bind" row is endogenous here). Chips are exogenous only in the `no_west_hardware` and segments variants; the
   new channels do nothing there, and the scope note should say so. What the model lacks is a **capacity** effect: nothing
   slows the growth of the chip gate itself. That is the one new mechanism this plan needs (fab item F5, tool slip).
2. **Inside a layer, inputs are complements** (`cover = min over inputs`). Across layers, `hw = min over layers of
   (1 - essential) x ahead + essential x serving`. And hardware is built only for power that exists. So channels do **not**
   add up in the model: optics plus fab plus yttrium will give roughly the largest of them plus timing effects, not the sum.
   The analysts' "roughly 3 months" for R4 (optics 1.8 + fab 1.6) is an upper bound on what the model will show.
3. **Adding an input to a retaliation text is what makes it bite.** `west_gas_inputs` exists, but no retaliation text has a
   `yttrium` key, so the flag on gives zero today (the config's own comment on variant `west_grid_gas_inputs` says so).

## 1. One switch for all three channels

Rule 4 (structural additions behind flags, old rule kept as a named variant, reported per setting) is met by one small,
generic mechanism rather than three ad-hoc ones:

- **Config.** A new block `west.v4` with, per channel, additions to the `sites_p3` lists, to `west.effective_shares`, to the
  retaliation texts and to the top-level `tc_depth_groups.groups`, and the list of rows that get a `.v4` twin:
  ```yaml
  v4:
    optics:  {hardware: {optics: [optics_parts]}, in_gate: [optics_module, optics_parts], outbid_upstream: [optics_parts],
              retaliation: {TC: {optics_parts: retal.TC.depth}, R4: {optics_parts: 1.0}},
              tc_depth_groups: {retal.TC.depth.parts: [optics_parts]},
              twins: [west.optics_module.supply_own, west.optics_module.sub_cover, west.optics_module.outbid,
                      west.optics_module.stock_months, west.optics_module.reroute]}
    fab:     {hardware: {chips: [yttria_fab]}, in_gate: [yttria_fab], outbid_upstream: [yttria_fab],
              effective_shares: [yttria_fab], soften_delayed: [yttria_fab],
              retaliation: {TC: {yttria_fab: retal.TC.depth}, R2w: {yttria_fab: retal.R2.depth}, R4: {yttria_fab: 1.0}},
              tc_depth_groups: {retal.TC.depth.ree: [yttria_fab]},
              twins: [west.hf.supply_ratio0], node_rows: [passthrough, stock_q]}
    yttrium: {outbid_upstream: [yttrium], soften_delayed: [yttrium], model: {west_gas_inputs: true},
              retaliation: {TC: {yttrium: retal.TC.depth}, R2w: {yttrium: retal.R2.depth}, R4: {yttrium: 1.0}},
              tc_depth_groups: {retal.TC.depth.ree: [yttrium]},
              twins: [west.yttrium.dc_share, west.yttrium.outbid, west.yttrium.pre_cut,
                      node.JP.yttrium.share, node.JP.yttrium.upstream]}
  ```
- **Flag.** `model.west_v4: []` (the rule before) or a list of channel names. One function, `core.v4_cfg(cfg)`, returns the
  config with each listed channel's additions merged in (lists extended, retaliation keys added to every text of that name,
  `model` keys set). `west.simulate` and `bwest.simulate` call it first, before `share_rows`, `subtier_rows` and
  `derisk_rows`, so `subtier_rows` sees `yttria_fab` in `west.effective_shares` and `_sites` sees the merged `sites_p3`. With
  `[]` it returns `cfg` itself.
- **Value changes to rows the default already reads go into `.v4` twins, never onto the base row** (verify.md H1). Today's R4,
  TC and R3 read `west.optics_module.*` and `west.hf.*`, and `core.own_supply` reads any `west.<j>.supply_own` row that
  exists, so a new `west.optics_module.supply_own` row would change the default R4 by its presence alone. So: the base rows
  stay as they are; the proposed values go into `<row>.v4` rows; and `core.v4_rows(p, cfg)` (the `core.derisk_rows`
  pattern) sets `p[row] = p[row + ".v4"]` for each row in a listed channel's `twins`, adding the base key where it did not
  exist (so `own_supply` then finds `west.optics_module.supply_own`). It runs next to `derisk_rows`, before `_sites`. The
  unread-rows map in `core.py` (the one that explains `.derisk` twins, around line 779) gets the matching entries: twins
  unread under `west_v4: []`, base rows unread for a channel that is on.
- **Mechanism rows** (`node.<n>.<j>.passthrough`, `node.<n>.<j>.stock_q`, `west.<j>.layer_ess`) are read only when the
  channel that brings them is listed (`fab`); with the channel off the code takes the old path whether or not the row exists.
  This matters because TC's cascade, R3 and R4 all reach `node.JP.tungsten` today.
- **Rows that exist only for a new input** (`optics_parts`, `yttria_fab`, `node.*.yttria_fab`, `retal.TC.depth.parts`) are
  never read unless the input is in a list. `node.JP.yttrium` is the exception: `yttrium` is already an input under
  `west_grid_gas_inputs`, where a Japan node row would be read, so its two rows are `.v4` twins too. Draws are seeded per row name (`core.sample`,
  `crc32(name)`), so new rows and twins do not shift any existing row's draws.
- **Why retaliation keys go through `v4` too.** A key for an input that is not in the list is ignored, but `yttrium` is an
  input under the existing variant `west_grid_gas_inputs` (`west_gas_inputs: true`). Writing `yttrium` into the TC and R4
  texts directly would make that variant bite and change its reported result. Merged through `v4.yttrium`, it does not.
- **Result:** with `west_v4: []` and `west_tool_slip: false`, every configuration, the default included, is bit-identical to
  today (test 1). The value changes are still range-rule and derivation changes (rule 2), logged in `derivations.csv`; they
  become a deviation (rule 4) only when a channel is made the default, which is a separate, later decision (section 6).
- **Named variants:** `west_v4_none: {west_v4: []}` (the rule before), `west_v4_optics`, `west_v4_fab`, `west_v4_yttrium`
  (each channel alone), and `west_tool_slip` (section 3.4). Plus three diagnostic retaliation texts (section 5).

**Evidence first (rule 1).** The analysts' facts live only in CSV and markdown, which is not evidence under rule 1. Step 0 of
any channel is to rewrite the `fact` rows of `optics.csv`, `fab.csv` and `yttrium.csv` in the claims template and ingest them
(proposed collection `V3G`). The derivation rows below cite those facts by their CSV ids (e.g. optics F12); at ingest they get
evidence ids. Until then the grader holds a stated grade at C or below (D-HC-62's checker gap), and the plan's grades are the
analysts' grades, to be confirmed at ingest. Estimate inputs (`E.*`) are judgements: they enter as the reason of a judgement
derivation, not as evidence rows. Step 0 comes before any row is added or changed (verify.md L6).

Rows below are in `params/west.csv` order (`param,block,value_low,value_central,value_high,unit,placeholder,ledger_id,note`),
with the grade and source at the head of the note. "Before" gives today's row. "Handoff union" means rule 2's clause for
narrowing on C/D evidence: the widen-only union of the old and proposed ranges, with the analyst's central as the PERT mode.

## 2. Optics (do this first)

### 2.1 Where it enters
Hardware layer `optics`, as today. Two changes:
- **A. Fix the copied rows on `optics_module`** (the firm-level stop; R4 only). Today it sits in the common supply pool:
  `supply_ratio0` 0.6/1.2/1.8 (copied from Faraday) x `west.supply_slack` 1/1.5/2, so about 80% spare at the centre. The
  evidence says the market is about 30% short (optics F12, C; the same finding set `west.inp.supply_own`). The model already has
  the right tool: a `supply_own` row (read without the slack under the default `west_supply: own_gate`) and membership of
  `in_gate`, so the row cannot make the baseline short by itself. This is the most likely reason the model's whole R4 (0.9
  months) is below the optics analyst's optics-alone 1.8 months (separate estimate, not a model output). It is not yet checked in a run.
- **B. Split out `optics_parts`**: Chinese-made passives and sub-assemblies inside any maker's module (Thai, Taiwanese, US
  assembly), including isolator assembly beyond the crystal. **Not** InP substrates and **not** Faraday/garnet crystals:
  the model already has `inp` and `faraday` in this layer and cuts both in TC (verify.md H2). A new input in the optics
  layer, and the only new optics input in TC. Within the layer, complements: under R4
  the layer is limited by the worse of `optics_module` and `optics_parts`, so the two do not double count (the model will
  slightly under-count the analyst's embedded 0.26 months on top of 3.4).

`reach` (Beijing ordering offshore plants) needs no new row: it is `1 - reroute`. The analyst's reach 0.4/0.75/1 is reroute
0/0.25/0.6, inside today's 0/0.2/0.6.

Outbidding: `optics_module` is bought by the data centre (not in `outbid_upstream`), so its outbid sits outside the recovery
cap. The model's own cap is a **different mechanism** from the analyst's reshuffle ceiling (verify.md M2):
- The analyst's ceiling (0.44 at full reach, 0.59 at the central reach 0.75; C) is non-Chinese supply held by **non-US AI
  buyers**, who sit inside `dc_share`.
- The model's cap under `west_outbid_form: cut` is what **other (non-AI) buyers** still receive, `others x keep` with
  `others = (1 - dc_share)/dc_share` = 0.43 at `dc_share` 0.7. At a 0.45 loss that is 0.43 x 0.55 / 0.45 = 0.52 of the
  loss. The analyst says non-AI buyers have little to give.
- The two land near each other by coincidence, not because one enforces the other. The handoff union below keeps the
  `outbid` high end of 1; the analyst's mode 0.25 enters as the PERT mode.

### 2.2 Rows

```
west.optics_module.supply_own.v4,west,0.5,0.85,1.1,ratio,n,,"Grade C. v4 optics twin: copied to west.optics_module.supply_own only under model.west_v4 optics (core.v4_rows); a base row would be read by core.own_supply in every run. optics_module joins west.sites_p3.in_gate under the same channel. Module supply over baseline demand, read without west.supply_slack. Market about 30% short before any cut (optics.csv F12, C: LightCounting, Lumentum, Coherent; the same evidence set west.inp.supply_own). Before: no row; the common pool gave 0.6|1.2|1.8 x 1|1.5|2. New row: no range-rule narrowing."
west.optics_module.sub_cover.v4,west,0,0.2,1,share of China share,y,,"Grade D. v4 optics twin (base row 0|0.5|1 unchanged and read by the default). Handoff union: analyst 0|0.2|0.5 (optics.md sec. 4; capacity plans F08-F10, C, are absorbed by demand growth); before 0|0.5|1 (copied placeholder). Central 0.2 as PERT mode."
west.optics_module.outbid.v4,west,0,0.25,1,share,y,,"Grade D. v4 optics twin (base row 0|0.3|1 unchanged). Handoff union: analyst 0|0.25|0.45 (reshuffle ceiling 0.44 at full reach, 0.59 at reach 0.75, optics.csv O.reshuffle_ceiling, C; non-US AI buyers); before 0|0.3|1. The model's cap at non-AI buyers' remaining supply ((1 - dc_share)/dc_share x keep) is a different mechanism that happens to bound the draw near the analyst's range."
west.optics_module.stock_months.v4,west,0.5,1.5,4,months,y,,"Grade D. v4 optics twin (base row 1|2|4 unchanged). Handoff union: analyst 0.5|1.5|3 (optics.csv E.stock_months, no source); before 1|2|4."
west.optics_module.reroute.v4,west,0,0.25,0.6,share,y,,"Grade D. v4 optics twin (base row 0|0.2|0.6 unchanged). Read as 1 - reach: share of Chinese-HQ offshore output Beijing does not stop (optics.csv E.r4.reach 0.4|0.75|1, D; Innolight's 2.8m modules a month in Taiwan and Thailand, F06, C). Before 0|0.2|0.6; central moved by the handoff clause."
west.optics_parts.china_share,west,0.05,0.15,0.4,share,y,,"Grade D. v4 optics. Share of US AI module supply that needs Chinese-made passives or sub-assemblies, including isolator assembly beyond the crystal; excludes InP substrates and Faraday/garnet crystals, which are the model's inp and faraday (optics.csv E.tc.at_risk, re-drawn after verify.md H2; before 0.1|0.3|0.6). Informed by F20 (Chinese firms about 90% of world isolators, C), F21 (passives 10-20% of module material cost, C), TFC's China-made passives sold to Fabrinet (C)."
west.optics_parts.lever,west,,Z,,lever,n,,"v4 optics. A Chinese licence on parts exported to any module maker."
west.optics_parts.q,west,,1,,units/unit,y,,"v4 optics. Placeholder, as every hardware input."
west.optics_parts.e,west,,0,,units/quarter,y,,"v4 optics. Placeholder."
west.optics_parts.stock_months,west,0.5,1.5,3,months,y,,"Grade D. optics.csv E.stock_months; no source for module-maker parts stocks."
west.optics_parts.supply_own,west,0.8,1,1.2,ratio,y,,"Grade D. Placeholder: no evidence that parts are short outside a Chinese control; in_gate so it cannot bind the baseline."
west.optics_parts.sub_cover,west,0,0.2,0.5,share of China share,y,,"Grade D. As optics_module's analyst range; new capacity at Oxide (F19, B) is small."
west.optics_parts.sub_start_yr,west,,2027,,year,y,,"Placeholder, as optics_module."
west.optics_parts.sub_end_yr,west,2028,2029,2033,year,y,,"Placeholder, as optics_module."
west.optics_parts.dc_share,west,0.4,0.7,0.85,share,y,,"Grade C. As west.optics_module.dc_share (B11): AI data centres' share of high-speed module demand, so of the parts in them."
west.optics_parts.outbid,west,0,0.3,0.6,share,y,,"Grade D. optics.csv E.tc.outbid. In outbid_upstream (the buyer is the module maker), so inside the recovery cap."
west.optics_parts.alpha,west,0,0.3,1,share,y,,"Placeholder, as optics_module."
west.optics_parts.resp_lag_q,west,1,2,4,quarters,y,,"Grade D. Parts requalify faster than modules (optics.md sec. 4)."
west.optics_parts.reroute,west,0,0.2,0.5,share,y,,"Grade D. Placeholder: parts move through Hong Kong and SEA distributors."
west.optics_parts.design_out,west,0,0.1,0.3,share,y,,"Grade D. Little redesign inside the horizon; isolators are needed in every laser path."
west.optics_parts.design_lag_q,west,2,4,8,quarters,y,,"Grade D. Placeholder."
west.optics_parts.soften_full_q,west,1.33,3,6,quarters,n,,"Grade C. Months to requalify non-Chinese parts 4|9|18 (optics.csv E.tc.recover_months, C), by analogy with rotator lines: restart 6 months (RWIN-001), Oxide capacity 8-13 months after Granopt's cut (F19, B). The analogy is the only clock on record for optics parts."
west.optics_parts.pre_cut,west,0,0.05,0.2,share,y,,"Grade D. Share already withheld from passives and sub-assemblies: no parts squeeze on record. (Granopt, F17, B, is a Faraday-rotator episode and belongs to the model's faraday input, not here.)"
retal.TC.depth.parts,hillclimb_ts,0.15,0.4,0.75,share,y,,"Grade D. v4 optics: TC depth on Chinese-made module parts (not InP, not Faraday crystals), a group of tc_depth_groups (merged through west.v4.optics) tied to retal.TC.depth's quantile under tc_depth_draw comonotonic (optics.csv E.tc.depth). No parts squeeze is on record; the depth is judgement from the model's licensed-material depths. Reopens DECIDED B4 (TC variant with Chinese-made optics: no); variant only until Quinn decides."
west.optics_module.pre_cut.fcc,west,0,0.3,0.6,share,y,,"Grade D. Scenario variant west_fcc_draft only, never the default: a twin read through a new flag model.west_fcc (false | draft), which core.v4_rows handles as one more twin list (pre_cut.fcc to pre_cut under draft). an FCC ban on new Chinese transceiver models (F23, B; a draft, not adopted) moves the next generation to non-Chinese makers before any Chinese cut."
```

`west.hw.optics.essential` (0.2/0.6/1, no source) stays. It carries as much weight as any share row; sourcing it (reference
cluster designs, or an expert question) is a research task, not a model change.

### 2.3 Retaliation sets
| Input | TC (hold) | TCf (deal) | R4 | R3 (Japan) | R2w |
|---|---|---|---|---|---|
| optics_module | no (DECIDED B4, unchanged) | no | 1.0 (as today) | no | no |
| optics_parts | `retal.TC.depth` via group `retal.TC.depth.parts` (0.15/0.4/0.75); **variant only, reopens B4** | eased by `fold.*` as the rest of TC | 1.0 | no (Japan's exposure is already `node.JP.faraday`) | no (not part of the 2025 package) |

**DECIDED B4 is wider than "finished modules"** (verify.md M3). `choices.md` B4 reads "TC variant with Chinese-made optics.
DECIDED: no", and the article says TC leaves out Chinese-made optics. `optics_parts` in TC is a TC variant with Chinese-made
optics, so adopting it as the default reopens B4 and would make the article sentence false. It is defensible (a licence
squeeze on parts is the kind of control that exists), but it is Quinn's call. Until then `optics_parts` enters TC only under
`west_v4_optics`, reported beside the default; R4's cut on it is not affected by B4.

### 2.4 Interactions
- **Outbidding:** module outside the cap, bounded by `dc_share`; parts inside it (`outbid_upstream`).
- **Allied nodes:** none new. Japan's rotator makers are `node.JP.faraday` (R3 already reaches them), and the Granopt episode
  (F17, B) is evidence for `faraday`'s TC depth (group `retal.TC.depth.ree`), not for `optics_parts`. Thai assembly is the
  `optics_parts` direct share, not a node: a node is cut only when the same input is cut directly or the ally is targeted, and
  TC must not cut finished modules.
- **Stocks and recovery:** `stock_months`, `soften_full_q` (modules 8/12/20 q unchanged; parts 1.33/3/6 q), `resp_lag_q`.
- **Deal case:** no new mechanism. TCf's relief ends the parts squeeze; with resumption at 1-4 months against 1.5 months of stock
  the analyst finds almost nothing (0.02 months, separate estimate, not a model output).

### 2.5 Expected effect (separate estimates, not model outputs)
- **R4, year 2:** the analyst's optics-alone delay is 1.76 [0.79-3.41] months. In the model, the fix (A) should move R4 from 0.9
  toward **roughly 1.5-2 months** at the median. It will be less than 0.9 + 1.8: optics overlaps with the site cuts (no hardware
  is built for halls that lack power), and the model has catch-up and the chip margin, which the estimate leaves out. Year 4: similar, a little lower.
- **TC:** the parts squeeze adds about 0.11 [0.03-0.33] months (analyst, re-run after leaving out InP and Faraday crystals;
  it was 0.18 with them, which double counted the model's TC). The model's TC median should stay 0. The 95th percentile (1.0
  at year 2) may rise by a tenth or two. The article's TC sentence on minerals holds; its sentence that TC leaves out
  Chinese-made optics holds only while this stays a variant (2.3).

## 3. Fab and HBM materials

### 3.1 Where it enters
Hardware layer `chips`, which already has tungsten (WF6) and HF. Four pieces, in order:
- **F1. Diagnostic first, no code** (section 5): how much of today's 0.9 months comes from the chips layer.
- **F2. `yttria_fab`: etch-chamber coatings**, a new chips-layer input, separate from the turbine `yttrium` rows (same mineral,
  different buyer and clocks). It is the natural home for yttrium in fabs.
  - Partial essentiality (the analyst's 0.3 of etch output lost per unit of coating missing) needs a per-input weight inside a
    layer, because layer inputs are full complements today. Proposed generic row `west.<j>.layer_ess` (default 1 when absent,
    so bit-identical): an input's effective cover in its layer is `1 - layer_ess x (1 - cover)`. That is better than the
    analyst's stand-in (design_out after a lag), which would let the full cut bite in the first quarters.
- **F3. HF row fixes** (range rule) and **WF6 node rows from B18** (Japanese pass-through and per-node stock). B18's
  `passthrough` and per-node `stock_q` have no mechanism today: `node.stock_q` is one global row, and a node's loss is
  `share x upstream` with no repricing term. Two optional, default-absent rows:
  `node.<n>.<j>.passthrough` (multiplies `node_dep`) and `node.<n>.<j>.stock_q` (per-input node buffer). Both are read only
  when `fab` is in `west_v4`; with the channel off, or the row absent, the code uses 1 and `node.stock_q` as today. Gating
  on the flag, not on the row's presence, matters: TC's cascade, R3 and R4 all reach `node.JP.tungsten` in the default run
  (verify.md H1).
- **F4. Leave out** neon (0.02 months, separate estimate, not a model output), gallium and germanium in the fab (F35, D:
  negligible use in AI logic and DRAM). Say so in the scope note.

### 3.2 Rows

```
west.yttria_fab.china_share,west,0.8,0.9,1,share,y,,"Grade C. v4 fab. Effective Chinese share of yttrium oxide for etch-chamber coatings, sub-tier included (in west.effective_shares through west.v4.fab, merged by core.v4_cfg before core.subtier_rows; split into direct and allied coaters under subtier_shares net, using the node.<n>.yttria_fab.share and .upstream rows below). fab.csv E.y.cn (C); yttrium.csv F01-F02 (A: US 100% import-reliant, 70% direct from China, the rest China-processed)."
west.yttria_fab.lever,west,,Z,,lever,n,,"Grade A. MOFCOM Announcement 18 (April 2025), live and outside the truce (fab.csv F22; yttrium.csv F25)."
west.yttria_fab.q,west,,1,,units/unit,y,,"Placeholder, as every hardware input."
west.yttria_fab.e,west,,0,,units/quarter,y,,"Placeholder."
west.yttria_fab.layer_ess,west,0.1,0.3,0.6,share,y,,"Grade D. Share of chip output lost per unit of coating missing: chambers run longer between refurbishments, other coatings and refurbishers take part of it (fab.csv E.y.ess). Read only with the new layer_ess mechanism; absent = 1."
west.yttria_fab.pre_cut,west,0.3,0.6,0.9,share,n,,"Grade B. Already withheld from fab coating chains: US yttrium arrivals 333 t to 17 t (fab.csv F24, B), Japan's imports -74% 1H26 vs 1H24 (F25, B); world exports -55% in 2026 (yttrium.csv F04, A)."
west.yttria_fab.stock_months,west,3,6,12,months,y,,"Grade C. Inventory plus life left on coated parts in service (fab.csv E.y.stock); Japanese officials expect bottlenecks by end-2026 (B)."
west.yttria_fab.supply_own,west,0.9,1,1.1,ratio,y,,"Grade D. Placeholder: no record of a coating shortage outside the control; in_gate."
west.yttria_fab.sub_cover,west,0,0.3,0.6,share of China share,y,,"Grade D. Lynas (first yttrium early 2028, 75% of heavy oxides promised to Japan; yttrium.csv F18, C), ReElement unproven (F19, C)."
west.yttria_fab.sub_start_yr,west,,2028,,year,n,,"Grade C. First non-Chinese yttrium oxide of scale 2028 (fab.csv F27; yttrium.csv F18)."
west.yttria_fab.sub_end_yr,west,2029,2030,2034,year,y,,"Placeholder, as west.yttrium.sub_end_yr."
west.yttria_fab.dc_share,west,0.05,0.1,0.3,share,y,,"Grade D. AI logic and HBM share of the coatings market the fabs' coaters buy (fab.md sec. 4; HBM about 0.2 of DRAM wafers, fab.csv F33, B)."
west.yttria_fab.outbid,west,0,0.2,0.5,share,y,,"Grade D. Fabs push a coating shortage onto non-AI tools (fab.csv E.y.protect 0.3|0.6|0.85, D) but aerospace bids for the same oxide at 128x China's price (F26, B); in outbid_upstream (inside the recovery cap)."
west.yttria_fab.alpha,west,0,0.3,1,share,y,,"Placeholder, as the other hardware inputs."
west.yttria_fab.resp_lag_q,west,2,6,12,quarters,y,,"Placeholder."
west.yttria_fab.reroute,west,0,0.1,0.3,share,y,,"Grade D. fab.csv E.y.reroute: re-exporter liability (Ann. 2026 No. 1, yttrium.csv) limits third-country routes."
west.yttria_fab.design_out,west,0.1,0.3,0.6,share,y,,"Grade D. Alternative chamber coatings (YOF, alumina); in addition to layer_ess, after design_lag_q."
west.yttria_fab.design_lag_q,west,2,4,8,quarters,y,,"Grade D. fab.md sec. 4."
west.yttria_fab.soften_full_q,west,4,8,12,quarters,n,,"Grade C. Months to replace Chinese yttrium 12|24|36 (fab.csv E.y.R, C; F27)."
node.JP.yttria_fab.share,west,0.2,0.4,0.6,share,y,,"Grade D. Placeholder: Japanese chamber-part coaters' share of the non-Chinese coating supply to TSMC, Samsung, SK hynix, Micron."
node.JP.yttria_fab.upstream,west,0.8,0.95,1,share,n,,"Grade A. Japan's yttrium is Chinese: China's yttrium oxide exports to Japan 1,572 t in 2024, 18 t in Jan-Sep 2026 (24 t annualised) (yttrium.csv F07, A)."
node.KR.yttria_fab.share,west,0.1,0.25,0.4,share,y,,"Grade D. Placeholder: Korean coaters and refurbishers."
node.KR.yttria_fab.upstream,west,0.7,0.9,1,share,y,,"Grade A for the flow, D for the share: Korea still receives Chinese oxide, more than before (yttrium.csv F08, A)."
node.TW.yttria_fab.share,west,0.1,0.25,0.4,share,y,,"Grade D. Placeholder: Taiwanese coaters (no source; TSMC makes nearly all US-bound accelerators, fab.csv F34, B)."
node.TW.yttria_fab.upstream,west,0.7,0.9,1,share,y,,"Grade D. Placeholder: assumed as Korea (fab.md sec. 5 gap)."
west.hf.supply_ratio0.v4,west,0.6,1,1.8,ratio,y,,"Grade D. v4 fab twin (base row 0.6|1.2|1.8 unchanged and read by the default R4). Handoff union: analyst 0.8|1.0|1.3 for electronic-grade purification, not acid (fab.md sec. 4, item 3); before 0.6|1.2|1.8 (copied from tungsten). Central 1.0 as PERT mode."
west.hf.outbid,west,0,0.3,1,share,y,,"Unchanged. Analyst 0|0.3|0.6 narrows on D evidence; the handoff union is the old range (log the proposal in the note)."
node.JP.tungsten.passthrough,west,0.2,0.6,1,share,n,,"Grade A for the fact, C for the range. New mechanism row, read only under model.west_v4 fab (off or absent = 1). Central Glass kept supplying after the reported 1 July 2026 stop and raised guidance (fab.csv F09, A); the WF6 price rose five-fold with no chip cut reported (F06, F12, B). B18's proposed node.JP.wf6.passthrough 0.2|0.6|1.0."
node.JP.tungsten.stock_q,west,1.5,2,4,quarters,y,,"Grade B. New mechanism row, read only under model.west_v4 fab (off or absent = node.stock_q). Chain stock of WF6, gas makers plus fabs, 2|5|8 months (fab.csv E.w.stock, B); B18's node.JP.wf6.stock_q 1.5|2|4."
```

`node.JP.tungsten.share` (0.2/0.5/0.8) stays: B18's 0.35/0.5/0.6 narrows on C evidence. `west.hf.china_share` stays: it already
reads the Korean and Taiwanese fabs' feed as the direct share. **No KR or TW node rows for HF or tungsten**: they would only
re-split a share the direct row already counts. Add them only with a Korea- or Taiwan-targeted retaliation text (an `R3KR`
analogue), which nobody has proposed. The Taiwan HF and neon origin share remains the biggest data gap (fab.md sec. 5).

### 3.3 Retaliation sets
| Input | TC | R4 | R3 (Japan) | R2w |
|---|---|---|---|---|
| tungsten | `retal.TC.depth`, cascade 1 (as today) | 1.0 (as today) | via `node.JP.tungsten` (as today) | as today |
| hf | **no** (China controls neither fluorspar nor HF, fab F17, A) | 1.0 (as today) | via `node.JP.hf` (as today) | no |
| yttria_fab | group `retal.TC.depth.ree` (an Ann. 18 element), netted against `pre_cut` by `retal_depth: total` | 1.0 | via `node.JP.yttria_fab` at `retal.R3.depth` | `retal.R2.depth` (yttrium was in the April 2025 package) |
| tool slip (3.4) | follows dy_magnet's loss | follows dy_magnet's loss | follows `node.JP.dy_magnet` | follows dy_magnet |

The `yttria_fab` keys are merged through `west.v4.fab` (section 1), not written into the texts.

### 3.4 Tool slip: making chip capacity respond, without breaking the power-bound design
Magnets in fab tools slow **new** chip capacity, not today's wafers. The chips layer's gate is `gate0 x (1 + chip_margin)`
times the power path. Proposed flag `model.west_tool_slip: false` (variant `west_tool_slip`):
- Each step, the chips layer's planned capacity becomes
  `plan_slip(t) = (1 - cs) x plan(t) + cs x plan(t - s(t))`, where `plan` is the chips layer's existing plan path, `cs =
  west.hw.chips.capacity_share`, and `s(t)` is the slip in steps.
- `plan(t - s)` needs the plan's history. `west.simulate` can keep the whole path; `bwest` streams step by step, so it needs
  a ring buffer of the last `ceil(max s)` steps of the plan per draw (max s = the high of `tool_slip_q` over `dt`, a few steps),
  with linear interpolation between steps for a fractional `s`. Under `west_tool_slip: false` the buffer is not allocated.
- `s(t) = tool_slip_q x m(t - tool_stock_q)`, a ratchet (the running maximum; delayed tools stay delayed, so the effect grows
  with the build-out, as the analyst finds for year 4). `m` is dy_magnet's **market** loss share: the cut on the whole market's
  supply after rerouting, alpha, design_out, nodes and the recovery cap, before data centres' outbidding (toolmakers are other
  buyers). It is computed in the input loop today (`1 - keep`, or `lost` while the cap holds); expose it as a diagnostic
  `out["mkt_loss"]`, and read the previous step's value, because the layer asks are set before the input loop.
- The layer's `ask` is additionally capped at `plan_slip(t) + leaving - built - coming`. The cap can only **lower** chips.
  Power, sites and `C = min(N_W p_W, P_W eta_W)` are untouched. With no magnet cut, `m = 0`, `s = 0` and the run is identical.
  A positive `chip_margin` absorbs a small slip, a negative one passes it straight through: the analyst's "bind" is then
  endogenous, so it is not a row.
- Rows:
```
west.hw.chips.tool_slip_q,west,0.08,0.33,1,quarters,y,,"Grade D. v4 fab, model.west_tool_slip. Quarters of slip in fab-tool deliveries at a full magnet cut (fab.csv E.k: 0.25|1|3 months under R4; TC's 0|0.25|1 months follows from TC's lower dy_magnet loss). Expert question pending (fab.md sec. 4 item 5)."
west.hw.chips.capacity_share,west,0.5,0.7,0.9,share,y,,"Grade D. Share of AI-chip output growth from new fab and HBM capacity (fab.csv E.c_new)."
west.hw.chips.tool_stock_q,west,1,2,4,quarters,y,,"Grade D. Toolmakers' magnet stocks, 3|6|12 months (fab.csv E.mag)."
```
- Not modelled: magnets in tools serving existing fabs (spares). Recovery follows dy_magnet's own clocks (its soften rows);
  the analyst's 12/24/48-month magnet recovery is the check.

### 3.5 Interactions
- **Outbidding:** yttria_fab in `outbid_upstream` (the buyer is a coater for the fab), inside the recovery cap, as HF and tungsten.
- **Allied nodes:** JP for WF6 (pass-through, stock) and yttria coatings; KR and TW only for yttria_fab (the share there is the
  coaters', not already in a direct row). R3 now reaches yttria_fab through `node.JP`.
- **Stocks:** `stock_months` for the fabs' chain; per-node `stock_q` for Japan's WF6.
- **Recovery:** `soften_full_q`, `soften_delayed` (yttria_fab added, as the other licensed minerals), `sub_start_yr` 2028.
- **Outside the default:** `west_derisk` has no twin for yttria_fab (Project Vault is about magnets, gallium, germanium,
  tungsten); leave it out and say so.

### 3.6 Expected effect (separate estimates, not model outputs)
- **TC:** the analyst's all-fab estimate is 0.24 [0.09-0.52] months at year 2 and 0.45 [0.16-1.1] at year 4; WF6 alone 0.03,
  in line with the model's 0. The model's TC median should stay 0. With tool slip on, year-4 tails rise by a few tenths.
- **R4:** the analyst's 1.6 [0.8-2.9] at year 2, 2.5 [1.2-4.7] at year 4, of which 0.73 [0.30-1.5] at year 2 is outside the model
  (yttria 0.27, magnets in tools 0.39, neon 0.02). In the model, expect +0.2-0.6 months at year 2 and more at year 4 (tool slip).
  These overlap with optics (section 0, fact 2).

## 4. Yttrium in gas turbines (power-source input)

### 4.1 Where it enters
`model.west_gas_inputs` already makes the share `west.src.gas.input_dep` of new gas power need `yttrium`
(`sites_p3.source_inputs.gas: [yttrium]`). Part of a source's shortfall moves to other sources (`flex`), which is the analyst's
takeover. The flag is off and no retaliation text cuts yttrium. The plan: fix four rows, add yttrium to the sets, add a Japan
node, and put `west_gas_inputs: true`, the retaliation keys and the row changes into the v4 yttrium channel (so `west_v4:
[..., yttrium]` turns it on, and `west_v4_none` restores the off rule). The changed rows are `.v4` twins: the base rows are
read today by the variant `west_grid_gas_inputs`, and the twins keep its result unchanged. Fab yttria is section 3; the two share evidence but not rows.

### 4.2 Rows
```
west.yttrium.dc_share.v4,west,0.0001,0.001,0.15,share,y,,"Grade D. v4 yttrium twin. Handoff union: analyst 0.0001-0.001 (data-centre turbines need about 1 t of yttria a year [0.4-2.2], yttrium.csv O09, D, against about 1,000 t of turbine-coating demand, F22, and 1,245 t of Chinese exports, F04, A); before 0.005|0.03|0.15. Central 0.001 as PERT mode."
west.yttrium.outbid.v4,west,0,0.6,1,share,y,,"Grade D. v4 yttrium twin. Handoff mode 0.6 (yttrium.csv E11, R4 buy-back under a targeted cut, 0.2|0.95, D; TC's 0.7|1.0, E08, C, in the note). One row serves both cases: R4 is where the channel matters. Range unchanged."
west.yttrium.pre_cut.v4,west,0.3,0.45,0.95,share,y,,"Grade A for the fact, C for the central (a judgement between -45% US direct and -55% world; D-HC-65 C2 caps a judgement at C). v4 yttrium twin. Census rule (rule 2, item 3): the note's -95% for 2026 only fits Apr-Dec 2025; US arrivals 329 t (2024), 84 t (2025), 136 t Jan-Sep 2026, about -45% annualised (yttrium.csv F06, F26, A); world -55% (F04, A). Central 0.7 had no support; moved, width kept."
node.JP.yttrium.share.v4,west,0.1,0.2,0.35,share,y,,"Grade D. v4 yttrium twin (no base row; core.v4_rows adds it under the channel). Placeholder: Mitsubishi Heavy's share of the non-Chinese coated-turbine supply to US data centres (no source)."
node.JP.yttrium.upstream.v4,west,0.8,0.95,1,share,n,,"Grade A. v4 yttrium twin (no base row). Japan's yttrium is Chinese; exports to Japan 1,572 t (2024) to 18 t in Jan-Sep 2026, 24 t annualised (yttrium.csv F07, A)."
```
Kept, because the analyst's evidence agrees: `stock_months` 3/9/24 (E04, C; F11, B), `reroute` 0/0.3/0.8 (E10), `sub_start_yr`
2028 (F18, C), `west.src.gas.input_dep` 0.3/0.6/1 (E02, C).

### 4.3 Retaliation sets
All keys below are merged through `west.v4.yttrium` (section 1), not written into the texts.
TC: `yttrium: retal.TC.depth` in group `retal.TC.depth.ree`, netted against `pre_cut` (`retal_depth: total`): at the centres,
(0.75 - 0.45)/0.55 = 0.55 of today's remaining flow, near the analyst's extra depth 0.4 (E07, D). R4: 1.0. R2w: `retal.R2.depth`.
R3: through `node.JP.yttrium`. TCf: eased with the rest of TC.

### 4.4 Interactions
Outbidding: in `outbid_upstream` (the buyer is a coater for the turbine maker), so inside the recovery cap. That matches the
analyst: money moves oxide outside China, but cannot bring Lynas forward. With `dc_share` at 0.001 the cap at other buyers'
supply never binds. Stocks: `stock_months`. Recovery: `soften_delayed` plus `sub_start_yr` 2028. Takeover: the existing `flex` to other sources.

### 4.5 Expected effect (separate estimates, not model outputs)
TC: about 0.06 [0-0.25] months alone (analyst), so the model's TC median stays 0. R4: 0.26 [0-1.03] at year 2, 0.29 at year 4.
In the model expect +0-0.3 at year 2, mostly hidden under the site cuts, which hit the same power.

## 5. Tests, diagnostics and the D-HC text

### 5.1 Tests (`tests/test_west_v4.py`, plus additions to `tests/test_batch_west.py`)
Default-off, bit for bit (rtol 0, atol 0):
1. `west_v4: []`, `west_tool_slip: false`, with every new row and every `.v4` twin present in `params/west.csv`:
   `west.simulate` and `bwest.simulate` equal today's outputs for every configuration in `bwest.coverage(cfg)` (the default
   and `west_grid_gas_inputs` included) and every retaliation text. The replicate snapshot passes unchanged. This holds
   because no base row changes value (section 1).
2. Twins and mechanism rows: with a channel on and each `.v4` twin set equal to its base row, the run equals the channel's
   run with no value changes; `layer_ess`, `node.<n>.<j>.passthrough` and `node.<n>.<j>.stock_q` set to 1, 1 and
   `node.stock_q` give the same outputs as the rows absent; with `fab` off, any value of those rows gives today's output.
3. Each flag on with no cut (`R0`) leaves the baseline `C` unchanged up to the new in_gate rows (in_gate keeps the baseline).
4. `bwest` equals `west` draw by draw with every new flag on (add the variants to `coverage()`).

Direction at toy scale (fixed central draw, short grid):
5. R4 with `west_v4: [optics]`: `C` weakly below `west_v4: []` at every step, strictly below at some step; raising
   `optics_module.supply_own` toward 1.5 shrinks the gap.
6. TC with `retal.TC.depth.parts = 0` equals TC without `optics_parts`. TCf with a one-quarter fold gives a West delay
   within 0.05 months of none.
7. `yttria_fab`: delay weakly rising in its depth and in `layer_ess`. `layer_ess = 0` gives no effect. With `chip_margin = 0.2`
   and a cut under 20%, `C` is unchanged (the margin absorbs it).
8. Tool slip: `tool_slip_q = 0` is identical. Delay rises in `tool_slip_q` and `capacity_share`. `N_W` never exceeds the
   no-slip run. `C` never exceeds the power bound. The year-4 delay is at least the year-2 delay (ratchet).
9. Yttrium turbines: with `dc_share = 0.0001` and `outbid = 1`, the delay tends to 0. With `input_dep = 0`, identical to flag off.
10. Node pass-through `0` removes the JP tungsten node loss. A larger `node.JP.tungsten.stock_q` delays it.

### 5.2 Diagnostics before any adoption (config retaliation texts, not in the report set)
- `R4opt: {optics_module: 1.0, cascade: 1.0}`: optics' share of R4 today and after fix A.
- `R4fab: {tungsten: 1.0, hf: 1.0, cascade: 1.0}` and `TCw: {tungsten: retal.TC.depth, cascade: 1.0}`: the chips layer's share
  today (fab analyst's item 1).
- `R4y: {yttrium: 1.0, yttria_fab: 1.0, cascade: 1.0}` with the yttrium channel on.
All four fit one rebuild window. Read them from the run's outputs (rule 3), not ad hoc.

### 5.3 D-HC entry (draft, for `docs/hillclimb/DECISIONS.md`; numbers after the next free ids, D-HC-66 and D284)
> **D-HC-66. Three retaliation channels the West block under-counted: optics, fab materials, yttrium (date; v4;
> docs/writeup/v3/retaliation_gaps/MODEL_PLAN.md; deviation D284).** The v3 gap review (optics.md, fab.md, yttrium.md; facts
> ingested as collection V3G) found that a broad cutoff's West delay is likely under-counted. Separate estimates, not model
> outputs: optics alone 1.8 months at year 2, fab channels 1.6, yttrium 0.26, against the model's 0.9 for every input.
> (1) **Optics.** `west.optics_module` read its supply from copied Faraday placeholders x `west.supply_slack`: about 80% spare
> against a market 30% short (F12, C). Under the channel it reads `supply_own` 0.5|0.85|1.1 and is in `in_gate`; `sub_cover`,
> `outbid`, `stock_months` and `reroute` take the handoff union with the analyst's centrals. All five are `.v4` twins; the
> base rows are unchanged. A new input `optics_parts` (Chinese-made passives and sub-assemblies in any maker's modules; not
> InP or Faraday crystals, which the model already cuts) enters the optics layer, R4, and TC at `retal.TC.depth.parts`
> 0.15|0.4|0.75 (D). Its TC cut reopens DECIDED B4 (TC with Chinese-made optics) and stays a variant until Quinn decides.
> (2) **Fab.** New chips-layer input `yttria_fab` (etch-chamber coatings; Ann. 18; pre_cut B) with a per-input `layer_ess`, cut in
> TC (rare-earth depth), R2w, R4 and R3 through `node.JP`; `west.hf.supply_ratio0.v4` takes the handoff union 0.6|1.0|1.8;
> `node.<n>.<j>.passthrough` and `stock_q` rows, read only under the channel, carry B18's WF6 findings (Central Glass, A). Tool slip (`west_tool_slip`, variant
> only): magnet shortfalls delay a share of new chip capacity by up to `tool_slip_q`. It lowers the chip path only, never power.
> (3) **Yttrium.** `west_gas_inputs` joins the v4 yttrium channel; `dc_share` (0.0001|0.001|0.15) and `outbid` mode 0.6 by the
> handoff clause; `pre_cut` central 0.7 to 0.45 by the census rule (F26, A for the fact, C for the central); all three as `.v4`
> twins; yttrium added to TC (ree group), R2w and R4 through `west.v4`; `node.JP.yttrium`.
> All behind `model.west_v4` (the rule before: `west_v4_none`); each channel also alone as a variant. Value changes to rows the
> default reads are `.v4` twins (`core.v4_rows`), and retaliation keys and list additions are merged by `core.v4_cfg`, so
> `west_v4: []` runs, the default included, are bit-identical (tests/test_west_v4.py). Effect seen first: no; the deviation
> and this entry precede the run. Making a channel the default is a later decision with its own deviation. Not modelled: neon,
> gallium and germanium in fabs (negligible, fab.md), Taiwan's HF origin (no source), the FCC draft ban (variant
> `west_fcc_draft` only).

## 6. Effort, rebuilds and order

| Step | Work | Hours | Rebuild |
|---|---|---|---|
| 0 | Ingest the three CSVs' facts (claims template, collection V3G); derivation and parameter_rows entries | 4 | none (make check) |
| 1 | `core.v4_cfg` (lists, `effective_shares`, retaliation keys, `tc_depth_groups`, `model` keys) and `core.v4_rows` (`.v4` twins, plus the `west_fcc` twin), called from `west.py` and `bwest.py`; unread-rows map entries; tests 1-4 | 4 | none |
| 2 | **Optics**: rows, config lists, `retal.TC.depth.parts` group, sets, `west_fcc_draft` variant, tests 5-6 | 5 | one canonical rebuild with diagnostics `R4opt`, `R4fab`, `TCw` |
| 3 | **Yttrium turbines**: rows, sets, node, tests 9 | 2 | with step 4 |
| 4 | **Fab yttria**: `layer_ess` mechanism (both blocks), rows, nodes, sets, HF union, tests 7 | 6 | one rebuild (with `R4y`) |
| 5 | Node pass-through and per-node stock (both blocks; the per-input node buffer is the fiddly part in `bwest`) + test 10 | 4 | with step 6 |
| 6 | **Tool slip** (plan path history: a ring buffer per draw in `bwest`; ratchet, `mkt_loss` diagnostic; bit-for-bit batch twin) + test 8 | 10 | one rebuild |
| 7 | Deviation entries, D-HC text, analysis-plan robustness list, re-derive article claims (`night/final_numbers.py`) if the headline set changes | 3 | none |

Total about 38 hours. Each rebuild is `make check` plus `make reproduce`: about 18-20 minutes at CORES=4 MEM_MB=10000, run
serially, not while Quinn is working, with the memory watchdog on. Three rebuilds in all (after steps 2, 4 and 6); steps 3-5 can share one.

**Do optics first.** It is the largest gap (1.8 months alone against 0.9 for everything, separate estimate, not a model output).
Its main cause is probably a copied placeholder that a sourced row already fixed for InP. It needs almost no new code (step 1's
merge and config lists), and its evidence is mostly already in the repo (B10, B11). Its rebuild also carries the fab
diagnostic for free. Then yttrium (turbines and fab together: shared evidence, small, closes Quinn's yttrium request). Then
tool slip last: the weakest evidence (all D), the most code, and its effect lands mostly at year 4. An expert question
("How many weeks of tool delivery did the 2025 Sm, Dy and Tb licensing cost?") could be asked meanwhile, and could be cheaper than the code.

**Adoption.** Land each channel as a named variant and report it beside the default (`west` report rows `[M, R4]` with
`west_v4_*`). Make it the default only after the diagnostics confirm the placeholder reading; that step moves the `.v4`
values onto the base rows (or turns the channel on in the default `model:` block) and is the deviation under rule 4, logged
before the run. `optics_parts` in TC also needs Quinn's decision on B4 (2.3). Changing the R4 sentence in the
published article is outward-facing; that is Quinn's call.

## 7. What this plan does not settle
- `west.hw.optics.essential` (0.2/0.6/1) has no source, and it scales the whole optics channel.
- The Taiwan origin shares for HF and neon are missing; TSMC makes nearly all US-bound accelerators.
- The yttrium node shares (MHI; Japanese, Korean and Taiwanese coaters) are placeholders.
- The size of any combined R4 figure. The model will not add the analysts' channels, and only a run can say how much they
  overlap. Until then, "roughly 1.5-3 months at year 2 under R4" is a separate estimate, not a model output (designer's
  judgement, D).

## 8. Changes after verification (verify.md, 2026-11-12)

Taken:
- **H1.** Option (a): every value change to a row the default reads is a `.v4` twin (`core.v4_rows`, the `.derisk`
  pattern), including `west.optics_module.supply_own`, which `core.own_supply` would read by its presence alone (found while
  applying H1). Node pass-through and per-node stock are read only under `west_v4: [fab]`. Retaliation keys, `tc_depth_groups`
  and `effective_shares` additions go through `core.v4_cfg`, because writing `yttrium` into TC and R4 directly would change
  the existing variant `west_grid_gas_inputs`; for the same reason `node.JP.yttrium.*` are twins. Test 1 now holds as written; section 1, test 2 and the D-HC draft say so.
- **H2.** `optics_parts` excludes InP substrates and Faraday/garnet crystals. `E.tc.at_risk` re-drawn 0.1|0.3|0.6 to
  0.05|0.15|0.4 and `optics_estimate.py` re-run (seed unchanged): TC holds 0.18 to 0.11 [0.03-0.33] months, TC deal 0.03 to
  0.02, TC dollars 0.6bn to 0.34bn; R4 unchanged. Granopt moved to `faraday` in optics.md, optics.csv F17 and here;
  `optics_parts.pre_cut` lowered to 0|0.05|0.2 with no episode cited.
- **M1/L5.** yttrium.md (short version item 7, section 2.5) and fab.md (bind, section 4 item 5) now say the chip gate is
  exogenous but chips are built from inputs the model cuts.
- **M2.** Section 2.1, the `outbid.v4` note, optics.md and optics.csv: the model's cap counts non-AI buyers, the analyst's
  ceiling non-US AI buyers; ceiling 0.44 at full reach, 0.59 at reach 0.75 (added to the script's output).
- **M3.** Section 2.3, 2.5, the `retal.TC.depth.parts` note, the D-HC draft, section 6 and optics.md: `optics_parts` in TC
  reopens B4 and the article sentence; variant only, Quinn's call.
- **M4.** fab.md's TC by-hand block gives central products (0.05 / 0.11 / 0.08) then the draw medians.
- **M5.** `west.yttrium.pre_cut.v4`: A for the fact, C for the central.
- **L1.** Japan 18 t Jan-Sep 2026 (24 t annualised) in both node rows.
- **L2.** fab.md's dollar sentence carries the 2x (TC) and 4x (R4) premium multiple.
- **L3.** optics.md: year 4 "about the same" (1.77 against 1.76).
- **L4.** `.fcc` twin read through a new flag `model.west_fcc` inside `core.v4_rows`; `effective_shares` merged by
  `core.v4_cfg` before `core.subtier_rows`; tool slip's plan history as a ring buffer in `bwest`. Step 1 is 4 hours, total 38.
- **L6.** Step 0 before any row change, stated in section 1.

Not taken, with reason:
- **L4, subtier rows.** The rows `core.subtier_rows` needs for `yttria_fab` (`node.<n>.yttria_fab.share` and `.upstream` for
  JP, KR and TW) are already in section 3.2; what was missing was the route by which `yttria_fab` reaches
  `west.effective_shares`, now `core.v4_cfg`. No further rows added.
- **R4's embedded parts** (`E.r4.embedded`, optics.csv) still include isolator crystals. Left as is: the R4 optics estimate is
  compared with the model's R4, not added to it, and the verifier found no double count there.

