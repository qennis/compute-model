# Hill-climb round 1, block CA: C-A's own ally rows (D-HC-02)

Implements docs/hillclimb/DECISIONS.md D-HC-02 (phase 8b question CERT 2). Deviations D203 (model structure) and D204 (robustness
set). No FIX entry: this is a change to a scenario's definition, not a bug.

## What changed and why

Q8 files C-A as "the ally's own controls only", on the broad reading of "same practical effect" (counsel Q1). The phase 8b prompt
(item 2.4) reports C-A beside C-B-fast as a bounding scenario. As phase 8b built it, C-A read the certified mirror rows
(`ally.leakage.NL` 0.1 / 0.45 / 0.9, `.JP` 0.2 / 0.6 / 1.0, KR and SG `ally.leakage.KR` 0.45 / 0.7 / 0.9, all running off with
`ally.leakage.decay_q` 0.5 / 2 / 20 q). Those rows describe a mirror of the US rules with a policy of denial. So C-A cut about as hard
as C-B-fast and bounded nothing. On the broad reading, an ally can be certified while keeping its present case-by-case licensing with
no denial policy. B17 has the record for that regime, so C-A now gets rows of its own.

- **`model.ca_layer`** (configs/toy.yaml `model:`; model/cert.py). `own` is the new default and `mirror` is the variant `ca_mirror`
  (the rule before). Under `own`, `cert.apply` rewrites each switched allied lever's keys under C-A:
  `leak:<L>` reads `cert.CA_LEAK[L]` (`ally.leakage_ca.NL` for NL, KR and SG; `ally.leakage_ca.JP` for JP), and `leak_decay_q:<L>` is
  None (no run-off). Under `mirror`, or a config without the key (configs written before the setting), C-A's keys are what phase 8b
  wrote. No other scenario reads the setting (tested). The ally lens (`imposed:<L>`, `cert_fixed`) keeps its own route as before.
- **A new scenario key, `leak_decay_q:<lever>`**, is a lever's own run-off time constant, used in place of the scenario-wide
  `leak_decay_q`. None means no run-off: the model's existing "none" is a time constant of 1e9 quarters. It is implemented in both
  `china.simulate` (`bite`) and `bchina` (`bite`) in the same expression. The scenario-wide key could not express "no run-off for this
  lever only", because the mirror family's `leak_decay_q` reaches every lever.
- **KR and SG follow NL.** That is the brief's choice and the model's existing rule (`cert_scenario` `rest: as_NL`). The record holds
  no Korean or Singaporean licensing regime. Present Korean and Singaporean practice on the HBM bonders is closer to no control at all
  (leakage 1.0), which the NL row's high end reaches.
- **The ally copula group.** `stochastic.common.ally` gains `ally.leakage_ca.*` with sign `up`, as the mirror rows are in it (B17-026:
  a longer window goes with more leakage). The sampler keys one stream per parameter by name, so adding rows leaves every other draw
  unchanged.

## The rows (evidence and derivations route)

Both rows are new (params/china_hillclimb_ca.csv, block `hillclimb_ca`), so there was no prior range to widen. Both are derived with
`covers_evidence`, which checks that every cited number appears in its row and lies inside the range.

| Row | low / central / high | Grade | Evidence | How |
|---|---|---|---|---|
| `ally.leakage_ca.NL` | 0.8 / 0.9 / 1.0 | B | B17-029 (A): Dutch-origin litho into China, 4 q after the 7 Sep 2024 licence requirement / 4 q before = 0.88 (0.85-1.0). B17-030 (A): quarters 5-8, 0.92 (0.86-1.0). B17-031 (B): servicing licensed case by case, no refusal known, 1.0 (0.8-1.0) | The lever's leakage is one share for goods and servicing alike, so the range covers all three rows. The central is the midpoint of the two goods measures (0.88, 0.92), not pulled up to servicing's 1.0, because the goods cut carries most of the lever. This is the decision's "0.88-0.9". |
| `ally.leakage_ca.JP` | 0.2 / 0.9 / 1.0 | C | B17-032 (C): Japan-origin 8486.20 into China ran 1.5x its pre-control level after the 2023 controls; 0.2 / 0.9 / 1.0. B17-033 (B): no Japanese servicing rule, 0.9-1.0. EVK32-Q7-B-056 (B): Japan's 23 SME items need individual licences for China (case by case, not a ban). W2-157 (A): METI requires no licence for the minimum technology to install, operate, maintain and repair exported goods | Japan's equivalent on record. Its present regime is already individual licensing, so B17-032 measures C-A's quantity for Japan. B17-032's own range and central are kept (no narrowing on grade-C evidence, no invented precision). They cover B17-033. |

- **No run-off.** B17-034 (C) says that under a licence regime the leakage showed no run-off in 8 quarters (its high end of 12 is
  "beyond horizon of evidence"), and servicing showed none in 12 or more quarters. The record supports no run-off, so none is used,
  not a long time constant.
- **Quotes.** B17's rows are legacy sourcing rows with no `quote` field: their numbers sit in `value_text` and `notes`, which
  `covers_evidence` checks. EVK32-Q7-B-056 and W2-157 have quotes ("Most of about 160 countries are not covered by a general licence and
  need individual licences. China is included."; METI's Q&A on minimum technology, in Japanese). I ingested no new evidence. Every row
  this block reads is already on record.

## Values before and after (what C-A reads)

| Lever | Before (C-A = mirror rows) | After (C-A own) |
|---|---|---|
| NL | `ally.leakage.NL` 0.1 / 0.45 / 0.9, run-off `ally.leakage.decay_q` 0.5 / 2 / 20 q | `ally.leakage_ca.NL` 0.8 / 0.9 / 1.0, no run-off |
| JP | `ally.leakage.JP` 0.2 / 0.6 / 1.0, same run-off | `ally.leakage_ca.JP` 0.2 / 0.9 / 1.0, no run-off |
| KR, SG | `ally.leakage.KR` 0.45 / 0.7 / 0.9, same run-off | `ally.leakage_ca.NL`, no run-off |

Unchanged: C-A's timing (`ally.cert_q`), the absent backstop and reimposition, the fold's slip, the servicing reach's own-law column
(block SVC: the reach is the law's coverage, the leakage is the licensing practice on what it covers), and every other scenario. The
default certification scenario stays C-B-fast, so the default runs do not move.

## Size (a scratchpad check, not cited)

200 draws (seed 7), lead slice (setup_p central, smic_op defect), pair M / TC (hold, no reallocation), relative delay on installed
compute in months, median (5th-95th percentile):

| Quarter | C-B-fast (default) | C-A own (new) | C-A mirror (before) |
|---|---|---|---|
| 8 | 1.35 (-1.63 to 4.79) | 0.33 (-3.19 to 1.52) | 1.21 (-1.72 to 5.57) |
| 16 | 10.07 (2.13 to 16.56) | 1.75 (-2.93 to 6.04) | 9.14 (1.30 to 15.76) |
| 28 | 29.55 (13.58 to 45.08) | 5.24 (-0.18 to 15.44) | 26.21 (12.33 to 40.41) |

C-A is now the weaker bound. At 16 quarters it is close to C-none (block CERT's check put C-none at 1.3 months). An allied layer that
lets 0.8-1.0 of the flow through, and never runs off, adds little to the US-tool layer. The canonical run gives the cited numbers.

## Tests

- tests/test_cert.py:
  - `test_ca_layer_keys`: the keys under own, mirror and a config with no key; the other scenarios do not read the setting; the ally
    lens is kept.
  - `test_ca_mirror_reproduces_the_rule_before`: `ca_mirror` equals the `cert_CA` spec as it was, bit for bit, and the default is
    untouched by the setting.
  - `test_ca_own_is_the_mirror_route_with_its_rows_and_no_run_off`: own equals mirror with the rows set to C-A's values and a 1e9
    time constant, and the decay row moves nothing under own.
  - `test_ca_own_lets_more_through_than_c_b_fast`: with C-A's controls and C-B's rule at the same date, installed compute under C-A is
    never below C-B-fast or the mirror C-A, and above both somewhere.
  - `test_c_a_has_no_backstop` now runs under `ca_mirror`, the rows phase 8's rule reads, which its equality needs.
- tests/test_batch_china.py: the fast subset adds `robustness cert_CA min` and `robustness cert_CA_mirror min`, and the edge draws run
  `cert_CA`. Per-draw equals batch bit for bit. The default's batch checks already carry the cert_report's `~C-A` texts under own.

## For the lead at merge

- Deviation ids used: **D203, D204** (renumbered at the merge: block BR took D202). D204 carries the plan's new SHA-256
  (`68b658b7...`). If another block also changes `analysis_plan.yaml`, recompute it after the merge.
- configs/toy.yaml edits are local: `model.ca_layer` after `kr_sg_imposed`; the variants `ca_mirror`, `cert_CA_mirror` after
  `kr_sg_imposed_jp`; `ally.leakage_ca.*` in `stochastic.common.ally.up`; `cert_CA_mirror` at the end of `phase6.specs` (and of the
  plan's `robustness_rule.specs`).
- **Chain:** the chain tests require every row that differs from a reference run to belong to a step. So the two new rows are listed
  under the phase 8b step `certification` in configs/phase8b_changes.yaml, with a comment. That step's scenario is the one they
  belong to. They change none of that chain's numbers: its pairs run the default (C-B-fast) or `cert_legacy`, and its variants carry no
  `ca_layer` key, so they read the mirror rows. If the hill-climb gets a chain of its own, move them to a step "C-A's own rows" (rows
  `ally.leakage_ca.NL`, `.JP`, the setting `ca_layer`). That step moves only C-A rows (cert_report's C-A texts, the cert_CA spec).
- **Snapshots:** no snapshot run was made. Only C-A outputs change (headline_table5 / headline_grid6 rows with cert C-A, and the
  ROBUSTNESS rows of spec cert_CA). A snapshot failure confined to those rows is expected.
- docs/phase8b/questions/CERT.yaml question 2 is marked `status: decided` with a `decided:` text. docs/phase8b/questions.yaml (the merged
  file) is generated by `pipeline.reports.phase8b_status`, so regenerate it if the status report is rebuilt.
- docs/assumption_register.csv and docs/ASSUMPTION_REGISTER.md are generated outside `derivations.generate`, so I did not regenerate
  them. They gain the two rows when they are next rebuilt.
