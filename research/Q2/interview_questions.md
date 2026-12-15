# Interview questions for litho process engineers

**Who to ask:** litho and process-integration engineers at TSMC, Samsung or GlobalFoundries with 7nm-class DUV multipatterning experience; former SMIC or CXMT litho staff; ASML application engineers; and KLA or ASML overlay-metrology people.

**Why these questions:** each one narrows the input that moves the answer most, listed in order of value. The inputs are the operating point (W/O), the critical-layer count and structure, the drift mode, and the drift rate. Claim ids refer to `claims.csv`.

## A. Operating point: overlay margin today (highest value)
1. On a 7nm-class DUV multipatterning flow (N7, or an N+2 analogue), what is the **on-product overlay spec** for the tightest layers, such as M0/M1 cut and block masks, V0/V1 and the gate cut? Is it quoted as mean + 3σ or as 3σ? *(Model window 2.5–3.8 nm; Q2-D-003.)*
2. What **OPO do you actually run** on those layers, after etch, with full high-order corrections? And how does it differ between NXT:1980i-class and 2050i/2100i-class tools? *(Model 2.0–3.5 nm; Q2-D-007.)*
3. At SMIC N+2 and N+3, are the overlay-critical layers exposed on **NXT:2050i, or on NXT:1980i with matched-machine correction**? Are critical layers chuck-dedicated?
4. When yield is lost on such a flow, what share is **overlay or EPE**, what share is defectivity or particles, and what share is parametric? Is the 30–40% Ascend yield litho-limited or defect-limited? *(This decides between W/O ≈ 0.8 and about 1.4; see `operating_point.md`.)*
5. Is CTS's "window = spec" reading right? That is: does die-level overlay failure begin roughly at the OPO spec, and how steep is the curve? The model predicts that a 1 nm rise in OPO on a large 7nm-class die, 3 → 4 nm, cuts overlay yield from about 0.96 to 0.68 (650 mm² die), roughly 28 points. Does that match experience, or is the real loss nearer 5–10 points? *(ASML 2014 and 2018 data, Q2-D-001.)*

## B. Critical-layer count and structure
6. How many **overlay-critical exposures** does a 7nm-class all-DUV flow have, and how many for SMIC N+3? Is CTS's count of 38 at 7nm reasonable? *(Q2-2-030; N+3 = 46 is graded D, Q2-D-006.)*
7. Is overlay loss dominated by **one or two layers**, as CTS's experts say (Q2-C-007)? Which layers: the M0 cut, V0, the gate cut, or the contact to gate?
8. For SAQP metal with cut masks, does a cut's EPE include the **full overlay or about half** of it? What tip-to-tip and via-enclosure margins (nm) do the N+2 and N+3 design rules carry?
9. For **DRAM (1z, CXMT G4)**: which layers are overlay-critical (storage-node contact, landing pad, bit-line contact)? What are their OPO specs? Does array repair recover overlay-driven failures? *(The spec-based window is 3.4 nm and the bottom-up window 1.2 nm; this is the largest structural gap.)*

## C. Focus and CD
10. What is the **usable DOF**, at 5% exposure latitude, on the tightest N+2 and N+3 layers? What is the total on-product focus budget (3σ), including topography? *(Model DOF 45–90 nm, partly graded D; Q2-D-008/009.)*
11. How sensitive is CD to **laser bandwidth (E95) and dose** on those layers? Is about 3 nm of CD per 100 fm a fair figure? *(W1-013.)*

## D. How drift without ASML would reach the product
12. Which scanner drifts do the **fab's own loops** (APC, BaseLiner on the fab's monitor wafers) remove fully, and which leave a residual? Is that residual systematic, behaving like a fixed offset (the linear variant), or scattered (the RSS variant)? *(This choice moves Δ50 by about 2×.)*
13. Without ASML's periodic calibration, how fast does OPO **actually degrade** on an NXT:1980i? For example, after a missed preventive-maintenance visit, after a lens or stage intervention, or once the machine-matched reference wafers are worn out (20–30 reworks, W1-122). Answer in nm of OPO per quarter. *(This replaces the grade-D Q2-D-011.)*
14. How long can a fab run on **its own reference wafers and calibration recipes** before matched-machine overlay drifts measurably? Can those references be remade without ASML?
