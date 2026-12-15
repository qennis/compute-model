# Hill-climb round 2, block RS: allied leakage under denial runs off as a step after a grandfather window (D-HC-13)

Decision D-HC-13 (docs/hillclimb/DECISIONS.md), on campaign c6-allies' record. Deviations D215 (the structure: model.leak_runoff) and
D216 (the variant leak_runoff_exponential in the robustness set), numbered after main's D213 when main was merged into the branch. No FIX entry: nothing was a bug. The new row goes through its
derivation (CONVENTIONS.md section 2).

## 1. The evidence (collection RS1, evidence/hillclimb/rs1_claims.csv)

Six claims, ingested with `pipeline.evidence.ingest --collection RS1` from the main checkout's evkit store. Every row names its
capture; ingest located every quote in its capture, and `pipeline.evidence.quote_check` finds all six (three exact, three normalised).

| id | what | source (capture) | grade |
|---|---|---|---|
| RS1-001 | the Dutch measure on NXT:2000i and later in effect 1 Sep 2023: time 0 of the window | ASML 20-F FY2023 (C-1fc58b10e00dab49) | A |
| RS1-002 | from 1 Jan 2024 ASML delivers only systems the measure does not cover: the window is 122 days, 1.34 quarters | same | A |
| RS1-003 | a licence for 2023 shipments of NXT:2050i/2100i partially revoked "recently" (statement of 1 Jan 2024; the 20-F: "at the end of 2023"), a small number of customers: their window closed early, but no earlier than December (1.0 to 1.34 quarters) | ASML statement, Wayback id_ copy (C-10950e14d44ebead) | A |
| RS1-004 | PRC orders of NXT:2100i and 2050i "dropped to zero due to export restrictions" in 2024, NXT:1980i nearly tripled | House Select Committee, Selling the Forges of the Future, p. 28 (C-106460ea05374484) | A |
| RS1-005 | 2023 imports of the class by Chinese fabs: 6 NXT:2100i + 16 NXT:2050i = 22 | CTS live page, Appendix E (C-9e39e2cd14e1a2ae) | B |
| RS1-006 | the shared cause: the class's China-wide restrictions took effect in January 2024 (CTS) | same | B |

Readings and choices:

- **The Select Committee is preferred** for the zero after the window (c6's blind verifier). Its Table 7 (FY2021-FY2024 by model) and
  the sentence that the Netherlands "does not appear to have approved any licenses for the NXT:2000i, NXT:2050i, and NXT:2100i since
  2023" are on p. 29, an image with no text layer: I read them from the rendered page (2050i + 2100i about 4 in FY2022, about 22 in
  FY2023, 0 in FY2024) and recorded them in RS1-004's notes, not as quotes. The committee's counts are "to China"; CTS's restriction to
  Chinese-owned fabs is its own estimate.
- **CTS's Table 38.** The live CTS page lacks the table's rows; c6's manual capture of the project's text copy (C-28b2a3390d39cee1,
  URL `match:research/Q3/work/CTS_DUV_2026.txt`) has them, but ingest cannot take a capture without a URL ("a claim with an evkit
  capture needs the URL it was captured from"). Rather than change the ingest machinery inside this block, RS1-005 quotes the live
  page's sentence on the 2023 counts and records the table's 2021, 2022 and 2024 counts in its notes with the manual capture's id. A
  manual capture route in ingest (a `match:` URL) would be a machinery change of its own; I list it for the lead.
- **A correction to the record.** D-HC-13 and c6's note give the class as "6 in 2022". Table 38 gives 4 in 2022 (NXT:2050i 4,
  NXT:2100i 0); 6 is the 2021-2022 total or the 2023 NXT:2100i count. 2023 (22) and 2024 (0) stand. RS1-005 and the derivation's reason
  say so. DECISIONS.md is the lead's file: I have not edited it.
- **The shared cause** (c6's blind verifier). CTS dates China-wide restrictions on the class to January 2024 (the US rules), and reads
  three NXT:2050i at SMIC in 2024 as imported in late 2023 because the Dutch government "reportedly began denying licenses for NXT:2050i
  beginning January 2024". So the window's end on 1 January 2024 is a joint date of the Dutch licences' term and the US rules, and the
  zero after it cannot be credited to the Dutch measure alone. The step rests on the window's end date; the zero is confounded and
  carries no weight in the derivation. It informs the high end (below).
- The 2023 units are not split around 1 September 2023, so the record does not give the window's start share (ally.leakage.NL is
  unchanged; c6 found no packet for it).

## 2. The derivation: ally.leakage.window_q 1.0 | 1.3 | 4 quarters (new row, grade B)

`covers_evidence` on RS1-001 to RS1-006, covering RS1-002's 1.34, RS1-003's 1.0 and 1.34 and RS1-006's 1.34
(params/china_hillclimb_rs.csv; block hillclimb_rs; unit quarters).

- **Central 1.3**: the dates (1 Sep 2023 to 1 Jan 2024, 1.34 quarters), rounded to D-HC-13's figure.
- **Low 1.0**: the early revocations closed some customers' windows before the end, but "at the end of 2023", no earlier than December
  (3 months, 1.0 quarters). The record does not support a lower end.
- **High 4**: the window's end is a joint date with the US rules (RS1-006), so a measure without a US backstop may grandfather longer;
  the 2023 licences covered a calendar year of shipments, so a window can run up to four quarters where a measure takes effect at the
  start of a licence year. High over low is 4, the width rule's ratio for a new row resting on one episode. No precision is invented
  between these: the draw is PERT on 1.0 | 1.3 | 4.
- **Grade B**: the dates are A, but the high end rests on RS1-006 (B) and reasoning; pipeline.derivations.grades gives B (the weakest
  row a bounding cites).
- **Correlation**: the row joins the copula group `ally` as `up`, beside ally.leakage.decay_q (a longer window, like a slower decay,
  lets more through). Draws are keyed by row name, so no other row's draws move.
- `pipeline.derivations.generate --write`: 1,258 derivations (after the merge of main), all reproduce; parameter-table version
  2f8353983c9b. ally.leakage.decay_q (0.5 | 2 | 20, grade C) is unchanged; its note now says it is read only by the variant.

## 3. The model

- `model.leak_runoff` (configs/toy.yaml): **step** (default) | **exponential** (variant `leak_runoff_exponential`, the rule before).
  The code default for a config without the key is exponential, so the backtest configs are untouched.
- **step** (china.simulate `bite`, bchina `_Cuts.bite`): `1 - leak x clip((window - since) / dt, 0, 1)`. `since` is the existing clock
  (quarters since the lever's start, or since a US reimposition). The step in which the window ends lets through the share of the step
  inside it, so the integrated leakage is window x leak at any step length and a drawn window moves the result smoothly. The imposed
  leakage (leak + leak_extra x (1 - leak)) runs off the same way, as before.
- The scenario key `leak_window_q` (`ally.leakage.window_q`) is added to the three base M scenarios (phase 4, 5 and 6 blocks; every M
  family member inherits it); `leak_window_q:<lever>` overrides it per lever; None, or no key, means no run-off (as `leak_decay_q`).
- **C-A own** (model/cert.py) sets `leak_window_q:L` to None beside `leak_decay_q:L`: no run-off under either rule. Under step, "no
  run-off" is exactly a factor 1, where the exponential's "none" is exp(-t / 1e9): C-A's outputs move by at most 3e-9 relative (6 draws).
- **Chain attribution**, as blocks HG, TD and GR did: `*dhc13_old` (`leak_runoff: exponential`) is added to every chain7_*, chain8_*
  and chain8b_* variant (21); chain8b_fix050 (FIX-050 and D-HC-12's steps) carries it beside GR's `*gr_old`; a new variant chain8b_gr
  (`{leak_runoff: exponential}`: GR's import rate applied, D-HC-13 at its old rule) runs the import rate and D-HC-15 steps, which ran
  on the default model before; a new last step D-HC-13 on the default model; configs/phase8b_changes.yaml
  `D-HC-13: [ally.leakage.window_q]`. Phase 8b's chain: ... FIX-050, D-HC-12, import rate, D-HC-15, D-HC-13.
- **Robustness set**: leak_runoff_exponential in phase6.specs and the plan's robustness_rule.specs (new plan SHA b66f82f7...);
  validation/robustness/spec_classes.csv regenerated (the variant classed "superseded on evidence", D215).

## 4. Before and after (computed after the code, tests and deviations were written)

**The exponential variant reproduces the rule before exactly**: per-draw china.simulate on 6 sampled draws (seed 5) for M, M-full-fold,
S4281, M~C-A and M-fold~C-B-partial, main at the merge (7539f0c) against this branch's leak_runoff_exponential: 30 of 30
installed-compute paths identical bit for bit (and the same before the merge, against 834b6ba).

**The bite on NL's tools** (bchina._Cuts, M at the default certification C-B-fast: the imposed leakage applies; the bite times the
window, by quarter since the US cut):

| draw | leak NL, imposed extra, window, decay | q0 | q1 | q2 | q3 | q4 | q6 | q8 | q11 |
|---|---|---|---|---|---|---|---|---|---|
| central | 0.45, 0.3, 1.3, 2 | step 0 / exp 0 | 0.385 / 0.385 | 0.816 / 0.627 | 1 / 0.774 | 1 / 0.863 | 1 / 0.950 | 1 / 0.981 | 1 / 0.996 |
| draw 0 | 0.351, 0.216, 1.57, 3.35 | 0 / 0 | 0.509 / 0.509 | 0.718 / 0.636 | 1 / 0.730 | 1 / 0.799 | 1 / 0.889 | 1 / 0.939 | 1 / 0.975 |
| draw 1 | 0.423, 0.328, 1.68, 6.34 | 0 / 0 | 0 / 0 | 0.388 / 0.388 | 0.581 / 0.477 | 1 / 0.553 | 1 / 0.674 | 1 / 0.762 | 1 / 0.852 |
| draw 2 | 0.597, 0.036, 1.81, 5.46 | 0 / 0 | 0 / 0 | 0.389 / 0.389 | 0.505 / 0.491 | 1 / 0.576 | 1 / 0.706 | 1 / 0.796 | 1 / 0.882 |
| draw 3 | 0.392, 0.596, 2.31, 8.03 | 0 / 0 | 0.246 / 0.246 | 0.246 / 0.334 | 0.769 / 0.412 | 1 / 0.481 | 1 / 0.595 | 1 / 0.685 | 1 / 0.783 |

(Draws 0-3: `sample(table, 4, 5)` under the default sampling; quarter 0 is before the (c)(3) rule binds; NL's lever starts at q1 or q2.)
The two rules agree at the lever's start; the step bites fully from the window's end, where the exponential with the drawn decay
(central 2, up to 20) still lets 2% to 25% through two years on. In draw 3 the step bites less than the exponential in its second
quarter (the window, 2.31, is still open), then more.

**Installed compute** (per-draw, the same 6 draws, after the merge of main; relative difference, step against the rule before):
at the 20th quarter of the grid M is lower by 0.2% to 14% (largest anywhere 15%), M-full-fold by 0 to 1.4% (largest 6.4%),
M-fold~C-B-partial by 0.1% to 9.3% (largest 14%); S4281 unchanged (no allied leakage); M~C-A unchanged to 3e-9. The canonical run, its headline and the chain's D-HC-13 step are the lead's.

## 5. Tests

- tests/test_leak_runoff.py (new, 11 tests): the switch, variant, robustness set, chains, the row and the scenario keys; under step the
  bite is 1 - leak while the window is open, 1 after it, the boundary step's share in between, and the decay row is not read (windows 0,
  0.5, 1, 1.3, 2, 4); under exponential the bite is 1 - leak x exp(-t / decay) exactly and the window row is not read; per-draw limits on
  M (window 0 = no leakage exactly; a window past the horizon = no decay; the two rules differ at the centrals).
- tests/test_batch_china.py: "robustness leak_runoff_exponential min" added to FAST; the default specs now run step. Per-draw == batch
  bit for bit: 54 passed.
- tests/test_cert.py: C-A own against ca_mirror under both rules (the mirror's window at 1e9 under step), and neither the decay nor
  the window row moves C-A own.
- tests/test_fix050.py, tests/test_phase8b_chain.py, tests/test_import_rate.py: the chain's variants chain8b_fix050 and chain8b_gr
  and the step D-HC-13 (GR's import rate step now on chain8b_gr, not the last).
- tests/test_phase7_q7.py: the KR mirror test's "no run-off" now sets the window row to 1e12 beside the decay row.
- Full run `pytest -m "not snapshot and not slow" -n 4` after the merge of main: 737 passed, 10 skipped, none failed.
- Snapshot: tests/test_snapshots.py::test_small_replication_matches_its_snapshot fails (largest difference 28.3), and fails by the same
  28.3 with leak_runoff set to exponential, so the difference is main's (the snapshot predates the round's parameter and structure
  changes), not this block's. The lead updates it after the canonical run.
- `pipeline.checks --only lint types secrets raw params plan`: all passed. ruff clean on every changed file.

## 6. What the lead must do at merge

- Deviation ids D215 and D216 (main's highest at the merge was D213): renumber on conflict, in deviations.yaml, the comments in
  configs/toy.yaml, model/china.py, configs/phase8b_changes.yaml, the plan, the two parameter notes (regenerate) and spec_classes.csv
  (`python -m pipeline.validation.spec_classes --write`).
- configs/toy.yaml: the chain lines carry `*dhc13_old`; a block merged beside this one that adds its own `*..._old` anchor to the same
  lines conflicts textually only. Any later structural step goes after D-HC-13, with D-HC-13's step moved onto a variant that holds
  the later rule at its old value (as chain8b_gr does for D-HC-13 now).
- Run the canonical run and the phase 8b chain (its D-HC-13 step); rebuild the evidence database (the parquet files were left to the
  lead: build_db needs build/parameters.csv); update the replication snapshot.
- D-HC-13's "6 in 2022" should read 4 (or "6 in 2021-2022") in DECISIONS.md.
- Optional machinery: ingest cannot take a manual evkit capture (no URL), which kept CTS Table 38's rows to notes.
