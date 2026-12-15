# Q2 yield-versus-drift model

Computes die yield against **added** scanner error (overlay, focus, die-level CD), per node, with P10/P50/P90 bands from a Monte Carlo over sourced input ranges.

## Files
- `yield_model.py`: the model. Every assumption is at the top as `(P10, P50, P90, unit, claim_ids, grade, distribution)`.
- `run_curves.py`: runs everything and writes `../curves/*` and `../node_parameters.csv`. Takes about 5 minutes for 10,000 draws per node.
- `validate_cts.py`: reproduces CTS Appendix C, and fits the ASML 2014 and 2018 overlay–yield data. Writes `../curves/validation_cts.csv`.

```
cd research/Q2/model
python3 validate_cts.py
python3 run_curves.py
```
Needs numpy, scipy and matplotlib.

## Structure
`Y_die = Y_base × Y_overlay × Y_window`

- **Y_overlay.** This is CTS's form, generalised: `(1 − P_ref)^m`, where `m = √(A/100)·L/14`.
  - `P_ref = P(|o| + |c|/2 > W)`.
  - `o` is the die-level 2-D overlay error, Rayleigh with σ = O_eff/3. `c` is the added die-level CD error; an edge moves by c/2.
  - `W = S·√(κ/4.5)`. With no added CD error this is exactly CTS's `exp(−κ(S/O)²)`. κ = 4.5 means the overlay window equals the node's OPO spec S, with O read as 3σ (claim Q2-D-001).
  - Added overlay combines with today's error in one of two ways:
    - **RSS** (default): `O_eff = √(O² + ΔOV²)`, for drift that looks random from die to die once the fab's loops have run.
    - **Linear** (bound): `O_eff = O + ΔOV`, for a systematic error the fab cannot correct.
- **Y_window.** This is the elliptical focus–dose process window, `(f/F)² + (d/E)² ≤ 1`.
  - F = DOF/2 and E = half the exposure latitude.
  - The focus error f comes from today's total focus error (XT:1900i, measured) plus the added focus error.
  - The dose-equivalent error d comes from today's global CDU plus the added CD error divided by the dose sensitivity.
  - The term uses the same exponent m. It replaces CTS's constant Y_residual (0.97–0.99), and that constant is now a check. The model's loss at zero added error comes out at 0–2% at P50. At the low-DOF P10 it is about 4% for 7nm and N+2 and about 30% for N+3, which flags N+3's low DOF tail as too pessimistic.
- **Y_base** = line × non-patterning × random-defect yield from CTS. It cancels in the relative curves.
- **Bottom-up cross-check.** `W_bu = pitch/4 − z_N·σ_loc − CDg/2` (claim Q2-D-012). It is reported beside the spec-based W and is not used in the curves.

## Validation
- **CTS reproduction.** With CTS's inputs the code reproduces Appendix C to within 1 point (`../curves/validation_cts.csv`):
  - Table 12, Y_random: exact.
  - Table 14, Y_overlay for NXT:1980i at 7nm: [76, 89, 96] against CTS's [77, 89, 96].
  - Table 9, die yield: every cell exact, except 1980i at 7nm, which gives [49, 59, 68] against [49, 60, 68].
- **An independent test of the functional form.** ASML's 2018 investor-day slides give three points of after-etch overlay against the share of good die: 5.35 nm → 61%, 3.26 nm → 90%, 2.1 nm → 98%. One curve `(1 − exp(−a/O²))^m` fits all three, predicting 0.61 / 0.90 / 0.99. The fitted window is W = 2.2 nm, a leading-edge node.
- **What the ASML 2014 slide pins down.** The slide CTS fits is 20nm, 100 mm², 14 passes: <1% loss at 5 nm against ~4% at 6 nm.
  - With m = 1, the slide's own geometry, κ = 4.6 reproduces both points (1.0% and 4.1%).
  - Letting m float, and reading "<1%" as 0.5–1%, gives κ = 4.5–6.9.

  The model samples κ over 4.5 / 4.6 / 5.5 as a structural range.

## Known limits
- **Exposure scaling.** Every critical exposure counts the same, as in CTS. CTS notes that real overlay loss is often dominated by one or two layers (Q2-C-007), so per-layer structure is an interview question.
- **Correlated errors.** Errors are treated as independent between layers. Correlated drift, such as a stage-grid error seen by every layer, would act more like the linear variant.
- **DRAM.** DRAM uses the logic structure with a 100 mm² die and 11 exposures. This makes DRAM look robust: its exponent m is small. The bottom-up window disagrees (1.2 nm against a spec-based 3.4 nm). This is the largest structural uncertainty for CXMT.
- **The quarters curve** uses provisional grade-D drift rates (claim Q2-D-011). `run_curves.py` reads `research/Q1/drift_estimates.csv` instead once it exists, with columns `channel` (overlay / focus / cd), `low`, `central`, `high` in nm per quarter, and optionally `unit`.
