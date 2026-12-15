# Phase 8b, block CERT: readings

Sections 2 (certification as a reported scenario; the rest of the allies; reporting; phase 8 question 1) and 4 (the timing machinery)
of `docs/prompts/TOY_MODEL_PHASE8B_Q8.md`. Code: `model/cert.py` (the switch and `allied_layer`), the two lines that call it in
`china.simulate` and `bchina.simulate`, `phase2.cert_pairs` and the `cert` column of `p5out` (so of `headline_grid6.csv`).
Deviations D194-D197; no FIX entry (no bug found).

## Section 2.1: the machinery before phase 8b

How the model represented certification and the allied layer at phase 8's canonical run (p6-66109b1a0114; configs/toy.yaml
`phase6.allied`, `china.simulate`'s scenario keys).

- **The levers.** Each allied supplier country is a lever (`NL`, `JP`; under `hbm_kr_sg` also `KR`, `SG` on the HBM bonders) whose cut
  reaches that country's vendors' tools, parts and OEM servicing. The US lever (`US`, `service:US` 1.0) is the 3(c)(1) layer.
- **The mirror family (`M` and every scenario based on it: the headline).** An allied lever bites from `lag:<L>` quarters after the
  US cut with a leakage `leak:<L>` that runs off with `ally.leakage.decay_q`: the share of the lever's cut, goods and servicing alike,
  still getting through. `lag:NL` and `lag:JP` read `ally.cert_q` (0 / 1 / 4.9 q; B17's measured allied lags, grade A in its notes);
  `lag:KR` and `lag:SG` its copies `ally.cert_q.KR`, `.SG` (phase 7, Q7). `leak:NL` = `ally.leakage.NL` (0.1 / 0.45 / 0.9), `leak:JP` =
  `ally.leakage.JP` (0.2 / 0.6 / 1.0); KR and SG read `ally.leakage.KR` (0.45 / 0.7 / 0.9). These rows describe "an exact mirror of
  the US rules (A0c.2)", with a policy of denial (ally.leakage.NL's note: a mirror "carries a policy of denial").
- **Imposed versus certified leakage (phase 5, A5).** Where the controls on an ally's items are imposed by the United States (zero de
  minimis, the foreign-direct-product rule) rather than adopted by the ally, the leakage is drawn higher: `leak + leak_extra x (1 -
  leak)` with `leak_extra:NL` = `ally.imposed_extra.NL`, `:JP` = `.JP` (both 0 / 0.3 / 0.7, no source, grade C). KR and SG have no
  imposed-extra row, so for them imposed equals certified (phase 8 question 1). The imposed leakage applies with `imposed:<L>`
  (throughout), before certification under `late_cert`, and after a US reimposition.
- **The `late_cert` deadline (phase 5 A6; phase 6 decision 9: `deadline`).** An ally not yet certified at the statutory deadline
  counts as imposed from `deadline_q:<L>` (`scenario.waiver_q`, 0 / 0 / 1 q after the cut: day 150 plus the one 90-day waiver)
  until it is certified at `lag:<L>`. So in the default mirror an ally is never left uncontrolled after the deadline: in the draws
  where `ally.cert_q` exceeds the deadline, the United States imposes the controls on its items from the deadline.
- **`fold.cert_extra_q` and the fold's certification slip.** In the fold scenarios (`M-fold`, every `-fold` text) the keys
  `cert_extra:<L>` (NL, JP and, phase 8 Q20, KR and SG) add `fold.cert_extra_q` (S. 4281: its own row `fold.cert_extra_q.S4281`, 0 / 1 /
  4 q, via `core.derived` under `fold_ceiling: text`) to `lag:<L>`, only in the draws where the executive folds (`fold_cert: fold`,
  FIX-014). Under `late_cert` the slip lengthens the imposed window rather than leaving the ally uncontrolled.
- **The S4281 scenario (in `phase6.allied`: "the variant reading of alignment").** NL, JP, KR and SG adopt with the phase-2 rows
  (`eff:<L>` = `scenario.eff.aligned`, `service:<L>` = `scenario.service_denial.aligned`) from `scenario.waiver_q`: an adopted ally
  with no servicing test, no leakage machinery, no imposed window. Not in the headline (`phase6.report.china`).
- **The ally lens.** `M-JPimposed`, `M-NLimposed` (`imposed:<L>` from `scenario.waiver_q + scenario.impose_lag_q`, 0 / 1 / 7 q):
  the ally never certified, the controls imposed throughout; `M-NLimposed-p2` the same with the phase-2 rows; `M-noNL`, `M-noJP` the
  lever off. The allies' own folds (`M-NLsolo`, `M-fold-allies`, `M-fold-NLsolo`) ease a lever's cut (`ease_*:<L>`, drawn), and the
  reimposition variants (`-reimp`) impose the controls after an ally eases.
- **No probability of certification.** The model never drew whether an ally is certified: only when (`ally.cert_q`), how leaky,
  and whether the fold delays it.

**Which Q8 scenario the default corresponds to: none of the five.** The mirror `M` puts an ally's own controls, at mirror strength,
in force at `ally.cert_q` (C-A's layer, if the ally's controls are a mirror), and before that, from the certification deadline, a
US-imposed layer on its items (C-B's layer) that starts automatically. Q8 finds the text gives no such automatic backstop: the
3(c)(3) rules are mandatory only for an ally for which a (B) certification was filed, on findings the certifiers make about
themselves; they have no date (Q8-R1-018); filing nothing has no stated consequence (H2); and (e)(2) reimposition follows only an
(e)(1) termination or modification, so it cannot reach an ally certified under (A) (Q8-R1-099, Q8-R1-029). Phase 8's rule is
therefore C-A with a C-B backstop at the deadline: where the ally is certified by the deadline it equals C-A exactly
(tests/test_cert.py, `test_c_a_has_no_backstop`); where it is late it adds a C-B window with a date Q8 does not support. The ally
lens's `M-JPimposed` is C-B for Japan with the (c)(3) rule at 0 / 1 / 7 q after the cut (between C-B-fast and C-B-slow); `M-noNL` and
`M-noJP` are C-none for one ally; nothing before phase 8b was C-B-partial. The old rule stays as the variant `cert_legacy`.

## Section 2.2: the switch `model.cert_scenario`

- **Form.** `cert_scenario: {NL: <s>, JP: <s>, rest: <s or as_NL>}` (a single string sets every ally), s in C-A, C-B-fast, C-B-slow,
  C-B-partial, C-none, or `legacy`. A config without the key (the backtests, configs/smic.yaml and ymtc.yaml) is `legacy`, so nothing
  outside configs/toy.yaml moves. A scenario may carry its own `cert_scenario` (every ally) or `cert_scenario:<L>`: that is how the
  report runs every scenario in one ensemble, on the same draws.
- **What it acts on.** The mirror family only: an allied lever that is on and carries `leak:<L>`. It leaves a lever alone where the
  scenario fixes the route itself: `imposed:<L>` (the ally lens: `M-JPimposed` keeps Japan imposed at its own date while the
  Netherlands follows the switch) or `cert_fixed: <L>` (added to the three phase-2-row lens scenarios, `M-NLimposed-p2` and phase 4's
  `M-JPimposed` and `M-NLimposed`, whose `leak:<L>` is 0). The phase-2 texts (the S4281 variant reading and the phase-2 block) carry
  no `leak:` key and are untouched: they are readings of alignment, not certification routes.
- **Each scenario through the existing machinery** (model/cert.py's docstring; tests/test_cert.py):
  - **C-A**: the scenario's keys as written, less the late_cert keys (`impose_q:<L>`, `deadline_q:<L>`) and the US reimposition keys
    (`reimpose_*:<L>`, read by the `-reimp` variants): the ally's own controls from `ally.cert_q`, no US
    backstop before and no (e)(2) reimposition after (it follows only an (e)(1) termination or modification, Q8-R1-099; block EV8B's
    readings). If the ally eases its own controls (its fold), it stays eased. The fold's slip still delays it. **Its leakage (hill-climb
    D-HC-02, D203; docs/hillclimb/readings/CA.md):** under `model.ca_layer: own` (the default since the hill-climb) the ally keeps its
    present case-by-case licensing with no policy of denial, so `leak:<L>` reads C-A's own rows `ally.leakage_ca.NL` (0.8 / 0.9 / 1.0,
    grade B: B17-029, -030, -031) and `ally.leakage_ca.JP` (0.2 / 0.9 / 1.0, grade C: B17-032, -033), KR and SG the NL row, with no
    run-off (`leak_decay_q:<L>` None; B17-034). Under `ca_mirror` (as phase 8b built it) it reads the certified mirror rows with their
    run-off.
  - **C-B-fast / C-B-slow**: `imposed:<L>` (the imposed leakage throughout) from `lag:<L>` = `cert.rule_q.fast + t.apa_overlay` /
    `cert.rule_q.slow + t.apa_overlay`, the late_cert keys dropped (nothing on the ally's items before the (c)(3) rule: the US-tool
    layer is the US lever). The fold's slip delays the rule as it delayed certification (the (B) filing slips with it).
  - **C-B-partial**: as C-B from `t.allied_rule + t.apa_overlay` (either reading of the date), then the (e)(1) modification as an
    ally easing that is not drawn (no `ease_u:<L>`: it happens in every draw; the one structural addition, in `ally_ease` of both
    implementations): from `cert.modify_q` quarters after the rule the share `cert.modify_relief` of the lever's cut, goods and
    servicing, is given back. A scenario with its own easing for that lever (an ally's fold) keeps it and gets no modification.
  - **C-none**: the lever off (`<L>: 0`), as `M-noNL`. The US lever stays on.
- **New parameter rows** (params/china_phase8b_cert.csv, block phase8b_cert): `cert.rule_q.fast` 0 / 1.3 / 1.7 and `cert.rule_q.slow`
  2.4 / 4.35 / 6.3. They are not a second set of timing values: they are the two readings' parts of block EV8B's `t.allied_rule` (0 /
  1.3 / 6.3 q after day 150, the one timing row, which C-B-partial reads whole), in its unit and rounding, derived from it and citing
  its evidence. Fast: its low to the prompt-issuance cap (about 10 months: 1.7 q), with its central (1.3). Slow: the no-date
  reading, 12 months (2.4 q) to its high (6.3); Q8 gives no central inside it, so the midpoint, drawn uniform. Truncating the one
  draw of t.allied_rule instead would put a mass at the cap (fast) or the floor (slow) that no reading supports, so each scenario
  draws its own reading's range (grade C); `cert.modify_q` 1 / 4 / 16 q and `cert.modify_relief`
  0 / 0.5 / 1 (grade D placeholders: Q8 says only that (e)(1) is "may" and undated; research targets); `ally.imposed_extra.KR`, `.SG`
  (section 2.5). Each derivation names its counsel questions (`counsel_q:`).
- **Servicing (block SVC).** `allied_layer(cfg, ally, c_A)` returns the layer (C-B / C-A / C-none / legacy), the rule's row and whether
  it is partial. C-B-partial's modification already scales the lever's servicing cut (`ease_service`): SVC's reach factors for the
  allied column should not be scaled for the modification again.
- **Reading: C-A reads the mirror leakage (decided in the hill-climb, D-HC-02: C-A now reads rows of its own; see the C-A item
  above and docs/hillclimb/readings/CA.md; the paragraph below is phase 8b's reading as written).** Q8's C-A is "the ally's own controls only" on the broad reading of "same practical
  effect" (Q8-R1-011, counsel Q1). The model's C-A keeps the certified leakage rows, which describe a mirror with a policy of denial;
  an ally certified under (A) on its present law (the Netherlands licenses case by case, with no denial policy) would let more
  through (B17: case-by-case licensing passed 0.88-0.9 of the flow, the high end of ally.leakage.NL). The rows' ranges already reach
  that; their centrals were not moved (grade C never moves a central on its own). This is a judgement call for Quinn
  (docs/phase8b/questions/CERT.yaml), because in this model C-A then cuts more than C-B (the certified leakage is lower than the
  imposed one), the opposite of what the bounding pair is meant to bracket if (A) is filed on present law.

## Section 2.3: the rest of the allies

- `rest` sets every allied lever besides NL and JP, default `as_NL`. The model carries two (KR and SG, the HBM bonders' vendors under
  `hbm_kr_sg`); the bill's definition (3(g)(2): any country that is not a country of concern and produces covered SME) reaches more
  (Korea, Taiwan, Germany, even the United States), and a lever added later for any of them is covered by `rest` without a change to
  the switch (`cert.REST` lists the levers it covers). The KR and SG levers read the fold's slip as NL and JP do (phase 8 Q20).
- The covering list (`bchina.canonical`) carries two mixed settings (NL C-A, JP C-B-partial, rest C-B-slow; NL C-B-fast, JP C-none,
  rest C-A), so the batch twin is checked with the allies on different scenarios.

## Section 2.4: reporting, and the default

- **Side by side, never drawn.** `phase6.cert_report` runs the S. 4281 headline pair under every scenario: the hold pair (`M`, TC)
  and the fold pair (`M-fold`, TCf), at each reallocation policy (eight pairs), as allied texts `<pair>~<scenario>` with their own
  `cert_scenario`, on the same draws (`phase2.cert_pairs`; the config's own scenario is the pair itself, so it is not run twice).
  `headline_table5.csv` and `headline_grid6.csv` gain the columns `cert` (the scenario of the row) and `cert_bounding` (True for C-B-fast
  and C-A, the bounding pair of model_handoff.md section 1); the existing columns are unchanged and the rows under the default come
  first. The all-chips stock is reported for these texts as for the headline (`stock_all_names`). C-none is reported like the rest.
  No row averages over scenarios.
- **"The S4281 pair"** is read as the headline's pair of regimes, hold and fold, on the S. 4281 mirror (phase 8's headline tables), at
  every policy; the `S4281` scenario of `phase6.allied` (the variant reading of alignment) is not it (it has no leakage machinery for
  the switch to act on).
- **The robustness set** gains the other scenarios and phase 8's rule as specifications (`cert_CA`, `cert_CBslow`, `cert_CBpartial`,
  `cert_none`, `cert_legacy`; analysis plan and configs/toy.yaml phase6.specs; D195), so a verdict of "robust" now means the claim holds
  whichever limb is filed, and ROBUSTNESS.csv gives each claim's share under each scenario.
- **The default: C-B-fast for every ally**, for runs that need one setting (the canonical run's slices, the chain, the sensitivity
  steps, value of information). Why:
  1. On the plain text, (B) is the limb available today: neither the Netherlands nor Japan meets (A) on a formal match
     (research/Q8/cert_feasibility.csv, joint verdicts: no denial policy, no facility end-user control); (A) is available only on the
     contested broad reading of "same practical effect" (Q8-R1-011; counsel Q1), and a certification is mandatory (Q8-R1-001).
  2. "Fast" is the prompt-issuance reading, the one that gives "shall issue regulations" its effect; Q8 names C-B-fast with C-A as the
     two bounding cases if the model needs a single run.
  3. It is the smallest change to phase 8's structure that removes what Q8 rejects: the allies' items are under US-imposed controls
     from about the deadline in both; the (c)(3) rule now has a date of its own and the ally is not later certified.
  It is a reporting convenience, not a likelihood. No headline number depends on it silently: every headline table carries all five
  scenarios beside it, and the robustness verdicts hold across all of them. What does depend on it: the chain's step, the sensitivity
  rankings and the value of information, which are computed at the default (as they are at the lead slice); they say so.

## Section 2.5: phase 8 question 1 (KR and SG imposed leakage)

- Both options are settings: `model.kr_sg_imposed: equal` (default, as phase 8 ran: no imposed-extra row for KR and SG) and `jp_copy`
  (variant `kr_sg_imposed_jp`: `ally.imposed_extra.KR` and `.SG`, copies of `ally.imposed_extra.JP`, 0 / 0.3 / 0.7). The copy's low of 0
  is already the other option (imposed equal to certified), so section 5's widening (keep the full span of two readings) adds
  nothing to it.
- The question is live in more of the model now: under C-B every allied lever is imposed throughout, so the KR and SG imposed rows
  act in every draw, not only in the late-certification window.
- The paired difference (scratchpad run, not cited: 200 draws, the lead slice, the S. 4281 pair at no reallocation, relative delay on
  installed compute, jp_copy less equal): 0.0 months at the median at 8, 16 and 28 quarters, under both the default (C-B-fast) and
  phase 8's rule, the 5th-95th percentile within -0.001 to 0, no draw over a month; the KR and SG bonders almost never bind. The
  default stays `equal`, and the question goes back to Quinn with this size (docs/phase8b/questions/CERT.yaml).
- **A first look at the scenarios** (the same scratchpad check, 200 draws, lead slice, hold, no reallocation, 16 quarters, relative
  delay on installed compute, median): C-B-fast 17.3, C-A 17.2, C-B-slow 11.6, C-B-partial 7.9, C-none 1.3 months. Not cited; the
  canonical run gives the numbers.

## Section 4: the timing rows on the model's machinery

Block EV8B's rows (params/china_phase8b_q8.csv; docs/phase8b/readings/EV8B.md, "Timing rows"), all in quarters. The model measures
every allied lag from the US cut (`scenario.cut_start_q`, a calendar quarter), which Q8 and EV8B take at day 150.

| Row | Read by | How |
|---|---|---|
| `t.us_rule` (1.633 / 2 / 4 q from enactment) | nothing | The model dates the US cut in calendar quarters (`scenario.cut_start_q`, 2027Q1-2028Q2) and has no enactment date; every allied lag is measured from the cut, taken at day 150 (t.us_rule's low, the statutory date). The month between day 150 and t.us_rule's central is inside cut_start_q's spread. |
| `t.cert` (filing) | `legacy` only, through its counterpart `scenario.waiver_q` (0 / 0 / 1 q after day 150; EV8B: the union is Q8's range) | In the new scenarios the filing itself changes nothing on the ground: C-A bites when the ally's controls are in force (`ally.cert_q`), C-B when the (c)(3) rule is (`t.allied_rule`, which counts from day 150 and so includes the filing). |
| `t.allied_rule` (0 / 1.3 / 6.3 q after day 150, given (B)) | C-B-partial (full span); C-B-fast and C-B-slow through its two readings' parts, `cert.rule_q.fast` (0 / 1.3 / 1.7, the prompt-issuance reading, about 10 months at most) and `cert.rule_q.slow` (2.4 / 4.35 / 6.3, the no-date reading, 12-24 months) | `lag:<L>` of the allied lever. The old counterpart `scenario.impose_lag_q` stays for `legacy` and the ally lens. |
| `t.NL_measure` (1 / 2.333 / 6 q from enactment, given NL acts), `t.JP_measure` (1.333 / 2 / 4) | C-A and `legacy`, through `ally.cert_q` | The same quantity as `ally.cert_q` (quarters after the cut at which an ally's own controls begin): after day 150, NL -0.63 / 0.7 / 4.37 q and JP -0.3 / 0.37 / 2.37 q, a measure in force before the cut biting from the cut as every lever does (0). Both lie inside `ally.cert_q`'s 0 / 1 / 4.9, so the widen-only union (section 5.3) is `ally.cert_q` itself, and its central rests on B17's measured allied lags (stronger than Q8's proposal): kept, with Q8's rows recorded in its derivation. NL and JP keep one shared row. The t.* rows are not read. |
| `t.apa_overlay` (0 / 0 / 0.333 q) | every C-B scenario | Added to the (c)(3) rule's lag (`lag:<L>` = `<rule row> + t.apa_overlay`). Not to the US cut (a calendar quarter). |
| `fold.cert_extra_q` (0 / 1 / 4; its S. 4281 row) | every scenario with the fold | Unchanged (Q8 confirms its low and central): the certification slip delays C-A's controls and C-B's rule alike in the draws where the executive folds. |

The structure added for timing: C-B's lag reads `t.allied_rule` (or its parts) plus the APA overlay; the (e)(1) modification time
`cert.modify_q`. The chain lists them under "timing" (configs/phase8b_changes.yaml).

## Changes for the chain

`certification` (configs/phase8b_changes.yaml): the switch at its default; its old setting is the variant `cert_legacy` (phase 8's
rule, which the earlier chains, chain7_* and chain8_*, now name so that they keep reproducing their runs; phase 8's last chain step
is `chain8_q13`, not `default`). Rows: `cert.rule_q.fast`, `cert.rule_q.slow`, `cert.modify_q`, `cert.modify_relief`,
`ally.imposed_extra.KR`, `ally.imposed_extra.SG` (new; the last three are read by no default scenario). `timing` (EV8B's values):
CERT adds no row there; the structure that reads them is the switch's.
