# A: FOR narrowing retal.TC.depth (amended: 0.7 | 0.9 | 1, with depth slices reported)

## 1. The low end 0.1 has no basis anywhere in the project
The 0.1 low was not chosen from evidence. Phase 5 widened the phase-4 range 0.7|0.9|1.0 (parameter_history, dcdaebc -> 673b5fd)
under the width rule, which by its own text (docs/ASSUMPTIONS.md:138; methods.widened_range docstring: "grade C may only widen")
applies to placeholders graded none or C. The census then regraded the evidence to A (B3-009-c1: 0.81|0.9|1, "low 0.6 has no
basis"), and the parameter's own grade is now A. The census rule left 0.1 standing only because the evidence lies inside it; that
rule protects against narrowing on weak evidence, it does not convert a grade-C artefact into a grade-A range. CONVENTIONS section 2
lets a range narrow "on a primary source or two independent secondary sources (grade A/B)". This parameter now has exactly that.

The artefact is not cosmetic. PERT(0.1, 0.9, 1) puts 50% of its mass below 0.81 and 12% below 0.6 (the canonical run's draws: 475 of
1,000 below 0.81). Half of the headline's draws sit in a region the grade-A evidence says did not happen.

## 2. TC is a scenario with a stipulated severity, not an open forecast
configs/toy.yaml defines TC as "the October 2025 package returns ... with a broad rare-earth cutoff (all magnets) ... Between
R2-wide and R4", and phase 4's header calls hold "heavy retaliation (TC) sustained". R2-wide uses retal.R2.depth = 0.81|0.9|1 on the
same evidence row. A TC draw at depth 0.3 is milder than the historical-size embargo it is defined to exceed, and milder than R1's
licensing slowdown (0.25|0.5|0.8). The question "will China cut deeply?" is answered by which retaliation set you read (R0, R3, R2w,
TC, R4 are all reported); within TC, the depth is "how deep is a broad cutoff", and depths of 0.1-0.5 contradict the scenario's name.
A forecast of China's restraint belongs in the choice and weighting of scenarios, not smuggled into the depth of the severe one.

## 3. The evidence measures the right quantity, across independent episodes
Concede first: B3-009-c1 was written for retal.R2.depth (gallium, germanium, antimony), not for an eight-input package with an
extraterritorial cascade. TC itself has never been observed (the October 2025 extension was suspended). So the evidence bears on TC
by analogy, and I do not ask for the evidence range itself.

But it measures the same kind of number: the gross share of a controlled flow to the target withheld, before rerouting (rerouting is
modelled separately; the row's note forbids lowering depth for it). And every observed directed cutoff lands high, in separate
episodes with separate primary sources:
- gallium, 2023 licensing: zero exports Aug-Sep 2023; 2025 exports -94% (GACC, checked locally by the census);
- antimony, December 2024 US ban: "banned all exports ... to the United States" (USGS MCS 2026, archived), global oxide -80.6%,
  unwrought -89.4% (SunSirs);
- magnets, April 2025: -93% to the US in the acute phase (B3, grade A, behind retal.R1.depth);
- yttrium to Japan, 2026: Japan's imports -84% to -100% (B3, grade A, behind retal.R3.depth).
Four episodes, four targets or materials, at least three independent primary sources (customs, USGS, importer statistics). No
observed directed cutoff ran below about 0.8 to its target. The one low number, magnets -53% to the world, is a licensing average
over all destinations, which is R1, not TC.

## 4. The amended range: 0.7 | 0.9 | 1
I do not argue for 0.81. A broad package across eight inputs enforced at one scalar depth plausibly averages below a three-metal ban
(cells, tungsten and the cascade are harder to police). So keep a margin under the evidence: restore the phase-4 low 0.7, which
the range rule allows (it narrows on A evidence, and it is wider than the evidence, never narrower). Central 0.9 is unchanged and is
the evidence central. The derivation becomes range_of_values citing B3-009-c1 plus the R1 and R3 rows as measures, with the before-
range 0.1|0.9|1 logged in the note.

## 5. The jump in value of information is real, and it is the artefact speaking
voi_decisions.csv: the jump comes from one decision, "enact S. 4281 if E[relative delay at 16q] > 0 (M-full, TC)": EVPPI 0.093 on an
EVPI of 0.456, noise floor 0.0037, so 25 times the floor. It is not estimator noise. The other two policy decisions have EVPPI 0.

But I read the canonical run's draws (runs/p6-6fa8548e7d22, relative_installed at 16 q, M-full, TC by depth bin):
depth <= 0.5: mean +0.63; 0.5-0.7: +0.31; 0.7-0.81: -0.12; 0.81-0.9: -0.45; 0.9-1.0: -1.54. Overall E = -0.46 (do not enact).
The decision flips to "enact" only in the draws below about 0.75, the region the grade-A evidence rules out. Restricted to
depth >= 0.81, E = -1.01 and every bin is negative, so this EVPPI largely disappears. retal.TC.depth tops the value-of-information
table because the width-rule artefact put half the mass where the policy decision changes sign. That is a reason to fix the range,
not a reason to spend research on it; "learn TC's depth" is a poor instruction when the answer the evidence already gives is "high".

## 6. What it costs, conceded
This moves the headline: M, TC at 16 q has mean 9.9 months below depth 0.81 and 8.2 at or above; narrowing to 0.7|0.9|1 lowers the
headline by roughly 0.5-0.8 months (M-fold similarly). The change runs against the headline, which answers the worry about
narrowing after seeing results, but it must be logged (derivation reason; a status note, since a headline claim moves). P(relative delay > 3 months) for M, TC falls only from 0.91 to about 0.86; the
robust claims should survive.

## 7. What else serves robustness
Also report TC at depths 0.7, 0.9 and 1.0 as slices, so severity is shown, not averaged in. "A partial collapse" is a named
scenario (R2w exists; an R1-depth set could be added), not TC's left tail. If China might not cut deeply, that belongs in scenario
weighting, not in a 0.1 low on the scenario whose name says the opposite.
