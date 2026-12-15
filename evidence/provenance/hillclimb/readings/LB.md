# LB: how drift rows on one channel combine, a drawn row with independent errors as its high end (2026-10-29)

Quinn, 2026-10-29: "just make the independent the high end, not separate variant". The finding is PAP2's mechanism finding 2: the
model adds each drift row's loss exponent D_i on a channel. On the channel's yield curve, Y = exp(-ln2 (Delta/D50)^beta), adding D
combines the rows' physical errors as an L-beta norm, (sum Delta_i^beta)^(1/beta). On the RSS overlay curve (beta 3.284) two equal
errors give 1.235x one error. Independent errors added in quadrature give 1.414x. Q2's handoff said to combine by RSS.

Files:
- Claims: `docs/hillclimb/rederive/LB/claims.csv`, 9 claims RLB-001..009. The ingest dry-run gives 9 valid, 0 errors and 1 warning
  (a unit the checker does not know).
- Proposals: `proposals.csv` (1 row). Verdicts: `verdicts.csv` and `claim_verdicts.csv`.
- Code: branch `hc-lb`. It adds `model.drift_combine` (default `drawn`), the variant `drift_combine_sum`, the row in
  `params/hillclimb_lb.csv`, the chain step "LB drift combine" and `tests/test_drift_combine.py`.

## The rule

`china.combine_rows` takes a curved channel's rows (overlay, focus, CD under `yield_map: curves`). For each row it takes the
increment since the lever's service cut, D_i. It returns

    D = (1 - w) x sum_i D_i + w x D_rss,   D_rss = ln2 (sum_i (D_i / ln2)^(2 / beta_ref))^(beta_ref / 2),

with w = `svc.drift_combine`. D_rss recovers each row's error, Delta_i = D50_ref (D_i / ln2)^(1/beta_ref). It takes their root sum
of squares and puts that back on the reference curve; D50 cancels. `on_curve` then maps D to each segment's curve as before.
- w = 0 is the rule before.
- w = 1 is independent errors.
- A "split" row (lens ageing, the wafer table) is one row on overlay and one on focus, at its shares.
- The set-up event row is one row on overlay, like the others.
- The rows are added in table order, the same in `bchina._groups`, which calls the same function.

Where it applies:
- **Curved channels only.** Uptime and the process tools' yield channel add D as before. They are independent loss mechanisms, and
  independent loss mechanisms multiply yields. Under `yield_map: node_x` (variant `node_x`) no channel is curved, and the row is read
  nowhere (tested).
- **The linear overlay curve** (variant `overlay_linear`: beta central 1.93, about 35% of its draws below 2). For beta below 2 the
  L-beta norm is already above the RSS, so w lowers the loss slightly. Two equal errors give 1.414x against 1.432x. The same holds in
  the default's draws whose reference beta is below 2. The curve rows are drawn triangular, which puts about 7% of draws below 2 for
  overlay, 8% for CD and under 1% for focus. The linear column's own premise is "a systematic error the fab cannot correct" (RLB-006).
  Under that premise errors from several rows would add in nm, above both. That is not modelled.
- **Fully correlated errors** (a linear sum in nm) would combine above RSS. Examples are errors with one cause and direction: the
  coupling rows' shared reference, or an unrestored set-up's offset. ASML adds "systematic errors that repeat each die" linearly
  (RLB-003). The row stops at independence, as the brief says, and its note says so.

## Evidence

| Claim | Source (grade) | What it states |
|---|---|---|
| RLB-001 | Numonyx/Cymer, SPIE 2010, Table 1 (B) | A litho cell's CDU total (3.05 / 2.78 / 2.30 nm) is the RSS of its five contributors to 0.001 nm. The L-beta norm at beta 3.28 would give 2.49 for Line A |
| RLB-002, 003 | ASML, IITC 2021 (A) | Overlay and global CDU are "added in quadrature as they represent independent random variables". Systematic errors that repeat each die are added linearly |
| RLB-004 | ASML, SPIE 2017 (A) | Global overlay and CDU errors are "seen as independent and therefore summed in a root sum square way". Overlay pools reticle, imaging and grid-matching sources |
| RLB-005, 006 | research/Q2/model_handoff.md (C) | "Subsystems on the same channel combine by RSS, matching the curves". What the RSS and linear columns mean |
| RLB-007, 008 | research/Q1/bracket.md (C, D) | Q1 read multiplied yields (adding D) as independence. Its totals are the direct sum of the rows, compared with whole-tool readings |
| RLB-009 | research/Q1/bracket.md (D) | A fleet that loses the OEM primaries drifts in common mode, and this largely cancels in layer-to-layer overlay inside one fab |

Already held: RPAP-012 (the laser row of the same Table 1), W1-167 and Q2-D-009 (derivations in quadrature), Q2-2-042 (EPE as the
RSS of its terms).

## The row (verified by Fable 5.1; see below)

| Row | Values | Basis |
|---|---|---|
| svc.drift_combine | 0 / 1 / 1 (accepted by the verifier) | Judgement; see below |

- **Low 0, the rule before.** It is right only if Q1's rows were sized so that their D add to a scanner total. That is how Q1
  reconciled its bottom-up sum with whole-tool readings (RLB-008), and how it read multiplied yields (RLB-007).
- **High 1, independent errors.** This is the convention of every budget in the record that combines contributors on one channel
  (RLB-001, 002, 004; W1-167, Q2-D-009). Q2, which built the curves, said so too (RLB-005).
- **Central 1, a judgement.** Nothing measures how an unserviced scanner's subsystem errors combine. The physics and two ASML papers
  put independent contributors in quadrature. The copula's premise is that rows of one mechanism move together (`drift_corr` 0.5,
  the `drift_common_factor` spec's reason). That premise is about the rows' rates, not the directions of their errors on the wafer,
  so it gives no reason to put the central below RSS. CONVENTIONS.md section 2's rule for a handoff's value against the rule in force
  gives the same 0 / 1 / 1. That rule takes the widen-only union of the two, with the handoff's central as the PERT mode.
- **The draw.** PERT with its mode at 1, which is Beta(5, 1) on [0, 1], mean 0.83.

## Identity and paths

- With `drift_combine: sum` (variant `drift_combine_sum`, w fixed at 0), every output is byte-identical to main's. This was checked
  on 8 draws per draw (baseline and M) and on 16 draws on both batch paths, the numba kernel and numpy (MATCH_NUMBA=0), with
  `full=True` and pickled outputs compared whole.
- With the row drawn, the kernel and numpy batch paths are byte-identical. Batch equals per draw at rtol 1e-9 (5,104 arrays over 8
  draws, and tests).
- Drawn at w = 0 equals the variant bit for bit (tested on the default, overlay_linear and curve_n3).
- The drift code is the only model code touched: `china.drift_weight` and `china.combine_rows` are new, and four lines change in each
  `drift()`/`kept()`. bchina_jit.py needs no change, because the drift is computed before the step loop and both batch paths read it.
  `model/sides.py` lists `drift_combine` as China-only.

## Tests and the toy run

- `tests/test_drift_combine.py` has 9 tests:
  - the config, the chains and the changes file;
  - the RSS identity on the curve, the 1.235 and 1.414 factors, and the sign below beta 2;
  - w = 0 against the variant, bit for bit;
  - the uncurved channels unchanged;
  - more loss at w = 1 where every beta exceeds 2;
  - batch against per draw on the default, drift_combine_sum and overlay_linear;
  - the kernel against the numpy path.
- Updated:
  - test_phase8b_chain: the step, and `drift_combine: sum` in the old settings;
  - test_phase8_stb and test_phase8b_svc: `drift_combine_sum` in the old-variant lists. These two reproduction tests still fail on
    main's block CC (KeyError on `nonfab.compliant.*` in the old runs' tables; `compliant_none` is not in their lists). That is not
    this block.
- **At central rows (w = 1)** the AI logic lines' channels change as follows:
  - Overlay has seven rows. D is 3.2-3.3x the sum, and the physical error is 1.43x: 4.9 to 7.0 nm at 16 quarters, net of the
    Chinese correction at central cover, with the set-up event row and the coupling term included.
  - Focus has six rows, at 3.2-3.3x the sum.
  - CD has three rows, at 1.9x.
- **The toy run** used 48 draws, M against TC, the lead slice's defaults and stock_def fu. It gives China's median delay at 16
  quarters:

  | Rule | Median delay at 16 q (months) | Mean (months) |
  |---|---|---|
  | Sum (rule before) | 7.88 | 8.70 |
  | Drawn (default) | 8.78 | 9.50 |
  | w fixed at 1 | 8.91 | 9.58 |

  - At 8 quarters it moves from 0.58 to 0.67 months.
  - Under stock_def all it moves from 8.42 to 9.05 at 16 quarters.
  - The AI subfleet's scanner fade loss at 8 quarters (median) rises from 13.6% to 19.5%.
  - The replication snapshot will change with the default on; the lead refreshes it with the build.
  - The SMIC backtest (configs/smic.yaml) does not carry the flag and stays at the sum rule, as it does for D256 and D259. Carrying
    it there is the lead's call. YMTC's backtest has no curved channel.

## Mechanism findings

1. **The size of the change grows with the number of rows on a channel.** n equal rows combine to n^(1/beta) under the sum and n^(1/2)
   under RSS. For overlay's seven rows that is 1.81x against 2.65x one error. So the rule matters more than PAP2's two-row example
   suggested: 3.3x in D at the centrals.
2. **The higher total stays inside the whole-tool readings.** Q1's net bottom-up was below CNAS's reading (0.09-0.30 a quarter). The
   toy's median scanner loss at 8 quarters, 13.6% to 19.5%, is about 0.018 to 0.027 a quarter as an exponent. That is within ASML's
   33%-reading (0.018-0.055) and below CNAS's, so the RSS rule moves the model toward the top-down readings, not past them.
3. **Correlated errors are the open side.** The coupling term (R2) is one reference chain weakening for five rows. Their extra errors
   share a cause, and on a single tool they would add above RSS. Across tools anchored to one fab reference they drift in common mode,
   which Q1 reads as largely cancelling in layer-to-layer overlay (RLB-009). Nothing in the record splits the two.

## What the record does not state

- Any measured combination of subsystem drift on an unserviced scanner: overlay, focus or CD by subsystem over quarters, with the
  total.
- Whether Q1's per-row yield values are each subsystem's effect alone (RSS applies) or shares of a tool total (the sum applies).
- What would settle it: overlay and focus monitor logs decomposed by fingerprint (grid, intrafield, reticle, alignment) on tools
  after OEM service ended, with the product total; or Q1's experts asked how they sized the rows.

## Verifier (Fable 5.1, 2026-10-29)

Files: `claim_verdicts.csv` (9 claims: 9 accept) and `verdicts.csv` (1 proposal: accept 0 / 1 / 1). The ingest dry-run gives 0 errors.
The verifier reproduced the arithmetic (RLB-001's RSS 3.0506 / 2.7805 / 2.2992; 1.235, 1.414, 1.432; the beta-below-2 shares 7.3%,
35.1%, 0.3%, 8.5%; Beta(5, 1), mean 0.833) and checked the code against the reason text. On the central: the record's only
statements on how contributors on one channel combine are quadrature for independent terms, and the model already reads every D on a
curved channel as an nm error, so RSS is the coherent rule. An interior central would need evidence that the rows are partly
yield-unit-calibrated, and none is in the record. Cautions (not blocking):
1. The set-up row is RSS-ed with the others. An unrestored set-up offset is systematic and would add linearly; this is named as not
   modelled.
2. bchina_jit.py has no drift code, so it needed no change.
