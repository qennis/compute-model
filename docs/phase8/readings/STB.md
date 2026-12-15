# Phase 8, block STB: readings (Quinn's answers Q18-Q21)

Deviations D180-D184 (analysis_plan/deviations.yaml); tests tests/test_phase8_stb.py.

- **Q18 (adopt Q4-P03 and Q4-P07 as a variant `stock_in_china`).** Flag `model.stock_scope` (`with_offshore`, the default, | `in_china`).
  "In China only" is read as the handoff's rows say: without the offshore rented stock. So the variant reads the in-China starting
  stock and also leaves out compute rented abroad from then on (no leased starting pool, no rented stream); otherwise the stock
  would start without offshore compute and then gain it, which is neither reading. The other non-fab streams (licensed, smuggled,
  stockpile) are chips in China and stay. Why: the phase-7 deferral reason ("no structure reads a stock without the offshore
  rented stock") names exactly this structure.
- **Q18, thresholds.** The handoff gives the in-China frontier-usable reading at N = 2k only (Q4-P07), so `stock_in_china` runs at
  `fu_threshold` T2k and raises an error at T1k or T10k rather than inventing a row. Under `stock_all` it reads Q4-P03.
- **Q18, the age span.** The span of ages over which the starting stock was acquired stays `conv.N_Z0_quarters` (phase 7 read that
  row as definition-independent for this purpose); under `fu` the scattered pool starts from the in-China all-chips row less the
  in-China FU stock.
- **Q18, census.** The census correction of Q4-D-001 (Q4-D-001-c1: the offshore high 1.91M, not 2.34M) bears on the offshore stock
  only, which both new rows leave out, so their values are the handoff's (7 | 12 | 22, 3 | 6 | 13). The rows are new, which the
  range rule allows.
- **Q18, the robustness set.** Phase 7 put the stock-definition variants (stock_all, fu_1k, fu_10k) in the robustness set, so
  `stock_in_china` joins it (D184).
- **Q19 (count every group fractionally).** Implemented as `model.integer_tools: false` (the one switch that floors every group);
  the phase-7 rule is the variant `whole_tools_logic` and the phase-6 rule `hbm_whole_tools`, which now also sets integer_tools true
  so that its name keeps its meaning. Neither joins the robustness set, as phase 7 judged for the HBM groups (an artefact of
  rounding). The backtest configs keep their own model blocks (smic.yaml is already fractional; ymtc.yaml and lightsrc.yaml floor):
  whether the backtests carry the change is Q8's (another block), not changed here.
- **Q20 (KR and SG in the fold, M-fold-p4 and S4281).** Applied in the live scenario block (`phase6.allied`), where M carries the
  KR and SG keys; the phase-2, -4 and -5 blocks have no KR or SG lever and are left alone. "Consistently with NL and JP in each":
  M-fold slips KR and SG certification by `fold.cert_extra_q` (and so does every scenario based on M-fold); M-fold-p4 relieves
  `US,NL,JP,KR,SG`; S4281 adopts KR and SG on the aligned rows NL and JP use (`scenario.eff.aligned`,
  `scenario.service_denial.aligned`, lag `scenario.waiver_q`). The allies-following and solo easings are not extended: they read
  per-ally rows (allyfold.NL.*, allyfold.JP.*) that KR and SG lack, and the answer names only the three scenarios.
- **Q20, the old rule as a variant.** Scenario keys are config, so the old rule is a model flag (`kr_sg_scenarios: mirror`, variant
  `kr_sg_mirror_only`) under which `china.simulate` drops exactly the added keys (S4281 is marked `hbm_kr_sg: extend` so all its KR
  and SG keys go). Each scenario is then its phase-7 self exactly (tested, and the phase-7 run is reproduced under `stb_old`).
- **Q20, an inert slip.** Under the default `late_cert: deadline` an ally's cut runs from the deadline at the imposed leakage until
  certification, then at the certified leakage. KR and SG have no imposed-extra row (Q7 proposed none; phase 7 read none), so
  their two leakages are equal and the fold's certification slip changes nothing for them under the default; it acts under
  `late_cert` none or imposed. Implemented as answered; the imposed-extra row is listed as a question.
- **Q21 (US and Japanese bonders' heads follow their vendors).** Flag `model.bond_head_vendors` (`all`, the default; `kr_sg`, variant
  `bond_head_kr_sg`). Read within the `hbm_kr_sg` structure, where the bond head is split by vendor: under `hbm_kr_sg_off` the bond
  head stays the phase-6 single part, so that variant still names the phase-6 rule. With the US and Japanese shares at 0 the
  default is the phase-7 rule exactly.
- **Old settings together.** The variant `stb_old` puts all three changed defaults back (integer_tools true, kr_sg_scenarios mirror,
  bond_head_vendors kr_sg); with it and the phase-7 run's parameter table the phase-7 canonical run (p6-2c20f5afd7eb) is reproduced
  draw for draw on the pairs the block touches. The phase-7 chain's settings (q7_old, chain7_q7) gained the same old values.
