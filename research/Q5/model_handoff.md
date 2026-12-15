# Q5 model handoff: fold, ally fold and concession parameters

This is a proposal only; the model is unchanged. Current values are taken from `params/*.csv` and listed in full in `work/current_fold_params.csv`. Claim IDs refer to `claims.csv`, episode IDs to `episodes.csv`, and survival numbers to `timing_survival_summary.csv`.

## How the evidence is combined
- **Probability and timing.**
  - The base rates carry weight 0.7. They come from Kaplan–Meier estimates over dated, verified episodes (n = 12–24, grade A/B for the dates).
  - Structured judgement carries weight 0.3: markets, forecasters, and official and lobbying signals (R3).
  - Judgement gets the smaller weight for three reasons. No market or forecast prices MATCH, a fold, or servicing. The relevant Metaculus questions have 12–18 forecasters and the Manifold ones 4–7 bettors. Official signals are negotiating positions.
  - Judgement still gets some weight because the base rates contain no statute of this kind.
- **Depth.**
  - R2's legal ceiling is a hard cap per text. It is not weighted against anything.
  - Below the cap, the record's depths set the central value: about 0.6 on the softened instrument for chip and SME cases.
  - The low end of each range is what is lawful. The high end includes non-enforcement, which is unlawful but has been practised (TikTok, EO 14166).
- **Width.** Every row stays at least as wide as before unless verified evidence narrows it. Changes are marked.

## US fold (`fold.*`)
| Parameter | Current | Proposed | Grade | Derivation |
|---|---|---|---|---|
| `fold.prob` | 0.3 / 0.6 / 0.9 | **0.2 / 0.45 / 0.8** (House substitute: 0.25 / 0.5 / 0.85) | C | See the derivation below the table. |
| `fold.q` | 0.25 / 0.5 / 2 (B) | **Mixture**: Tri(0.15, 0.4, 0.75) with weight `w_fast`, else Tri(0.75, 1.5, 4). `w_fast` = 0.5 for S. 4281 and H.R. 8170, 0.6 for SA 6691, 0.7 for the House substitute. Single-triangle fallback: 0.2 / 0.45 / 3 | Fast mode B (dated folds); slow mode C | Fast mode: the record's folds given that they happened, 18–53 days in the retaliation group and 1–122 in all US episodes. Slow mode: licence-practice drift and rule rewrites under a statute, which the record never observed (judgement). S. 4281 median 0.72 q, p95 3.1 q; record-only median 0.43 q (`timing_survival.md`). Censoring does not move this row. It moves `fold.prob`: no US fold happened after day 122. |
| `fold.relief_goods` | 0.2 / 0.6 / 1.0 | **S. 4281 and H.R. 8170: 0.05 / 0.25 / 0.7.** SA 6691: 0.05 / 0.35 / 0.75. House substitute: 0.05 / 0.3 / 0.75 | C (cap C/D) | Cap from `legal_ceiling.csv` on the "goods: US-origin" row: lawful / aggressive-lawful / including non-enforcement. The central is min(record central 0.6, the ceiling's central). The old high of 1.0 needs new legislation in every text. |
| `fold.relief_service` | 0.2 / 0.6 / 1.0 | **S. 4281 and H.R. 8170: 0.05 / 0.2 / 0.8.** SA 6691: 0.2 / 0.45 / 0.85. House substitute: 0.3 / 0.7 / 0.95 | C; House substitute B | S. 4281 sec. 3(g)(7) and 3(c)(3)(B) fix a "policy of denying" (Q5-R2-006, -007). SA 6691 has a rebuttable presumption (Q5-R2-019, -020). The House substitute 3(f)(3)(B) and 6(6) require a licence only, with no stated policy (Q5-R2-029, -030), and Reuters reports this was deliberate (Q5-R2-066). Most US servicing is already gone in the baseline, so this row matters less than the Dutch rows. |
| `fold.retal_relief` | 0.3 / 0.7 / 1.0 | **unchanged** | C (B for the pattern) | Busan: China suspended its Oct 2025 package in full for a year but kept the April 2025 regime (B3). Manifold puts the chance the suspension still holds on 30 Nov 2026 at 0.87 (Q5-R3-007, thin). |
| `fold.cert_extra_q` | 0 / 1 / 4 (placeholder) | **S. 4281: 0 / 1 / 4.** House substitute: 0 / 0.66 / 4 | Central A (text); high C | Central: one lawful waiver. That is 90 days in S. 4281, SA 6691 and H.R. 8170 (Q5-R2-004, -017, -044) and 60 days in the House substitute (Q5-R2-031). High: the allied-item regulations carry no date in S. 4281 and H.R. 8170, and no text gives a remedy for a missed date (R2). |
| `fold.u` | U(0,1) | unchanged | — | Draw. |
| `sample.fold.factor`, `sample.fold.corr` | 0 / 0.5 / 1; 0 / 0.5 / 0.9 | **unchanged** | C | The record supports a positive link between severity and fold: 8 of 9 heavy-pressure US episodes folded against 1 of 4 moderate ones. But it is confounded, because the moderate cases are the core SME rules (E06, E07). |

**`fold.prob` derivation.**
- **Base rate, central 0.48.**
  - Retaliation or deal-linked episodes, ever-fold: 0.67, 0.56 (dedup), 0.56 (strict) and 0.47 (dedup strict). Mean 0.565.
  - Chip and SME controls: 0.47 and 0.33 (strict). Mean 0.40.
  - MATCH is a chip-tool control under retaliation, so the two families are averaged: (0.565 + 0.40) / 2 = 0.48.
  - Variant range 0.33–0.67. The 90% bootstrap for the retaliation group is 0.42–0.92.
- **Judgement, central 0.35 (range 0.1–0.7).**
  - Metaculus gives 9.9% that a 2026 US–China AI agreement includes export-control concessions, and 43.7% that the US tightens before 2027 (re-read 15 Oct 2026).
  - USTR Greer (25 Sep 2026) put national-security export controls "off the table" in trade talks.
  - Polymarket's chip-relief-at-summit market peaked at 0.72 and resolved NO.
  - Against these: China accounts for 30–34% of AMAT, Lam, KLA and TEL revenue, and 54 LD-2 filings named MATCH in Q1–Q2 2026.
  - Bipartisan sponsorship raises the oversight cost of a fold: 11 cosponsors including Schumer (Q5-V-002), and a 36–8 committee vote.
- **Weighted.**
  - Central: 0.7 × 0.48 + 0.3 × 0.35 = 0.44.
  - Low: 0.7 × 0.33 + 0.3 × 0.1 = 0.26, widened to 0.2.
  - High: 0.7 × 0.67 + 0.3 × 0.7 = 0.68, widened to 0.8 so that the bootstrap top is not excluded.
- **House substitute.** Raised by 0.05 because lawful servicing discretion makes some softening cheap.

## Allies following a US fold (`allyfold.<NL|JP>.follow_*`)
| Parameter | Current | Proposed | Grade | Evidence |
|---|---|---|---|---|
| `NL.follow_prob` | 0.15 / 0.5 / 0.9 | **unchanged** | C | One case, and it followed (Nexperia, a ministerial order, not SME). Dutch SME rules have never eased (E29). Sjoerdsma (23 Jun 2026) called MATCH-style "cooperation by force" undesirable (Q5-R3-040). That supports easing a MATCH-imposed layer, but it was not an SME easing. |
| `NL.follow_lag_q` | 0.1 / 0.5 / 3 | **unchanged** | C | Nexperia came 9 days (0.1 q) after the US stay took effect (E26). |
| `NL.follow_relief_goods` / `_service` | 0.1 / 0.5 / 1; 0.2 / 0.7 / 1 | **unchanged** | C | No new evidence. |
| `JP.follow_prob` | 0.1 / 0.4 / 0.85 | **unchanged** | C | No Japanese easing of any export control in the record (E27, E28). |
| `JP.follow_lag_q` and relief rows | as now | **unchanged** | C | No new evidence. |

## An ally folding alone (`allyfold.<NL|JP>.solo_*`)
| Parameter | Current | Proposed | Grade | Evidence |
|---|---|---|---|---|
| `NL.solo_prob` (US holds) | 0.02 / 0.1 / 0.35 | **unchanged** | C | The only Dutch fold was joint with a US concession. Allies' ever-fold is 0.25 (n = 4). |
| `JP.solo_prob` | 0.02 / 0.15 / 0.45 | **0.02 / 0.1 / 0.45** (central lowered) | C | Japan has been censored at 335 days under the deepest targeted cut in the record with no easing (E27). Japan also held through the 2023 seafood ban (B3). The high end is kept for the Taiwan-specific nature of the 2025–26 dispute. |
| `NL.solo_lag_q`, `JP.solo_lag_q` and the solo relief rows | as now | **unchanged** | C | No new events. |

## The joint Dutch–US structure
- **Rows:** `allyfold.NL.solo_prob_fold` (now 0.2 / 0.55 / 0.9) and `NL.solo_after_us_q` (now 0.05 / 0.1 / 1).
- **Proposal:** unchanged. These are Quinn's decision 4. Grade C, and the evidence base is one case.
- **What the joint structure means.**
  - P(NL eases | US folds) has central 0.55; P(NL eases | US holds) has central 0.10.
  - That implies a central odds ratio of about 11.
  - The Dutch easing lags the US fold by about 0.1 q.
- **Caveat for Quinn.** Nexperia (E26) is the only data point, and it was a ministerial order rather than an SME control. When the US folded at Busan, the Dutch eased Nexperia and left their SME rules untouched. But the US fold did not touch SME either, so that is not a test.
- **Suggested sensitivity:** 0.15 / 0.45 / 0.85.

## Reimposition (`allyfold.reimpose_*`)
| Parameter | Current | Proposed | Grade | Evidence |
|---|---|---|---|---|
| `reimpose_prob` | 0.2 / 0.6 / 0.95 | **unchanged**; fix the note | C | The verifier found a 60-day reimposition duty in S. 4281 sec. 3(e)(2) as well, not only in the House substitute 3(k) (Q5-V-001). It is triggered by the executive's own "materially weakened" determination, so it binds only if the executive chooses to find one. Set to 0 in fold worlds, as now. |
| `reimpose_lag_q` | 0.66 / 1 / 3 | **unchanged** | A (60 days in the text); C (high) | |

## Concession variants (`concession.*`)
| Parameter | Current | Proposed | Grade | Evidence |
|---|---|---|---|---|
| `concession.q` | 1 / 3 / 12 | **0.25 / 1 / 6** | B (low, central); C (high) | US concessions in the record fell 0.2–1.3 q from the trigger (A/B). The current high of 12 q rested on China's own suspension of its December 2024 ban, which was a Chinese concession. The high is kept long for statute slow-walks: Turkey/CAATSA ran 17 months, about 5.7 q (Q5-R2-069). |
| `concession.retal_relief` | 0 / 0.6 / 1 | **unchanged** | B | B3. |
| `concession.relief_goods` | 0 / 0.3 / 1 | **0 / 0.25 / 0.7** (S. 4281); as `fold.relief_goods` for the other texts | C | Same cap as the fold rows. Above 0.7 needs legislation. |
| `concession.relief_service` | 0 / 0.3 / 1 | **0 / 0.2 / 0.8** (S. 4281); 0.3 / 0.7 / 0.95 (House substitute) | C | As above. |
| `concession.licensed_add`, `_ration`, `_fill`, `licensed_ramp_q` | as now | **unchanged** | B (ration) | New evidence agrees with B9b. H200 was approved in Dec 2025 but deliveries stalled after the May 2026 summit (Q5-R1-017), and Nvidia took a USD 400m H200 inventory charge (Q5-R3-032). |

## Notes for implementation
1. **`fold.q` as a mixture.** It needs a new draw: `fold.q_fast_u ~ U(0,1)` against `fold.q_fast_share` (per text), plus `fold.q_fast` and `fold.q_slow`. Severity coupling should act on the share, with `down` meaning more fast folds under heavier retaliation, as the record suggests.
2. **Per-text relief rows** need text-scoped parameter names (for example `fold.relief_service.HSUB`) or a scenario override. The current single row is closest to nothing in the texts.
3. **Live check before the next run.** On 10 Nov 2026 the Affiliates Rule stay lapses unless BIS publishes an extension (none found as of 15 Oct). The truce was extended to 10 Jan 2027 on 24 Sep 2026. Whether and when BIS extends the stay is the next fold observation (E12).
