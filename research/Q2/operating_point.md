# SMIC and CXMT operating points: how much overlay margin is left today

**Bottom line.** The public record cannot tell whether SMIC N+2 is litho-limited or defect-limited. Both readings fit the reported 30–40% Ascend yields.

| Reading | SMIC's operating point | Linear ΔOV50 | RSS ΔOV50 |
|---|---|---|---|
| Defect-limited | W/O ≈ 1.15–1.6 | ≈ 1.7–2.5 nm | ≈ 3.5–4.0 nm |
| Litho-limited | W/O ≈ 0.70–0.76 | ≈ 0.8–0.9 nm | ≈ 2.75–2.8 nm |

W/O is the overlay window over today's on-product overlay. ΔOV50 is the added on-product overlay (3σ, nm) that halves yield: linear for a systematic offset, RSS for drift that looks random from die to die.

The two readings differ by a factor of about 2–3 in how much uncorrected systematic drift SMIC can absorb. **This is the single most valuable thing to narrow by interview.**

All figures come from `curves/operating_point_sweep.csv` (650 mm² Ascend die, 10,000 draws) and `curves/cliff.csv`. Claim ids refer to `claims.csv`.

## SMIC N+2 (Ascend 910B/C): the inference chain

1. **What the node needs: an overlay window W of 2.5 / 3.1 / 3.8 nm** (Q2-D-003, C). This is the generic 7nm spec scaled by N+2's tightest pitches.
   - Generic 7nm spec: ASML 2.5 nm (Q2-1-021, A), CTS 3.0 nm (Q2-1-041, C), IRDS 3.6 nm 3σ (Q2-1-033, A).
   - N+2 pitches: M0–M2 of 40–42 nm and CGP of about 63 nm, derived from SemiAnalysis's measured N+3 shrinks (Q2-2-003…006, A; Q2-D-002).
   - That κ ≈ 4.5 means "window = spec" is checked against ASML's 2014 and 2018 overlay–yield data (Q2-D-001).
2. **What the tools deliver: today's OPO is 2.0 / 2.75 / 3.5 nm (3σ)** (Q2-D-007, C).
   - SMIC Shanghai has about 24 NXT:1980i and 7 NXT:2050i (B14; CTS Appendix E).
   - NXT:1980Di: 2.5 nm matched-machine overlay (W1-144, A). CTS puts its production OPO at 3.0–3.5 nm.
   - NXT:2050i: about 1 nm single-machine overlay (Q2-3-021, C), so roughly 2.0 nm OPO if SMIC's critical layers run on it.
3. **The model's overlay yield at a 650 mm² die and 38 critical exposures:**

   | OPO (nm) | Overlay yield, P50 (P10) |
   |---|---|
   | 2.0 | 1.00 (0.996) |
   | 2.75 | 0.985 (0.87) |
   | 3.25 | 0.92 (0.65) |
   | 4.0 | 0.68 (0.31) |
   | 4.5 | 0.48 (0.16) |

   The NXT:1980i figure of CTS's own Table 14 (89%) falls inside this range.
4. **What SMIC reports: about 30–40% die yield.** Every report is secondary and none defines yield.
   - About 20% in early 2024 rising to about 40% by February 2025, per the FT via TrendForce (Q2-3-008, C).
   - About 30% wafer yield for the 910B in September 2025, with 70% "no earlier than 2027", per Morgan Stanley (Q2-3-009, C).
   - CTS uses [30, 40, 50] for NXT:2050i/2100i and [18, 32, 45] for NXT:1980i (Q2-C-010). The 1980i case fits SMIC's mostly-1980i fleet better.
   - Older and weaker: 20% (W4-044, C), and "below 50%" for the small Kirin 9000s die (Q2-3-024, C).
5. **A leading fab's non-litho yield at 650 mm² is about 0.54 / 0.64 / 0.71.** This is CTS's line, non-patterning and random-defect yield at D0 = 0.06 (Q2-C-001…004), times the focus-dose window. The 30–40% that SMIC reports is about **0.47–0.63 of it**. Two readings bracket the gap:
   - **Defect-limited.** Critical layers run at about 2.0–2.75 nm OPO, so overlay yield is about 0.98 or more.
     - The gap is then random defects and process: a defect density D0 of **0.17–0.25 per cm²**, which is 3–4 times CTS's TSMC-like 0.06.
     - Margin: W/O ≈ 1.15–1.6. Linear ΔOV50 ≈ 1.7–2.5 nm; RSS ΔOV50 ≈ 3.5–4.0 nm.
   - **Litho-limited.** All of the gap is overlay.
     - This needs an effective OPO of about 4.1–4.5 nm at the central window (modelled die yield 0.40 at 4.1 nm, 0.30 at 4.5 nm), or about 3.4–3.75 nm if the window is at its low end (about 2.6 nm). That is W/O ≈ 0.70–0.76: SMIC running its critical layers on poorly matched 1980i-class tools.
     - Margin: linear ΔOV50 ≈ 0.8–0.9 nm; RSS ΔOV50 ≈ 2.75–2.8 nm.
6. **Weak evidence favouring the defect-limited reading for the trend.** Reported yield doubled from 2024 to 2025 (Q2-3-008) while the scanner fleet barely changed. NXT:1970i/1980i exports have needed a Dutch licence since September 2024 (B17). Learning curves of that size are typical of falling defect density. But fab overlay control also improves with learning, so this does not settle the *level*. Grade: C at best.

**Model central (all draws, 500 mm² die):** W/O = 1.18 (P10–P90: 0.83–1.69). Overlay yield today is 0.99 (P10: 0.76).

**Interview targets:**
- which tools expose N+2's overlay-critical layers;
- the measured on-product overlay (mean + 3σ) on the worst layer;
- that layer's overlay spec or design-rule margin;
- the yield-loss Pareto between litho and defectivity.

## SMIC N+3 (Kirin 9030)

- **The window is tighter: 2.0 / 2.5 / 3.0 nm** (Q2-D-004, C). The SAQP M0 sits at a 32.5 nm pitch (Q2-2-003, A).
- **More exposures: 38 / 46 / 55** (Q2-D-006, D). The basis is a forum reading of one more M0 cut exposure (Q2-2-008, D) and via layers needing 3–4 masks on some layers (Q2-2-036, C).
- **Same tools.** W/O = 0.95 (P10–P90: 0.68–1.37). Overlay yield today at 500 mm² is 0.88 (P10: 0.37). Linear ΔOV50 = 0.94 nm (0.46–1.9); RSS = 2.5 nm (1.7–3.5).
- **Reported yields are thin.** 30–40% (Q2-3-013, D) and "as low as 20%" (W4-036, D), mostly for a small mobile die, which has a much smaller exponent m.
- **Inference.** On any reading, N+3 sits at or past the knee of the overlay curve. The model's focus-window term also shows thin margin at the low end of the DOF range: today's window yield has a P10 of 0.70, which looks implausible for a node in volume. That points to the low DOF values (45 nm) being too pessimistic, and to DOF being an interview item.

## CXMT G4 (16nm-class DRAM, HBM die)

- **Window: 2.5 / 3.3 / 4.0 nm** (Q2-D-005, C), from ASML D1xH 4 nm, IRDS 3.4–3.6, ITRS 0.2 × half pitch and KLA 2–3 nm.
- **OPO: 2.5 / 3.25 / 3.75 nm** (Q2-D-007), since CXMT runs mostly NXT:1980i.
- **Overlay yield today: 0.995** for a 100 mm² die with 11 critical exposures (P10: 0.94).
- **Reported:** HBM3 front-end yield of about 30–35%. Two independent estimates agree: ChosunBiz 30% and SemiAnalysis 35% (Q2-3-010, B). DDR5 claims run from 80% down to 10–20% (Q2-3-011, D).
- **Inference.** Under the spec-based window, overlay explains almost none of CXMT's HBM gap; defectivity, process and design do. Under the bottom-up EPE window (1.2 nm, Q2-D-012, D), overlay would dominate. The two framings disagree by a factor of three here, more than at any logic node.
- **Interview targets:** CXMT's overlay spec and measured OPO on the storage-node contact / landing-pad and bit-line contact layers, and whether those layers run on 1980i or 2050i.

## Grades
- **The window (S):** B for generic 7nm, C for the SMIC and CXMT derivations.
- **OPO:** C. The tool mix is B, but which tools run the critical layers is unknown.
- **Reported yields:** C/D.
- **The operating point:** C overall, and explicitly a range rather than a point.
