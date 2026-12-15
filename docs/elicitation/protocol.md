# Expert elicitation protocol (Cooke's classical model)

**Status: drafted, not sent.** Whether and to whom to send it is Quinn's decision (organizer prompt, step 7). Nothing here has been
shown to an expert.

## Why

Ten of the model's judgement parameters (grade C, D or none) carry more of the value of information for the analysis plan's
decisions than any others of that kind: they rank highest by `voi_score` (`pipeline.validation.voi`: the share of the expected loss
that learning a parameter would remove from the plan's claim assertions and its policy choice) in the canonical run
`runs/p6-a158e9ac4d42` (hill-climb round 11, whose ranking is round 10's `runs/p6-10a81535e424` unchanged;
`validation/results/worth_learning.csv`), a member of any copula group (`china_soften`,
`west_adjust`, `ally`, `fold`) with the group's common factor held fixed (phase 8, Q96; FIX-047; D-HC-14), and a parameter that no
decision depends on scored zero (FIX-047, deviation D201), as is a row tied to another (round 7). They are about how much HBM
China's back end can supply against its AI-logic capacity, how many months of HBM thinning consumables China's HBM back end holds,
how far Chinese makers' own wheels, blades and etch rings take over without a cut, how well Chinese-made HBM thinning tools perform,
how fast China could move whole tools from its other fabs into its AI lines, how China's etch capacity compares with its
lithography, and, on the West's side, how much of the West's data-centre cooling runs on NdFeB magnets, how much spare capacity the
world's NdFeB magnet makers have, and how much compute AI servers lose when GaN power stages are short: questions on which engineers and industry analysts know more than any document the project found. A structured elicitation
turns that knowledge into distributions with a track record attached. The list was rebuilt in phase 7 on the decision measure (Quinn's decision 9), again in phase 8 on the
conditional measure (questionnaire version 3), re-selected by the same rule on phase 8b's canonical run (version 4), and again on
the value of information rebuilt on that run under FIX-047 (version 5), on hill-climb round 1's canonical run
`runs/p6-6fa8548e7d22` (version 6), on hill-climb round 3's `runs/p6-02e25a9d3a50` (version 7), on hill-climb round 4's
`runs/p6-172c9c6c33fe` (version 8), on hill-climb round 7's `runs/p6-430f212b9155` (version 9), on hill-climb round 10's
`runs/p6-10a81535e424` (version 10), and on hill-climb round 11's `runs/p6-a158e9ac4d42` (version 11: the same ranking, so the
same ten targets).

## Why these ten

The ten are the first ten such judgements in the ranking that an expert can answer as observable quantities; on
`runs/p6-2c20f5afd7eb` one was skipped (`conv.gamma`, a coefficient of the model's functional form), on `runs/p6-8b51de7f305a` none
of the first twenty-two (version 4), under FIX-047 two of the first twenty-seven: `reach.w.us.us_firm` (a relative weight
normalised within its set, with no scale of its own) and `hbm_depo.depo_kit.k` (the shape coefficient of the Weibull failure law),
and on `runs/p6-6fa8548e7d22` two of the first twenty-seven: `hbm_depo.depo_kit.k` again and `west.gallium.supply_ratio0` (a
multiplier on the common factor `west.supply_slack`, so an expert's supply ratio fixes only their product), and on
`runs/p6-02e25a9d3a50` seven of the first thirty: those two again, `west.nd_magnet.supply_ratio0` (as gallium's),
`hbm_thin.wheel_blade.cover_scale` and `litho.light_src.cover_scale` (multipliers on the common `stock.cover_months`),
`hbm.headroom` (the common factor of the five HBM steps' capacities, each multiplied by its own step headroom) and
`realloc.consumables.ceiling` (a bound on a step of the model's reallocation algorithm, applied with `realloc.parts.ceiling`),
and on `runs/p6-172c9c6c33fe` seven of the first twenty-six: four of those again (`hbm_thin.wheel_blade.cover_scale`,
`hbm.headroom`, `west.nd_magnet.supply_ratio0`, `hbm_depo.depo_kit.k`) and three new ones, `west.faraday.supply_ratio0` (as
gallium's), `litho.gen_spares.cover_scale` (a multiplier on `stock.cover_months`) and `west.src.gas.share` (a weight normalised
over the three power sources, as `reach.w.us.us_firm`), and on `runs/p6-430f212b9155` two of the first twenty-three
(`hbm.headroom` and `litho.gen_spares.cover_scale`, both again). Blocks CS and SO (D226, D224) gave two of the products that were
not observable rows of their own, `hbm_thin.wheel_blade.cover_months` (the months of stock) and `west.nd_magnet.supply_own` (the
whole supply ratio); the old multipliers are unread under the defaults, tied to the new rows, and score zero. On
`runs/p6-10a81535e424` one of the first fourteen (`litho.gen_spares.cover_scale`, again); block HB (D231) gave `hbm.headroom`'s
product a row of its own, `hbm.backend_headroom` (the chain's capacity at its tightest back-end step), and `hbm.headroom` is unread
under the default and scores zero.
The selection is applied by `pipeline.validation.elicitation_targets`
(`validation/results/elicitation_targets.csv`, a pipeline step), so a new canonical run re-selects them; the question texts are
written by hand in the questionnaire, and its test fails when a selected target has no question. In phase 7 most targets owed their
rank to the common factor the sampler uses to move China's response parameters together (the copula group `china_soften`): beyond
the factor, only the first two explained anything of their own. Phase 8 ranks those parameters on what they add once the factor is
known (Q96), and reports the factor's own value apart as structural (`docs/GAP_LIST.md`, section 4); two of the phase-7 targets kept
a place in version 3 (T11, T12) and the rest were retired. Version 4 kept T11 and two of version 3's (T26, T22) and added seven.
Version 5 keeps T11, T26 and three of version 4's (T30, T34, T35) and adds five (T37 to T41). Version 6 keeps T11, T26, T30,
T34, T35 and T40 and adds four (T42 to T45); T37, T38, T39 and T41 are retired. Version 7 keeps T26, T42 and T45 and adds seven
(T46 to T52); T34, T30, T11, T35, T43, T44 and T40 are retired. Version 8 keeps T26, T45, T46, T47, T50 and T51 and adds four
(T53 to T56); T42, T48, T49 and T52 are retired. Block MG (D219) split T42's parameter, the Chinese share of magnets in
data-centre cooling, into the exposure (the share of cooling on NdFeB magnets) and the Chinese origin of the magnets (measured on
US Census imports); T53 asks the exposure. Version 9 keeps T26, T50 and T53 and adds seven (T57 to T63); T45, T46, T47,
T51, T54, T55 and T56 are retired. Version 10 keeps T26, T50, T53 and T57 to T60, moves T64 (written ahead by block HB) into the
targets and adds two (T65, T66); T61, T62 and T63 are retired. Version 11 keeps all ten.

**Leg 2 (D-HC-38, from version 11).** Beside the ten ranked targets, and never displacing one, at most three questions per version
that decide between live specifications binding a headline cell, each named in a DECISIONS entry. The ranked leg cannot see such a
choice when the default reads none of its rows. A leg-2 question may ask a row the default does not read, a transformation row its
decision names, or a structural switch whose answer maps to which specification holds (`selection.spec_leg`, `spec_questions`;
checked by `pipeline.validation.elicitation_targets`). Version 11 asks three (T67 to T69, D-HC-36): the idle share of scanners and
of etch and deposition tools on the non-AI lines of China's AI logic fabs (SMIC's advanced fabs and the Huawei-linked fabs) at
mid-2027, and the quarters to put them to AI work. They decide between `idle_tools` and `idle_tools_net_ai`, the live
specification that moves the headline most (5.6 against 9.7 months at 16 quarters in `runs/p6-a158e9ac4d42`; 10.5 under the
default). The leg was decided after that result was seen; it adds questions and moves no number.

Version 4's two targets that changed nothing in a read check (`west.inp.supply_ratio0`, T31, and `west.germanium.design_out`, T33;
`docs/evkit/readings/QV4.md`) are gone in version 5, with T22, T32 and T36: under FIX-047 a parameter no decision depends on
scores zero. Of version 10's ten targets (version 11's are the same), seven are in the equipment module (China's tools, their parts and their suppliers:
T26, T50, T57, T58, T59, T64, T66) and three are West-side (T53, T60: magnets; T65: data-centre power electronics). D-HC-20's rule
for T47 lapses with T47's retirement. T53, a cooling-equipment question, is scored with the equal-weight decision maker until a
cooling-equipment seed is written (D-HC-24); version 9's gallium rule for T61 lapses with T61's retirement
(docs/hillclimb/readings/QV9.md, QV10.md).
Decided (docs/hillclimb/DECISIONS.md, D-HC-03): the West-side targets form a separate West module (T34 and T35 in version 5; T42
and T43 added in version 6; in version 7 T42 alone; in version 8 T53 alone; in version 9 T53 and T60 to T62; in versions 10 and 11 T53, T60 and T65), put to grid and magnet-supply experts with calibration seeds of their own and
pooled separately.
Scoring them against the equipment seeds would make the Cooke weights meaningless for them. The West module's eight seeds
(S13 to S20) are written (docs/hillclimb/readings/WS.md); every question in the questionnaire now carries its module, and each
module has its own experts' copy, answer sheet, key and scoring.

## Materials

| File | What it is | Sent to experts? |
|---|---|---|
| `validation/elicitation/questionnaire.yaml` | The questions, the scenario, the seed answers and their evidence, the parameters the targets inform | No (holds the answers) |
| `docs/elicitation/questionnaire_for_experts.md` | Equipment module, generated from the YAML: scenario, instructions, 22 questions (12 seeds, 7 ranked targets, 3 leg-2 questions) under neutral codes, seeds and targets mixed, no answers | Yes (equipment experts) |
| `docs/elicitation/questionnaire_for_experts_west.md` | West module, generated the same way: instructions, 11 questions (8 seeds, T53, T60 and T65); no shared scenario (each target states its conditions) | Yes (West experts) |
| `docs/elicitation/answer_sheet.csv`, `answer_sheet_west.csv` | One row per question code of the module: q05, q50, q95, comment | Yes |
| `validation/elicitation/question_key.csv`, `question_key_west.csv` | Code to question id, per module | No |
| `pipeline/validation/elicitation_package.py` | `build` regenerates both modules' copies (and refuses if a question has no module or any seed answer of either module appears in either copy); `collect DIR --module M` turns completed answer sheets into `answers.csv` / `answers_west.csv` | No |
| `pipeline/validation/cooke.py` | Scoring and the decision maker, one module at a time (`--module equipment` or `west`, on that module's seeds only); `--selftest` checks it on synthetic experts | No |

## Questions

- **Targets (10, versions 10 and 11):** `hbm.backend_headroom` (T64), `west.nd_magnet.exposure` (T53),
  `hbm_thin.wheel_blade.cover_months` (T57), `etch.headroom` (T26), `hbm_thin.wheel_blade.dom_share_end` (T58),
  `west.hw.power_electronics.essential` (T65), `etch.sic_ring.dom_share_end` (T59), `west.nd_magnet.supply_own` (T60),
  `hbm_thin.tau_D_rel` (T50), `realloc.tools.ramp_q` (T66); version 9's T61, T62 and T63, version 8's T45, T46, T47, T51, T54, T55 and T56, version 7's T42, T48, T49 and T52, version 6's
  T34, T30, T11, T35, T43, T44 and T40, version 5's T37, T38, T39 and T41, version 4's T22 and T31 to T33 and T36, version 3's T18, T19, T21, T27, T28,
  T29 and T12, its earlier T20 and T23 to T25, version 2's T2, T3, T8 and T13 to T17 and version 1's T1, T4-T7, T9 and T10 are
  retired, their ids not reused (T39 asked T25's parameter with T25's text; T49 asked T38's with T38's text, T52 T13's with T13's; T54 asks T11's with
  T11's).
  Each question states the quantity as the model uses it. The equipment module's questions sit under one scenario (the MATCH Act
  and allied follow-on from mid-2027). One of version 10's asks about China's response to the cut: T66, how many quarters it would
  take China to move whole tools from its other fabs into its AI lines, once the first moved tools produce, if it chose to. T57 asks
  the stock of HBM wheels and blades just before the controls and T64 China's HBM capacity against its AI-logic capacity in early
  2027, before the controls, and both say so; the others ask about China's capacity, tools and own supply without new controls
  (T26, T50, T58, T59). The West module's ask about magnets (T53, the share of new US AI data centres' cooling that runs on NdFeB
  magnets, wherever made; T60, the world's sintered NdFeB capacity over demand at the start of 2027) and data-centre power
  electronics (T65, the share of compute lost per share of GaN power stages missing, with silicon parts substituting).
- **Leg 2 (3, version 11):** T67 (`idle.logic.share`) and T68 (`idle.etch.share`), the unused share of the scanners' and of the
  etch and deposition tools' capacity on the non-AI lines of SMIC's advanced fabs and the Huawei-linked fabs at mid-2027, before
  the controls (not memory fabs: those rows are read by the logic groups only; review AR5); T69 (no row), the quarters before most
  of those idle tools produce AI chips once the controls take effect. In the equipment module.
- **Seeds (12):** values recorded in grade-A evidence that experts in the field could estimate but are unlikely to know exactly:
  ASML's 2025 China share and China staff; CanSemi's 2025 utilisation; Cambricon's 2025 unit sales; Hygon's H1 2026 revenue; China's
  intelligent computing capacity (mid-2025); China's 2025 server imports from Malaysia; China's 2024 gallium exports; China's 2025
  imports of dry-etch and CVD tools; Camtek's and Nova's 2025 China shares. Eight are in the targets' own field (tools, their
  suppliers, China's chipmakers), as the classical model requires for calibration to transfer. These are the equipment module's.
- **West module seeds (8, S13 to S20):** realised quantities in the West experts' fields, quoted from official records and filings
  captured with evkit: China's 2025 exports of rare-earth magnets (GACC); US 2025 imports of sintered NdFeB magnets (Census); the
  2025 average NdPr oxide price (USGS, from Argus); MP Materials' 2025 NdPr oxide output (10-K); US 2025 imports of 650 kVA-10 MVA
  liquid-dielectric transformers (Census); US utility-scale solar added in 2025 (EIA); US commercial-sector electricity sales in
  2025 (EIA); ERCOT's large-load interconnection queue on 26 March 2026 (ERCOT board). Four on magnets, four on data-centre power.

## Experts

- **Who:** 6 to 10 people with direct knowledge of semiconductor equipment service and supply in China: field-service and
  applications engineers (current or former) of ASML, Lam, TEL, AMAT, KLA, Besi, ASMPT or Hanmi; fab equipment and supply-chain
  managers; analysts who track Chinese toolmakers (NAURA, AMEC, Piotech, SMEE, Hwatsing) and their parts suppliers. At least one
  or two with HBM back-end knowledge (bonders and bond heads, wafer thinning and dicing tools and their consumables, back-end
  service; e.g. DISCO, Accretech and their distributors, and Chinese makers of wheels and blades) for T50, T57 and T58, and HBM
  capacity across the chain (CXMT, XMC, their packaging partners, or analysts of China's HBM build-up) for T64, one who knows
  etch-chamber consumables (SiC focus and edge rings: Lam or TEL field service, CoorsTek, Tokai Carbon, or Chinese ring makers) for
  T59, and one who has seen tools moved and requalified between Chinese fabs (fab equipment or installation managers) for T66 and
  T69, and one who knows SMIC's or the Huawei-linked fabs' line loading (fab operations or capacity planning, or an analyst of
  their utilisation) for T67 and T68. A mix of backgrounds
  and of views on China's capability, chosen before anyone's answers are seen.
- **West module (T53, T60, T65):** 3 to 5 people who know data-centre power supply (grid interconnection, transformers, on-site generation)
  and rare-earth magnet supply chains, scored on the module's own eight seeds (S13 to S20) and pooled separately from the equipment
  module. In versions 7 and 8 the module has one target, a magnet-and-cooling question (docs/hillclimb/readings/QV7.md, QV8.md; in
  version 8 the share of cooling on NdFeB magnets, T53, which data-centre cooling and motor engineers know better than magnet
  traders): data-centre cooling and magnet supply-chain experts fit it; the power experts and the four power seeds are not needed
  for it (D-HC-20). T53 is scored with the equal-weight decision maker until a cooling-equipment seed is written (D-HC-24). Version 9
  adds two magnet-market questions (T60, the world's spare capacity; T62, its growth), which the magnet supply-chain experts and the
  four magnet seeds fit well, and one on gallium (T61), which wants one person who knows minor-metal (gallium) supply and is scored
  with the equal-weight decision maker until a gallium seed is written in the West module (docs/hillclimb/readings/QV9.md).
  Version 10 retires T61 and T62 and adds one on data-centre power electronics (T65, how much compute AI servers lose when GaN power
  stages are short and silicon ones substitute), in the power experts' field broadly (power conversion inside the data centre) and
  calibrated on the four power seeds (S17 to S20); it wants one person who knows server power supplies and voltage regulators (a
  server or PSU maker's power engineer). The power seeds are needed again (docs/hillclimb/readings/QV10.md).
- **Declarations:** each expert declares employment, consulting and financial interests in the firms concerned; these are
  recorded with their code, not their name.
- **Anonymity:** answers are stored under codes (E1, E2, ...); names and the code key stay outside the repository.

## Procedure

1. **Briefing (30 minutes, recorded):** the purpose, the scenario, what a 5-50-95 percentile answer means, and two practice
   questions with feedback (not scored), so that every expert has seen how overconfidence is scored.
2. **Individual answers:** each expert answers their module's questions (22 for equipment, 11 for the West) alone, without
   looking anything up, in one sitting or in two within a week. Comments on assumptions are encouraged and kept.
3. **Check:** the facilitator checks that each answer is complete and increasing, and asks about answers outside the physical range
   (a share above 1), without discussing the substance.
4. **Scoring:** per module, `python -m pipeline.validation.elicitation_package collect <folder> --module M` then
   `python -m pipeline.validation.cooke --module M` (M = equipment or west; each module's experts on its own seeds only).
   Calibration (how often the seed answers fall in each inter-quantile bin, against 5/45/45/5%), information (against a uniform
   background on each question's intrinsic range, log scale where marked), weights C x I above the cutoff alpha that maximises the
   decision maker's own score; the equal-weight decision maker beside it.
5. **Validation of the weights:** the performance-weighted decision maker is kept only if it beats the equal-weight one out of
   sample: cross-validated on the seeds (fit the weights on a subset of seeds, score on the rest; Colson and Cooke 2017).
6. **Feedback:** experts see their own scores and the decision maker's answers, and may comment; answers are not revised after
   the seed answers are shown.

## How results enter the model

Not automatically. Each target's decision-maker quantiles (5/50/95) become a proposed range for its parameter, with the experts'
answers ingested as evidence rows (`pipeline/evidence/ingest.py`; source kind `expert elicitation`, grade by the decision maker's
calibration score). Adopting a range is a change of judgement: under Quinn's rules a range narrows only on a primary source or two
independent secondary ones, and the analysis plan logs the change as a deviation before any re-run. A range the elicitation
widens can be adopted under the same rule.

## Costs and timing

About 2 hours per expert (briefing plus answers) and a week of calendar time. The scoring runs in seconds. The forecasts in
`validation/forecasts.yaml` resolve from June 2027 and give an independent check on the model's near-term calibration.
