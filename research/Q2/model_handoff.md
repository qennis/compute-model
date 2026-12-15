# Handoff: replacing the main model's node factor with yield-versus-drift curves

*Read only; nothing in the main model was edited.*

## What the main model does now
The relevant section is `ASSUMPTIONS.md`, Phase 4, "Node".
- **The rule.** Each yield subsystem's output multiplier is `exp(−cumulative drift)`. Drift is in yield units per quarter (B13b, grade C), written for multipatterning nodes. On the rest of the fleet, a yield subsystem drifts `node_x` times slower.
- **The factors.** `node_x` is 2 / 4 / 10 for overlay and 1.5 / 2.5 / 4 for focus.

## What Q2 finds
**A single constant factor cannot represent the physics.** Yield falls along a sigmoid in the physical error. All values below are relative yield Y/Y₀ from `curves/cliff.csv` and are fitted by

    Y_rel(Δ) = exp( −ln2 · (Δ / Δ50)^β )        (Weibull form)

Here Δ is the added post-correction error as a 3σ-equivalent in nm, Δ50 is the added error that halves yield, and β sets the steepness.

### Δ50 and β by node, P50 (P10–P90)

| Node | Overlay RSS: Δ50 (nm) | β | Overlay linear: Δ50 (nm) | β | Focus: Δ50 (nm) | β | CD: Δ50 (nm) | β |
|---|---|---|---|---|---|---|---|---|
| 28nm | 13.6 (11.1–17.3) | 3.5 | 10.8 (8.3–14.4) | 2.7 | 217 (158–295) | 2.6 | 13.0 (8.6–17.7) | 2.4 |
| 16/14nm | 6.8 (5.6–8.3) | 3.5 | 4.2 (3.2–5.7) | 2.3 | 126 (100–152) | 3.3 | 8.5 (6.8–10.5) | 3.2 |
| 7nm generic | 3.2 (2.4–4.3) | 2.5 | 1.3 (0.8–2.2) | 1.4 | 65 (52–78) | 3.6 | 4.5 (3.0–6.1) | 2.0 |
| SMIC N+2 | 3.7 (2.5–5.0) | 3.3 | 1.9 (0.9–3.1) | 1.9 | 65 (51–79) | 3.6 | 5.3 (3.5–7.0) | 3.3 |
| SMIC N+3 | 2.5 (1.7–3.5) | 2.4 | 0.9 (0.5–1.9) | 1.3 | 44 (30–64) | 2.9 | 3.6 (1.9–5.3) | 1.8 |
| CXMT G4 | 9.1 (6.6–12.0) | 2.2 | 6.5 (4.1–9.4) | 1.5 | 181 (119–263) | 1.7 | 12.2 (8.7–16.5) | 2.2 |

- **Which overlay column to use.** "RSS" means the drift adds in quadrature to today's overlay. Use it for drift the fab's loops turn into die-to-die scatter; it is the default. "Linear" adds the drift directly. Use it for a systematic error the fab cannot correct; it is the bound.
- **Where to read the β ranges.** The full P10–P90 ranges of β are in `cliff.csv`, in the `*_beta_*` columns.

## Recommended replacement
**Functional form.** Drop `node_x`. Give each fleet segment (the AI subfleet and the rest) a yield multiplier per channel c ∈ {overlay, focus, CD}:

    Y_seg(q) = Π_c  exp( −ln2 · (Δ_c(q) / Δ50_seg,c)^β_seg,c )
    Δ_c(q)   = sqrt( Σ_{s∈c} [ r_s · (1 − cover_s(q)) · q_s ]² )

- **Inputs.** `r_s` is subsystem s's physical drift in nm per quarter, and `cover_s` is the existing Chinese-servicer correction share. `q_s` is the number of quarters since that lever's service cut, following the existing per-lever clocks.
- **Combining subsystems.** Subsystems on the same channel combine by RSS, matching the curves.
- **Subsystem-to-channel map** (B13b rows):
  - **Overlay:** wafer-stage position measurement, wafer table and clamp, reticle stage, alignment sensor and baseline, calibration routines, fleet matching, and lens aberration through its distortion part.
  - **Focus:** level sensor, lens heating, immersion hood and water, wafer table flatness, and lens aberration through its best-focus part.
  - **CD:** line-narrowing and bandwidth, illuminator and beam delivery, and lens contamination and transmission through dose.

**Parameters.** Draw Δ50 and β per segment from the table above.
- **AI subfleet:** SMIC N+2 for logic, CXMT G4 for HBM. SMIC N+3 is a variant.
- **Rest of the fleet:** 28nm, with 16/14nm as a high-sensitivity variant. The rest is mostly 28nm and above (B14).
- **Overlay:** use the RSS column as the default and the linear column as a named variant.

**If the main model keeps drift in yield units** (as B13b does), use this translation instead of a node factor. A cumulative yield-unit drift D on the AI subfleet, where `Y_AI = exp(−D)`, corresponds to a physical error

    Δ = Δ50_AI · (D/ln2)^(1/β_AI)

and the rest of the fleet then has

    Y_rest = exp( −ln2 · (Δ/Δ50_rest)^β_rest )

The implied factor `D_AI / D_rest = (Δ50_rest/Δ50_AI)^β_rest · (D/ln2)^(1 − β_rest/β_AI)` is not constant.

### The implied node factor at the AI subfleet's halving point (D = ln 2)
Values are P50 (P10–P90), from `curves/node_factor.csv`.

| AI node | Against rest = 28nm: overlay RSS | Focus | CD | Against rest = 16/14nm: overlay RSS | Focus | CD |
|---|---|---|---|---|---|---|
| SMIC N+2 | 109 (26–527) | 25 (9–65) | 11 (3–53) | 9 (2–45) | 9 (3–25) | 5 (1.4–27) |
| SMIC N+3 | 443 (94–2,200) | 68 (19–253) | 31 (7–384) | 35 (8–200) | 29 (7–134) | 19 (4–206) |
| CXMT G4 | 4 (1.1–17) | 1.6 (0.4–6) | 1.1 (0.2–3.4) | 0.4 (0.1–1.4) | 0.3 (0.1–1.4) | 0.3 (0.1–1.2) |

**What this means for the main model:**
1. **For SMIC's AI logic, the current factor is too small by an order of magnitude or more.** Against a 28nm rest of fleet, the rest is essentially untouched at drift levels that halve AI yield. With the factor set at 2–10, the rest of the fleet loses too much under the cut and the AI subfleet's relative loss is understated.
2. **For CXMT's HBM DRAM, the factor is about 1** (0.3–4). This rests on CTS's area-and-exposure scaling: a small die with few critical exposures. The bottom-up EPE window disagrees, at 1.2 nm against a spec-based 3.4 nm (`operating_point.md`). Run a variant with HBM given the SMIC N+2 curve until interviews resolve it.
3. **The halving point moves with SMIC's operating point.** The linear-mode Δ50 for N+2 runs from 2.5 nm at 2.0 nm OPO to 0.8 nm at 4.5 nm OPO (`curves/operating_point_sweep.csv`). Draw `O` as a scenario parameter, not a constant.

## Quarters without service (provisional)
- **Status.** Q1 has no `drift_estimates.csv` yet. The combined curves (`curves/*_quarters.csv`, `all_nodes_quarters.png`) use grade-D placeholder rates (claim Q2-D-011), applied comonotonically:
  - overlay 0 / 0.33 / 1.0 nm per quarter;
  - focus 0 / 1 / 3 nm per quarter;
  - CD 0 / 0.12 / 0.35 nm per quarter.
- **Quarters to half yield, P10 / P50.**

  | Node | P10 | P50 |
  |---|---|---|
  | SMIC N+3 | 2.0 | 6.3 |
  | 7nm generic | 2.7 | 8.4 |
  | SMIC N+2 | 3.0 | 9.5 |
  | 16/14nm | 5.9 | 18 |
  | CXMT G4 | 7.1 | 21 |
  | 28nm | 11.6 | more than 24 |

  The P90 is more than 24 quarters everywhere, because the low-rate tail is "loops hold".
- **Treat these as a format, not a result.** The robust deliverable is the Δ50/β table. Quarters to half is about Δ50 divided by the rate of the dominant channel, slightly fewer once channels combine (N+2: 3.67 / 0.33 ≈ 11 against 9.5 combined), for whatever rates Q1 produces. `run_curves.py` reads `research/Q1/drift_estimates.csv` (nm per quarter) automatically.
