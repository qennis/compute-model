# Time to fold, with censoring

Files: `timing_survival.csv` (Kaplan–Meier steps, Greenwood 95% CI, per group), `timing_survival_summary.csv` (one row per group), `timing_survival.png`, script `work/scripts/survival.py`. Episodes are in `episodes.csv`; every date is a verified claim in `claims.csv`.

![KM curves](timing_survival.png)

## Method
- **Clock.** Days from the trigger, meaning the date the pressure that could produce a fold began. For most US cases that is the date of Chinese retaliation or of a negotiation that explicitly linked the measure.
- **Event.** A fold, meaning any softening of how the measure is applied. In the primary run a partial fold counts as an event; the "strict" run treats it as censored.
- **Censoring.** Two kinds are right-censored at the last day observed:
  - "No fold": the pressure ended, or the measure was superseded by a stricter one.
  - "Censored": still open on 15 Oct 2026.
- **Exclusions from the KM.** Congressional attempts to bind the executive (E02, E19), softenings designed into a measure at birth (E05, E24), cases with no trigger or no pressure (E16, E20), and MATCH's own pre-enactment softening (E30). They stay in `episodes.csv`.
- **Groups.** A group is in the table only if it has at least 4 episodes. "Dedup" keeps one episode per negotiation: E12 for the Busan cluster (E12, E13, E23) and E10 for the London cluster (E10, E31).

## Results (days from trigger)

| Group | n | folds | KM q25 | KM median | ever-fold (plateau) | strict ever-fold | longest censored |
|---|---|---|---|---|---|---|---|
| US, all pressure types | 20 | 12 | 30 | 53 | 0.62 (boot 90%: 0.42–0.80) | 0.56 | 430 |
| US, retaliation or deal-linked | 12 | 8 | 23 | 39 | 0.67 (boot 90%: 0.42–0.92) | 0.56 | 367 |
| same, dedup | 9 | 5 | 39 | 53 | 0.56 | 0.47 | 367 |
| US chip and SME controls only | 11 | 5 | 39 | not reached | 0.47 | 0.33 | 430 |
| Statute-like (E14, E17, E21, E22) | 4 | 2 | 1 | 30 | 0.50 (boot 0–1) | 0.50 | 350 |
| Allies (NL, JP) | 4 | 1 | 46 | not reached | 0.25 | 0.25 | 372 |
| All, incl. allies | 24 | 13 | 35 | 97 | 0.56 | 0.51 | 430 |

Fold times among the episodes that folded:
- US, retaliation or deal-linked: 18, 21, 23, 35, 36, 39, 44, 53 days (0.20–0.58 quarters).
- All US: 1 to 122 days (0.01–1.34 quarters).

## What the censoring changes
1. **The record shows no slow folds. It shows non-folds.**
   - Every fold came within 122 days, and 10 of 12 US folds within 53 days.
   - Eight US episodes are censored at 90 to 430 days, and none of them folded later.
   - So the survival curves are flat after about four months. Censoring-aware estimation therefore produces a large never-fold mass (a cure fraction) rather than a long tail of late folds.
   - The current `fold.q` range (0.25 / 0.5 / 2 q) describes the timing *given a fold* reasonably well. What it leaves out is the probability of never folding, which `fold.prob` has to carry.
   - **The bias the brief worried about sits in `fold.prob`, not in `fold.q`.**
2. **The never-fold mass is concentrated in the core chip-tool rules.**
   - The Oct 2022, Oct 2023 and Dec 2024 rules held through 106, 367 and 341 days of mineral retaliation (E06–E08). Busan traded the Affiliates Rule, port fees and tariffs, and left those rules in place.
   - Among chip and SME controls the plateau is 0.47, or 0.33 in the strict run. Across all retaliation or deal-linked cases it is 0.56–0.67.
   - What folded quickly was mostly bargaining chips created weeks earlier: the EDA, ethane and jet-engine letters, port fees and the Affiliates Rule. Chip licensing (H20, H200) also folded.
3. **Counting only statute-like controls (n = 4) does not show slower folding. It shows a split by who controls the trigger.**
   - Where the statute let the executive soften on its own terms, it did so at once: TikTok was non-enforced from day 1 by EO 14166, extended by three more delay orders and then covered by the framework order EO 14352; the sec. 889 waiver came at about day 30.
   - Where the statute was default-on, nothing folded: DJI under sec. 1709 (297 days) and UFLPA (350 days, with tightening).
   - Both TikTok and sec. 889 were softenings the executive itself wanted. Neither was a concession to Chinese retaliation.
   - With n = 4 the curve can be read only qualitatively. The bootstrap interval on ever-fold is 0 to 1.
4. **Allies.** One fold in four episodes. It was Nexperia: 46 days after China's ban and 9 days after the US Affiliates stay. That was a ministerial order, not an SME control. Japan held for 335 days under the deepest targeted cut in the record, and the Dutch SME rules have never been eased.

## Biases that remain
- **Selection.** Episodes were found by looking for known concessions and known holds. Quiet holds that never made the news are missing, and that would push the ever-fold shares down.
- **Clustering.** The Busan and London cases are not independent. The dedup row is the honest lower variant.
- **Mixed trigger types.** Lobbying-triggered folds (H20 at 97 days, AI Diffusion at 122) are the slowest. Retaliation-triggered folds are faster.
- **One administration dominates the record.** 2025–26 supplies 9 of the 12 US folds.

## Why a statute could still slow a fold (judgement, grade C)
Under MATCH the executive loses the record's usual currency, which is suspending the newest rule. R2 finds no waiver of the controls in any text. Only certification deadlines can be extended: by 90 days in S. 4281, SA 6691 and H.R. 8170, and by 60 days in the House substitute. What is left:
- **Licence approvals.** These are lawful under the House substitute's servicing clause (licence only, no stated policy). Under S. 4281 and H.R. 8170 they run against a statutory "policy of denying".
- **Generous equivalence findings** for allies.
- **Slow or minimal rulemaking.** No text provides a remedy for a missed date.
- **Open non-enforcement**, TikTok-style.

The first and last can be fast. Licence-practice drift and rule rewrites are slow, and the record has no observation of them. China may also value a non-suspendable statute's "concession" less, which lengthens bargaining. Nothing in the record measures these effects. They enter the proposed distribution as a slow mode whose weight is judgement.

## Proposed `fold.q` (quarters from the cut to the fold, given a fold)
The proposal is a mixture of two modes:
- **Fast mode, from the record:** Tri(0.15, 0.4, 0.75).
- **Slow mode, from the statute:** Tri(0.75, 1.5, 4).

The weight on the fast mode, `w_fast`, depends on the text (`work/foldq_mixture.csv`):

| Text | w_fast | p5 | p25 | p50 | p75 | p95 | mean |
|---|---|---|---|---|---|---|---|
| record only | 1.0 | 0.24 | 0.34 | 0.43 | 0.52 | 0.65 | 0.43 |
| House substitute | 0.7 | 0.25 | 0.38 | 0.51 | 1.38 | 2.83 | 0.93 |
| SA 6691 | 0.6 | 0.26 | 0.40 | 0.56 | 1.75 | 2.99 | 1.09 |
| S. 4281 / H.R. 8170 | 0.5 | 0.27 | 0.43 | 0.72 | 1.98 | 3.10 | 1.26 |

The weights follow how much fast relief each text allows lawfully:
- **S. 4281 and H.R. 8170:** fast relief needs non-enforcement.
- **SA 6691:** the presumption of denial is rebuttable.
- **House substitute:** servicing licensing is discretionary.

If the model needs a single triangle, 0.2 | 0.45 | 3 keeps the record's mode and adds the tail. It moves the median from 0.43 to about 1.1 q, which over-slows the record mode, so the mixture is preferred.
