# Verify log: NEWB (gensets, gas-turbine parts, chillers), verifier run 2026-11-13

## Counts
50 claims: 44 accepted, 6 corrected, 0 rejected. No supersede rows were needed. Output: work/claims_NEWB_verified.csv.
Every quote was found in its sources/ file after whitespace and hyphen normalisation.

## Comtrade trade-share claims (001-005, 020-022, 033-034, 036-041; 16 claims, 15 distinct API calls)
- I re-fetched the raw UN Comtrade public-preview replies (no key). I hit one 403 quota wait (~20 min) and a few 429s, then all 15 succeeded. Unmodified bodies are saved at work/verify/PW-NEWB-0xx.txt.
- I recomputed China (partner 156) / World (partner 0) from the raw JSON. All 16 values match to 4 dp, and the cached re-serialised source files are faithful. Partner rows sum to World. All rows are customsCode C00 with all transport modes.
- Grade A is kept for the statistics. Caveat: these are direct-import HS6 proxies. 841869 includes heat pumps and 841590 is AC parts.

## Corrections
- 011 (Cummins doubling): the quote came from the Fool AI "Takeaways", which says "by the end of 2024". That contradicts the call. I replaced it with CEO Rumsey's verbatim words (Nov 2025): "We are reaching the end of that doubling in capacity ... on large engines". The ~2-year window behind the 9%/q figure is unsourced.
- 015 (Generac/Amazon): date changed 2026-11 -> 2026-09-24; low set to 1.25 ("more than $1.25bn"). The Amazon deal is confirmed: initial ~$2.4bn of deliveries in 2027-28, up to $8bn in total, plus a warrant for 1.69m shares.
- 016 (Daventry): unit changed to engines/week. "Up to 65 units a week" refers to QSK78/QSK95 engines, not gensets.
- 018 (Jereh $1.72bn): the figure and date are right, but the meaning was wrong. $1.72bn is the cumulative value over 12 months with ONE "internationally known cloud provider", including the 22 Jul 2026 $1.465bn order. It is not Jereh's total since Nov 2025 across five North American customers. That total is roughly >= $2.2bn: Jiemian gives >RMB 5.7bn for Nov 2025-Mar 2026, plus the $1.465bn order. Jereh buys turbine cores from Siemens, Baker Hughes and Kawasaki.
- 023 (Howmet >50%): the quote is NOT broken in the source. The full text reads "maintains a market share in excess of 50% globally for turbine blades in the industrial gas turbine market". It is a Fool editorial summary of the 6 Aug 2026 call, so grade B is kept. Value changed to a lower bound (value/low 0.5, high blank).
- 027 (Jereh $341m): the quote was extended to contain the $341m figure; date set to 2026-03-30.

## Special checks
- Hunterbrook Abilene (006): confirmed: 62 gensets, 34 Cat + 28 Baudouin (2.8 MW each, ~78 of ~170 MW). 28/62 = 0.452. Baudouin is Weichai-owned. Caveats: units were not yet delivered, and IGSA (Mexico) may be the supplier. B is fine; the permit itself was not opened.
- CBP ruling N351449 (008): confirmed against the primary CBP CROSS API (work/verify/PW-NEWB-008_cbp.txt), not only the usebase mirror. It is dated 13 Aug 2025, concerns DeepCoolAI's 3.3 MW module "designed to provide emergency power to data centers", and applies a 25% S301 duty plus 10% reciprocal.
- Yingliu/Siemens Energy (026): this is a Guojin Securities note relaying the company's report of a visit; it gives no quantity. C is right. The note's "exclusive H-class blade supplier" statement is not in any saved source and should not be used.
- Howmet >50% (023): see above. Fine as a lower bound.
- Amazon-Generac $2.4bn (015): confirmed (DCF, 24 Sep 2026).

## Sources re-opened live (work/verify/)
006/007, 008 (mirror + CBP primary), 009, 010/011, 012, 015, 018/019, 023/024, 025, 026, 027, 028, 030/031, 032, 035, 042, 043/044, 045/046, 047, 049, plus all 15 Comtrade calls. That covers 27 of the 34 non-Comtrade claims and every A claim. Every quote was still present.

## Do notes_NEWB.md proposed ranges still hold?
Every proposed row has a "Meaning:" sentence. Each sub_start_yr row has only a central value (no low/high), which is fine if it is intended as fixed. My corrections do not move any range. The issues are text and grading:
1. Bottom line, and Biggest unknowns 3: "about USD 1.7bn ... with US data-centre customers since Nov 2025" understates. Use ">= ~USD 2.2bn across five N. American customers ($1.72bn with one cloud provider)".
2. west.genset.supply_own: "lead times run 70-107 weeks". No claim supports 70 weeks; Generac says ~30 weeks for some lines. Use "30-107 weeks / >12 months". Grade B -> C, since it is a judgement on qualitative evidence.
3. west.genset.supply_growth: the Cummins ≈9%/q rests on an unsourced 2-year window (011). The Cat "double in ~3 years" is from Barron's, which was not saved; 014 supports only the $725m. Generac's 3x runs from Q4 2026 to Q3 2027, which is ~44%/q from a small base. The 0.04-0.12 range is still plausible, but grade B -> C.
4. west.genset.china_share: the 0.005 low follows from 001. The 0.04 central and 0.2 high are judgement, anchored on one site (006). Grade B -> C.
5. west.genset.spare_china (0.4-0.8, C): export growth (009) does not measure China's share of spare capacity. Grade -> D.
6. west.gtpart.china_share 0.01/0.04/0.12 follows from 020/022/033/034/030 plus the 035 tungsten upper end. OK.
7. west.gtpart.stock_months: grade B on one qualitative EPRI remark -> C.
8. west.gtpart.dc_share: 341/2,550 = 13.4% checks. 13.4% × 0.5-0.7 = 6.7-9.4% supports the 0.08 central. OK.
9. west.chiller.china_share 0.02-0.2 follows from 036-043 (0.6%-19.7%; Vertiv 1-9%; Trane >95% US). OK.
10. west.chiller.supply_growth: grade A -> B. "Past few years" ≈ 3 years is an assumption; 2^(1/12) = 1.059 is arithmetically right.
11. west.chiller.dc_share: grade "A/B" is not a valid single grade; use B. Carrier's ~1/6.5 is global and one firm. "+50% for 2026" comes from TIKR, which was not saved.
12. west.gtpart.supply_growth and resp_lag_q are consistent with 024/025.
