# Block BR: pre-registration of the import-response backtest

**What was done.** The import-response backtest was designed and pre-registered (docs/hillclimb/prereg/IMPORT_BACKTEST.md), and
deviation D202 (`results_seen_first: no`) was added. Nothing was run on data. No model code, parameter, evidence row or config was
changed.

## Blindness
- **Not opened:** trade_data/out, trade_data/clean, trade_data/raw*, raw/gacc, raw/trade, collection CU1, the A1/A3 ledger rows, any
  file of block CU, and any web page on China's imports of fab tools.
- **Evidence rows:** read only through filtered queries that excluded every row mentioning customs, Comtrade, GACC, 8486 or CU1. Only
  the rule-date rows were printed.
- **Parameters:** the values of `litho.M0` and the other M0 / N_W0 rows were not printed, since they may rest on customs data. Their
  names and units were.
- **Customs-derived figures seen by accident: none.** Section A of trade_data/HS_MAPPING.md, which the brief allows, does carry some.
  It states that Dutch lithography machines had monthly average unit values of $40-75M under 84862031 until mid-2023 and about
  $6-7M afterwards, and that 84869099 is 90-94% of 8486.90 by value. These are unit values and value shares, not counts of fab
  tools, and nothing in the design rests on them. The design keeps the two litho lines summed, which HS_MAPPING.md prescribes anyway.
- **Not consulted:** no recollection of import trends was used. Every threshold comes from the model's own draws and the bootstrap
  defined in the file.

## Why the design is what it is
- **The mechanisms are analytic, not rerun.** The model cannot be run on 2022-2025 dates. Its grid starts in 2027Q1; the SMIC replay
  covers SMIC's advanced lines and starts its cuts at step 0. The surge and pull-forward mechanisms are closed-form in four
  parameters, so their predictions are computed from the model's own formulas on the canonical 1,000 draws. A test checks the replica
  against china._groups and bchina.
- **Surge has a clean observable.** With the window fixed by the rule dates, the model's surge excess divided by window x pace is
  k - 1, whatever the window. The 2023 allied cluster is the only episode with a usable window before the first effect (announcement
  2023-03-08 / 03-31, effect 2023-07-23 / 09-01). The US rules of 2022 and 2024 and the Dutch rule of 2024 took effect at or within a
  day of announcement.
- **Pull-forward is confounded by cuts.** A decline in imports is predicted both by the run-off and by the default plus the later cuts,
  whose size per customs line is unknown. The exit is therefore one-sided: a draw whose run-off alone predicts less than the record's
  lower bound is inconsistent whatever the cuts did.
  - Growth after T0 fails the default's constant pace. Because every spec shares that pace, the pull-forward spec is then left
    inconclusive rather than ruled out.
  - The power implied by the prior makes a pull-forward exit unlikely. The file says so in advance.
- **Exits are conservative by conjunction; failures of the default are reported on the primary cell.**
  - An exit removes a veto from the gate, so it must hold in every cell: counts and values, both baselines (B12 guards against
    buying ahead in the baseline) and both windows (W1 avoids Japan's cut inside the window).
  - A failure of the default is reported on the primary cell and never hidden.
- **Some specs are declared untestable.** import_qual_arrival, import_qual_all and fix046_old act between a tool's arrival and its
  production, which customs data cannot see. no_imports concerns chips. All four stay in the gate whatever this test finds.
- **Circularity guard.** If block CU's derivations change any of the four mechanism rows using these same customs series, the test runs
  on the ranges registered here.

## Values computed (from the canonical draws only; no data)
Canonical sampler: params/ at 8bb7f60, configs/toy.yaml stochastic (seed 1, 1,000 draws, PERT).

| Prediction | 5% | Median | 95% |
|---|---|---|---|
| surge S = k - 1 | 0.114 | 0.391 | 0.788 |
| mechanisms_all S, B1 / W2 | 0.073 | 0.339 | 0.729 |
| mechanisms_all S, B12 / W2 | 0.025 | 0.299 | 0.683 |
| pullforward Q_A | -0.162 | -0.078 | -0.024 |
| pullforward Q_L | -0.248 | -0.133 | -0.042 |

## For the lead at merge
- **D202** is the next id after main's D201. The plan is unchanged (same SHA-256) and `python -m pipeline.plan check` passes.
- **The executing block (round 2)** gets IMPORT_BACKTEST.md as its brief. Its order of work: code and tests on synthetic data first,
  committed; then one read of the data.
- **Ingesting rule rows.** If anyone wants the end of the 2023 shipping licences or reports of a January 2023 allied agreement used,
  the rows must be ingested before the data are opened, and they feed secondaries only.
- **A RULED OUT verdict** needs its own deviation (citing D202) to remove the spec from phase6.specs and the plan's
  robustness_rule.specs.
