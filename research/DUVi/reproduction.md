# Reproducing the CTS calculation (DUVi-R1, step 2)

Report: Brown and Khan (2026), `sourcing/CTS_DUV_2026.pdf`; text `research/Q3/work/CTS_DUV_2026.txt`. Page numbers are the PDF's (equal to the printed numbers).
Code: `research/DUVi/cts_reimpl.py`; every number below is in `research/DUVi/cts_reimpl_out.csv` (237 rows, published against re-implemented).
Run it with `PYTHONPATH=. python research/DUVi/cts_reimpl.py` (about a minute, seed fixed).

One note on naming. The reviewer's "Appendix E forecasting assumptions" are in **Appendix F** (pp.108-121); Appendix E (pp.87-107) is the installed base. Both are covered here and in `appendixE_audit.md`.

## Result in brief

| Part | What was reproduced | How well |
|---|---|---|
| Appendix D (tool throughput, pp.81-86) | All 20 published P10/P50/P90 rows of Tables 15, 19, 22, 23 | P50 within 2.3%, mean 0.5%; P10 within 3.7%; P90 within 1.4%. With independent inputs. No fitting. |
| Appendix F (output, pp.113-116), medians | Table 45 "Physical ceiling", existing stockpile, 10 years; and newly imported tools, 5 import scenarios x 2 years | Within 4.1% (stockpile) and 2.4% (imports), **after fitting two things the report does not state** (below) |
| Appendix F, uncertainty | P10 and P90 of Table 45 | **Not reproduced**: our P10-P90 band is 22-43% narrower in log terms (P10 24% too high, P90 18% too low on average) |
| Table 47 (imports) | The five import paths from the stated rules | Banned, 90/yr, Robust: yes (within 0.4). Diminished and Acceleration: no (details below) |
| Table 45 "Total" column | Total = existing + indigenous + Robust imports | Exact at P10, P50 and P90 in all 8 rows checked, which is **not** what a Monte Carlo of a sum gives (below) |
| Mobilization and Baseline rows | AI allocation path | Not reproducible from the text (below) |

Not attempted: the indigenous-production column (needs the 2030/2033/2036 and ramp draws plus the unstated allocation path), the Baseline and Mobilization newly-imported columns, and the US production model (Table 41-44), which is outside what our model represents.

## Appendix D: reproduced without fitting

The method is as stated: each input is a P10/P50/P90 triple fitted in log space (positive quantities) or logit space (yields), 100,000 draws (p.81). I join the halves as a two-piece distribution (the Appendix E convention, p.90), draw inputs independently, share exposures per wafer, dies per wafer, back-end and packaging yield between the two tool types within a draw, and split the fleet between logic and HBM in inverse proportion to their per-tool output (p.86). The 1980i yield at SMIC/CXMT is the 2050i/2100i yield times the loss factor of footnotes 126 and 134 (0.6 / 0.8 / 0.9 at P10/P50/P90).

| Table 15, 910C-equivalents per tool-month | Published P10 / P50 / P90 | Re-implemented | Page |
|---|---|---|---|
| leading fab, 2050i/2100i | 34k / 42k / 54k | 34.5k / 42.5k / 53.6k | 81 |
| leading fab, 1980i | 30k / 37k / 47k | 30.2k / 37.4k / 47.5k | 81 |
| China (SMIC/CXMT), 2050i/2100i | 10k / 14k / 19k | 9.8k / 13.7k / 18.9k | 81 |
| China (SMIC/CXMT), 1980i | 6k / 10k / 15k | 6.2k / 10.1k / 15.2k | 81 |

The same holds for the 16 intermediate rows (dies per month, HBM stacks, logic and memory 910C-equivalents). Drawing every input at one common quantile instead misses the published spread by up to 28%, so the report's inputs are independent. The equation for the blended throughput (p.86) is an image missing from the text; the harmonic form `L*M/(L+M) x packaging yield` is rebuilt from the words and the 2.4 : 1 CXMT : SMIC tool ratio the report quotes (p.86), and it reproduces the table.

**Reading:** the per-scanner arithmetic is internally consistent and checkable. One tool in a Chinese fab makes about 10,000 910C-equivalents a month (P50), the figure behind "over 100,000 a year" (p.36).

## Appendix F: medians reproduce after two fits

The model, as the text describes it (p.116): output = tools x AI share x physical throughput x H100-eq per chip. Existing stock is 249 / 270 / 294 NXT:1980i plus 28 NXT:2050i/2100i; the 1980i-equivalent imports are Table 47 with half weight in the delivery year; throughput goes "smoothly" from the 2026 SMIC/CXMT level (Table 15, China) to the mature level (Table 15, leading fab) by 2031; H100-eq per chip grows 1% / 3% / 8% a year.

Two things are needed that the report does not give:

1. **H100-eq per 910C-equivalent.** The text implies 800 TFLOPS (910C, p.36 note 57) over 989 (H100, p.9 note 9) = 0.809. The published ceiling path needs **0.613** (it hits the 2031 cell, and the 2026 cell then follows with no further fitting). The ratio 0.613 / 0.809 = 0.76 is unexplained; it is near the 75% SMIC packaging yield and near the 0.60 H100 ratio the Q4 evidence gives for a 910C cluster (Q4-4-024, grade D), but I cannot tell which, if either, the authors used. With the stated 0.809, every cell is 32% too high.
2. **The shape of "smoothly".** Linear, smoothstep and quadratic ramps miss the intermediate years by up to 30%, 13% and 20%. A smoothstep that starts a quarter of a year into 2026 and ends in 2031 (a fit, two numbers; it reaches 99.3% of the mature level in 2031, slightly short of "by 2031") matches within 4.1%.

| Physical ceiling, existing stockpile (million H100-eq) | Published P10 / P50 / P90 | Re-implemented |
|---|---|---|
| 2026 | 13 / 23 / 38 | 15 / 23 / 34 |
| 2028 | 25 / 42 / 69 | 33 / 43 / 58 |
| 2030 | 54 / 85 / 141 | 67 / 85 / 115 |
| 2031 | 61 / 99 / 169 | 76 / 99 / 137 |
| 2035 | 66 / 112 / 224 | 83 / 112 / 179 |

Newly imported tools, Physical ceiling, 2035, P50 (published / ours): banned 21 / 22; 2024-25 pace 302 / 305; Diminished 180 / 181; Robust 400 / 404; Acceleration 1,200 / 1,219. For 2030 the same five are within 2.4%. These ten cells are not fitted separately (they share the two fits), so they test the import mechanics: half weight, 1980i-equivalents, no retirement, calendar-year throughput. They hold. One cell does not: 2026 imports alone give 1 / 1 / 3 in the report and 1.3 / 2.2 / 3.3 here; a new tool seems to count for less than half a year in its delivery year (unstated).

## Where the report's calculation is underspecified or inconsistent

1. **Missing equations.** The blended-throughput formula (p.86) and the production formula (p.116) are images. The text says the production formula "is a conceptual simplification" (p.117) of an implementation that is not published.
2. **H100-eq per chip is stated one way and used another** (0.809 stated, 0.613 needed). This is the single biggest unexplained factor: 32% of every Chinese output figure.
3. **Spreads.** Published P10-P90 widths in Table 45 are wider than anything the stated inputs produce: ln(P90/P10) for the 2035 stockpile ceiling is 1.22 published and 0.77 here; 0.96 against 0.55 for 2030. A stochastic input is not documented (or the correlation structure differs).
4. **Totals and the headline are sums of quantiles.** In every one of the 8 rows I checked (2026, 2030, 2033, 2035; Baseline, Mobilization, Ceiling) the "Total (Robust imports)" P10, P50 and P90 equal the sum of the three component columns exactly (e.g. 2035 ceiling 66+8+232 = 306, 112+20+400 = 532, 224+55+792 = 1,071). The quantile of a sum of independent draws would not do that; this is what adding quantiles gives, which overstates the width of the total unless the components move together perfectly. The text calls the column a sum (p.114), and says the stockpile and indigenous columns are Shapley-attributed within the Robust environment (p.114), so in Baseline (fixed logic/DRAM split, output not additive) those columns are shares, not stand-alone outputs; my comparison uses Physical-ceiling rows only, where output is linear in tools. **Verifier finding (DUVi-V):** the headline 87 / 153 / 321 (p.108) is itself Table 45's 2035 Physical-ceiling row summed quantile by quantile (stockpile 66/112/224 + indigenous 8/20/55 + banned imports 13/21/42). The text attaches to it an indigenous scanner in 2030 growing 100% a year, but that would give roughly 84 million H100-eq (about 235 tool-years by 2035 at my per-tool rate) against the column's P50 of 20 and P90 of 55, so the headline is over the sampled 2030/2033/2036 and 30/50/100% draws, not under the stated extreme case.
5. **Table 47.** Banned, 2024-25 pace and Robust follow from the stated rules (Robust: 90 held to 2028, then +10% a year; 90 x 1.1^7 = 175). Diminished: the shares are stated only for 2028 (p.118), so my 2027 value (25% of 169 = 42 against 55) is an extrapolation and 2027 is underspecified, not inconsistent; the real inconsistency is 2028, where the table has 50 and 25% of 220 is 55. Acceleration: 70% of ASML growing 30% a year gives 118, 154, then 200 to 966, the table 120, 150, 195 to 941 (the table's growth is 30% from 150, not from 154); the gap reaches 25 units (2.7%) by 2035.
6. **AI-allocation path.** The text says Mobilization rises "to the outside-China share in 2030 (45% / 52% / 57%)" and tracks it to 2035 (53% / 72% / 89%), and that this is "the single allocation factor estimated in the US production model above" (p.121). The US model (pp.111-113) estimates production, not a fleet share; the factor is never derived. The implied P50 share (Mobilization / ceiling, existing stockpile) is 0.17, 0.29, 0.45, 0.47, 0.52 for 2026-2030 and 0.71 in 2035: it matches the stated endpoints (0.52, 0.72) but the path is not smooth (+0.16 in 2028, +0.02 in 2029) and its 2026 start is nowhere given. Baseline: 5% / 10% / 20% in advanced fabs times about 0.41 of the stock there gives 0.04 in 2026 (matches), but rising to the same outside-China share gives 0.21 in 2030 against 0.14 published, and 0.29 against 0.21 in 2035.
7. **One reference chip for ten years.** The Ascend 910C (two 650 mm2 logic dies, eight HBM2e stacks, p.81) is the unit through 2035 (p.116), while the allocation arithmetic on p.120 uses the Ascend 950 (two ~400 mm2 dies, ~140 dies per wafer). Chip footprint and throughput per chip therefore change inside the report's own text but not in its model; only the 1% / 3% / 8% factor stands for all of it.
8. **Appendix E numbers feeding the model are cumulative imports, not operating tools** ("retirements and re-exports are not modeled", p.87), and 29 / 45 / 69 NXT:1970i and older tools are excluded (p.117), which the report says is immaterial.

## The reviewer's three flags, as questions

**1. A single GPU performance scaling factor.** *What does the factor do to the answer?* It multiplies every Chinese output by (1+g)^(years since 2026). With g fixed at 0, 1% or 8% (everything else central), the 2035 stockpile ceiling is 84, 91 or 167 against 112 central (0.74x to 1.49x), and Robust new imports 300 / 328 / 600 against 403. So the factor alone moves 2035 outputs by a factor of two, comparable to the whole P10-P90 band of Appendix D. It is also set to equal the US EUV model's "H100-eq per exposure" factor (pp.113, 116) while the US demand side uses a different one (H100-eq per dollar 5% / 10% / 20%, p.111), so it does not cancel in a China-to-US ratio. *Is it contradicted by anything?* It depends on the unit. In the report's own unit (dense 16-bit FLOP/s, p.9) our grade-A Ascend 950DT rows give 0.43-0.49 PFLOPS BF16 per package (Q4-4-021..023), below the 910C's 800 TFLOPS FP16 (Q4-4-028), so the 16-bit evidence does not contradict a low factor; Huawei's doubling per generation (Q4-4-008, Q4-4-003) is in FP8/FP4, and Q4 measures per-die design growth of 0 / 5 / 9% a quarter (research/Q4/model_handoff.md, section 5). The flag therefore stands as a definitional problem (one factor for a chip that changes format and footprint), not as a refuted range. See `appendixE_audit.md`, A-12 and A-13 (corrected after verification).

**2. Appendix E (F) forecasting assumptions.** *Which carry the answer?* Holding throughput at the 2026 Chinese level (no convergence) cuts the 2035 stockpile ceiling to 31 (0.28x of 112) and Robust new imports to 110; delaying convergence to 2035 changes 2035 not at all (112) but halves 2030 (53 against 85). The 2031 convergence is therefore the largest single forecasting assumption, larger than the performance factor; its own text calls it demanding (p.121). Verdicts on each assumption are in `appendixE_audit.md`.

**3. No effect of a service cutoff.** *Is that so?* Yes, by construction: "The model assumes no scanner retirements, failures, re-exports, or servicing losses" and a servicing ban "would probably constrain China more than the modeled import ban alone" (p.121). Section 9 says a servicing ban would degrade tools (p.53) but gives no magnitude. Illustration only, not a finding: a throughput loss L from 2027 scales every output by (1 - L); at our `litho.service_loss` low / central / high (0.05 / 0.5 / 1.0, P2S-066, B13-001) the 2035 stockpile ceiling is 107 / 56 / 0 against 112. A result about a servicing ban cannot be read from the report's model; it needs a loss rate and a fleet share (ours: `litho.service_loss`, `litho.covered_share`).
