# Q5 summary: concessions, the US executive and allied governments

**Question.** Under heavy Chinese retaliation, how likely is it that the US executive (and the Netherlands and Japan) soften MATCH implementation? How fast, and how deep can that go under each bill text? The brief's suspicion was that the fold-timing range (0.25–2 q, grade B) is too narrow and biased by survivorship.

**Team and verification.**
- Three Sonnet researchers (R1 episodes, R2 law, R3 judgement) and an Opus verifier.
- 172 candidates. Every source was opened in Chrome and every quote machine-checked in the page: 167 accepted, 5 corrected (quote form only), 0 rejected. The verifier added 2 claims.
- Grades: 113 A, 6 B, 55 C. Details are in `LOG.md`.

## Findings
1. **Censoring moves the probability, not the timing.**
   - The episode table has 31 episodes: 20 US and 4 allied in the KM.
   - All 12 US folds came within 122 days of the trigger, and 10 within 53.
   - Eight US episodes ran 90–430 days without folding, and none folded late.
   - The curves are flat after about four months. The record has a large never-fold share and no slow folds.
   - Ever-fold share by group:

     | Group | Ever-fold |
     |---|---|
     | US retaliation or deal-linked | 0.56–0.67 (0.47 dedup strict) |
     | US chip and SME controls | 0.47, or 0.33 strict |
     | Core SME rules of Oct 2022, Oct 2023 and Dec 2024 | 0 of 3, held 106–367 days |

   - The bias the brief worried about sits in `fold.prob` (now 0.3 / 0.6 / 0.9). The current timing range fits folds that happen.
2. **What folds is the newest, most tradeable measure.** That covers bargaining chips created weeks earlier (EDA, ethane and jet-engine letters, port fees, the Affiliates Rule) and chip licensing (H20, H200). Busan traded these and left the SME rules alone. BIS tightened chip-tool controls during the truce (Hua Hong letters, April 2026).
3. **The statute-like record (n = 4) splits by who controls the trigger. It does not show slower folding.**
   - TikTok's statute was non-enforced from day 1, by four orders plus a framework order.
   - The sec. 889 waiver came at about day 30, using the statute's own waiver.
   - Default-on statutes did not fold (DJI 297 days, UFLPA 350).
   - Congress lost both attempts in the record to bind the executive: the ZTE reinstatement in 2018 and GAIN AI in 2025.
4. **Legal ceiling (R2, verified text).**
   - No text lets the executive waive the controls. The only waivers extend certification deadlines: 90 days in S. 4281, SA 6691 and H.R. 8170; 60 days in the House substitute.
   - S. 4281 and H.R. 8170 fix a "policy of denying" for servicing. Lawful servicing relief is about 0.05, and anything more needs non-enforcement.
   - The House substitute requires only a licence for servicing, so lawful relief reaches 0.7. This was a deliberate change.
   - The allied-item layer is the weakest-bound element. It needs executive certifications and regulations that carry no date, and no text gives a remedy for a missed date.
   - S. 4281 also carries a 60-day reimposition duty in sec. 3(e)(2). This corrects B19's reading.
5. **Structured judgement is thin and does not price MATCH.**
   - Metaculus: 9.9% that a 2026 US–China AI deal includes export-control concessions; 43.7% that the US tightens before 2027.
   - USTR (25 Sep 2026): national-security controls "off the table".
   - Polymarket's summit chip-relief market peaked at 0.72 and resolved NO.
   - Pressure the other way: China is 30–34% of AMAT, Lam, KLA and TEL revenue, and 54 LD-2 filings named MATCH in H1 2026.
   - Support for the bill is bipartisan: S. 4281 has 11 cosponsors including Schumer, and the House committee vote was 36–8.
6. **Allies.** One allied fold in four episodes. Nexperia was eased 9 days after the US stay, but it was not an SME control. Japan held 335 days under the deepest targeted cut in the record. Dutch SME rules have never been eased.

## Proposed changes (full table and derivations in `model_handoff.md`)

| Parameter | Current | Proposed | Grade |
|---|---|---|---|
| `fold.prob` | 0.3 / 0.6 / 0.9 | **0.2 / 0.45 / 0.8** (0.7 base rate, 0.3 judgement) | C |
| `fold.q` | 0.25 / 0.5 / 2 | **Mixture** of the record's fast mode, Tri(0.15, 0.4, 0.75), and a statute slow mode, Tri(0.75, 1.5, 4). S. 4281 gives median 0.72 q and p95 3.1 q (fallback triangle 0.2 / 0.45 / 3) | B fast, C slow |
| `fold.relief_goods` | 0.2 / 0.6 / 1.0 | **0.05 / 0.25 / 0.7** (S. 4281), capped per text | C |
| `fold.relief_service` | 0.2 / 0.6 / 1.0 | **0.05 / 0.2 / 0.8** (S. 4281); 0.3 / 0.7 / 0.95 (House substitute) | C / B |
| `fold.cert_extra_q` | 0 / 1 / 4 | Central now grounded in the text: 90-day waiver; 0 / 0.66 / 4 for the House substitute | A central |
| `allyfold.JP.solo_prob` | 0.02 / 0.15 / 0.45 | 0.02 / **0.1** / 0.45 | C |
| `concession.q` | 1 / 3 / 12 | **0.25 / 1 / 6** | B / C |
| `concession.relief_*` | 0 / 0.3 / 1 | Capped as the fold rows | C |
| All other `allyfold.*`, `fold.retal_relief`, `sample.fold.*`, `concession.licensed_*` | | Unchanged; joint Dutch–US kept, with a suggested sensitivity of 0.15 / 0.45 / 0.85 | C |

## Caveats
- The episodes were found by searching for known folds and holds, so quiet holds are missing. That would push the ever-fold shares down.
- The Busan and London clusters are correlated, and nine of the twelve US folds fall in 2025–26.
- The statute-like group has n = 4, and the joint Dutch–US structure rests on one non-SME case.
- The slow mode of `fold.q` and the per-text weights are judgement. They are the first thing the expert survey (`elicitation_protocol.md`, not sent) should test.
- **Next live data point:** the Affiliates Rule stay lapses on 10 Nov 2026 unless BIS extends it. The truce runs to 10 Jan 2027, and no extension notice had been found as of 15 Oct.

## Files
`claims.csv`, `episodes.csv`, `timing_survival.md` / `.csv` / `_summary.csv` / `.png`, `legal_ceiling.csv`, `judgement.csv`, `elicitation_protocol.md`, `model_handoff.md`, `LOG.md`, and working files in `work/`.
