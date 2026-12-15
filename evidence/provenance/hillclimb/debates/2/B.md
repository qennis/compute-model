# B: against narrowing retal.TC.depth toward B3-009-c1

## Concessions first

- The low end 0.1 is an artifact. It came from phase 5's width rule for grade-C/unsourced ranges (high/low >= 3), applied on
  2026-10-14 (parameter_history 673b5fd: 0.7|0.9|1.0 -> 0.1|0.9|1). Nobody argued that China would collapse the truce and then
  withhold 10% of the flows. A "broad rare-earth cutoff" at 0.1 is not much of a cutoff.
- In practice the tail barely matters as drawn. PERT(0.1, 0.9, 1) puts 4.8% of its mass below 0.5, with a 5th percentile of 0.50.
  The live part of the range is 0.5-1, not 0.1-1.
- The jump in value of information is real, not noise. In voi_decisions.csv, "enact S. 4281 if E[delay at 16q] > 0 (M-full, TC)" has
  EVPPI 0.093 of EVPI 0.456 (share 0.20) against a 95% noise floor of 0.0037. "Relative delay > 3 months at 16q" has EVPPI 0.19 of
  0.855 (M, TC; floor 0.056) and 0.149 of 0.801 (M-fold, TCf; floor 0.034). Those results are well above noise.

None of this justifies narrowing toward 0.81 | 0.9 | 1. The value of information is real, and that is why the range should not be
cut on evidence that measures something else.

## 1. B3-009-c1 does not measure TC's quantity

B3-009 (and its correction -c1) is tagged to **retal.R2.depth**, not TC. Its contents are gross cuts of the direct flow to the US
for gallium and antimony after the December 2024 ban (MOFCOM Ann. 46), plus China's global gallium exports (-94%) and antimony
(-80.6% oxide, -89.4% unwrought). The census correction raised its low to 0.81 for *that* quantity: a targeted embargo on two
small-volume minor metals that China can police at a few exporters. TC's depth is a single share applied to **eight inputs at
once** (configs/toy.yaml: dy_magnet, nd_magnet, gallium, germanium, tungsten, inp, faraday, battery; cascade 1.0), and it reaches
allied exporters too. B3-009-c1 contains no observation on magnets, batteries, tungsten or the cascade. TC took over the R2 row
by analogy, and the derivation says so: "Evidence row B3-009 ... widened". The range rule (CONVENTIONS.md) allows narrowing "on
a primary source or two independent secondary sources (grade A/B)". That means sources *for this quantity*. Grade A on gallium
does not make a grade-A estimate of rare-earth and battery withholding. One episode family (the Ga/Ge/Sb bans of 2023-24) is
also not two independent sources for a different scenario.

## 2. The evidence that does cover TC's inputs sits below 0.81

The repository holds grade-B natural-experiment rows (pair ledger, pair4) on the inputs TC actually cuts:

- P4S-005 (B): China's global magnet exports in May 2025 were -77% against March, under the April 2025 licensing controls.
- P4S-004 (B): magnet exports to the US were -93% YoY in May 2025, but that was a one-month trough, and April was only -81% MoM
  from a level that still flowed.
- P4S-011 (B): Y/Dy/Tb exports were about -50% over the twelve months from April 2025, which is the *sustained* depth.
- P4S-051 (B): Dy/Tb to Japan -75% YoY in 2025.
- B3-009's own note: the net loss after rerouting was "about 0 for gallium and antimony and 0.25-0.67 for germanium".

Licensing regimes leak, and they get rationed and selectively granted. The sustained depths observed on rare earths run from
about 0.5 to 0.8, with a 0.9+ trough lasting a month or two. A range of 0.81 | 0.9 | 1 would exclude most of the observed
rare-earth record. That is narrowing *against* the B-grade evidence for the right quantity, using A-grade evidence for the wrong one.
The census rule says the range rule "exists to stop narrowing on weak evidence, not to protect an error". Here the error would
be the narrowing.

## 3. Definition or forecast? TC is a forecast with a name

TC is the retaliation in **every headline pair** (M/M-full/Mb/... with TC or TCf) and in the robust pairs. If it were a pure
stipulation ("assume a 0.9 cutoff"), its depth should be fixed and reported as a conditional. It is not. It is drawn,
`epistemic`, and it feeds the decision "enact S. 4281". A drawn parameter that drives a policy decision is a forecast of what
China does when the truce collapses. The name "broad cutoff" fixes *breadth* (which inputs: all eight plus the cascade), not
*depth* (how leaky the licences are). The April 2025 controls were broad in exactly that sense, and their depth was 0.5-0.8.
Read definitionally, the scenario's name rules out depths near zero, not depths near 0.5.

## 4. Narrowing would manufacture robustness

The decisions most sensitive to this parameter are the threshold claims ("delay > 3 months at 16q", P(true) 0.80-0.86) and
the S. 4281 call under M-full. Cutting off the 0.5-0.8 region removes the draws that make those claims uncertain. The robust-claims
count and the policy recommendation would then look firmer, but nothing would have been learned. Under PERT(0.81, 0.9, 1) the
mass below 0.75 goes from 36% to 0%. That would be the single largest change in the decision picture, made on evidence that is
not about rare earths.

## What I propose instead

1. **Fix the provenance, not the width.** Re-derive retal.TC.depth from the evidence on its own inputs (P4S-004/005/009/011/051,
   grade B, several independent sources: SCMP/GACC, Adamas, Reuters, Argus/Caixin) together with B3-009-c1 for the gallium/germanium
   components. A defensible range is **0.4-0.5 | 0.8-0.85 | 1**. The low 0.4 matches R4's "sustained broad cutoff" (the same
   kind of event, grade C, low 0.4) and the 12-month HREE record. The central near 0.8 reflects the sustained depths observed,
   not the one-month troughs. This range is narrower than 0.1 | 0.9 | 1 at the bottom, which the range rule allows here because
   two or more independent B sources address this quantity. It also moves the central *down*, which the B evidence supports.
   It does not rest on B3-009-c1. In draw terms it changes little: the current range already has a 5th percentile of 0.50.
2. **Report depth as a slice beside the draw.** Because the policy decision depends on this parameter, publish the S. 4281
   decision and the threshold claims at depth 0.5, 0.75 and 0.9 (TC@0.5, TC@0.75, TC@0.9) next to the drawn result, as the
   project already does for cert scenarios and gate_fails. That also settles the definitional question: a reader who takes
   "broad cutoff" as 0.9 by stipulation reads the 0.9 slice, and the headline stays the honest mixture.
3. **Split depth by input group if feasible.** One shared depth across magnets, batteries and minor metals forces the
   Ga/Sb evidence and the magnet evidence into one number. Even two rows (minor metals: anchored on B3-009-c1 at 0.81-1;
   rare earths and batteries: 0.4-1 on the P4S rows) would let each part of the evidence narrow only what it measures.
4. Log the before-range (0.1 | 0.9 | 1) and the reason in the row's note, as CONVENTIONS.md requires.

Summary: drop the artifact 0.1 on the right evidence, and do not import R2's 0.81 low into a different scenario. Keep the
decision-relevant uncertainty between 0.5 and 0.8, and show it as a slice.
