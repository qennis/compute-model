# Verification of R1's work (DUVi-V, pass 1)

Checked: branch `duvi-r1` at `9ba0635` (`assumptions.csv`, `cts_derivations.csv`, `cts_reimpl.py`, `cts_reimpl_out.csv`, `reproduction.md`, `appendixE_audit.md`).
Sources: `sourcing/CTS_DUV_2026.pdf`, read page by page (`pdftotext`, raw and layout). The table pages were also rendered and read as images (pp.83, 91, 116), and they match the text. Also read: `params/`, `evidence/tables/derivations.csv` and `evidence/tables/evidence.csv` at 6fb0cbb.
Script: `research/DUVi/verify_r1.py` re-runs checks 1 to 4 below from these files. I re-ran R1's `cts_reimpl.py` from a scratch copy, and its output CSV is byte-identical to the committed `cts_reimpl_out.csv`. It took 4 s, not the "about a minute" in R1's log.

Verdicts: **confirmed** (R1 is right), **corrected** (R1 is wrong, or the detail needs changing, with the fix in the note), **unsupported** (R1's claim cannot be checked from what R1 gives or cites).

## Summary

- **Extraction (68 rows): sound.** Every quote is on the page it cites. Every number in `their_value` agrees with the PDF, including the tables, which I checked against the page images. Every `our_value` equals params/, and every `our_derives_from_cts` flag equals `cts_derivations.csv`. There are two small corrections: one page (F08) and one note (F08).
- **The 37 is the number of derivations whose `reason` text contains the token "CTS"**, not the strict reading R1 guessed (that gives 27). R1's 63 (an evidence chain or reason text that names CTS) is the right reading for independence. The 37 misses 26 derivations, 12 of which read the report directly. Five rows of `assumptions.csv` (F06, F10, F16, F20, H06) would be wrongly called independent under the 37. A transitive reading (evidence rows whose `depends_on` reaches a CTS row) adds 7 more. None of the 7 is used in `assumptions.csv`.
- **Re-implementation: reproduces as claimed.** Appendix D statistics are exact. Two "within" figures are slightly loose (4.1%, not 4%; 2.4%, not 2%). Both unstated choices are genuinely unstated in the text (details below).
  - The fitted 0.613 H100-eq per 910C-equivalent is credible because a fit at the 2031 cell predicts the independent 2026 cell (23 against 23).
  - Missing context: p.114 says the stockpile and indigenous columns are Shapley-attributed.
  - New finding: the headline 87 / 153 / 321 (p.108) is itself a sum of Table 45 quantiles. It cannot be conditional on the "2030, 100% a year" indigenous assumptions the text attaches to it.
- **Appendix E audit: 5 verdicts change and 3 evidence citations are wrong.**
  - A-05 and A-07 fail R1's own rule for "supported" (no independent grade A/B row agrees), so they become unsupported. Of the rows R1 cites for them, B14-005 and P2S-003 are the CTS report itself. P2S-002 (cited for A-01) and P2A-019 (cited for A-17) are the report itself too.
  - A-12 is not contradicted in the report's own unit, dense 16-bit FLOP/s. Our grade-A Ascend 950DT rows show lower 16-bit performance per package than the 910C, so A-12 becomes unsupported.
  - Q7-A-084, cited for "the HBM back end is the named bottleneck" (A-19, A-20), says the opposite. The verdicts on A-19 and A-20 survive on other rows.
  - Revised counts: **5 supported, 7 contradicted, 12 unsupported** (R1: 7 / 8 / 9).
- **"Appendix E" is Appendix F: confirmed** (contents p.3, headings pp.87 and 108).

## 1. Extracted numbers (assumptions.csv) against the PDF

| Item | R1's value | Source's | Verdict | Note |
|---|---|---|---|---|
| All 68 quotes | quote on cited page | found verbatim on the cited page, 68 of 68 | confirmed | PDF page = printed page number (p.87 header reads 87). |
| E01-E07 installed base (p.87) | 249/270/294; 22; 6; 29/45/69; 312/343/383; 42/52/67; 396 (361-444) | same, p.87 and Table 25 p.91 | confirmed | Table 25 image read. |
| E09-E12 import-year profile (p.91) | 2024 90; 2025 72/89/111 (total 78/94/114); 2023 6/16/35 = 57; 2026Q1 9/11/13 | same | confirmed | |
| E13 CXMT 1980i (p.98) | 20/33/44 | Table 29: 20/33/44 | confirmed | |
| E14 SMIC 1980i (p.99) | 25/33/40 | Table 30: 25/33/40 | confirmed | "No NXT:1980i after 2023" is p.100 ("whether SMIC continued to receive NXT:1980i systems after 2023"). |
| E15-E17 advanced-fab allocation (pp.102, 120) | 37/57/89; 29/44/62; 27%/38%/53% | Table 33; p.120 | confirmed | |
| E18-E21 (p.120) | 5/10/20%; ~1M Ascend 950; 60,000 wspm; 30,000 wspm | same | confirmed | |
| D01-D12 Appendix D (pp.70, 81-86) | Tables 15-23 values | same | confirmed | D07's [49, 60, 68] is Table 9's column for a 500 mm² die (p.70). Appendix D uses 650 mm². Value right; note the die size. |
| D13, F01 (pp.82, 108) | independent bottlenecks; litho sole constraint | same | confirmed | |
| F04 performance factor (p.116) | 1% / 3% / 8% a year | same; equal to the US model's H100-eq per exposure growth (p.113) | confirmed | |
| F05, F06, F07 (pp.116, 121) | convergence by 2031; no retirements or servicing losses; ASML keeps making 1980i | same | confirmed | |
| F08 2026 imports | 69 (56/58/60 after Q1), page 117 | 69 on p.117; **56/58/60 on p.113** | corrected | The page of the after-Q1 figures is p.113 ("add only the 56 / 58 / 60 systems estimated after ... Q1"). The note "litho.M0 central 62/yr = 16/quarter" is also off: 16 a quarter is 64 a year. The 62 a year is in litho.N_W0's note. |
| F09-F10 scenarios (p.108) | 5 import, 3 allocation | same | confirmed | |
| F11 ASML output (p.118) | 130; +30%; +30% (~220) | same | confirmed | 130 x 1.3² = 219.7. |
| F12 China share from 2028 (p.119) | 25/40/70% | same (also p.118: "The 2028 estimates correspond to ... 25% / 40% / 70%") | confirmed | |
| F13, F14 (p.118) | 0/10/30%; Robust 90 to 175 | Table 47: Robust 90 (2027) ... 175 (2035) | confirmed | |
| F15-F23 (pp.117-121) | half weight; 2030/2033/2036; 5,10,20 then 30/50/100%; 27/38/53%; 5-20% to US share by 2030; Mobilization 45/52/57 and 53/72/89; ceiling 100%; ideal split; 1970i excluded | same | confirmed | |
| F24-F28 US model (pp.108, 111-112) | 13.9 and 29.3 M GB300-eq (35, 74 M H100-eq); 16/32/56%; ~310 EUV; 75 exp/h, 90%, 0/1.5/3%; 422/974/3,566 | same; Tables 41, 42 | confirmed | |
| H01-H06 headline outputs | 87/153/321; 166/309/642; 204/378/784; ~50x; >100,000; servicing unquantified | same (pp.108, 109, 6, 36, 53) | confirmed | H01's note leaves out the "indigenous in 2030, 100% a year" conditions the text attaches. See section 3: the numbers do not follow those conditions. |

## 2. Our side: parameters, independence, the 37

| Item | R1's value | Source's (params/, derivations.csv, evidence.csv) | Verdict | Note |
|---|---|---|---|---|
| `our_value` of the 45 rows with an `our_param` | as listed | identical to params/ low / central / high | confirmed | 0 mismatches (verify_r1.py, check 2). |
| `our_derives_from_cts`, `cts_tier`, `cts_evidence_ids` | as listed | identical to `cts_derivations.csv` | confirmed | |
| Independence classes in assumptions.csv | 27 not independent, 18 analogue, 23 no counterpart | same counts | confirmed | |
| "None of the 10 rows where our parameter measures the same quantity is independent" (audit) | 10 rows | no column marks which 10 | unsupported | Plausible: the same-quantity rows I can identify (E01-E05, E09-E12, E15, E17, E18, F18) all derive from CTS. But the 10 are not named. |
| Count of derivations citing CTS | 63 (27 direct, 32 relayed, 4 by reason text) | 63 under R1's reading; tiers reproduce | confirmed | `cts_derivations.csv` equals my recomputation exactly. |
| Where the prompt's 37 comes from | "probably the strict reading" | **37 = derivations whose `reason` text contains `\bCTS\b`**. The strict reading (an evidence row whose source is the report itself) gives 27. | corrected | Other readings: a source that names CTS gives 59; plus reason text gives 63; plus `depends_on` chains gives 70. |
| Which reading is right | 63 | 63 (or 70 with chains) | confirmed | The 37 is a subset of the 63. It misses 26, 12 of them direct: e.g. `litho.tool_lever`, `realloc.intensity`, `realloc.tools.reach`, `litho.vintage.2026`, `smic.nl_eff`, `idle.logic.share`. Under the 37, rows F06/H06 (`litho.service_loss`), F10/F20 (`realloc.intensity`) and F16 (`litho.A_start`) would be wrongly independent. The transitive reading adds `hbm_bond.N_W0`, `hbm.bond.share_{us,jp,kr,sgnl}`, `realloc.tools.reach.b21.hbm_bond` (via Q7-A-051/052, CTS dies per wafer) and `ally.leakage.KR`. None is in assumptions.csv. Flag them if R2's overlay touches them. |
| R1's list of CTS source ids | 9 ids | 4 further sources title themselves as the CTS PDF (L-99ed3b033a, L-cb2c4a1c19, L-d5d31895c2, S-185db35197) | confirmed | They are caught as "relayed" by the name match. No derivation's tier or membership changes. Many "relayed" rows are qualitative mentions (CTS notes 94-98 on overlay or depth of focus), not numbers, so counting them is conservative. |

## 3. Re-implementation and reproduction.md

| Item | R1's value | Source's / re-run | Verdict | Note |
|---|---|---|---|---|
| Re-run of cts_reimpl.py | 237 rows, seed fixed | 237 rows, byte-identical | confirmed | |
| Appendix D, 20 rows of Tables 15, 19, 22, 23 | P50 within 2.3% (mean 0.5%), P10 3.7%, P90 1.4% | re-run: 2.3% / 0.5%; 3.7%; 1.4% | confirmed | Inputs and footnote 126/134 factors (0.6/0.8/0.9) match pp.83-86. The 2.4 : 1 ratio is on p.86. |
| Appendix F stockpile ceiling, medians | "within 4%" | max 4.1% (2029: 64.6 vs 62) | corrected | Trivial. Say "within 4.1%". |
| New-import cells, 10 | "within 2%" | max 2.4% | corrected | Trivial. |
| Other ramps | linear 30%, smoothstep 13%, quadratic 20% | 29.9%, 13.4%, 19.8% | confirmed | |
| Spreads | log-width 22-43% narrower; P10 +24%, P90 -18% | 2026/2030/2035: 22%/43%/37%; all 10 years 23-45%; +24%, -18% | confirmed | |
| Unstated choice 1: H100-eq per 910C-eq | 0.613 needed against 0.809 stated | Text: H100-eq is dense 16-bit FLOP/s, 989 TFLOP/s (p.9); 910C "peak 800 TFLOPS at FP16" (p.36, note 57) | confirmed | No other conversion appears in the text. With the stated 0.809, every cell is 1.30-1.37x the published value. The fit is credible: tuned only at 2031 (the mature level), it gives 2026 (the Chinese level) at 22.9 against 23, for every ramp shape, so a single multiplier is missing. The DeepSeek "60% of H100" figure (our Q4-4-024, D) is the obvious candidate but is not cited in the report, and it would contradict the report's own FLOP definition. |
| Unstated choice 2: the ramp | smoothstep starting 0.25 years into 2026, ending 2031 (fitted) | p.116: "increase them smoothly to the mature levels ... by 2031", with no shape or start | confirmed | It is a fit, as R1 says. Caveat: the shifted ramp is at 99.3%, not 100%, of the mature level in 2031, a slight departure from "by 2031". |
| Table 47 from the rules | Banned, Pace, Robust reproduce; Diminished and Acceleration do not | Table 47 p.118; rules pp.118-119 | confirmed, with one nuance | The text gives the shares only for 2028 ("The 2028 estimates correspond to ... 25% / 40% / 70%"). So R1's 2027 Diminished value (25% of 169 = 42) is R1's extrapolation: 2027 is underspecified, not inconsistent. The real inconsistency is 2028 Diminished: 50 against 25% x 220 = 55. Robust (88 vs 90) and Acceleration (154 vs 150) are rounding. |
| Totals are sums of quantiles | 8 rows exact | pp.114-115: all 8 rows exact (checked on the PDF) | confirmed | Missing context: p.114 says the stockpile and indigenous contributions "are Shapley-attributed within the 'Robust' import environment". In Baseline (fixed logic/DRAM split, so output is not additive) the published stockpile column is a Shapley share, not a standalone output. R1 compares only Physical-ceiling rows with a standalone model, and there the balanced split makes output linear, so the comparison stands. |
| **New: the headline 87 / 153 / 321 (p.108)** | not in reproduction.md | = Table 45, 2035, Physical ceiling: stockpile 66/112/224 + indigenous 8/20/55 + imports banned 13/21/42, quantile by quantile | added | The headline is a sum of quantiles too. p.108 attaches "indigenizes ... in 2030 ... scales up ... at 100% year over year" to it. But with equivalence in 2030, about 235 tool-years by 2035 at 100% growth (117 at 30%) gives roughly 84 (42) million H100-eq at R1's per-tool rate, against the published column's P50 of 20 and P90 of 55. So the published quantiles are over the sampled 2030/2033/2036 and 30/50/100% draws, not under the stated extreme case. (V's rough arithmetic, verify_r1.py check 4.) |
| Implied allocation shares | Mobilization 0.17 ... 0.71; Baseline 0.04 ... 0.21; 0.41 in advanced fabs | re-run identical; (101+15+6)/(270+28) = 0.41 | confirmed | "The US model never derives the factor": pp.111-113 contain no fleet share. Confirmed. |
| Flag 1 sensitivity | 2035 stockpile 84/91/167 vs 112; Robust 300/328/600 vs 403 | re-run identical | confirmed | |
| Flag 1: "the central 3% is far below any series in our database" (audit A-12) | far below every series | Not so for the report's unit. 910C 800 TFLOPS FP16 (Q4-4-028) against 950DT 0.425-0.486 PFLOPS BF16 (Q4-4-021, -022, -023, all A): the 16-bit performance per package falls. The doubling (Q4-4-008, Q4-4-003) is in FP8/FP4. | corrected | See A-12 below. |
| Flags 2 and 3 | convergence 0.28x; 2035 convergence halves 2030; service loss 107/56/0 | re-run identical; p.121 quote verbatim | confirmed | |
| Reading of the 2026 imports cell (also used in A-11) | report 1/1/3 vs 1.3/2.2/3.3 | re-run identical | confirmed | It means the report credits a new tool with less than half a year. That points toward a lag, so it does not add to A-11's contradiction. |

## 4. Appendix E (F) audit verdicts against the cited evidence

Every cited evidence id exists in `evidence.csv`.

| Row | R1's verdict | Evidence check | Verdict on R1 | Note |
|---|---|---|---|---|
| A-01 installed base | supported | B17-021 (A, Select Committee shares; units "via CTS"), TRADE-A3 (Dutch customs vintages); **P2S-002 is the CTS report itself** (S-802a376a89 "CTS report; ...") | confirmed, evidence corrected | Drop P2S-002 as support. The support rests on Select Committee and Dutch customs, and it is only partly independent, as R1 says. |
| A-02 no retirements | unsupported | P2S-006 (A) longevity is with OEM service | confirmed | |
| A-03 SMIC no 1980i after 2023 | unsupported | Table 28 (p.96) Shanghai 34/43/57 (2025), 6/7/9 (2026Q1): verified | confirmed | |
| A-04 27/38/53% | unsupported | B14 rows are CTS only | confirmed | |
| A-05 5/10/20% AI use | supported | Q3-D-010 is grade C; B14-004 and B14-005 are CTS | **corrected: unsupported** | It fails R1's own rule (an independent row of grade A or B). It is consistent with one grade-C row. |
| A-06 new tools at fleet share | contradicted | B20-011 (C, partly CTS inputs), Q3-I-108-c1 (C) | confirmed | Directional, as R1 says. |
| A-07 69 imports in 2026 | supported | **P2S-003 is CTS** (S-5cdfb0ec5e). P2S-050 (A) gives ASML's total, not China's share. TD-007 (A): -15% on 2025 gives about 80. W2-058 / P1S-047: China's revenue share falls from 33% to about 20%, i.e. lower. | **corrected: unsupported** | Independent rows bracket 69, but none states it. |
| A-08 ASML 130, +30%, +30% | supported | P2S-050 (A) | confirmed | |
| A-09 0/10/30% growth after 2028 | unsupported | no row; no row with the 525M → 900M exposures | confirmed | |
| A-10a 25%/40% share | supported | B17-021 (A); P1S-047 (B), W2-058 (A) revenue shares | confirmed | Revenue share is not unit share, as noted. |
| A-10b 70% for ten years | contradicted | same rows, direction | confirmed | |
| A-11 full output after the delivery year | contradicted | Q3-I-049 (C), Q3-I-087..089 / -093 (A), Q3-P39 (C): arrival-to-production dwell | confirmed | Also: p.121 concedes that "process qualification time" is not modelled. The 2026-cell remark does not support the verdict (section 3). |
| A-12 1/3/8% per-chip factor | contradicted | Q4-4-008 and Q4-4-003 (A) double FP8/FP4 per generation. In the report's unit (dense 16-bit, p.9), Q4-4-021..023 (A) put the 950DT at 0.43-0.49 PFLOPS BF16 against the 910C's 800 TFLOPS FP16 (Q4-4-028, B), with less logic area (2 x ~400 mm² against 2 x 650 mm²). Q4-4-047 (C) rises by mix shift (910B to 910C). | **corrected: unsupported** | Our evidence splits by number format: it is not a contradiction in their unit, and if anything the 16-bit rows sit at or below their low end. The reviewer's flag stands as a definitional problem (one factor for a changing chip), which A-13 covers. |
| A-13 one reference chip | contradicted | Q4-4-003, -011, -021..023; p.120's own 950 arithmetic | confirmed | The 910C is a unit of fabrication footprint (p.116). The contradiction is that the footprint per H100-eq changes. |
| A-14 convergence by 2031 | unsupported | Q2-3-009 (C), B9-001-c1 (C), B13b-022 (B) bracket the logic yield; nothing on HBM by 2031 | confirmed | |
| A-15 no servicing losses | unsupported | P2S-012 (C), P2S-071 (B), P1S-039 (B, downgraded), P2S-066 (B), B13-001 (C) | confirmed | |
| A-16 ASML keeps making the 1980i | unsupported | P2S-071 (B) | confirmed | |
| A-17 equivalence 2030/2033/2036 | supported | P2S-022 (B, AI Futures 2032-2038, median 2035; source also names CTS); **P2A-019 is CTS** (S-5cdfb0ec5e) | confirmed, evidence corrected | Drop P2A-019 as support. The support is AI Futures alone, two years later at the median. |
| A-18 ramp 5, 10, 20, then 30-100% | supported | P2A-015 (A), P2S-017 (B), P2S-020 (C, contested), P2S-022 (B) | confirmed | Caveat: the evidence concerns tools below 1980i-equivalence, ramping from 2026, not from the equivalence year. |
| A-19 litho the sole constraint | contradicted | **Q7-A-084 says the opposite** (TSV formation and deposition "not a bottleneck"; MR-MUF "not a bottleneck for advanced generations"). B7_limits-003.5: "no source shows packaging as the short step". P1S-001 (B): SME localisation 30% in 2025. | confirmed, evidence corrected | The verdict holds on P1S-001 alone, and only as a near-term reading (the report calls it a bound, p.108). |
| A-20 independent logic/HBM bottlenecks | contradicted | Q7-A-084 misread (as above); Q3-D-015..017 (A): no HBM in CXMT's prospectus; the report itself, p.82 | confirmed, evidence corrected | Drop Q7-A-084. |
| A-21 Mobilization factor | unsupported | none; pp.111-113 never derive it | confirmed | |
| A-22 US production | unsupported | none | confirmed | |
| A-23 sums of quantiles | contradicted (internal) | pp.114-115 verified; the p.108 headline too (section 3) | confirmed | |
| Counts | 7 / 8 / 9 | after the three changes above | **corrected: 5 supported, 7 contradicted, 12 unsupported** | |
| "What their structure handles better" | 6 points | | confirmed | A fair reading. Point 1 (an absolute chain) is the substantive one. |

## 5. Appendix naming

| Item | R1's value | Source's | Verdict | Note |
|---|---|---|---|---|
| The reviewer's "Appendix E" forecast | is Appendix F | Contents (p.3): "Appendix E: Assessing China's DUVi installed base ... 87", "Appendix F: Lithography-bounded Chinese AI chipmaking ... 108". Headings on pp.87 and 108. | confirmed | This holds for the PDF. The web version (S-5cdfb0ec5e) was not checked and could letter its appendices differently. The only forward-looking assumption inside Appendix E is A-03. |
