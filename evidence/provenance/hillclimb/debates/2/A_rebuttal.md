# A rebuttal

**We agree on most of it.** The 0.1 low is an artefact, the jump in value of information is real, depth slices should be
reported, and B3-009-c1 alone is the wrong row for TC. I never proposed 0.81. A.md proposes 0.7|0.9|1, so the gap is 0.4-0.5 vs
0.7 at the low end and 0.8-0.85 vs 0.9 at the central. I accept B's point 3: splitting depth by input group is the cleaner fix.

**B's rows, read in full (evidence.csv), measure licensing averages, not a cutoff to a target.**
- P4S-005 (-77% global, May 2025) and the -74% total in P4S-004 cover all destinations under the April 2025 licensing regime (Ann.
  18). That is R1's quantity (0.25|0.5|0.8), not a "broad cutoff".
- P4S-011's "~-50% over 12 months" is global Y/Dy/Tb, averaged across the truce months (the October package was suspended from
  November 2025). The same row says "Japan received 4% of its prior-12-month Dy imports, Germany none": in that row, cuts aimed
  at a target ran at 0.96-1.0.
- P4S-051: Dy/Tb to Japan -75% in 2025 and **zero in H1 2026**, once Ann. 1 targeted Japan. That is depth 1.0.
- P4S-004: to the US -93% YoY in May 2025, during licensing alone, before any cutoff.
So B's own grade-B rows give a ladder: global licensing averages 0.5-0.77; the US under licensing 0.81-0.93; a named target under a
targeted control 0.96-1.0. TC is the top rung, aimed at the US and allies with the cascade. The rows support a central of 0.9 and a
low well above 0.4. Three of the four rows are "unverified" secondary rows from the skeptic side's ledger, which weakens them as a
source for moving the central down.

**B's low of 0.4 is borrowed from R4's grade-C row.** Under the range rule, grade C can only widen. It cannot anchor a narrowing,
and R4 is not run with that depth anyway (configs/toy.yaml sets R4's cuts at 1.0).

**"Manufactured robustness" goes the other way.** Narrowing lowers the M, TC headline by about 0.5-0.8 months and makes the M-full
S. 4281 call more firmly "do not enact" (E = -1.01 above 0.81). It removes favourable draws; it does not flatter the result. Draws
below 0.75 are exactly where the policy decision flips, and the rows above put that region in R1's world, not TC's.

**Amended proposal, meeting B partway:**
1. Split depth if feasible: minor metals 0.81|0.9|1 (B3-009-c1); rare earths and cells 0.6|0.9|1 (P4S-004/011/051 plus R1/R3's A
   rows; the low covers a leaky licence-style cutoff).
2. If depth stays one shared number: 0.6|0.9|1, with the before-range logged.
3. Report slices at 0.5, 0.75 and 0.9 (B's proposal), so that anyone who reads TC as R1-like sees that answer.
