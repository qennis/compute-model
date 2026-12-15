# Research brief Q5: concessions, the US executive and allied governments

## Context
You're supporting a ChinaTalk analysis of the MATCH Act (S. 4281). The project lives in `~/Projects/MATCH`; its Monte Carlo model estimates how far China's AI compute falls behind under the bill.

Under heavy Chinese retaliation (a "truce collapse"), the model lets governments **fold**, i.e. soften how the controls are implemented. It has three channels:
1. **US fold:** the executive softens implementation of the US lever and slows allied certification.
2. **Allies follow:** the Netherlands and/or Japan ease after a US fold.
3. **Ally folds alone:** under retaliation aimed at it.

**Phase 5 found that the Dutch fold matters far more than the US fold**, because most US servicing is already gone in the baseline while the Dutch lever carries ASML's servicing. Every fold probability, lag and relief share is currently grade C.

**The timing range (0.25–2 quarters, grade B from B18) is too narrow and almost certainly biased.**
- It comes from a handful of fast episodes, and we only observe folds that happened, so slow folds and non-folds drop out of the sample.
- A statute should make folding slower and partial: the executive needs legal cover inside the text rather than a simple reversal.

Rebuild the timing distribution with this in mind.

Read first (read only; don't re-pull what's there):
- `sourcing/B3*` (the 23-episode retaliation and easing table), `sourcing/B18*` (fold timing, the affiliates rule), `sourcing/B19*` (ally folds: Nexperia, Japan 2025–26), `sourcing/B17*` (allied enforcement record, certification lags).
- `TEXT_DIFF.csv` and `sourcing/B1*`: the four bill texts and their differences.
- `ASSUMPTIONS.md`, sections "Phase 4" and "Phase 5": how fold is modelled now (`fold.*`, `allyfold.*`, `concession.*`).

## What you may touch
- **Write only inside `~/Projects/MATCH/research/Q5/`.** Everything else is read-only.
- Don't open, print or copy any `*apikey.txt` file.
- Chrome and the web are fine. You may write and run Python inside `research/Q5/`.

## Team structure
**One Opus 5.5 verifier supervising three Sonnet 5.5 researchers.** The verification protocol is the same as Q1–Q4:
- Researchers push every notable claim to the verifier.
- The verifier opens the source, checks the quote and number, grades the claim (A/B/C/D) and tags its provenance.
- A search snippet is not a source.

### R1: The concession record (base rates)
Build a complete **episode table** of US export-control and sanction concessions, and of non-concessions, involving China, 2018 to today. At minimum:
- **ZTE 2018:** the denial order, the reversal as part of a trade deal, and the failed Senate attempt to reinstate it through the NDAA;
- Huawei temporary general licences;
- the A800/H800 and H20 episodes;
- the H20 and H200 licensing decisions;
- the affiliates (50%) rule and its suspension;
- the Busan truce;
- the Dec 2024 measures;
- any rule that was **threatened and not softened** despite Chinese pressure.

Add allied episodes: the Netherlands (2023–25 rules, licence revocations, Nexperia), Japan (2023 METI rules, and its response to China's 2025–26 measures), and Korea if relevant.

Per episode, record:
- the trigger (what pressure: retaliation, negotiation, lobbying);
- the instrument (regulation, licence, denial order, **statute**);
- whether a fold happened, and if so its **timing** from the trigger (days);
- its **form** (licence approvals, waivers, suspension, slower enforcement, reversal);
- its **depth** (share of the control given back);
- whether it was **reversed or partly reimposed** later;
- whether allies followed, and with what lag.

**Include the non-folds and the censored cases** (pressure applied, no fold yet). Build the timing distribution as a survival curve that accounts for censoring, not as a range of observed fold times. Report how the distribution changes if only statute-based or statute-like controls are counted.

### R2: The legal ceiling under each bill text
For S. 4281, SA 6691 sec. 6040, the House substitute and H.R. 8170, establish what the executive **can legally soften**:
- certification discretion (who certifies, on what test, how fast, whether it can be revoked);
- licensing policy (presumption of denial vs case by case, and who sets it);
- waiver authority (scope, duration, number, conditions, congressional notification);
- enforcement discretion;
- anything that requires congressional action to undo.

Turn this into **a ceiling on fold depth per text**: the maximum share of each lever (goods, servicing, certification) the executive could give back without new legislation. Use `TEXT_DIFF.csv` and B1. Go back to the bill texts where a section matters.

### R3: Structured judgement
The record is thin and contains no statute of this kind, so add structured judgement as a second line of evidence:
- **Prediction markets and forecasting platforms** (Polymarket, Kalshi, Metaculus, Good Judgment Open, Manifold): any questions on US–China export controls, truce durations, chip licensing decisions or MATCH itself. Record the question, price or probability, date and resolution criteria.
- **Published expert forecasts and surveys:** think-tank surveys, analyst probability statements, and congressional and lobbying signals (toolmaker statements; AMAT, Lam and KLA China revenue exposure and lobbying disclosures).
- **Draft an elicitation protocol** for a short expert survey (questions, scales, calibration items) that the team could send to 10–20 experts. Don't send it.

### Synthesis (the verifier)
Combine R1–R3 into proposed distributions for the model's fold parameters:
- P(US fold | truce collapse), its timing, and its depth, the depth capped by R2's ceiling per text;
- P(ally follows | US fold), its lag and depth, for the Netherlands and Japan separately;
- P(ally folds alone | targeted retaliation), and its timing and depth, for the Netherlands and Japan separately;
- the **joint** structure between the Dutch fold and the US fold (Nexperia: 9 days after a US concession).

Show how the base-rate evidence and the structured judgement are weighted, and why.

## Outputs (in `research/Q5/`)
- **`claims.csv`**: the same schema as Q1–Q4.
- **`episodes.csv`**: the full episode table, including non-folds and censored cases.
- **`timing_survival.md`** plus `timing_survival.csv`: the censoring-aware timing distribution, all episodes vs statute-like only, with a plot.
- **`legal_ceiling.csv`**: text × lever, giving the maximum softening without new legislation, the mechanism, the section reference and the grade.
- **`judgement.csv`**: market and forecaster probabilities, expert statements, lobbying signals.
- **`elicitation_protocol.md`**: the draft expert survey.
- **`model_handoff.md`**: proposed distributions for every `fold.*`, `allyfold.*` and `concession.*` parameter, with ranges, grades and the joint Dutch–US structure. Don't edit the model.
- **`SUMMARY.md`**, under two pages.
- **`LOG.md`**.

## Rules
- **No prior.** Don't steer toward "the US folds" or "the US holds".
- **Censoring matters.** A narrow timing range that ignores non-folds is the error this brief exists to fix.
- **Every number is traceable**, and derivations show their steps.
- **Ranges over points.** Keep conflicting evidence side by side.
- **Checkpoint** outputs incrementally.
