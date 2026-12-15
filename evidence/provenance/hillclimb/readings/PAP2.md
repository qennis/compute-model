# PAP2: the papers' mechanism findings, and three derived texts (2026-10-28)

Block PAP2 settled block PAP's three mechanism findings: coupling growth, lens heating on CD, and lens ageing on pulses. It also read
the three documents that pypdf could not read and that now exist as derived text. Claims are in
`docs/hillclimb/rederive/PAP2/claims.csv` (RPAP2-001..013). The ingest dry-run gives 13 valid, 0 errors and 6 unit warnings (units kept as text).
Proposals are in `docs/hillclimb/rederive/PAP2/proposals.csv`: 11 rows, all keep, no value changes. Each proposal's reason is the current
derivations.csv text with a PAP2 segment appended. Its evidence ids are the current ones plus the new ones, and its args are unchanged.

The figures below were computed by hand from the params centrals and the code's formulas. No model was run. Curves follow the pairing rule
the PAP verifier set:
- a linear nm difference goes on the linear curve (`curve.n2.overlay_lin_defect.d50` 2.085 nm, `curve.n2.overlay_lin.beta` 1.931);
- a quadrature component goes on the RSS curve (`curve.n2.overlay_rss_defect.d50` 3.77 nm, `curve.n2.overlay_rss.beta` 3.284);
- focus uses 65.07 nm and 3.559.

D = ln2 (Delta/D50)^beta. The script is in the session scratchpad and is not in the repo.

## Task 1: coupling growth. Conclusion: no change

**Double counting: none.**
- TSMC's loop-off statistics leave out "unexpected flyers, which are, for example, the sudden jump in the trend" (RPAP2-001, A). The one
  step in their scanner B series is put down to an intervention (RPAP2-002, A). So the 4 -> 5 nm trend that coupling.U rests on
  (RPAP-014/015) is drift with the steps taken out.
- In the code the coupling term is `U x (row central / five centrals' sum) x r x max(k_cut, 0)` (`model/china.py` and
  `model/bchina.py` `_groups` `drift()`). It is zero at the cut and has no step.
- Steps (Samsung's stage exchange RPAP-019, TSMC's intervention RPAP-018) enter only through `svc.scanner_q1.setup.*`, as
  lambda x -ln(1 - v p) a quarter (`setup_yield_rate`, D256).
- Samsung's offset after the exchange stayed flat over four weekly monitors. That is a per-event loss that persists, not a drift.

**Time shape in yield units, 4-16 quarters.**

The model's loop term adds D = U r t^2/2. The overlay part is 0.75 of it: grid, reticle and alignment, plus half of lens ageing, out of
the five centrals. At U 0.5 and r 0.02 this gives:

| quarters | 4 | 8 | 12 | 16 |
|---|---|---|---|---|
| model coupling D (overlay, before Chinese correction) | 0.06 | 0.24 | 0.54 | 0.96 |
| escaped nm, a r t^2/2 with a = 0.8 nm/q (TSMC trend) | 0.13 | 0.51 | 1.15 | 2.05 |
| that error alone, linear curve | 0.003 | 0.05 | 0.22 | 0.67 |
| that error alone, RSS (quadrature vs the 4 nm floor) | 0.01 | 0.10 | 0.42 | 1.27 |
| added in nm to the other overlay rows' error, linear | 0.05 | 0.31 | 0.94 | 2.1 |
| same, RSS | 0.06 | 0.34 | 1.04 | 2.5 |

A loop that loses r of its effect each quarter lets a drift of a nm/q escape at rate a r t. The escaped error is then quadratic in nm,
and its D grows as t^(2 beta). That is more convex than the model's t^2, not less.

The model's numbers lie between the two physical readings:
- above the reading where the escaped error stands alone;
- below the reading where the escaped error is added in nm to the drift already there, from 8 quarters on (2.6x lower at 16 quarters).

So PAP's worry that the quadratic overstates the measured shape (a step plus a slow linear trend) does not hold in yield units. The
record cannot settle more than this:
- the longest loop-off series is 1.24 quarters;
- THS could not tell a trend from bounded wander;
- every tool measured was serviced.

**Correction to the PAP verifier's horizon note.** Read consistently as a quadrature addition on the RSS curve,
sqrt((4 + 0.8 t)^2 - 4^2), TSMC's trend is 0.79 a quarter over one year and 1.87 a quarter over two. The note's 0.10 and 0.51 put a
linear 3.2 or 6.5 nm on the RSS curve. On the linear curve the note's 0.40 and 0.76 stand. The conclusion is unchanged: the
per-quarter equivalent rises with the horizon, and the central of 0.5 is consistent with the record.

## Task 2: lens heating on CD. Conclusion: no new row; the CD effect is the focus channel's

- **The measured CD change is a focus effect.** imec measured the CD change through a 49-wafer lot, which reaches about 10 nm at isolated
  pitches with correction off (RPAP-025). They state that "the impact on CD is directly related to the lack of DOF for the considered
  features" (RPAP2-003, A). It is the CD signature of a focus error, and Q2's focus curve (yield against focus error) already prices it.
  A CD row would count it twice.
- **Stake, in the model's units.** On the same tool, isolated lines change CD by about 9 nm per 50 nm of defocus (RPAP2-004, A;
  measured with an Annular source, while the heating test used DipoleY, so the conversion is approximate).
  - Correction off: 10 nm of CD is about 56 nm of defocus, which is D = 0.40 on the reference focus curve (50 nm gives 0.27).
  - Correction on: 1.5 nm of CD is about 8 nm of defocus, D = 0.0005.
  - For comparison, the row's cumulative drift is 0.032 (central) and 0.32 (high) at 16 quarters. The high end reaches the full
    uncorrected stake at about the headline horizon; the central stays an order of magnitude below it.
- **Why the low central holds.** The correction is calibrated per product from production lots (RPAP2-005, B). On NXT:1970Ci-class
  tools it runs on every wafer from in-tool lens metrology "without additional heating calibrations" (RPAP2-006, B, OEM). Both support
  Q1's low central of 0.002.
- **Rows checked:**
  - `svc.scanner_q1.lens_heating.drift_q` (focus): keep, re-based.
  - `lens_heating_up` (uptime): untouched.
  - The CD rows (bandwidth, dose, welle): untouched. None of them contains lens heating.
- **Remaining point (mechanism, small).** Lens heating is a bounded level, because each lot heats the lens anew. It is not
  cumulative wear. Within 16 quarters the range stays below the cap of about 0.3-0.4. Beyond about 20 quarters at the high end, the
  row would exceed the physical stake. If the horizon is ever extended, cap the row's cumulative D at the uncorrected stake.

## Task 3: lens ageing on pulses. Design (the lead writes the code)

**Finding.** The ageing rate does not change when a tool's use falls.
- `drift()` (`model/china.py` `_groups`, about line 663; `model/bchina.py` line 1045) accumulates every row as
  `cumsum(rate x dt_q)` in calendar quarters.
- The fade is computed before the simulation loop and never sees utilisation, uptime fade or idle tools.
- Only the parts code makes wear follow throughput (`model/china.py` around line 1582).
- Lens compaction is dose-driven (RPAP-028, W1-089), so a scanner that runs fewer hours after a cut ages more slowly than the model says.

**Reference use the row implies.** The row is Q1's judgement, carried from B13b, and states no use. It describes the AI subfleet's
scanners in production before the cut, so its reference is full pre-cut use (use = 1 at the cut). The rows need no rescaling.
- The one compaction magnitude in the record, RPAP-027, assumes 10 Bp a year (RPAP2-011).
- Fabs measured 17-41 Bp a year in 2007-08 (RPAP-001..003) and about 50 at a typical 2024 site (B5-009-g1).
- At that use, RPAP-027's seven-year change takes 1.5-3.5 years. That is consistent with a slow but non-zero row; it is not a rate
  that can be read into Q1's yield units.

**Design (smallest correct change).**
- Config:
  - `model.ageing_basis: pulses` as the default;
  - the rule before as variant `ageing_calendar: {ageing_basis: calendar}`;
  - a new key `china.ageing: {table: scanner_q1, rows: [lens_ageing]}`, the dose-driven rows.
- `model/china.py` `_groups`, inside `drift(which)`:
  1. **First pass.** Sum this table's uptime-channel rates, with the same recal x cover factor and the `ev` set-up uptime as now, into
     `up_rate` (by step).
  2. **Use path.** Set `use = exp(-(cumsum(up_rate x dt_q x (k_cut >= 0)) - up_rate x dt_q x (k_cut >= 0)))`. This is the tool's kept
     uptime since the cut, lagged one step, and equals 1 before the cut.
  3. **Second pass.** As now, but for a sub in `china.ageing.rows` multiply `r` by `use`. `r` already holds the row's own rate plus its
     `loop` share, and the loop share is ageing that the loop would have removed, so it is dose-driven too.
- `model/bchina.py`: the same change in `drift()` on (N, T) arrays.
- Not included:
  - tools down for a missing part;
  - utilisation below 1 at a group that is not binding.

  Both would need the drift moved inside the step loop, on last step's `util` and `U`. At the AI subfleet, litho is normally the
  binding group, so the uptime factor is the main term.
- Tests:
  - `ageing_calendar` reproduces the current outputs exactly;
  - with every uptime row at 0, `pulses` equals `calendar`;
  - a single draw shows the scanner fade at 16 quarters slightly smaller under `pulses`.

**Expected effect.**
- At centrals, kept uptime falls to 0.62 by 16 quarters (net of Chinese correction; 0.53 gross).
- The row's cumulative drift, with its loop share, falls by about a quarter: 0.33 to 0.25 net, 0.48 to 0.33 gross.
- The sign is a smaller scanner fade, so a slightly smaller loss for China.
- Size: `svc.scanner_q1.lens_ageing.drift_q` explains under 0.2% of output variance (`evidence/parquet/variance_share_detail.parquet`,
  every 16-q and 28-q output, below the noise floor). A cut of about 25% at the central is far below the row's own range, so the headline
  should move by much less than its Monte Carlo noise. This is an estimate, not a run.

## Task 4: the derived texts

**ASML, 10.1117/12.2087112 (NXT:1970Ci/XT extensions; pdftotext -layout, sha c13d6b37...).**
- **Text quality.** The text reads in order but doubles letters where the two columns overlap ("waafers", "calibraations"). Quotes are
  copied exactly as stored, and quote_en gives the clean reading. All of them match after normalising.
- **What it gives:**
  - MMO below 2.3 nm after the new grid calibration (RPAP2-008, A);
  - intrafield distortion below 1 nm (RPAP2-009, A);
  - matching and grid calibration use OEM baseline reference wafers made on a well-calibrated TWINSCAN, with an OEM correction file
    (RPAP2-007, B);
  - reticle-heating control in the tool, with active cooling cutting excursions and net distortion by more than a factor of 2
    (RPAP2-010, B);
  - per-wafer PARIS lens metrology allowing lens-heating feedback without heating calibrations (RPAP2-006, B);
  - focus uniformity 10.3 nm, of which 8.8 nm correctable;
  - KrF/ArF dry MMO designed for 7 and 5 nm;
  - productivity above 250 wph.
- **What it lacks.** Every figure is a serviced capability. There is no drift rate and no stability series.
- **Rows:**
  - matching, grid, reticle, alignment, coupling.r and svc.scanner.stages.recal: keep, with re-based reasons;
  - the other recal rows: nothing new.
- **New point for the model's premises.** There are two reference families:
  - Baseliner monitor wafers: fab-made, and they hold the tool's own state (RTHS-004).
  - Matching and grid references: OEM-made.

  coupling.r describes the first. Losing the second is the set-up event (p).

**周善洪, SJTU 2011 (Vision OCR, sha c5ee0d88...).**
- The research site is the company's packaging and test base, not its wafer fab (RPAP2-012, C, OCR quoted as stored).
- Its figures are for assembly and test spares:
  - service levels 99/95/90% by urgency;
  - 12% of part types whose stock-out stops the line (RPAP2-013, C);
  - an 8% cut in inventory capital;
  - lead times only as symbols (LT1, LT2).
- None bears on the wafer-fab parts rows. stock.cover_months is kept, with the reading recorded. THS's guess from the partial decode
  ("a multinational chip maker from wafer fab to packaging and test") was right about the firm, but the data are from the test site.

**胥恩浩, SEU 2024 (pdftotext, sha 76a30ff0...): provenance only.**
- The data are two anonymised ion etchers, M01 and M02, with 1,048,575 rows each, sampled every 4 s.
- The faults are backside-cooling pressure low or high, and coolant leak, with a mean of about 5,537 minutes between faults.
- This is the PHM Society 2018 ion-mill challenge's layout, an ion mill, not a fab's plasma etcher.
- No claim made.

## Mechanism findings (for the lead; no code changed)

1. **The base rows' time shape is concave in nm.** Every drift row adds a constant D a quarter, so the physical error grows as
   t^(1/beta). Overlay at centrals (gross, RSS curve) is 1.8, 2.9, 3.8 and 5.1 nm at 1, 4, 8 and 16 quarters. The measured loop-off
   behaviour is a step plus a linear trend in nm, and Q2's handoff (`research/Q2/model_handoff.md`) recommended nm linear in quarters.
   With the same 16-quarter end point, a linear-in-nm path has D(4 q) = 0.02 against the model's 0.30. The model front-loads the loss.
   No multi-year series exists to choose between them, so this is a flag, not a change.
2. **Rows on one channel combine as an L-beta norm, not RSS.** Adding D across rows means (sum Delta_i^beta)^(1/beta). Two equal
   errors combine to 1.24x on the RSS curve (beta 3.28), not 1.41x, and 1.43x on the linear curve, not 2x. Q2's handoff said to
   combine by RSS. This understates joint error, and it is why the joint reading in task 1 exceeds the model's coupling D after
   8 quarters.
3. **Set-up events compound as shares.** If each event were instead a nm shift in a random direction adding in quadrature, D after n
   events would grow as n^(beta/2), about n^1.6 on the RSS curve. That is more convex than the share rule's n. The record has no series
   of repeated events to choose between them.
4. **Lens heating saturates.** Lens heating is a bounded level; see task 2. A cap would matter only past about 20 quarters.

## What the record does not state
- A loop-off series longer than 1.24 quarters, or any series on an unserviced tool.
- The Zernike-to-focus conversion for an NXT lens under heating at production dose. imec's conversion goes through CD and DOF.
- Pulse counts at Chinese AI fabs after a cut.
- Any wafer-fab spares cover, in months, in the theses.
- What would settle these: overlay, focus and CD monitor logs over a year or more on scanners after OEM service ended (Entity-List
  fabs), and the fabs' pulse counters (light-source logs).

## Verifier (Fable 5.1, 2026-10-28)

Files: `docs/hillclimb/rederive/PAP2/claim_verdicts.csv` (13 claims: 11 accept, 2 amend, 0 reject) and `verdicts.csv` (11 proposals:
10 accept, 1 amend). Every figure below was recomputed from the params centrals and the code's formulas by a small script (no model run).

**Claims.** All 13 quotes are in the stored texts: RPAP2-001/002 (SPIE 7971), 003/004/005 (SPIE 7973) and 011 (SPIE 5377) in the pypdf
texts; 006-010 in the pdftotext derived text (doubled letters as stored, clean readings right); 012/013 in the Vision OCR text (found with
whitespace removed, the stored characters exactly). The ingest dry-run gives 13 valid, 0 errors. Two amendments:
- RPAP2-003: grade A -> B. "The impact on CD is directly related to the lack of DOF" is the authors' attribution (with their ref. 14), not a
  measurement; the measurement is RPAP-025. The same passage says the vertical lines are "strongly affected by lens heating" without
  correction (an astigmatism-like H/V effect), so "focus effect" is the authors' reading at isolated pitches with DOF under 100 nm.
- RPAP2-004: value (9 nm per 50 nm), unit and grade right; the derivation's "0.18 nm CD per nm of defocus" is a secant on a Bossung parabola.
  Read as quadratic, 10 nm of CD is 53 nm of defocus (D = 0.33 on the focus curve) and 1.5 nm is 20 nm (D = 0.011), against the block's
  56 nm (0.40) and 8 nm (0.0005).

**Task 1 arithmetic: reproduced.** Overlay share of the loop 0.75; coupling D 0.06/0.24/0.54/0.96 at 4/8/12/16 q; escaped nm 0.128/0.512/
1.152/2.048 (a 0.8 nm/q, r 0.02); alone 0.003/0.046/0.220/0.670 (linear curve) and 0.009/0.100/0.424/1.273 (RSS, quadrature against 4 nm);
added to the other overlay rows' error at centrals (0.0592/q with setup in event mode: grid, half table, half lens ageing, reticle, alignment,
matching, 0.0167 set-up) 0.051/0.311/0.936/2.113 and 0.057/0.336/1.038/2.502. The correction of my PAP note is right: 0.10/q and 0.51/q put a
linear 3.2 and 6.5 nm on the RSS curve; the quadrature reading I used for the low end (sqrt(5^2 - 4^2)) gives 0.79/q and 1.87/q over one
and two years, and the linear-curve figures 0.40 and 0.76 stand. The conclusion (no change; the quadratic in yield units lies between the
two physical readings; no double count, since TSMC's statistics exclude the steps) is accepted. One caution for the register: the RSS
quadrature reading against a 4 nm floor and the joint reading both rest on how the 4 nm loop-on state is treated, and the record cannot settle
that beyond 1.24 quarters, as the block says.

**Task 2: accepted, with the Bossung correction.** No new CD row: the imec CD change is the CD signature of a heating-induced focus/
aberration error that Q1's `lens_heating` row on the focus channel already prices. Stake 0.33-0.40 (quadratic/linear reading) for the
correction lost altogether at isolated pitches; the corrected-on level 0.011 (not 0.0005); the row's cumulative 0.032 (central) and 0.32 (high)
at 16 q. Correction to the block's horizon: at the high end the row meets the quadratic stake at 16-17 quarters (the headline horizon), not
past 20, and the 28-quarter outputs (0.56) exceed it. A cap at the stake is therefore worth a line in the register for the 28-q outputs; it
does not move the 16-q headline (the high end, not the central).

**Task 3: the lens-ageing design.** Finding confirmed in the code: `model/china.py` `_groups` `drift()` (line 667) and `model/bchina.py`
`drift()` (line 1045) accumulate every row as `cumsum(rate x dt_q)` in calendar quarters, with `rate = (drift_rate x grow + loop) / slow x
(1 - recal x cov)` for the drawn rows and the constant `ev` for the set-up rows; nothing in either reads utilisation or uptime. Only the parts
code makes wear follow throughput. Design review:
- *Use path.* `use(t) = exp(-sum_{s<t} up_rate(s) dt_q)` over `k_cut >= 0`, 1 before and at the first cut step, with `up_rate` the net
  uptime rates (after `recal x cov[which]`, including `ev[setup_up]`) of the same table: correct, and it equals the uptime factor `kept()`
  applies to a tool cut at `first`. The one-step lag is right (the quarter's pulses are set by the uptime going in). It inherits the loop
  term's approximation that `k_cut` counts from `first`, not from a lever's own cut step `b` (a tool cut later would be given too little
  use); that is the existing coupling term's convention and acceptable. Both paths are the same closed form (china.py on (T,) arrays,
  bchina.py on (N, T) with `cumsum(axis=1)` and `k_cut` already `(N, T)`); the memoised `cum` in bchina.py includes it since it lives inside
  `drift()`. The test "every uptime row at 0 gives pulses = calendar" must also zero the set-up uptime event (`setup.hours` or `p`).
- *Reference use = 1 at the cut: right.* Q1's row is a yield share per quarter at the AI subfleet's production use with no stated pulse rate
  (research/Q1/drift_estimates.csv: compaction dose-proportional, manipulator range, WELLE-driven aberration drift); nothing in it is
  calendar-only, so scaling the whole row, and its loop share, needs no rescaling of the values. RPAP2-011 (10 Bp/yr behind RPAP-027's
  seven-year figure, a 50 Bp exposure) and the measured 17-41 Bp/yr are consistent with a slow non-zero row but cannot be read into yield units.
- *Sign and size: reproduced.* Kept uptime at 16 q 0.53 gross, 0.61 (unlagged) to 0.63 (lagged) net at centrals; the row's cumulative D
  with its loop share 0.48 -> 0.32 gross and 0.32 -> 0.25 net. Smaller scanner fade, a smaller loss for China. `lens_ageing.drift_q`
  explains under 0.2% of output variance in every output (variance_share_detail: all below the noise floor), so the headline moves by less
  than its Monte Carlo noise. Agreed.
- *What it leaves out.* Tools down for a missing part and litho idling when another group binds. After a cut the parts channel is the
  headline's main driver, so these are the larger use effects; the design therefore lands between the calendar rule and the true pulse
  rule, and the register should say so. Counting them needs the drift inside the step loop on last step's `util`, a larger change.
- *Call: make `ageing_basis: pulses` the default and keep `ageing_calendar` as the variant.* The physics is grade A (dose-driven), the
  change is confined to `drift()` in two files, it is precomputed (no kernel change), and it is conservative (it lowers China's loss, so it
  cannot be read as inflating the headline). The partial use path is a documented limit, not an error: it moves the row toward the right
  answer from a known wrong one. The old rule stays as a variant for the replication snapshot. If the lead prefers not to refresh the
  snapshot for a below-noise change, a variant first is defensible; the default is what an expert reader would expect.

**Task 4.** The ASML paper's figures used in the reading but not claimed (focus uniformity 10.3 nm, 8.8 nm correctable; above 250 wph) are
in the derived text. 周善洪: provenance and the 12% by type as stated. 胥恩浩: the M01/M02 layout, 1,048,575 points and 5,537 min between
faults are in the text; no claim is right.

**Mechanism findings.**
1. Base rows concave in nm: correct (Delta grows as t^(1/beta); overlay at centrals 1.8/2.9/3.8/5.1 nm at 1/4/8/16 q reproduced; a
   linear-nm path to the same 5.1 nm gives D(4 q) = 0.020 against the model's 0.297). A flag, rightly: the measured loop-off shape (a step,
   then a slow trend) is not the pure linear-nm path either, so the truth lies between.
2. L-beta norm, not RSS: correct (two equal errors combine to 2^(1/3.284) = 1.235 on the RSS curve and 2^(1/1.931) = 1.432 on the linear,
   against 1.414 and 2). Physically independent nm errors add in quadrature before the curve, so additive D understates joint error when
   beta > 2; worth a variant (overlay rows combined in nm by RSS, then on the curve), not a silent change, since Q1 stated the rows in yield units.
3. Set-up events as shares vs quadrature: the arithmetic is right (n^(beta/2) = n^1.64 on the RSS curve), but the alternative's premise
   (each unrestored set-up a random nm vector) fits the record less well than the share rule (a lost qualification, Samsung's flat offset);
   a flag with no evidence to act on.
4. Lens heating saturates: correct in physics (a bounded per-lot level, not wear). Horizon corrected: with the quadratic reading the stake
   (0.33) is met by the high end at 16-17 quarters and exceeded in the 28-quarter outputs, so a cap matters there, not only "past 20 quarters".
