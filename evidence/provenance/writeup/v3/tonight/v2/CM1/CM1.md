# CM1: is Western AI compute chip-bound or power-bound, 2026-2030? (`west.chip_margin`)

Block CM1, night of 12-13 Nov 2026. 29 evkit captures (http tier, `--no-unblock`, burner User-Agent, 0 Bright Data credits, logged in
`research/credits.log`). Claims are in `claims.csv` (CM1-001..027 sourced, CM1-D01..D05 derived), built by `build_claims.py`. The script
checks every quote as a substring of its capture's extracted text (`_scratch/CM1/_text/`), and all 27 pass. It also writes
`margin_by_year.csv` (the graded range by year) and `margin_arithmetic.csv` (the 2027 stock arithmetic, 64 cases). Nothing was ingested,
and every row is `unverified` until an other-model verifier re-opens it.

**The row today** (`params/west.csv`, `docs/ASSUMPTION_REGISTER.md`): `west.chip_margin` is uniform -0.2 / 0 / 0.2, ratio, grade C,
"judgement", and it is constant over the run. The model sizes chips as N_W·p_W = (1 + m)·P_W0(t)·η_W, and the run starts in 2027Q1. Here
m means *chips available, in the power they would draw, relative to AI power ready to host them, minus 1*. m < 0 means chip-bound and
m > 0 means power-bound. CM0 showed that optics (and any chip-side input) bites only in chip-bound draws.

## Findings

**1. 2025: chips ran ahead of power (m > 0).** This is already in the evidence. Nadella (Nov 2025, PW-GATE-043/044) said "It's not a supply
issue of chips. It's actually the fact that I don't have warm shells to plug into". Epoch's AI-chip power capacity grew about 24% a quarter
against energised data-centre growth of about 5% a quarter (PW-GATE-020). Grade C. Range 0 / +0.08 / +0.2.

**2. 2026: both sides bind, roughly balanced (m ≈ 0).**
- Power side:
  - Business Insider (Oct 2026, via IBTimes, CM1-023, C) reported that AWS took GB300 racks early and held some in warehouses "because certain AWS facilities lacked the power needed to operate it". The first tranche was about $5B, with about $3B a month projected. Against Amazon's roughly $200-220B of 2026 capex, that staged hardware is small and temporary.
  - CBRE (H1 2026, CM1-022, B) reports primary-market vacancy of 1.4% (Northern Virginia 0.2%), with "power constraints … extending completion timelines". There is no energised-but-empty slack to rent.
  - Nvidia (Feb 2026, in the RWP-026 notes): "Every data center is power constrained".
- Chip side:
  - SemiAnalysis (12 Mar 2026, CM1-006/007, B): "There is simply not enough advanced logic and memory fabrication capacity to support the pace of compute deployments"; "For the next 2 years, TSMC will not be able to add enough capacity to fully meet demand."
  - The CoWoS supply-demand gap was about 20% in mid-2026, narrowing to about 10% by year-end (TrendForce/EDN, CM1-018, C).
- Ambiguous:
  - Microsoft (28 Oct 2026, CM1-001/002, B): "third-party providers of graphics processing units had delays that will push out some available capacity until the first half of 2027". The providers are neoclouds (CoreWeave, IREN, Nebius), whose delays have been buildings as often as chips.
  - Alphabet: outside compute "came online only at the very end of Q3" (CM1-003, B).
  - CoreWeave had more than 1.7 GW active against more than 4.6 GW contracted (CM1-016, A). That is a pipeline ratio, not a test of which side binds.
- Range -0.12 / 0 / +0.12, grade C.

**3. 2027: the shortage moves to chips (m < 0).** This is the year the model starts in.
- Nvidia (26 Aug 2026): "At this point we have supply for 70%. ... Our demand is much higher than that" (CM1-005, B; A version RWP-026). The figure is for fiscal 2028, which is about calendar 2027, and it is measured against customers' plans, not against power.
- Jassy (29 Oct 2026, CM1-004, B): "There's only so many chips that provider can provide each year. Everybody gets an allocation."
- SemiAnalysis (19 Oct 2026, CM1-008..012, B):
  - power is "largely solved" through behind-the-meter generation, which Data Center Frontier calls the "aggressive position";
  - more than 24 GW is in advanced construction for 2027, and 51.2 GW of net DC IT capacity will be added ex-China in 2027 against 25 GW in 2026;
  - "memory and logic possibly becoming the new #1 constraint in 2027-28".
- Memory: TrendForce says DRAM will be "tight through 2027" and Nvidia is weighing lower HBM stacks for Rubin Ultra (CM1-019, B). Citi puts the 2027 DRAM deficit at 8.7% (CM1-020, C).
- Stock arithmetic (CM1-D02, `margin_arithmetic.csv`): 64 cases, using a stock of about 90.6 GW IT ex-China at end-2026 and CTOL's estimate that Nvidia's revenue path fills 15-20 GW (likelier) or 28-37 GW (wider) of 2027 halls (CM1-015, C). Across the cases the 10th / 50th / 90th percentiles are -0.32 / -0.14 / +0.08. The dominant uncertainty is $/GW, which differs about 2x between CTOL's two readings.
- SemiAnalysis's own joint chip-and-DC view is milder (finding 4), so the centre is set at -0.10.
- Range -0.32 / -0.10 / +0.10, grade C.

**4. 2028: still chip-bound, by a small margin.**
- SemiAnalysis's accelerator team (via KuCoin, CM1-014, C) sees "a potential surplus of approximately 10 gigawatts (GW) of data center capacity relative to available AI chips by the end of 2028". On an AI stock of 100-135 GW that is -0.07 to -0.10 (CM1-D03). Against all DC capacity it would be about -0.05.
- Citi: DRAM deficit 9.7% and HBM deficit 36% by 2028 (CM1-020, C).
- CoWoS roughly doubles from about 130k to about 260k wafers a month by end-2028 (CM1-017, C).
- Range -0.30 / -0.08 / +0.05, grade C.

**5. 2029-2030: the direction is open.**
- Toward balance: new memory fabs land from 2028, and CoWoS (and Intel EMIB) keeps ramping.
- Toward power-bound again:
  - SemiAnalysis's grid model (Jun 2026, CM1-025/026, B) gives "barely 15GW of net-new ELCC capacity being added annually"; headroom "turns negative by 2027"; the US DC build-out runs from +21 GW (2026) to +84 GW (2030), and behind-the-meter must carry "well over half of new US datacenters in 2028+".
  - Epoch (Apr 2025, CM1-027, B) found that chips and capital for the 2030 leading supercomputer "can likely be met" and that power (9 GW) is the doubt.
- Toward chip-bound: SK hynix's CEO sees memory demand above capacity "beyond 2030" (CM1-021, C, a seller's statement).
- 2029: -0.30 / -0.05 / +0.15. 2030: -0.30 / -0.03 / +0.20. Grade D.

**6. Is a drifting margin supported?** Partly.
- The record shows a clear move from power-bound (2025) to roughly balanced (2026) to chip-bound (2027-28). Over 2026-2028 every chip-side source says the same thing, so a margin that starts negative in 2027 is supported (C).
- After 2028 the evidence gives only the sign of the drift, toward zero:
  - halls without chips slow new construction;
  - the chip and memory fabs ordered in 2026 land from 2028;
  - power could re-bind by 2030.
- The slope is not measured anywhere. A start-plus-linear-drift pair fits the year centres (-0.10, -0.08, -0.05, -0.03) to within 0.01 with a drift of about +0.02 a year. The drift row is still a judgement (D).
- A better form would be reversion toward 0, with drift = -k·start and k from 0 to 0.3 a year. Two independent rows are acceptable if start + drift·t is clamped.

**What it means for CM0 and the article.** Under the current uniform row, 25% of draws are chip-bound (m < -0.1). Under the proposed start (triangular -0.32 / -0.10 / +0.10), about 52% are chip-bound and none are power-bound beyond +0.1 at the start. Chip-side retaliation (optics/InP, gallium, germanium, any input into accelerators, memory or packaging) therefore bites in about half the draws in 2027-28, against a quarter today. Power-side levers (transformers, batteries, UPS) bite less early and more if the drift turns positive. This supports Quinn's path (2), cutting supply to the Western AI build-out, as the sharper lever in 2027-28. That conclusion is conditional: it holds while chips, not power, are the short side.

## Article lines

- Western AI compute was power-bound in 2025, when Microsoft had chips it could not plug in. By late 2026 the binding constraint had moved toward chips and memory: Nvidia said it had supply for about 70% of demand, and SemiAnalysis expects memory and logic to become the main constraint in 2027-28.
- On our reading of company statements and analyst capacity counts, chips available in 2027 run roughly 0-30% short of the power ready to host them, with a central estimate near 10%. That is a modest gap, and the evidence for it is indirect.
- That matters for retaliation: a cut to inputs that go into chips, optics or memory bites while chips are the short side, which looks like 2027-28. Beyond 2028 it is genuinely unclear whether chips or power will bind.

## What we could not find

- Any direct, measured count of chips (or GW of accelerators) waiting for power against power (GW energised) waiting for chips, for the West as a whole. All evidence is statements, local anecdotes or third-party arithmetic.
- The SemiAnalysis accelerator-model note behind the "~10 GW surplus by end-2028" figure (only a secondary summary was captured). Also the paywalled datacenter/power sections of "The Great AI Silicon Shortage" and "Datacenters 2027".
- Microsoft's official FQ1 2027 transcript wording (Hood's remarks are reported speech), and whether the delayed third-party capacity was late on buildings, power or GPUs.
- CoreWeave/Nebius/Oracle Q3 2026 statements that say which side delayed energisation. Nebius Q3 2026 was not found, and Meta's Q3 2026 transcript (captured, C-87359b8e516b1976) says nothing specific on power vs chips.
- Gartner's "40% of AI data centres power-constrained by 2027" (gartner.com 403) and Utility Dive's 2026 delay pieces (403). None were used.
- An Epoch fleet-level (not frontier-site) chip-vs-power projection for 2027-2030.
- A clean AI share of DC capacity. The AI shares in the 2027 arithmetic (0.35-0.5 of the stock, 0.7-0.85 of additions) are judgement.

## Proposed rows

| row | low | central | high | unit | dist | grade | vs current | basis |
|---|---|---|---|---|---|---|---|---|
| `west.chip_margin` (value at 2027Q1) | -0.32 | -0.10 | +0.10 | ratio | triangular | C | **shifts and re-shapes**: centre 0 → -0.10 (chip-bound); low widens -0.20 → -0.32; high narrows +0.20 → +0.10 | CM1-D01/D02/D03/D04; margin_by_year.csv 2027 |
| `west.chip_margin_drift` (new; per year from 2027Q1) | -0.04 | +0.02 | +0.07 | ratio / year | triangular | D | new row (today the margin is constant) | CM1-D05; centres -0.10 / -0.08 / -0.05 / -0.03 for 2027-30; clamp start + drift·t to [-0.40, +0.25] |
| fallback if no drift row: `west.chip_margin` constant over 2027-2030 | -0.30 | -0.07 | +0.12 | ratio | triangular | C/D | centre 0 → -0.07; low widens; high narrows slightly | average of the 2027-2030 year rows |

Notes for the row owner:
1. Prefer reversion (drift = -k·start, k ~ U(0, 0.3)/yr) over independent draws if the model can take it.
2. The 2026 row (-0.12 / 0 / +0.12) is the right value only for any pre-2027 back-cast.
3. Keep the parameter note candid: none of these ranges is a measured margin. They are statements and capacity arithmetic converted with stated assumptions.
