# Block VOL: Ascend volumes and a yield bound on Ascend output (after Dan Kim's reply)

Block VOL, 2026-10-28. Files:
- `docs/hillclimb/rederive/VOL/claims.csv`: RVOL-001..024 cite sources, RVOL-030..032 are derivations. The dry-run ingest reports 27 valid rows, 0 errors and 14 unit warnings. Every quote was checked against its evkit capture.
- `docs/hillclimb/rederive/VOL/proposals.csv`: 6 rows.
- `docs/hillclimb/rederive/VOL/yield_bound.py`: the yield calculator. Its output is in `yield_bound_out.txt`.

No model code, config, params or evidence table was edited. 26 plain evkit captures, no unblock tier.

Block ASC (running in parallel) owns the Ascend die, foundry and die-bank facts (RASC-*) and the `nonfab.stockpile.*` rows. VOL cites ASC's
rows in the text where it relies on them and does not duplicate them as claims.

## What was examined
- **Model rows.**
  - `conv.N_Z0_quarters` and the FU and in-China variants.
  - `conv.output_mh100e_q` (Q4-D-006).
  - `nonfab.stockpile.share` and `.end_yr`.
  - `fleet.logic.ai_use_share` and `hbm.headroom`.
  - The code paths:
    - model/china.py ~500-505: capacity is normalised, so `unit = conv.cap0 x ...` and every conv.d, y_L, h, y_H, p_Z is 1.
    - ~897: chips = capacity / (d x y_L) for logic and capacity / (h / y_H) for HBM, the minimum over groups.
    - ~1326-1341: the starting stock and the IDC variant.
    - ~1386-1420: the nonfab streams.
- **What this means for the model.** China's output at t=0 is 1 by construction. Absolute volumes enter only through ratios: quarters of 2027Q1
  output (N_Z0), multiples of 2027Q1 output (the nonfab shares) and, in the variant `stock_idc_high` only, `conv.output_mh100e_q`
  (0.30 / 0.36 / 0.50 M H100e a quarter). That row is also the stated denominator of every N_Z0 derivation (Q4-D-003).
- **Record.** evidence.csv (136 rows mention Ascend), SOURCING_LEADS.md, research/Q4 (vintage_stock.csv, model_handoff.md), research/Q2
  (operating_point.md: D0 readings), the CTS DUV report (sourcing/CTS_DUV_2026.pdf, pp. 84 and 121).
- **Web.**
  - Bloomberg, Reuters, The Information, WSJ, SemiAnalysis, TrendForce, Morgan Stanley, Bernstein, Jefferies, Mizuho, JP Morgan, Goldman.
  - Epoch, CSIS, IFP, CFR, US testimony and letters, Huawei keynotes, 36Kr.
  - TechInsights, Tom's Hardware, TechPowerUp, Nikkei, FT relays.

## Task A: every public Ascend volume estimate

Basis key: S = shipments, P = production, F = forecast or plan, L = logic (die) capacity, not packaged output. "910C" is two compute dies a
package, "910B" one, and "950" two (Huawei's white paper: 2 AI dies + 2 IO dies, RASC-001).

| # | Source (as relayed) | Date | Period | Unit | Number | Basis | evidence.csv | SOURCING_LEADS | Claim |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Kessler (BIS), HFAC South and Central Asia subcommittee, via Reuters/MarketScreener | 2025-06-12 | 2025 | Ascend chips | at or below 200,000 | P (capacity) | no (Lutnick relay only, Q4-1-031; Epoch's catalogue Q4-1-008) | no | RVOL-001 (B) |
| 2 | Commerce projection as cited to Lutnick (House Select Committee letter) | 2025-08-25 | 2025 | Ascend chips, **indigenously manufactured** | up to 200,000 | P, China-fabricated only | no | no | RVOL-002 (B) |
| 3 | Lutnick, Senate Appropriations, via Bloomberg/TrendForce | 2025-06-05 | 2025 | 'advanced chips' (AI and phone) | ~200,000 | P | yes, Q4-1-031 | no | - |
| 4 | Mizuho (Vijay Rakesh) via Wccftech/TechNode | 2025-05-18 | 2025 | 910A/B/C units | 700,000 | S, F | **no** | yes, line 9 (lead only) | RVOL-003 (C) |
| 5 | Bernstein (via Epoch's methodology page) | 2025 | 2025 | 910B + 910C | 350,000 + 350,000 | S, F | yes, Q4-1-008 | line 873 (snippet) | - |
| 6 | SemiAnalysis, 'Huawei Ascend Production Ramp' | 2025-09-08 | 2024; 2025 | units | 507k; 805k (653k 910C) | S (TSMC + SMIC dies) | via Q4-1-008, Q3-D-010 | lines 7, 9, 861 | RVOL-004 (C) |
| 7 | SemiAnalysis, same | 2025-09-08 | 2025 | SMIC-made 910C / 910B | 1M / ~0.5M (about 2.5M dies) | L (not all packaged) | **no** | no | RVOL-005 (C) |
| 8 | SemiAnalysis via Tom's Hardware | 2025-09-10 | 2025Q4 | 910B dies | up to 1.2M a quarter | L | **no** | no | RVOL-023 (C) |
| 9 | Bloomberg (via Gulf News) | 2025-09-30 | 2025; 2026 | 910C packages; dies | ~300k 910C (200k + 100k); 600k 910C plan; dies up to 1M (2025), 1.6M (2026) | S, F; **counts inventory dies** | yes, Q4-1-023..025 | line 9 | RVOL-012 (definition) |
| 10 | WSJ (via TrendForce) | 2025-06 | 2025 | 910B + 910C | over 800,000 | S, F | yes, Q4-1-032 | no | - |
| 11 | Nvidia's report to the US government (The Wire China) | report undated; article 2026-07-02 | 2024; 2025 | AI chips | 200-450k; 1M | S | **no** | no | RVOL-017 (D, interested party) |
| 12 | Nvidia's report, same | idem | by end of the report's year | SMIC-made 910C | more than 700,000; 50k a month | P | **no** | no | RVOL-018 (D) |
| 13 | CFR (McGuire) | 2025-12-15 | 2025; 2026 | 910C | 400k median; 1M | P | CFR rows (other topics) | line 146 | - |
| 14 | Epoch AI, chip-sales data and 'Will Huawei catch up' | 2026-09 to 10 | 2024; 2025; 2026 | units | 450k; 800k (200k 910B + 600k 910C); 1.5M median (750k 950PR, 430k 910C, 320k 950DT) | P | yes, Q4-1-001..006, Q4-1-038 | lines 145, 858-859 | RVOL-009 (mix) |
| 15 | Epoch rows, 2026H1 | 2026-10-08 | 2026H1 | 910C; 950PR | 428k; 138k (566k) | P | yes, Q4-1-005/006 | no | - |
| 16 | WSJ via Epoch | 2026 | 2026 | units | Huawei expects 1.5M | S, F | **no** | no | RVOL-008 (C) |
| 17 | IDC (via Reuters, ifeng, Guancha) | 2026-03 to 04 | 2025 | cards | 812,000 (all Ascend models) | S | yes, Q4-1-019, Q4-2-013 | no | - |
| 18 | IDC (via Reuters; C114; TechNode; 36Kr) | 2026-10-13 | 2026H1 (2025H1) | accelerators | 572,000 (more than 300,000) | S | yes, Q4-1-035 | no | (Q4-1-035) |
| 19 | 36Kr (source not named) | 2026-10-14 | 2026Q1 | units 'delivered' | 150,000 | S | **no** | no | RVOL-019 (D) |
| 20 | Reuters (via RTHK, Asharq Al-Awsat) | 2026-03-27 | 2026 | 950PR | ~750,000 planned | F | **no** (Epoch relay only) | line 752 (via Epoch) | RVOL-020 (C) |
| 21 | Huawei AI chip revenue (Tom's Hardware) | 2026-05-05 | 2025; 2026 | USD | $7.5B; ~$12B expected | revenue | **no** | no | RVOL-021 (C) |
| 22 | Huawei's own (Xu keynote; Huawei Connect 2026) | 2025-09-18; 2026-09-17 | to date | Atlas 900 A3 SuperPoDs (384 x 910C) | more than 300; more than 1,000 (at most about 384k 910C) | deployed systems | yes, Q4-2-026, Q4-4-009, Q6-2-026 | no | - |
| 23 | Goldman (Tiger Brokers); JPMorgan (wccftech) | 2026-07 to 09 | 2025-28 | all domestic AI chips | 1.1M, 2.4M, 4.8M (2025-27); 1M (2025) to 5M (2028) | S, F | no | lines 864-865 | - |

**Where Dan's numbers come from.**
- **"~0.7M in 2025".** This matches Mizuho's 700k forecast (row 4: a lead in SOURCING_LEADS, never an evidence row), Bernstein's
  350k + 350k (row 5, in the record), and Nvidia's ">700,000 SMIC-made 910C" (row 12, new). The outturn estimates are higher: 0.80-0.81M
  (Epoch, SemiAnalysis, IDC).
- **"~0.5M in H1 2026".** This matches IDC's 572k (row 18) and Epoch's 566k (row 15), both in the record.
- **What our searches missed.** Mizuho was left as a lead. The primary record of the 200k figure was missing: Kessler's words and Commerce's
  "indigenously manufacture" in the Select Committee letter. Also missing were Nvidia's submission, Huawei's revenue, SemiAnalysis's
  logic-output line and the 36Kr Q1 figure.

**The 200k vs 800k puzzle is a definitional difference, not a conflict.**
- Commerce's figure is China-fabricated chips (RVOL-002).
- The 0.7-0.8M figures are shipments built mostly from the TSMC die bank of more than 2.9M dies (SemiAnalysis; block ASC RASC-023/025).
- Bloomberg's targets explicitly count "dies that Huawei has in inventory" (RVOL-012).
- TechInsights found TSMC dies in every Ascend sample examined (RASC-020/021/028), and the evidence agrees with Dan.
- So realised SMIC-made Ascend output in 2025 was somewhere between near zero and 0.2M packages. Logic-capacity readings (RVOL-005,
  RVOL-023) are much higher. That gap matters for task B.

**Reconciliation with the model.**

*2027Q1 output (`conv.output_mh100e_q`, Q4-D-006, 0.30 / 0.36 / 0.50 M H100e a quarter, all vendors).*
- **The 2026H1 base rate.** The record's 2026H1 rate is 0.276M a quarter (RVOL-031: Huawei 0.203M plus 0.073M others).
- **Epoch's 2026H2.** Epoch's 2026 total (1.5M units = 0.88M H100e) puts Huawei's H2 at 0.24M a quarter. That is lower than the 0.28M used
  in Q4-D-006 (934k units x 0.6).
- **What each end implies.** The model's 2027Q1 rate is 1.09x / 1.30x / 1.81x the 2026H1 rate. In Ascend packages (0.50-0.60 H100e a package,
  the 950 era), Huawei's share is 0.40-0.84M packages a quarter (1.6-3.4M a year pace). The central is about 0.5M a quarter, Epoch's H2-2026
  pace grown about 15%.
- **What is missing at the low end.** A 2027Q1 at or below the 2026H1 rate is plausible on the record and is not covered:
  - the die bank is spent;
  - per-package compute falls from the 910C (0.77) to the 950PR (0.505);
  - HBM is short.
- **Proposal: widen the low end to 0.23.** Computed as IDC's 2026H1 Huawei unit pace at 0.55 H100e a package, plus the 2026H1 non-Huawei rate.
- **Effect on the default run.** None: the row is read only in `stock_idc_high`.

*Stock (`conv.N_Z0_quarters`, 5 / 16 / 40).*
- Cumulative domestic Ascend through 2026 is about 2.75M packages, or 1.6M H100e. That is 4.4-5.5 quarters of the 2027Q1 Huawei rate,
  which matches the row's note ("domestic chips only 5-6 quarters").
- The range is set by imports, smuggling and rental, which the volume record does not touch. **Keep.**

*Stockpile (`nonfab.stockpile.*`, block ASC).*
- VOL's own count on Epoch's units:
  - 2024: 0.50M dies;
  - 2025: 1.40M;
  - 2026H1: 0.86M;
  - total 2.76M compute dies by mid-2026, or 3.0-3.7M at 75-95% packaging survival.
- Against a bank of more than 2.9M, that is spent by about mid-2026. This agrees with ASC's 2026.0-2026.8, SemiAnalysis's "within the next
  9 months" from September 2025, and Epoch's "fully spent in 2026".

*New observable.* Proposal F15: China's domestic AI chip output in 2027Q1 in H100e, from Epoch's 2027Q1 chip rows, cross-checked with IDC's
2027H1 count. It is the unit of every "quarters of t=0 output" and "x fab output" row, and it resolves on public data about 2027-10.

## Task B: the yield bound (yield_bound.py)

**Inputs.**
- **Dies per wafer.** CTS's formula with a 3 mm edge exclusion. It gives 77 for the 910B die (Morgan Stanley: 78; CTS 76-85) and 137 for a
  400 mm2 die (CTS: about 140).
- **Die areas.**
  - 910B/910C compute die: 665.61 mm2 (Kurnalsalts die shot, RVOL-016; Epoch ~665).
  - 950 die: two dies of ~400 mm2 (Epoch RVOL-010; expert call 410, RASC-014).
  - Dan's one-die 950PR: Huawei's own white paper says two AI dies, so it is not carried (the 800-860 mm2 scenario was dropped on 2026-10-29).
- **D0 (killer defects per cm2).**
  - A TSMC-like 7nm: 0.05 / 0.06 / 0.09 (CTS, Q2-C-004).
  - SMIC N+2 has no measurement. Inverting the reported Ascend yields on 665.6 mm2 gives:
    - 20% (W4-044; CSIS ~20%, RASC-027): Poisson 0.24, Murphy 0.29, negative binomial (alpha 2) 0.37;
    - 30% (Morgan Stanley, Q2-3-009): 0.18 / 0.20 / 0.25;
    - 40% (FT, Q2-3-008): 0.14 / 0.15 / 0.18.
  - Epoch's illustration (Kirin 9020, 137 mm2, at an *assumed* 70%) implies Poisson 0.26 (RVOL-011).
  - N+3 has no number either (TechInsights, in a search snippet that was not captured: "significant yield challenges" at its metal pitch, not quantified). The grid goes to 0.40.
- **Packaging survival.** 0.75 (CSIS, RASC-026) to 0.95.
- **Ascend wafer starts a month.**
  - Morgan Stanley: 7k (2025), 13k (2026), 18k (2027) (RVOL-013).
  - SemiAnalysis: "at most 20k" of 45k/60k/80k total advanced capacity (RVOL-006).
  - Nikkei: fewer than 20k China-wide at 7/5nm in Feb 2026 (RVOL-014). This conflicts with SemiAnalysis by more than two times.
  - FT: SMIC to double 7nm capacity in 2026 (RVOL-015).
  - JP Morgan: wafer start to packaged Ascend takes about 8 months (RVOL-022), so 2027Q1 packages come from mid-2026 starts.

**Die yield at 400 mm2** (one die; two per package):

| D0 | Poisson | Murphy | NegBin(a=2) | good dies a wafer |
|---|---|---|---|---|
| 0.10 | 0.67 | 0.68 | 0.69 | 92-95 |
| 0.20 | 0.45 | 0.47 | 0.51 | 62-70 |
| 0.30 | 0.30 | 0.34 | 0.39 | 41-54 |
| 0.40 | 0.20 | 0.25 | 0.31 | 28-42 |

At 665.6 mm2 the same D0 values give 0.51-0.56, 0.26-0.36, 0.14-0.25 and 0.07-0.18. Halving the die from 665 to 400 mm2 roughly doubles
good silicon a wafer at D0 0.2-0.3, which is Epoch's and Jukan's reading of why the 950 die is smaller.

**Packages a year (M), 950 (2 x 400 mm2).** Each cell spans the yield model and packaging survival 0.75-0.95.

| Wafer starts a month | D0 0.10 | D0 0.20 | D0 0.30 | D0 0.40 |
|---|---|---|---|---|
| 7k | 2.9-3.8 | 1.9-2.8 | 1.3-2.1 | 0.9-1.7 |
| 13k | 5.4-7.1 | 3.6-5.2 | 2.4-4.0 | 1.6-3.1 |
| 18k | 7.4-9.8 | 5.0-7.2 | 3.3-5.5 | 2.2-4.3 |

The same for 910C (2 x 665.6 mm2) at 7k is 1.2-1.7, 0.64-1.10, 0.33-0.77 and 0.17-0.56.

**Wafers the model's 2027Q1 output needs** (section 5 of the output; 950-class dies):

| Model output | D0 0.1 | D0 0.2 | D0 0.3 | D0 0.4 |
|---|---|---|---|---|
| Low, 0.30 | 2.9-4.6k | 4.0-6.9k | 5.2-10.3k | 6.6-15.4k |
| Central, 0.36 | 3.6-5.6k | 4.9-8.4k | 6.3-12.5k | 8.0-18.6k |
| High, 0.50 | 5.2-8.1k | 7.0-12.1k | 9.2-18.1k | 11.6-27.0k |

A 960DT with four 410 mm2 dies at about 1.0 H100e (RASC-015; Huawei 2 PFLOPS FP8) needs the same dies per H100e as the 950 (about 4). The
bound therefore carries over to 2027Q1 whichever chip ships.

**What the bound says.**

1. **Consistency.**
   - The model's low and central 2027Q1 output need 3-19k Ascend wafer starts a month: within Morgan Stanley's 13-18k and SemiAnalysis's 20k at
     any D0 up to 0.4.
   - The high needs up to 27k at D0 0.4. Logic binds the high only if N+3 yields are at the bottom of the grid and wafers stay on Morgan
     Stanley's path. **The model is consistent with the logic bound.**
2. **No range narrows.**
   - The bound is an upper bound on what logic allows, not an estimate of output.
   - Its own track record shows that. For 2025, 7k wafer starts a month at the reported 30% yield give 0.64-1.10M SMIC-made 910C a year
     (RVOL-032). SemiAnalysis's logic line says 1M 910C + 0.5M 910B (RVOL-005). Commerce's indigenous ceiling is 0.2M, and TechInsights found
     only TSMC dies.
   - Realised SMIC-made output sat 3-5x or more below the wafer x yield product. Allocation, HBM, packaging and unreported yield losses
     (yields "not defined" in any report) took the rest.
   - So the bound cannot lift the low of any row, and it is too loose to cut a high.
3. **It supports the shape of `hbm.headroom`.** At 13k and D0 0.2-0.3, logic allows 2.4-5.2M 950 packages in 2026 against 1.5M expected.
   Realised output is 0.29-0.63 of logic, consistent with the row's 0.15 / 0.6 / 1.6 and with SemiAnalysis's "front-end logic is currently not
   the binding constraint" (RVOL-007). Half of 2026 units carry no HBM (RVOL-009; memory_tiers).
4. **It sizes `fleet.logic.ai_use_share` (flagged).**
   - On SemiAnalysis's capacity, Ascend is 0.16-0.23 of SMIC's advanced logic. With CXMT's HBM share (0.09-0.17), the row's quantity is
     about 0.18.
   - On Nikkei's capacity it would be 0.22-0.41, above the 0.33 high.
   - The two capacity readings conflict by more than two times and both are grade C, so no change. A second source for Nikkei's level would
     justify widening the high to 0.4.

## Proposals (proposals.csv)
| Row | Before | Proposed | Action | Basis |
|---|---|---|---|---|
| conv.output_mh100e_q | 0.30 / 0.36 / 0.50 | **0.23** / 0.36 / 0.50 | widen (low) | 2026H1 measured rate 0.276 (RVOL-031); the die bank is spent and the per-package mix falls; low computed at no unit growth from IDC's H1 pace |
| conv.N_Z0_quarters | 5 / 16 / 40 | unchanged | keep | volume table; domestic-only 4.4-5.5 quarters, the range set by non-domestic stock |
| hbm.headroom | 0.15 / 0.6 / 1.6 | unchanged | keep | logic bound: realised over logic 0.29-0.63 |
| fleet.logic.ai_use_share | 0.05 / 0.1 / 0.33 | unchanged | flag | 0.18 on SemiAnalysis's capacity, up to 0.41 on Nikkei's; conflicting C sources |
| nonfab.stockpile.end_yr | 2025.9 / 2026.5 / 2027.5 | (ASC) | flag | VOL's count on Epoch units: the bank is spent by about mid-2026, agreeing with ASC |
| forecast F15 (new) | none | registered observable | new | 2027Q1 domestic output in H100e from Epoch's rows, cross-checked with IDC 2027H1 |

## What the record does not state (and where VOL looked)
- **A measured SMIC N+2 or N+3 defect density or Ascend 950 yield.**
  - The "50-60%" for the 950PR (tech-insider.org) names no source.
  - The 20-40% figures do not define yield: die or wafer, before or after harvesting.
  - Settling evidence: TechInsights' proprietary calculator, or SMIC disclosure.
- **The 950's foundry.**
  - TechPowerUp (Dec 2025): "We have no information on the node selection".
  - TechInsights' library page (ARI-2604-803), whose search snippet reads "We have yet to witness a China-produced Ascend chipset", is
    JavaScript-rendered and could not be captured: the plain tier returned an empty shell, and the browser tier needs warcprox. It is not cited
    as a claim.
- **Huawei-linked fab capacity (SiCarrier, SwaySure, PST, PXW).** Only the FT's three Guanlan sites (via DCD, captured
  C-015c10a19f3e3440, no capacity stated) and a SwaySure DRAM plan of 140k wpm at 28nm (X posts, not citable). No wafers-a-month figure for
  Huawei's own 7nm lines exists in the public record.
- **The original notes.** No primary text from Morgan Stanley, Bernstein, Jefferies, Mizuho or JP Morgan; every figure is a relay. Nothing
  from The Information on Ascend volumes was found. IFP has no Ascend count. CSIS's numbers are in block ASC (RASC-025..027).
- **Kessler's hearing transcript.** Not opened; RVOL-001 quotes Reuters' text of his words.

## Mechanism findings (for the lead; no code changed)
1. **Shipments are not fab output.** Shipment counts (IDC, Epoch, SemiAnalysis) mix TSMC-bank dies with SMIC dies until about mid-2026.
   Any history-based rate for China's fab output before 2026H2 overstates SMIC's own output, as the conv.chip_growth_q note already says.
   2027Q1 is the first quarter that is plausibly all SMIC (or Huawei-fab) silicon, which is the model's t=0. That timing is fortunate.
2. **The logic bound is loose.** It overstates realised output by 3-5x historically. Any future proposal that uses wafers x yield to set a
   *central* should be rejected. It is good only for an upper bound and a consistency check.
3. **`conv.output_mh100e_q`'s central used 0.6 H100e a unit.** Epoch's own 2026 rows imply 0.51 for H2. The central survives (growth to 2027Q1),
   but the Q4-D-006 text should say so.

## Search audit (feeds the audit block)
Sources already in evidence.csv:
- Bernstein (Q4-1-008).
- Bloomberg (Q4-1-023..025).
- WSJ 800k (Q4-1-032).
- Lutnick 200k (Q4-1-031).
- Epoch units and H1 2026 rows (Q4-1-001..006, 038).
- IDC 812k and 572k (Q4-1-019, Q4-2-013, Q4-1-035).
- Huawei SuperPoD counts (Q4-2-026, Q4-4-009).
- MS yield and dies a wafer (Q2-3-009, Q2-V-002).
- FT 40% (Q2-3-008).
- CTS die and D0 (Q2-C-004, Q2-C-011).

Sources in SOURCING_LEADS only (never evidence rows):
- Mizuho 700k (line 9).
- MS wafer path (lines 694, 862).
- Nikkei 100k/20k (lines 720, 869).
- Epoch's 2 x 400 mm2 (line 859).
- The 950PR 750k via Epoch (line 752).

New to both:
- Kessler's words (Reuters) and Commerce's "indigenously manufacture" (Select Committee letter).
- Nvidia's report (The Wire China).
- SemiAnalysis's SMIC logic line and the 1.2M-dies-a-quarter figure.
- The WSJ 1.5M expectation.
- Reuters' 750k 950PR at source.
- 36Kr's 150k in 2026Q1.
- Huawei's $7.5B/$12B revenue.
- JP Morgan's 8-month cycle time.
- The 910B die shot (665.61 mm2).
- The FT's doubling of SMIC 7nm (The Standard).
- Kirin 9030 ~140 mm2 (SemiAnalysis N+3).

Dan's two figures were therefore findable: one (H1 2026) was in the record, and the other (2025) was a lead left unpromoted.
