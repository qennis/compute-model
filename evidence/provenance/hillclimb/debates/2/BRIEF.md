# Debate 2: should retal.TC.depth's range be narrowed toward its grade-A evidence?

retal.TC.depth is now the parameter with the most value of information (0.122 of the decisions' EVPI; validation/results/
worth_learning.csv; it was 0.045 on the previous canonical run: its policy-choice share rose from 0.044 to 0.18). Its definition
(params, build/parameters.csv description): "Phase 4. Retaliation level TC (truce collapse): the October 2025 package returns with a
broad rare-earth cutoff; share of the flows withheld." Current range 0.1 | 0.9 | 1 (bounding), derivation (evidence/tables/
derivations.csv) on B3-009-c1 (grade A after the census correction: 0.81 | 0.9 | 1; "embargoes ran at 0.6-1.0" before the
correction). The range's low end 0.1 comes from phase 5's width rule for grade-C/unsourced ranges (high/low >= 3 or width >= central),
applied when the row was grade C; the census later regraded the evidence to A and raised its low to 0.81, and the census rule left
the widened range standing because the evidence lies inside it.
Read (in /Users/q/Projects/MATCH, read-only; never edit a repo file): CONVENTIONS.md (the range rule: narrowing needs grade A/B
evidence and independent sources; what a definitional reading of a scenario allows), the B3 evidence rows and their sources
(evidence/tables/evidence.csv, raw/sources), the derivation and parameter_history for retal.TC.depth, how the model uses it
(model/west.py, model/bwest.py: grep retal), configs/toy.yaml's retaliation sets, docs/hillclimb/DECISIONS.md, and the value-of-
information files (validation/results/voi_decisions.csv for retal.TC.depth).
Questions to settle: Is TC's depth a scenario definition (a stipulated "broad cutoff", so depths far below the evidence contradict
the scenario's own name) or a forecast of China's behaviour (so a wide range is honest)? Does B3-009-c1 measure the same quantity
(share of the flows withheld, which flows, which episodes, how many independent episodes)? Does the range rule allow narrowing here,
and to what? Is the jump in its value of information real (a change in the model) or estimator noise on a small policy EVPI (check
voi_decisions.csv: the policy decisions' EVPI and the noise floors)? What would a defensible range be, and what else (e.g. making
the depth a reported scenario slice instead of a drawn parameter) would serve robustness?
Argue your side with specifics, concede what is true, at most ~900 words, to the file in your prompt; then reply with a 5-line
summary. You will then get the other side's argument and write a rebuttal (<=400 words) to <your file>_rebuttal.md.
