# Phase 8b, block SVC: readings

Section 3 of `docs/prompts/TOY_MODEL_PHASE8B_Q8.md` (servicing reach by servicer category and legal layer; the BIS response), from
`research/Q8/model_handoff.md` sections 2 and 4, `servicing_reach.csv` and `bis_discretion.md`. Code: `model/reach.py`, read by the
servicing bite of `model/china.py` and its batch twin `model/bchina.py`. Rows: `params/china_phase8b_svc.csv` (32, through
`evidence/tables/derivations.csv`). Deviations D198 (the reach), D199 (the BIS response), D200 (the robustness set).

## Where the reach enters the servicing channel (3.7)

Q5's reach is not a parameter in the model: it is the absence of one. Every servicing cut denied all the servicing it was set to. So the
factor enters at the one place every servicing cut passes through, the cut machinery's `bite` for the kind `service` (per-draw and
batch alike), and every reader of a servicing cut gets it from there:

- **The service cut's share.** `service:US` 1.0 in the mirror family (the US denial of OEM service on US-vendor tools) is multiplied by
  the US factor. The lever fraction itself (`US: 1`, a vendor's share under `service_vendors share` and `tool_vendors`, and the
  `partial_cut` exponent on it) is untouched: the reach multiplies the bite, not the fraction, so a partial lever still bends as before.
- **The service fade of every group** (scanners on NL, etch on US and JP by vendor share, the HBM groups by B21's vendor shares, KR and
  SG bonders) through `cut(lever, "tool:...", "service")`, and **repair of parts** (`repair_mode cut_dependent`: repair is servicing,
  `cut(lever, "part:...", "service")`).
- **The leak rows for service** (`ally.leakage.*`, `leak_extra` from `ally.imposed_extra.*`, the run-off `ally.leakage.decay_q`). Read as
  enforcement within the servicing the controls cover: the leakage acts first, as before, and the factor multiplies what bites. The
  goods side of the same rows is untouched.
- **The `service_denial` rows** (`scenario.service_denial.aligned`, `.imposed`, `.presumption`, and `scenario.service_denial` under
  `service_text substitute`): read as the share of the *reached* servicing that licensing denies (reach is coverage by a licence
  requirement; these rows are the denial rate on it), so they are multiplied too. The phase-2 imposed row
  (`scenario.service_denial.imposed`, e.g. M-NLimposed-p2) reads the 3(c)(3) column, as an imposed window does.
- **The fold's service relief** (`fold.relief_service`, its text rows), **the concession's** (`concession.relief_service`), **the allies'
  easing** (`allyfold.*.relief_service` via `ease_service:<lever>`) and **CERT's (e)(1) modification** (`cert.modify_relief`): shares of
  the denial given back. Unchanged in form: they now give back a share of the reached denial.
- **covered_share** (`service_scope facility`, `facility_named`: variants only): unchanged; it multiplies as before. It is a facility
  dimension, the reach a servicer dimension. The one cell whose value is a facility limit (3(c)(3)(B) reaches covered facilities only:
  the grandfathered fabs' 3(c)(3) cell) has no weight here (below), so nothing is counted twice.
- **The pre-cut shares** (`<chain>.pre_cut.<lever>`, `china_pre_cut service`, the default): see the increment below.
- **Not touched:** the goods cuts; Chinese servicers' cover after a cut (`service.*.cover*`, `service.local_cover`: the servicing that
  remains, not the reach of the controls); the reallocation's service channel; the West block.

## The table

- **Columns.** cur (current EAR), us (3(c)(1), US-produced tools), cb (3(c)(3), allied tools after (B)), ca (allied tools in C-A / C-none,
  the ally's own law). The US lever reads us; an allied lever (NL, JP, KR, SG) reads cb or ca (below); any other lever (the companions'
  JPX, CHIPS) has no Q8 row and no factor.
- **Two sets of categories**, by the origin of the tools serviced: the US set (US persons, A:5 US nationals, non-US staff of US firms,
  third parties, remote) and the ally set (US persons, A:5 US nationals, ASML/TEL home staff, Chinese staff of the foreign toolmakers' China
  subsidiaries, third parties, remote). Each set has its own weights.
- **"n/a" cells** (non-US staff of US firms under 3(c)(3); ASML/TEL home staff under 3(c)(1)): the category does not service tools of
  that origin, so it is not in that set (weight 0), not a reach of 0.
- **"—" cells** (non-US staff of US firms, and the grandfathered fabs, in the C-A / C-none column): read as "n/a" (the first: they do
  not service allied tools; the second: below).
- **"as current" cells** (US persons, remote in C-A / C-none) read the current-EAR row itself (the same draw), so they add nothing to the
  bill's increment. **"~0 beyond items"** (third parties in C-A / C-none): read as current too (what items carry today).
- **"as US-firm row"** (Chinese staff of the foreign toolmakers' China subsidiaries under 3(c)(1)): for US-produced tools those staff
  are in the non-US-staff-of-US-firms row (Q8's own row includes "Chinese nationals at US toolmakers China subs"), so the US set has no
  separate China-subsidiary category. **"as ASML row"** (non-US staff of US firms on NL/JP law) is "n/a" as above.
- **The fixed zeros** (A:5 US nationals today, and in C-A / C-none: 744.6(d)(4)(i)) are rows with a central of 0 and no range.
- **The grandfathered foreign-owned fabs** (Samsung Xi'an, SK hynix Wuxi, TSMC Nanjing): no weight and no row. The model's fleets are the
  Chinese-owned fleet (`litho.N_W0` "at Chinese-owned fabs"; etch and the HBM groups are sized on it; `foreign_fix`), so no servicing in
  the model happens there. Counsel Q3 still moves the US-persons 3(c)(1) cell (its low end is "the carve-out read loosely").
- **The ally's own law (C-A / C-none column):** the NL and JP splits (`NL.service_reach_if_NL_adopts_denial`, `JP.service_reach_if_JP_acts`)
  are the reach of the ally's law on the servicing by the ally firms' own staff (home staff and their China subsidiaries' Chinese staff:
  Q8's "parts and know-how flows only" for the latter is the data- and parts-borne share the NL split is). They apply where the ally acts,
  as it does in every scenario whose lever is on (in C-none CERT turns the lever off). KR and SG read NL's split: no Q8 row for them, and
  `cert_scenario`'s rest follows NL by default.
- **Draws.** The prompt asks for PERT draws on Q8's low / central / high. The project's sampling rule (Quinn's decision 6) draws a range
  PERT where its central is off its midpoint and uniform where it sits on it; the rule was kept, so the symmetric cells (e.g. US persons
  today, 0.3 / 0.5 / 0.7; the NL and JP splits) are drawn uniform, which is wider than a PERT on the same range and consistent with
  "wide grade C".

## The factor: the bill's increment over today's coverage, by category (decided: question 2)

Q8's cells are totals: the share of a category's servicing covered once the bill is in force, today's coverage included (the US-persons
cell 0.95 contains the 0.5 that 744.6 reaches today). The status quo's effect is in the model's baseline (`china_pre_cut service`, the
default: the pre-cut shares of each chain's tools are already without that lever's service, and a cut reaches only the rest). So a
scenario's servicing cut is what the bill adds over today's coverage that the baseline does not already hold:
f = (R − B) / (1 − B), clipped to [0, 1], R the column's weighted reach, B the weighted base (`model.reach.base`), category by category:

| Category | Today's coverage | Base on the US lever | Base on the allied levers | Basis |
|---|---|---|---|---|
| US persons (US firms) | fab-specific: 744.6's US-person servicing control reaches only the advanced-node fabs of Chinese-headquartered entities (744.6(c)(2)(i), (c)(3)(i)(C), (d)(5)) | **0**: those are the pre-cut fabs (`logic.pre_cut.US`, `hbm.pre_cut.US`) the baseline already removes | today's (cur cell): the allied levers have no pre-cut share (`logic.pre_cut.NL`, `hbm.pre_cut.JP`/KR/SG are 0), so the baseline does not hold it | Q8-R2-015, Q8-R2-016, Q8-R2-017; the verifier's correction Q8-V-001 (R2 Frame 1 holds only at Chinese-HQ fabs) |
| US natural persons at A:5 firms | none (exempt, 744.6(d)(4)(i)) | 0 either way | 0 either way | Q8-R2-018, Q8-R2-070 |
| Non-US staff of US firms | item-based, fleet-wide (parts, software, technology releases) | today's | (not in the set) | Q8-R2-007, Q8-R2-010, Q8-R2-011, Q8-R2-012 |
| Dutch/Japanese staff of ASML/TEL | item-based (items/FDP; Supp. 4 exclusion), fleet-wide | (not in the set) | today's | Q8-R2-021, Q8-R2-022, Q8-R2-032, Q8-V-002, Q8-V-004 |
| Chinese staff of the toolmakers' China subsidiaries | item-based (technology released in China), fleet-wide | (in the non-US staff row) | today's | Q8-R2-010, Q8-R2-069 |
| Chinese third parties | item-based (EAR parts and software, Entity List, GP10), fleet-wide | today's | today's | Q8-R2-035, Q8-R2-056 |
| Remote and software servicing | item-based (US-origin software, everywhere), fleet-wide | today's | today's | Q8-R2-012, Q8-R3-017 |

Lead's decision (Quinn: "do whatever evidence and logic supports"): today's coverage is subtracted only where it is item-based and
fleet-wide; where it is fab-specific and the baseline already removes those fabs, subtracting it again would count today's controls
twice and understate the bill, so its base is 0 (the factor is that category's reach itself on the rest of the fleet). Only US persons on
the US lever qualify. The "as current" cells of the allied own-law column (US persons, third parties, remote) keep a base equal to their
cell, so they add nothing, as Q8's "as current" means. The same formula under every `china_pre_cut` setting, so a pre-cut share of 0 is
still the model without the flag (tests/test_model.py's nesting test). The rule before the decision (today's coverage subtracted for
every category) is the setting `model.service_reach_base: increment_all` (variant `reach_increment_all`), kept for the chain only.

Central factors (Q5's rule was 1 in every case): **US lever 0.62** (R 0.75, B 0.34; 0.55 under increment_all); **allied, 3(c)(3) 0.30**
(0.11 under R-component, 0.50 under R-direct); **NL own law 0.25**; **JP own law 0.18**. The allied factors are unchanged by the
decision (no allied category's base is fab-specific in the baseline).

## Which allied column a lever reads

The column follows the legal layer as the certification switch (block CERT, `model.cert_scenario`, `model/cert.py`) carries it into the
scenario keys: the 3(c)(3) column wherever the United States imposes the controls on the ally's items, the ally's own law wherever it is
certified. In the model that is the imposed window the cut machinery already has: `imposed:<lever>` (CERT's C-B scenarios, and the ally
lens' imposed scenarios), before certification under `late_cert` (the legacy rule), and after a US reimposition; certified otherwise
(C-A). C-none turns the lever off, so no column is read. This is the same as `allied_layer(cfg, ally)`'s layer where CERT's switch acts,
and it also covers the legacy rule's imposed-then-certified path and reimposition, which a per-ally constant would not. `allied_layer`
(through `scenario_of`) is read for the BIS response's coherence. **C-B-partial:** CERT carries the (e)(1) modification as a relief
(`cert.modify_relief`) on the lever's cut, goods and servicing alike, from `cert.modify_q`; the reach stays the 3(c)(3) column and the
relief scales the reached denial back (switching to the ally's own column as well would count the modification twice).

## Other bill texts

Q8's table is for S. 4281 alone, so the factor applies only where `model.bill_text` is S4281 (every scenario of the canonical run). The
other texts' scenarios (phase 2's SA6691, HR8170, HouseSub) keep Q5's rule.

## Headcount weights (3.5)

The servicing-market parameters give no shares by servicer: the `service.*` rows are the cover Chinese and third-party servicers reach
after a cut, not who services today. So the weights are grade-D placeholders with wide ranges, relative and normalised within each set,
and research targets (`docs/phase8b/research_targets.csv`, RT-SVC-01 to -11; definition cards were not written: docs/evkit is not
adopted): 0.05 / 0.2 / 0.6 for each category (an even split, wide), except the A:5 US nationals (0 / 0.02 / 0.1: a subset of the A:5
firms' staff, small by how the category is defined) and the toolmakers' China-subsidiary staff (the non-US staff of US firms for US tools;
the Chinese staff of the foreign toolmakers' subsidiaries for allied tools: 0.1 / 0.4 / 0.8, because Q8 notes it is the largest category by
headcount, unquantified). No precise weight is set. For the status: the eleven `reach.w.*` rows are the research targets.

## The BIS response (3.6)

- **The switch** `model.bis_response`, beside `model.cert_scenario`, never drawn: unspecified (default), R-direct, R-component, R-slow,
  R-modify. Variants: bis_r_direct, bis_r_component, bis_r_slow, bis_r_modify (each sets the response only; R-slow is reported with
  cert_scenario C-B-slow and R-modify with C-B-partial, the scenarios they are the definition of).
- **The coupling.** R-component maps each 3(c)(3) cell's draw onto the low end of its range ([low, central]), R-direct onto the high end
  ([central, high]), by the same monotone map of the drawn value (so the paired draws stay paired and the order of draws is kept). Only
  the 3(c)(3) column moves: the 3(c)(1) column is fixed by statute whatever BIS does after (B), and the ally's own column is the ally's.
  R-slow and R-modify leave the reach as drawn: what they are is timing (`t.allied_rule` high) and a later modification, which the
  certification scenarios C-B-slow and C-B-partial carry.
- **The default (decided: question 1).** unspecified: the 3(c)(3) cells over their full ranges, which is Q8's own definition of the reach
  factor (an average over the readings A/B/C, J1/J2). No evidence favours either bound, the prompt forbids drawing the response, and the
  two bounds (R-component, R-direct) are reported side by side with it, so no headline depends on choosing one (the lead's decision, Quinn:
  "do whatever evidence and logic supports").
- **Combinations** (`model.reach.combinations()`), certification scenario × response:

| | unspecified | R-direct | R-component | R-slow | R-modify |
|---|---|---|---|---|---|
| C-B-fast | coherent | coherent | coherent | **incoherent** | **incoherent** |
| C-B-slow | coherent | coherent | coherent | coherent | **incoherent** |
| C-B-partial | coherent | coherent | coherent | **incoherent** | coherent |
| C-A | coherent | ignored | ignored | ignored | ignored |
| C-none | coherent | ignored | ignored | ignored | ignored |

  Why: R-slow is late issuance or phased compliance, which contradicts C-B-fast's prompt issuance (about 9 months) and C-B-partial (CERT
  issues its rules on the fast timing, `cert.rule_q.fast`, before the modification); R-modify is the (e)(1) modification, the defining step
  of C-B-partial, which C-B-fast and C-B-slow do not have. R-direct and R-component are the content of the (c)(3) rules (direct
  jurisdiction or an essential-components list), which any C-B timing can carry. Under C-A and C-none no (c)(3) rules exist, so a
  response has nothing to act on: those pairs are not incoherent, only empty, and should be reported once (as unspecified). Per ally:
  with NL and JP in different scenarios, the response acts on the ally in C-B only. The model does not enforce coherence (only R-direct
  and R-component move a number, and both go with every C-B scenario); `model.reach.check(cfg, c_A)` raises on an incoherent pair for a
  report that pairs settings.
- **Counsel questions.** The response's ends are readings counsel can settle: Q5 (Readings A/C, a licence binding any servicer, go with
  R-direct; Reading B, items only, with R-component), Q8 (J2 with the high end, J1 with the low), Q7 (the (c)(3) date: R-slow), Q9 (whether
  a partial adopter can lead to (B) at all: R-modify).

## Chains and the old rule

- The old rule is the variant `service_reach_broad` (and the anchor `svc_old`), in the robustness set (D200). Under it the model is phase
  8's exactly (tests/test_phase8b_svc.py reproduces p6-66109b1a0114's lead slice draw for draw; with every factor at 1 the new rule is the
  old one exactly).
- The phase-7 and phase-8 chains reproduce runs made before phase 8b, so every one of their steps carries `svc_old`; phase 8's last step
  (Q13) ran on `default`, now `chain8_last` (`svc_old` only). Blocks CERT and EV8B's old settings join it at the merge.
- The phase-8b chain's step "servicing reach" (configs/phase8b_changes.yaml) turns `service_reach` from broad to q8 and brings in the 32
  rows; `bis_response` stays at its default.
