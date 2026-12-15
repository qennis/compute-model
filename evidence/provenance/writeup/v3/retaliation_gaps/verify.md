# Adversarial verification: optics.md, fab.md, yttrium.md and MODEL_PLAN.md

Verifier, 2026-11-12. **NOT a MATCH model output.** No model was run (no make, gaprun or pytest), no git state was changed,
nothing outside this folder was written, and nothing in `model/`, `params/`, `configs/` or `tests/` was touched. I read the
three channel files, their CSVs, the three estimate scripts and outputs, `MODEL_PLAN.md`, `params/west.csv`, `model/west.py`,
`model/core.py`, `configs/toy.yaml` (model flags, `sites_p3`, retaliation texts, `tc_depth_groups`), `CONVENTIONS.md`,
`../us_exposure/US_EXPOSURE.md`, `../us_cost/US_COST.md`, `../night/DECIDED.md` and `choices.md` (B4),
`../retaliation_holds/BRIEF_FOR_QUINN.md` and `verify.md`, and re-read the yttrium customs rows from
`trade_data/clean_v2/china_monthly_spliced.parquet` (read-only, `.venv` python, `-I`). The estimate scripts were not re-run (their
outputs are shipped and I checked the by-hand arithmetic instead). Every rough-months figure below is a separate estimate, not a
model output, as the files say.

## What checks out

- **Model rows quoted in the three files match `params/west.csv`** (every one I opened): `west.hw.optics.essential` 0.2|0.6|1 (no
  source), `west.optics_module.{supply_ratio0 0.6|1.2|1.8, sub_cover 0|0.5|1, outbid 0|0.3|1, stock_months 1|2|4, reroute
  0|0.2|0.6, design_out 0|0|0.5, supply_growth 0.02|0.03|0.13, soften_full_q 8|12|20, dc_share 0.4|0.7|0.85}`,
  `west.supply_slack` 1|1.5|2, `west.inp.supply_ratio0` and `west.inp.supply_own` 0.4|0.85|1.2, `west.hw.optics.lead_q`
  0.51|1.5|4, `west.hw.chips.lead_q` 1|3|6, `west.chip_margin` -0.2|0|0.2, `west.hf.*` (china_share 0.48|0.8|0.95, stock 1|2|6,
  supply_ratio0 0.6|1.2|1.8 and outbid 0|0.3|1 copied from tungsten, dc_share 0.05|0.15|0.4, soften_full_q 2|6|12, design_out 0),
  `west.tungsten.{pre_cut 0.1|0.45|0.9, reroute 0|0.4|1}`, `west.yttrium.*` (china_share 0.5|0.9|1, stock 3|9|24, dc_share
  0.005|0.03|0.15, outbid 0|0.3|1, pre_cut 0.3|0.7|0.95 with the "-95%" note, reroute 0|0.3|0.8, sub_start_yr 2028),
  `west.src.gas.share` 0.2|0.35|0.6, `west.src.gas.input_dep` 0.3|0.6|1, `node.JP.tungsten.share` 0.2|0.5|0.8.
- **Config readings are right:** `west_hardware: true`; `sites_p3.hardware` chips `[tungsten, hf]`, optics `[inp, germanium,
  faraday, optics_module]`, power_electronics `[gallium]`; `in_gate` `[transformer, goes, electronics, inp]`; `outbid_upstream`
  `[tungsten, hf, inp, germanium, faraday, gallium]` with the comment that modules are outside it; `west_outbid_form: cut`;
  `west_gas_inputs: false`, `source_inputs.gas: [yttrium]`, and the `west_grid_gas_inputs` variant comment "needs a yttrium entry in
  the retaliation set to bite"; TC cuts tungsten, inp, faraday (not hf, not optics_module) at `retal.TC.depth` with cascade 1; R4 cuts
  hf and optics_module at 1.0; `tc_depth_groups` metals `[gallium, germanium]`, ree `[dy_magnet, nd_magnet, faraday]`;
  `retal_depth: total`. `retal.TC.depth` is 0.15|0.75|1 and `retal.TC.depth.ree` 0.25|0.75|1, so MODEL_PLAN 4.3's
  (0.75 - 0.45)/0.55 = 0.55 holds under either row.
- **Model numbers quoted are the canonical run's** (`US_COST.md`): TC 0 at the median every year (95th 1.0 at year 2); R4 0.9 at year 2
  (95th 4.0), 1.4 at year 4 (95th 6.2). Every file labels its own months as separate estimates, not model outputs, and the CSV
  O rows carry the label.
- **Yttrium customs facts (A) reproduce from the parquet**, HS 28469011, China exports, monthly: world 2,747 / 1,927 / 934 t
  (2024 / 2025 / Jan-Sep 2026); Japan 1,572 / 1,240 / 18.1; US 329 / 83.5 / 136 (2026 months: Feb 10, Mar 60, Apr 10, Jul 29, Sep
  27); Korea 256 / 235 / 318; Austria 0 / 60 / 220; Germany 78.5 / 137.5 / 106; no export rows for May or June 2025. The -45%
  (181 annualised against 329) and -55% (1,245 against 2,747) follow.
- **By-hand arithmetic** (my recomputation, integrals of the linear recovery): optics R4 central 1.64 (file: 1.6; draw median
  1.76), optics TC 0.157 (file: 0.16); fab R4 HF 0.60, WF6 0.36, yttria 0.43, magnets 0.32 (G = 1.5^1.25 - 1 = 0.66); yttrium R4
  0.23 x 0.22 x 9 x 0.8 = 0.36; reshuffle ceiling 0.16/0.36 = 0.44; big-four 730/12 = 61bn a month; 1.63 x 61 = 99; 0.26 x 61 = 16;
  O09 10 GW x 60 kg = 0.6 t (median 1.0 from the skew); tungsten in WF6 183.84/297.84 = 0.62. Dollar scales are labelled "deferred,
  not lost".
- **No double count between the three channels and the model's R4 for finished modules:** optics.md treats `optics_module` as
  already in R4 and compares, it does not add. fab.md separates "in the model" (WF6/tungsten, HF) from "not in the model" (yttria,
  neon, tools) and reports both. yttrium.md and MODEL_PLAN keep turbine `yttrium` and fab `yttria_fab` as separate rows with
  separate buyers. Gallium and germanium in fabs are left out (F35, D) rather than counted a second time. Magnets in fab tools are
  not the model's `dy_magnet` (a site input for cooling), so no overlap there.
- **Evidence ids cited exist** in `evidence/tables/evidence.csv` (B10-001-g1, B10-002-c1, B10-003, B10-004-c1, B10-005,
  B10-007-c1, B10-014, RWIN-001/004/006, RWM-028, RWP-001/006/029, P4A-018-g1, P4S-025-g1, P4A-016, P4A-046, B18-027, B10-140,
  RSC-019, RSC-024, P4S-013). Row contents not re-read.
- **MODEL_PLAN's three "facts"** are right: chips are a built layer in the default (`west_hardware: true`), so a chips-layer input
  cut already lowers the chip path; layer inputs are complements (`cover = min`); `west_gas_inputs` does nothing without a
  `yttrium` key in a retaliation text. The next free ids (D-HC-66, D284) are free. Draws are seeded per row name
  (`core.sample`: `default_rng([seed, crc32(name)])`), so adding new rows does not shift other rows' draws; the bit-identical
  claim is safe as far as new rows go. Retaliation keys for names that are not inputs are read with `c_Z.get(j)` over the input
  list, so a key for an input that is not in the list is ignored.

## Findings, by severity

### HIGH

**H1. MODEL_PLAN claims "default-off runs are bit-identical", but several of its value changes land on rows the default run
reads.** `west.optics_module.sub_cover` 0|0.5|1 to 0|0.2|1, `.outbid` 0|0.3|1 to 0|0.25|1, `.stock_months` 1|2|4 to 0.5|1.5|4,
`.reroute` 0|0.2|0.6 to 0|0.25|0.6 (section 2.2) and `west.hf.supply_ratio0` 0.6|1.2|1.8 to 0.6|1.0|1.8 (3.2) are rows the
default R4 reads today (`optics_module` and `hf` are in `sites_p3.hardware`, both cut at 1.0 in R4). Changing them changes the
canonical R4 West delay with `west_v4: []`. Section 1 says so in one line ("where they change a default result they are a
deviation"), but test 1 ("`west_v4: []` ... equal today's outputs ... bit for bit") and the D-HC text ("Default-off runs are
bit-identical") say the opposite, and the brief asked for a plan that would not change default outputs. The `node.JP.tungsten.
passthrough` and `.stock_q` rows have the same problem: the plan calls them "default-absent = 1 / = node.stock_q", then lists
them as rows to add; once the row exists the default reads it (TC's cascade 1, R3 and R4 all reach `node.JP.tungsten`).
*Fix:* one of two. (a) Put every value change behind the channel flag as a twin row read only under `west_v4` (the `.derisk`
twin pattern in `core.derisk_rows`): `west.optics_module.sub_cover.v4` etc., `node.JP.tungsten.passthrough` read only when
`fab` is in `west_v4`. Then test 1 is true as written. (b) Keep the value changes on the base rows and say plainly, in section
1, the D-HC draft and test 1, that the default changes (a deviation logged before the run), and restate test 1 as "with the
base rows at today's values". The yttrium rows (4.2) are safe either way: `west_gas_inputs` is off by default.

**H2. The optics TC channel (`optics_parts`) double counts inputs the model's TC already cuts.** `E.tc.at_risk` is defined as
"Chinese passives, isolators and sub-assemblies"; the script comment adds "rotators ... InP"; the depth row's evidence is the
Granopt episode (F17). But the model's TC already cuts `inp` and `faraday` at `retal.TC.depth` with cascade 1, and Japan's
rotator makers are `node.JP.faraday`. Granopt is a Faraday-rotator episode: it is evidence for `faraday`'s TC depth (already
in the ree group), not for a new parts input. So the "adds about 0.2 months" in optics.md section 3 and the `retal.TC.depth.
parts` row in MODEL_PLAN count isolators and InP a second time. MODEL_PLAN 2.4 notes the node but still cites Granopt for the
parts row and for `optics_parts.pre_cut`.
*Fix:* define `optics_parts` as Chinese-made passives and sub-assemblies that are **not** InP substrates or Faraday/isolator
crystals (TFC-type passives, F21: 10-20% of material cost; Chinese isolator assembly beyond the crystal, F20). Re-draw
`E.tc.at_risk` on that definition (likely 0.05|0.15|0.4 rather than 0.1|0.3|0.6) and say the TC addition is below 0.2 months.
Drop Granopt from the `retal.TC.depth.parts` and `optics_parts.pre_cut` notes; cite it under `faraday` if anywhere.

### MEDIUM

**M1. yttrium.md section 2.5 and item 7 say "chips are exogenous in the model, so a shortfall [in etch-chamber coatings] would
not show up as West delay". That is wrong for the default run.** `west_hardware: true` builds a chips layer from `tungsten` and
`hf`; a cut on a chips-layer input lowers `N_W` and so `C = min(N_W p_W, P_W eta_W)`. MODEL_PLAN fact 1 says this correctly; fab.md
item 5 also says "chips exogenous" when describing the gate. The chip *gate* is exogenous; the chips *built* are not.
*Fix:* in yttrium.md 2.5 and 7, and fab.md 4.5: "the chip gate is exogenous, but chips are built from inputs the model cuts
(tungsten, HF), so a coating shortfall would show up once `yttria_fab` is an input".

**M2. MODEL_PLAN 2.1 says the model's outbid cap "already enforces" the optics analyst's 0.44 reshuffle ceiling. The two
numbers are close by coincidence; they count different buyers.** The analyst's ceiling is non-Chinese supply held by **non-US AI
buyers** (inside `dc_share`), and the analyst says non-AI buyers have little to give. The model's term is other buyers' remaining
supply, `others x keep` with `others = (1 - dc_share)/dc_share`, that is **non-AI buyers** (outside `dc_share`), the channel the
analyst says does not work. At a 0.45 loss and `dc_share` 0.7 the model's cap is 0.43 x 0.55 / 0.45 = 0.52 of the loss, not
0.43. And the ceiling itself is computed at reach 1; at the analyst's central reach 0.75 it is 0.16/0.27 = 0.59.
*Fix:* in 2.1 and the `west.optics_module.outbid` note, say the cap is a different mechanism that happens to bound the draw near
the analyst's range, and keep the handoff union as proposed; in optics.md section 2, state the ceiling is at full reach.

**M3. DECIDED B4 is wider than MODEL_PLAN reads it.** `choices.md` B4: "TC variant with Chinese-made optics. DECIDED: no", with
the article sentence "TC leaves out Chinese-made optics". MODEL_PLAN says B4 "kept finished modules out of TC and is unchanged",
then puts `optics_parts` (Chinese-made optics parts) into TC. That is a TC variant with Chinese-made optics; if adopted as a
default, the article sentence becomes false. Adopting it is outward-facing.
*Fix:* say in 2.3 and the D-HC draft that `optics_parts` in TC reopens B4 (it is defensible: a licence squeeze on parts is the kind
of control that exists), keep it a variant until Quinn decides, and flag the article sentence.

**M4. fab.md "Central TC, Washington holds, by hand" reports draw medians as central arithmetic.** At the centrals the
arithmetic gives WF6 0.05 (file 0.03), yttria 0.11 (file 0.06), magnets 0.08 (file 0.11); the file's numbers are the table's
medians. The R4 by-hand block is honest about this ("draw median ..."), the TC block is not.
*Fix:* give the central products and then the medians, as the R4 block does.

**M5. MODEL_PLAN grades two judgements A.** `west.yttrium.pre_cut` "Grade A for the central": the fact (-45% US, -55% world) is
A, but choosing 0.45 (US direct, not world or embedded) is a judgement. `node.KR.yttria_fab.upstream` "Grade A for the flow, D for
the share" is fine; `west.yttria_fab.lever` "Grade A" is fine. Under D-HC-65 C2 a judgement's grade is C at best.
*Fix:* "A for the fact, C for the central (judgement between -45% US and -55% world)".

### LOW

**L1. Japan yttrium tonnage mis-copied in MODEL_PLAN.** Lines for `node.JP.yttria_fab.upstream` and `node.JP.yttrium.upstream` say
"24 t in Jan-Sep 2026"; the parquet (and yttrium.md) give 18.1 t Jan-Sep, 24 t annualised. `yttrium.csv` F07's `high` column holds
the annualised 24 under a 2026 label; the note is right.
*Fix:* "18 t Jan-Sep 2026 (24 t annualised)".

**L2. fab.md dollars sentence omits a factor.** "At CNY 300,000/t on about 9,000 t, x 0.6 ... x 0.15 ... x 0.6, the extra spend is USD
0.05bn" leaves out the premium multiple (x2 under TC, `E.wf6.prem`); without it the product is 0.02bn. The script and CSV are right.
*Fix:* add "x a premium of 2x the early-2026 price".

**L3. optics.md says "Year 4 is the same, because no catch-up is assumed"; the R4 year-4 figure is 1.77 [0.79-3.51] against 1.76
[0.79-3.41] because the 36-month recovery tail falls inside year 4.** Harmless; say "about the same".

**L4. Unspecified mechanisms in MODEL_PLAN.** `west.optics_module.pre_cut.fcc` is to be read by variant `west_fcc_draft`, but no
".fcc" twin reader exists (the `.derisk` pattern would need a new flag); `west.v4.fab.effective_shares: [yttria_fab]` puts the input
through `core.subtier_rows`, which needs the rows that split a net share (origin/subtier rows) or the input must be listed as
direct; neither is in the row list. Tool slip's `plan(t - s(t))` needs the layer plan history kept, which `bwest` streams. Not
errors, but the hours in section 6 assume them.
*Fix:* add the twin flag, the subtier rows (or drop `effective_shares`), and a line on the plan-history buffer.

**L5. Scope sentence contradiction inside the folder.** The task brief and yttrium.md 2.5 say chips are exogenous; MODEL_PLAN
fact 1 corrects this and says the scope note should say the channels "do nothing" under `no_west_hardware`. Good, but fab.md
section 3 ("`(1 + chip_margin) x power`") should carry the same correction so the three files agree (see M1).

**L6. optics.md F01 is C because the Cignal page is not archived (the file says so).** Under CONVENTIONS rule 1 none of the
three CSVs is evidence until ingested; MODEL_PLAN step 0 covers this. Fine as long as step 0 precedes any row change.

## Not checked

- The 20,000-draw outputs were not re-run; medians were checked against the by-hand centrals only.
- Press facts (Innolight 1260H listing, FCC component rule dates, Fastmarkets WF6 shares, Börsen-Zeitung yttrium price) were not
  re-opened; grades are as the analysts set them and they state what was and was not opened.
- Whether `optics_module` in `in_gate` under `own_gate` changes any R0 baseline value: the floor keeps the baseline's order (west.py
  lines 342-356), so it should not, but only a run shows it (MODEL_PLAN test 3 is the right test).
