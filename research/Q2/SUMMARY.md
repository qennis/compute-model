# Q2 summary: how much yield scanner drift costs, by node

**Answer.** Advanced nodes are far more drift-sensitive than mature ones. The added overlay they tolerate is about 4–5× smaller than at 28nm when drift scatters from die to die, and 6–12× smaller when it is a systematic offset. For SMIC N+2, though, the margin left today is uncertain by about 2.5×, and that is the open question.
- **The cliff.** The added post-correction overlay that halves yield is 0.9–3.7 nm at SMIC N+2 and N+3. At 28nm it is 11–14 nm.
- **Today's margin.** We cannot tell whether SMIC sits just above the knee or with modest headroom. The public record fits both a litho-limited and a defect-limited reading of its 30–40% Ascend yields.

## What is known, by grade
**136 claims** in `claims.csv`: 128 accepted or corrected, 8 rejected, mostly duplicates. Of the accepted, 46 are A, 7 B, 67 C and 8 D. The verifier re-opened the sources in Chrome and checked their text with pdf.js. 13 claims carry "not re-verified" notes: relays, derivations, and pages that could not be reached (SPIE paywall, WikiChip down, 3DNews). None feeds the curves; one (Q2-2-042) feeds the bottom-up cross-check. 20 claims were corrected, typically for page, quote or misreading. Q1 claims are cited by `W#-###`.

**A: measured or primary**
- **Overlay-yield calibration (ASML).**
  - 2014 investor day, 20nm, 100 mm² die, 14 passes: under 1% die loss at 5 nm OPO, about 4% at 6 nm (Q2-1-025).
  - 2018 investor day, after-etch OPO: 5.35 nm → 61% good die in spec, 3.26 nm → 90%, 2.1 nm → 98% (Q2-1-013).
- **Overlay requirements and roadmaps.**
  - ASML OPO roadmap: 7 nm at 28nm, <5 nm at 20/16/14, <3.5 nm at 10, 2.5 nm at 7nm (Q2-1-021).
  - IRDS 2020 overlay, 3σ: 3.6 nm at "7", 3.0 at "5" (Q2-1-033); DRAM 3.4–3.6 nm (Q2-1-034).
  - ITRS 2007: overlay ≈ 0.2 × DRAM half pitch (Q2-1-038).
  - Burn Lin (TSMC): about 0.21 × poly half pitch (Q2-1-012).
- **SMIC N+3 pitches (SemiAnalysis teardown):** fin 30–32 nm (SAQP); M0 32.5 nm (SAQP); M1 38 nm; M2 40 nm; CGP 57 nm. Each is stated as a shrink from N+2, which gives N+2's M0–M2 of 40–42 nm and CGP of about 63 nm (Q2-2-001…006, Q2-D-002).
- **Process window.** Usable DOF of 70–86 nm at 5% EL on a 10nm-node triple-patterned M1 (Q2-3-006). ArFi dose sensitivity 0.70–0.94 nm per %, with EL of 10–12% (Q2-1-030). XT:1900i focus 23 nm 3σ and CDU 1.1 nm (Q2-1-026/027).
- **EPE statistics (Mack/Fractilia).** The overlay window shrinks from 3.5 to 0.5 nm as σ_OVL goes from 0.8 to 1.2 nm (Q2-1-005). Design-rule values need testing at 7–8σ (Q2-1-016).

**B: two or more independent sources**
- Generic-7nm overlay window of 2.5–3.6 nm, from ASML, CTS and IRDS.
- CXMT G4 pitches of 29.8 / 41.7 / 47.9 nm, 16 nm F (TechInsights; Q2-2-011…013).
- CXMT HBM3 front-end yield of about 30–35%, from ChosunBiz and SemiAnalysis (Q2-3-010).
- GlobalFoundries 7nm at 30 / 56 / 40 nm, alongside CTS's N7 assumptions (Q2-2-034).

**C: single secondary or derivation**
- Every reported SMIC yield: about 20% → 40% from 2024 to 2025 (FT, Q2-3-008); 30% in September 2025 (Morgan Stanley, Q2-3-009). None defines yield.
- The SMIC N+2, SMIC N+3 and CXMT windows (Q2-D-003/004/005).
- Today's OPO at SMIC: 2.0–3.5 nm, from 24 NXT:1980i plus 7 NXT:2050i (Q2-D-007).
- CTS's yield factors (Q2-C-001…011).

**D**
- Forum readings of SMIC M0 exposure counts.
- The N+3 critical-exposure count.
- DOF at 28nm, N+3 and DRAM.
- Unsourced press yield claims for CXMT DDR5 and SMIC 5nm (Q2-3-011, Q2-3-013), and the bottom-up window (Q2-D-012).
- **All drift rates per quarter (Q2-D-011)**: Q1 found no NXT tolerance-and-interval pair, and its `drift_estimates.csv` does not exist yet.

## The model
- **Structure.** `research/Q2/model/` extends CTS's overlay-yield form to a die-level EPE model: the overlay window is consumed by die-level CD error, and an elliptical focus–dose process window is added.
- **Validation.** It reproduces CTS Appendix C to within 1 point. One curve shape fits ASML's three 2018 points, which are independent of CTS's fit.
- **A new reading of CTS's κ = 4.6.** It means the die fails once 2-D overlay exceeds the node's OPO spec, with OPO read as 3σ. With the slide's own geometry (m = 1), ASML's two 2014 points pin κ near 4.6.

## The cliff at each node
Values are P50 (P10–P90), relative to today. ΔOV50 is the added overlay (3σ, nm) that halves yield. "RSS" means the drift becomes die-to-die scatter, the default; "linear" means it is a systematic offset that is not corrected, the bound.

| Node | Window W / today's OPO | ΔOV50 RSS (nm) | ΔOV50 linear (nm) | Focus Δ50 (nm) | CD Δ50 (nm) |
|---|---|---|---|---|---|
| 28nm | 2.1 (1.8–2.6) | 13.6 (11–17) | 10.8 (8.3–14) | 217 | 13.0 |
| 16/14nm | 1.36 (1.16–1.63) | 6.8 (5.6–8.3) | 4.2 (3.2–5.7) | 126 | 8.5 |
| 7nm generic (NXT:1980i) | 0.96 (0.78–1.18) | 3.2 (2.4–4.3) | 1.3 (0.8–2.2) | 65 | 4.5 |
| SMIC N+2 | 1.18 (0.83–1.69) | 3.7 (2.5–5.0) | 1.9 (0.9–3.1) | 65 | 5.3 |
| SMIC N+3 | 0.95 (0.68–1.37) | 2.5 (1.7–3.5) | 0.9 (0.5–1.9) | 44 | 3.6 |
| CXMT G4 (100 mm² HBM die) | 1.06 (0.77–1.46) | 9.1 (6.6–12) | 6.5 (4.1–9.4) | 181 | 12.2 |

- **Shape.** The curves are steep sigmoids: Weibull β ≈ 2–3.5 for RSS overlay, focus and CD, and 1.3–1.9 for linear overlay. The first 10% of yield is lost at about 0.55 × Δ50 under RSS and 0.25–0.4 × Δ50 under linear. For SMIC N+2 that is 2.1 nm RSS and 0.7 nm linear.
- **The node factor.** At the AI subfleet's halving point, the implied factor against a 28nm rest of fleet is about 100× for overlay, 25× for focus and 11× for CD (SMIC N+2). The main model's current 2 / 4 / 10 understates the gap; see `model_handoff.md`.
- **Overlay comes first under the placeholder rates.** Focus needs tens of nm of added error before it matters, because usable DOF is about 2–5× today's 29 nm (3σ) focus error. Which channel binds first depends on the real drift rates.
- **CXMT is an exception, with a caveat.** It looks robust only because of CTS's die-area and exposure-count scaling.

## Quarters without service (provisional, grade D)
On placeholder rates (overlay 0.33 nm a quarter central, 1.0 nm high), yield halves in about 9.5 quarters at the central rate for SMIC N+2 (P10: 3.0) and 6.3 for N+3. For 28nm it takes more than 24. Treat these figures as a format: quarters to half ≈ Δ50 ÷ rate of the dominant channel (slightly fewer once channels combine), for whatever rates Q1 sources.

## The biggest remaining uncertainty
**SMIC's operating point.** The two readings imply different margins:

| Reading | What it requires | W/O | Linear ΔOV50 |
|---|---|---|---|
| Litho-limited | All of the yield gap is overlay: an effective OPO of about 4.1–4.5 nm | ≈ 0.70–0.76 | about 0.8–0.9 nm |
| Defect-limited | Critical layers on 2050i-class tools at 2–2.75 nm, and a D0 3–4× TSMC's | 1.15–1.6 | 1.7–2.5 nm |

The yield doubling over 2024–25 on a nearly fixed fleet leans weakly towards the defect-limited reading.

Next in line:
- whether drift reaches product as a systematic offset or as scatter (about 2× on Δ50);
- the real overlay-critical layer count, and whether one or two layers dominate;
- for CXMT, the gap between the spec-based and bottom-up windows (3.4 nm against 1.2 nm).

`interview_questions.md` targets all four. The operating point is written up in `operating_point.md`.
