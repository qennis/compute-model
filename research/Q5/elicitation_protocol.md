# Expert elicitation protocol: government fold and concession under Chinese retaliation (DRAFT, not sent)

Purpose: replace the placeholder fold and concession parameters in the Q5 Monte Carlo model with structured expert judgement. Target 10-20 experts, 20 minutes maximum, online form. Version 0.2, drafted 2026-10-15 by R3 and revised by the verifier (definitions aligned to the model; scenarios set by bill text; seeds checked against sources).

## 1. Panel
- 12-20 invitees across: former BIS/Commerce/USTR/NSC/State officials; Hill staff (Banking, HFAC, Senate Foreign Relations); export-control lawyers; China political-economy analysts; semiconductor-industry analysts; Dutch and Japanese trade-policy specialists (at least 2 each); one or two rare-earth supply-chain analysts.
- Individual answers are confidential; only the pooled distribution and panel composition are published. Experts may be named with consent.

## 2. Definitions box (shown on every page)
- MATCH, two scenarios, asked separately. **Scenario A**: S. 4281 (or H.R. 8170 as introduced) enacted as written: servicing licences under a statutory "policy of denying"; the only waiver extends the 150-day certification deadline by up to 90 days. **Scenario B**: the House substitute as amended (22 Apr 2026): servicing needs a licence with no stated policy; exports carry a presumption of denial; 240-day deadline, waiver of up to 60 days. In neither text can the executive waive the controls themselves.
- Truce collapse: China re-imposes rare-earth and magnet controls at least as deep as April-October 2025 (licensing slowdowns to a broad cutoff) in response to MATCH's implementation.
- Chinese retaliation episode: a Chinese measure, announced within 90 days after the US/allied measure takes effect, that materially restricts exports of rare earths, magnets, gallium/germanium or other critical inputs to US or allied firms, or imposes comparable costs.
- Fold (by the US): the US government, in response to a retaliation episode, suspends, delays, waives or does not enforce a material part of the measure (licence-policy change, stay, or non-enforcement), publicly or by documented practice.
- Concession (voluntary): a US relaxation inside a negotiated deal without a retaliation episode being the proximate cause.
- Relief fraction: share of the measure's intended revenue or capability effect on China that is removed during the fold. 0 = none, 1 = fully undone. Separately for goods (tool shipments) and service (maintenance, parts, software).
- Quarter: 3 months from the date the measure takes effect.
- Ally follows: NL or Japan relaxes its own comparable measure after the US folds.
- Solo move: NL or Japan relaxes without the US having folded first.
- "No fold" is a valid and expected answer. Every question has a "never occurs / not applicable" box.

## 3. Calibration seed items (Cooke; answered first, known answers, scored later)
Answer each with 5th, 50th, 95th percentiles. Experts are told seeds are scored.
1. Days between MOFCOM's 9 Oct 2025 export-control package and the effective date (10 Nov 2025) of the BIS rule suspending the Affiliates Rule. Answer: 32. (Cand Q5R3-037.)
2. Days the Affiliates Rule (effective 29 Sep 2025) was in force before suspension took effect on 10 Nov 2025. Answer: 42. (Q5R3-037.)
3. Number of executive orders delaying enforcement of the TikTok divestiture law (PAFACA) before EO 14352 of 25 Sep 2025 (EOs 14166, 14258, 14310, 14350). Answer: 4. (Q5R3-038.)
4. Number of "nay" votes in the House Foreign Affairs Committee markup of H.R. 8170 on 22 Apr 2026. Answer: 8 (36-8). (Q5R3-034.)
5. Number of Senate cosponsors of S. 4281 (excluding the sponsor) as of 15 Oct 2026. Answer: 11. (Q5R3-033.)
6. Lam Research FY2026 revenue from China as a share of total, percent. Answer: 33.8. (Q5R3-024.) Spare: KLA FY2026, 29.8 (Q5R3-025); AMAT FY2025, 30.1 (Q5R3-023); Nexperia order to suspension, 50 days.
Verifier check (2026-10-15): seeds 1-2 on the Federal Register (rule 29 Sep 2025, stay effective 10 Nov 2025); seed 3 on the Federal Register API (EOs 14166, 14258, 14310, 14350; EO 14352 is the separate framework order, so word the question as "delay orders"); seed 4 on BILLSTATUS (36-8; the 44-0 headline is wrong for this markup); seed 5 on BILLSTATUS XML (11 cosponsors, none withdrawn); seed 6 on Lam's FY2026 10-K. The spare Nexperia seed (30 Sep to 19 Nov 2025 = 50 days) rests on B17/B19 dates.

## 4. Target questions (one-to-one with model parameters)
All quantile questions: give 5th, 50th, 95th percentile. All probability questions: give a probability (0-100%) and your confidence in that number (low / medium / high). Randomise the order of Sections A-D per expert; within a section keep the order.

### A. US fold (parameters fold.*)
- A1 (fold.prob). Suppose MATCH (Scenario A) is enacted and takes effect, and a truce collapse follows. P(the US softens implementation, per definition, at any time within 3 years)? Show "never folds" as an explicit answer. Repeat for Scenario B.
- A2 (fold.q). Conditional on a fold, quarters from the start of the retaliation episode to the fold taking effect (5/50/95). Model range 0.25 / 0.5 / 2.
- A3 (fold.relief_goods). Conditional on fold, relief fraction for tool shipments (5/50/95). Model 0.2 / 0.6 / 1.0.
- A4 (fold.relief_service). Same for servicing, parts and software.
- A5 (fold.retal_relief). Conditional on fold, share of China's retaliation that China itself removes (5/50/95). Model 0.3 / 0.7 / 1.0.
- A6 (fold.cert_extra_q). Conditional on a fold, extra quarters by which the executive delays the start of allied controls (certifying allies late, or issuing the allied-item regulations late) beyond what it would otherwise do (5/50/95). Model 0 / 1 / 4.
- A7. Show the 2025 sequence (9 Oct package; 10 Nov suspension) and ask whether it is a good analogue for A2. Free text, one line.

### B. Ally behaviour after a US fold (allyfold.NL, allyfold.JP)
For each of NL and JP:
- B1 (follow_prob). Conditional on the US folding, P(country relaxes its own comparable measure)?
- B2 (follow_lag_q). Conditional on following, quarters after the US fold (5/50/95).
- B3 (follow_relief_goods, follow_relief_service). Relief fractions conditional on following.

### C. Ally solo moves and re-imposition
- C1 (solo_prob). Suppose China aims retaliation at NL (or JP) specifically, and the US does not fold. P(that country relaxes its own MATCH-aligned measure)? Model NL 0.02 / 0.1 / 0.35; JP 0.02 / 0.15 / 0.45 (shown only after the expert has answered, to avoid anchoring; see section 6).
- C2 (solo_lag_q, solo_relief_goods, solo_relief_service). Conditional on a solo move, lag in quarters and relief fractions (5/50/95).
- C3 (allyfold.NL.solo_prob_fold). Suppose the US folds AND China's retaliation is also aimed at NL. P(NL eases its own MATCH-aligned controls)? (Anchor shown only after answering: Nexperia, 9 days after the US Affiliates stay.) Model 0.2 / 0.55 / 0.9. Also solo_after_us_q: quarters after the US fold (5/50/95), model 0.05 / 0.1 / 1.
- C4 (allyfold.reimpose_prob, reimpose_lag_q). Conditional on a fold, P(the US reimposes a comparable measure) and quarters until reimposition (5/50/95). Model prob 0.2 / 0.6 / 0.95; lag 0.66 / 1 / 3.

### D. Voluntary concession (concession.*)
- D1 (concession.q). Quarters from MATCH taking effect to a negotiated US concession on tool or service controls, if one occurs (5/50/95). Model 1 / 3 / 12. Include "no concession within 12 quarters".
- D2 (concession.retal_relief, relief_goods, relief_service). Conditional on concession, relief fractions (5/50/95).
- D3 (concession.licensed_add). Conditional on concession, additional share of China tool demand that becomes licensable (5/50/95). Model 0 / 0.05 / 0.7. (licensed_ramp_q fixed at 4; not elicited.)

## 5. Format and time budget (20 minutes)
- 2 min: briefing and definitions. 5 min: six seed items (30 numbers). 10 min: A1-A6, B1-B2, C1, C3-C4, D1 (core). 3 min: optional items (A7, B3, C2, D2-D3, free text).
- Core items first within each randomised section; optional items skipped by default if the expert runs over.
- To keep it within 20 minutes use a spreadsheet or web form with sliders and pre-filled labelled quantile boxes; no model values are shown on first view.

## 6. Bias controls
- Anchoring: no model parameter ranges shown until the expert has submitted that item; the table in section 4 values are for analysts only. Quantiles asked 5th and 95th first, then median.
- Overconfidence: ask extremes first; show a visual interval check ("you expect 1 in 10 outcomes outside this range").
- Definition drift: definitions box on every page; scenarios A and B asked separately.
- Order effects: randomised section order per expert; fixed order of seed items.
- Motivated reasoning: ask each expert to write one reason for a fold and one against before A1; declare conflicts (lobbying, employer).
- Availability of the 2025 episode: A7 forces explicit analogue reasoning; ask for one disanalogy.
- Social influence: independent first round; optional second round after seeing anonymised pooled quantiles and a one-paragraph rationale summary (Delphi-lite); experts may revise, original answers retained.

## 7. Aggregation
- Primary: Cooke classical model. Score each expert on the six seeds: statistical accuracy (chi-square test on the 5/50/95 bins, 4 inter-quantile intervals) times informativeness (mean relative information against a uniform background, intrinsic range with 10% overshoot). Optimise the significance-level cut-off for the performance-weighted decision maker. Report both performance-weighted and equal-weight pools.
- Fallback: equal-weight linear opinion pool if fewer than 8 experts return or if the best performance-weighted pool does not beat the equal-weight pool on the seeds. With so few seeds (6), treat Cooke weights as noisy; cap any single expert's weight at 40%.
- Probabilities (A1, B1, C1, C3, C4): linear pool of probabilities, then median and 5-95 band across experts to show disagreement; confidence ratings used only as a diagnostic, not as weights.
- Quantile questions: fit a metalog or three-point distribution per expert to the 5/50/95 values, pool by mixture, and give the pooled 5/50/95 to the model team as the new low / central / high.
- Report: pooled quantiles with the number of experts, an explicit "never occurs" share per item, and the dispersion across experts (inter-expert interquartile range).
- Do not mix fold elicitations from Scenario A and B in one pool.

## 8. Mapping table
| Question | Model parameter |
|---|---|
| A1 | fold.prob |
| A2 | fold.q |
| A3, A4 | fold.relief_goods, fold.relief_service |
| A5 | fold.retal_relief |
| A6 | fold.cert_extra_q |
| B1-B3 | allyfold.NL/JP follow_prob, follow_lag_q, follow_relief_goods, follow_relief_service |
| C1-C2 | allyfold.NL/JP solo_prob, solo_lag_q, solo_relief_goods, solo_relief_service |
| C3 | allyfold.NL.solo_prob_fold, solo_after_us_q |
| C4 | allyfold.reimpose_prob, reimpose_lag_q |
| D1 | concession.q |
| D2 | concession.retal_relief, concession.relief_goods, concession.relief_service |
| D3 | concession.licensed_add |

Not sent. Before sending: verify seed answers against sources, set the date of invitation, and approve invitees.
