# CM1 verification (other-model verifier, Fable 5.1), 13 Nov 2026

Scope: `CM1.md`, `claims.csv` (27 sourced + 5 derived), `margin_arithmetic.csv`, `margin_by_year.csv`. Local captures only
(`_scratch/CM1/_text/`, 29 captures, http tier, 0 Bright Data credits per `capture_log.txt`); nothing re-fetched. Scratch:
`_scratch/ver_CM1/` (nothing written there; all checks were in-memory Python -I).

## 1. Quote check (every claim)

All 27 quotes are exact substrings of their capture's extracted text after whitespace and curly-quote normalisation (my own
check, independent of `build_claims.py`). The secondary quotes in the notes column were also checked where they are quoted
('silicon shortage phase', 'The Shortage Could Move to Chips', 'could begin to reverse during 2027 and 2028', 'Added more than
200 MWs ... over 1.7 GW', 'trade-off between HBM capacity per GPU', 'deficit of 36 percent by 2028', 'Vacancy held steady at
1.4%', 'headroom ... turns negative by 2027', '+21GW in 2026 to +84GW by 2030', 'well over half of new US datacenters in 2028+'):
all present. Numbers read off the captures and confirmed: Northern Virginia vacancy 0.2% and >80% preleased (CM1-022); $5B first
tranche, $3B a month, Amazon 2026 capex $220B (CM1-023); 24 GW / 40 campuses (CM1-010); 51.2 and 25 GW (CM1-011); 15.6 GW and
'2027 additions about equal to the ex-China stock built to end-2024' (CM1-013); 9 GW (CM1-027); 8.7% / 9.7% / 36% (CM1-020);
130k to 260k wpm (CM1-017); 20% to 10% (CM1-018); 'grid headroom dips negative at the end of 2027' (CM1-008 note); CTOL's two
readings are in site power (2.8 kW and 5.4 kW of site power per GPU), so the /1.25 PUE conversion in D02 is the right direction.

## 2. Per-claim verdicts

| claim | verdict | reason |
|---|---|---|
| CM1-001 | PASS (B) | Reported speech of Hood, CNBC. Side ambiguous, as noted. |
| CM1-002 | PASS (B) | Same call, Redmond Magazine. |
| CM1-003 | PASS (B) | Ashkenazi quote in CNBC. |
| CM1-004 | PASS (B) | Jassy, Motley Fool transcript; context ('everybody is producing their advanced chips with the same provider') supports the reading. |
| CM1-005 | **FAIL on value; quote PASS** | Huang's words 'we have supply for 70%' are verbatim, but the AP piece (and the Zacks capture C-cac5a54abb34caa2, and RWP-026 A) make clear the 70% is fiscal-2028 *revenue growth* against customer forecasts of roughly doubling. Supply over plans is 1.70/2.00 = 0.85, not 0.70. Delete `value 0.70 share`, or restate as 'growth ~70% vs ~100% asked': margin against plans about -0.15 (RWP-026). The CM1.md article line that says 'supply for about 70% of demand' must change (section 5). Grade B for the quote stands. |
| CM1-006 | PASS (B) | SemiAnalysis free section. |
| CM1-007 | PASS (B) | As above; chip demand, not power. |
| CM1-008 | PASS (B) | 'largely solved' is the firm's own framing; the same paragraph says grid headroom dips negative end-2027, which the note records. |
| CM1-009 | PASS (B) | |
| CM1-010 | PASS (B) | |
| CM1-011 | PASS (B) | Note correction: the Gerstner '25 GW' is not described as US-only in either capture (SemiAnalysis: 'only about 25GW would get built' against its +43GW; DCF: 'approximately 25 GW is more realistic'). Drop '(narrower scope)'. |
| CM1-012 | PASS (B) | |
| CM1-013 | PASS (C) | TechNews says 全球 for the 15.6/25 figures and 不含中國 for the cumulative-to-2024 comparison; DCF gives ex-China for 51.2 and 25. Consistent with the stock arithmetic's use. |
| CM1-014 | PASS (C) | KuCoin names the 19 Oct SemiAnalysis report and calls the 10 GW 'a research scenario'; the underlying note is not captured. C is the right grade; it is the weakest leg of the 2028 row. |
| CM1-015 | PASS (C), with a material caveat | CTOL's 2027 revenue path (+8% then +5% a quarter from the $108B guide) gives FY2028 of about $528B. Nvidia's own guide (RWP-026, A; Zacks capture) is about +70% growth; even with Q1 FY27 revenue set to zero, 1.7 x (96.2 + 108 + 116.6) = $545B exceeds CTOL's path, and with a realistic Q1 (~$80B) the guide implies about $680B, 1.3x CTOL's path. CTOL's GW-fit therefore understates 2027 chips by about 1.3x relative to Nvidia's stated supply. See D02. |
| CM1-016 | PASS (A) | Company release. |
| CM1-017 | PASS (C) | |
| CM1-018 | PASS (C) | |
| CM1-019 | PASS (B) | |
| CM1-020 | PASS (C) | KuCoin names Citi Research, 14 Sep 2026. |
| CM1-021 | PASS (C) | |
| CM1-022 | PASS (B) | |
| CM1-023 | PASS (C) | |
| CM1-024 | PASS (C) | Note correction: 'Oracle denied delays' is not in the Tom's Hardware capture (no 'deny/denied' in the text). Remove or source it. |
| CM1-025 | PASS (B) | |
| CM1-026 | PASS (B) | |
| CM1-027 | PASS (B) | Quote is the Epoch paper's text as relayed by PYMNTS. |
| CM1-D01 | PASS-with-change | Year rows recomputed from the record; 2027 row changes as below (high end +0.10 -> +0.20, mode -0.10 -> -0.08). 2025-28 C, 2029-30 D agreed. |
| CM1-D02 | PASS-with-change (C) | All 64 rows of `margin_arithmetic.csv` recompute exactly (AI power = a26 x 90.6 + a27 x adds; chips = a26 x 90.6 + fill/1.25 + carryover; 10th/50th/90th = -0.318 / -0.141 / +0.080, mean -0.130, range -0.419 to +0.220). But the fill input inherits CTOL's path (CM1-015 caveat). Scaling the fill by 1.3 to match Nvidia's guide gives 10th/50th/90th = -0.26 / -0.06 / +0.22; by 1.5, -0.22 / +0.01 / +0.31; at PUE 1.15 and 1.3x, -0.24 / -0.02 / +0.27. The arithmetic does not support a +0.10 upper bound for 2027; its own upper tail is above +0.20 once the fill matches Nvidia's guide. |
| CM1-D03 | PASS (C) | -10 / 100, 115, 135 = -0.100, -0.087, -0.074; against ~192 GW all-DC, -0.052. Rests on CM1-014 (secondary of an uncaptured scenario). |
| CM1-D04 | ADJUST | See section 4. |
| CM1-D05 | ACCEPT at D, with conditions | Linear fit checked: drift +0.02/yr reproduces -0.10/-0.08/-0.05/-0.03 to within 0.01 (+0.023 fits within 0.005). With the adjusted 2027 mode (-0.08) the implied drift is about +0.017/yr; +0.02 still fine. Slope is unmeasured; D. |

Grade changes: none to the sourced claims' grades. CM1-005's *value* field is wrong (not its grade).

## 3. Arithmetic and conversions

- Stock end-2026 = 50 + 15.6 + 25 = 90.6 GW IT (CM1-013): the '50' is TechNews's 'about equal to 2027 additions' read as ~50 GW; fine as C.
- Triangular probabilities: current uniform -0.2/0/0.2 gives P(m < -0.1) = 0.25 (CM1.md correct); researcher's triangular -0.32/-0.10/+0.10 gives 0.524 ('about 52%' correct); the adjusted row below (-0.32/-0.08/+0.20) gives 0.39; -0.32/-0.10/+0.20 gives 0.42. CM1.md's 'about half the draws' becomes 'about 40%' under the adjusted row.
- CM1-017 note: 130k -> 260k over two years is +41%/yr; 51.2 on ~92 GW is +56% (90.6 gives +57%). Fine.
- RWP-026: 1.70/2.00 = 0.85 -> -0.15 (verified row) is the correct reading of the Nvidia 70%; CM1-005's 0.70 is not.

## 4. Proposed rows (range rule: CONVENTIONS.md section 2)

Prior row: `west.chip_margin` uniform -0.2 / 0 / 0.2, C, judgement. The run starts 2027Q1 (`configs/toy.yaml`), and the
model reads the row as a scalar at every t (`model/west.py:137`), so a drift row needs a code change.

| row | verdict | values | reason |
|---|---|---|---|
| `west.chip_margin` at 2027Q1 | **ADJUST** | **-0.32 / -0.08 / +0.20**, PERT (or triangular; the project's PERT mode convention), grade C | Centre moving to the chip-bound side is allowed: A/B sources for the sign exist (Nvidia transcript RWP-026 A, SemiAnalysis Mar and Oct 2026 B, Jassy B, DCF B), and the handoff rule puts the handoff central as the PERT mode in any case. Low end -0.32 is a widening (always allowed). **Narrowing the high end from +0.20 to +0.10 is not allowed**: it rests on C arithmetic with judgement AI shares (D02) and, once the fill matches Nvidia's guide, that same arithmetic's 90th percentile is +0.22. The 2026 record still has power binding locally (AWS racks in warehouses, Oct 2026, C; Microsoft's third-party delays, B, side ambiguous; SemiAnalysis's own grid headroom negative at end-2027, B). Widen-only union with the prior: high stays +0.20. Mode -0.08 rather than -0.10: corrected grid median about -0.06, D03 -0.07 to -0.10, RWP-026 -0.15 against plans (not against power). -0.10 would also be acceptable; -0.08 is the better-supported centre of those three readings. Log the before-range (-0.2/0/0.2) in the note. |
| `west.chip_margin_drift` (new) | **ACCEPT at D, conditional** | -0.04 / +0.02 / +0.07 per year, triangular, clamp start + drift x t to [-0.40, +0.25] | New row, D (slope unmeasured; the sign rests on reasoning plus two-sided 2029-30 evidence). Conditions: (i) implement the clamp; (ii) prefer the reversion form (drift = -k x start, k ~ U(0, 0.3)/yr) if the model can take it, since independent draws produce paths that diverge from zero in a quarter of draws; (iii) if it is added as a mechanism change rather than a parameter, follow the project's named-variant practice (D282) so the canonical run's change is attributable. Not a verifier's call which of those the row owner takes. |
| fallback constant `west.chip_margin` 2027-2030 | **ADJUST** | **-0.30 / -0.07 / +0.20**, PERT, grade C/D | Average of the year rows is C/D evidence; widen-only union with the prior keeps the high at +0.20. Low -0.30, mode -0.07 as proposed. |

Year rows (`margin_by_year.csv`) for the record: 2025 0/+0.08/+0.20 C (keep); 2026 -0.12/0/+0.12 C (keep; back-cast only);
2027 -0.32/-0.08/+0.20 C (adjusted); 2028 -0.30/-0.08/+0.10 C (high end lifted from +0.05: the only 2028 evidence is a C
secondary of a scenario, which cannot narrow); 2029 -0.30/-0.05/+0.15 D and 2030 -0.30/-0.03/+0.20 D (keep).

## 5. Article lines

- Line 1 as written: **reword**. 'had supply for about 70% of demand' is the CM1-005 misreading. Also 'the binding constraint had
  moved toward chips' overstates late 2026, when AWS was still staging racks for want of power. Safe version: *Western AI compute
  was power-bound in 2025, when Microsoft's chief executive said his problem was not chips but 'warm shells to plug into'. Through
  2026 both sides bound at once. Looking into 2027, Nvidia said in August 2026 that it expected to grow about 70% when its customers'
  forecasts pointed to doubling, because it was supply-constrained, and SemiAnalysis expects memory and logic to become the main
  constraint in 2027-28.*
- Line 2 as written: **reword**. '0-30% short' drops the power-bound tail that the evidence and the arithmetic both keep. Safe
  version: *On our reading of company statements and analyst capacity counts, the chips available in 2027 could run anywhere from
  about 30% short of the power ready to host them to about 20% in surplus, with a central estimate near 10% short. The gap is
  modest and the evidence for it is indirect: statements and capacity arithmetic, not a measured count.*
- Line 3 as written: **safe**, with one word: 'which looks like 2027-28' -> 'which on current evidence is 2027-28'. 'Beyond 2028 it
  is genuinely unclear whether chips or power will bind' is right.
- 'What it means' paragraph in CM1.md: change 'about half the draws' to 'about 40% of draws' under the adjusted row (0.39), and
  keep the conditional sentence ('it holds while chips, not power, are the short side').

## 6. Notes for the row owner

- CM1-005: fix the value/quantity (growth ~70% vs ~100%; supply/plans 0.85) before ingestion; the quote itself is fine.
- CM1-011 note ('US', 'narrower scope') and CM1-024 note ('Oracle denied') are unsupported by the captures; edit.
- D02: add a 'fill scaled to Nvidia's guide' case (x1.3) to `margin_arithmetic.csv` or state the bias in the note; the present
  grid is pessimistic on the chip side by construction.
- Nothing in this block was ingested; every row stays `unverified` in the project tables until the researcher's files are corrected
  and the claims re-run through the ingest path.
