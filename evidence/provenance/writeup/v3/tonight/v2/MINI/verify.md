# Block MINI: independent verification (2026-11-13)

Verifier: a different model from the researcher. Scope: `MINI_FOLLOWUP.md`, `claims.csv` (73 claims), `comtrade_shares.csv`, `row_checks.csv`. Nothing of the researcher's was edited. Scratch and scripts: `v2/_scratch/ver_MINI/` (`quotecheck.py`, `ct_recheck.py`, `ctx.py`, `quotecheck.csv`, `text/`).

Method.
- Quotes: each text claim's capture id was taken from the claim row, the payload was read directly from `evidence/evkit/store/<xx>/<cid>/payload.*` (not from the researcher's `text/` dumps), re-extracted (project extractor, plus a second pymupdf pass for PDFs), whitespace-collapsed, and the quote searched. Every capture's `capture.json` URL matched the claim URL.
- Comtrade: every share was recomputed from the researcher's raw `ct/*.json` with a script of my own (7,820 records after de-duplication; partner sums equal the World row in every group), including monthly series, partner tops, weight shares and the estimated-weight flags.
- Rows: checked against `params/west.csv` as it stands, the mini's `proposals.csv`, and CONVENTIONS.md section 2 (narrowing or a central move only on a primary source or two independent secondary sources of grade A/B; otherwise widen-only union with the handoff's central as PERT mode).

## 1. Claims

### Text claims PWX-001..036
All 36 quotes are present verbatim (whitespace-normalised) in the stored captures; `quotecheck.csv` lists each. Context was read for every claim whose value is not literally the quote.

| Claim | Verdict | Notes |
|---|---|---|
| PWX-001 | PASS (A) | GAO p.7-8, Commerce 2020 figure via GAO. |
| PWX-002 | PASS (A) | 12-18 -> 18-36 months, one large utility. |
| PWX-003 | PASS (A) | Context confirms "from an average of 10 months to a range of 1 to 7 years" at a municipal utility. |
| PWX-004 | PASS (A) | Layout-interleaved sentence; fragment present; meaning (one US GOES producer as of 2023) confirmed in context. |
| PWX-005 | PASS (A) | 61 months; "compared to 36 months in 2015 and 22 months in 2008" present. Footnote: valid in-service date available for 73% of operating projects. |
| PWX-006 | PASS (A) | 19% of projects, 13% of capacity, 2000-2020 requests, by end-2025. |
| PWX-007 | PASS (A) | 253 GW, +86%; solar -19%, storage -16%, wind and other -19%. |
| PWX-008 | PASS (A) | 116 -> 122 GW, at least 130 GW by year-end 2026. |
| PWX-009 | PASS (C) | 122 / (5 x 4) = 6.1 years; 130/20 = 6.5. Arithmetic on A, grade C is right (run-rate extrapolation). |
| PWX-010 | PASS (A) | Orders 36.7 GW and sales 12.8 GW (9M 2026) both in the 10-Q table; 36.7/12.8 = 2.87. |
| PWX-011 | PASS (A) | US$42.2bn (+US$15.7bn y/y), book-to-bill ~1.4. |
| PWX-012 | PASS (A) | RPO note; 46,148 vs 34,242 = +34.8%; includes US$5.0bn from the Prolec GE acquisition (the researcher notes this). |
| PWX-013 | PASS (A) | US$26.2bn, 72% within 12 months. |
| PWX-014 | PASS (A) | +39% Electrical Americas orders (12-month rolling), Electrical backlog +46%. |
| PWX-015 | PASS (B) | The PDF is watermarked DRAFT on its pages; keep "draft" in the evidence note. 754 t = 22% and 2,917 t = 79% are consistent with G7+Australia demand of about 3.4-3.7 kt. |
| PWX-016 | PASS (B) | "have been reported at $900-3,000/kg" (CIF North America, July 2026) vs FOB China $8-12/kg; 75-375x. Reported prices, so B not A. |
| PWX-017 | PASS (B) | ~98% of separation capacity and oxide production. |
| PWX-018 | PASS (B) | US ~23%, China ~27% of 2025 demand. |
| PWX-019 | PASS (B) | 1 Jan 2027 US defence procurement restriction. |
| PWX-020 | PASS (B) | "Currently, the US only has 3 GW of cell capacity." See the PV-025 note in section 3: this confirms the mini's 3 GW but does not settle the 10.6 GW figure. |
| PWX-021 | PASS (B) | 78% of 2025 cell imports from the six countries. |
| PWX-022 | PASS (B) | Module production ~70% of 2025 installations. |
| PWX-023 | PASS (B) | 6 Aug 2026 proclamation, 15% + MIPs, effective 4 Dec 2026. |
| PWX-024 | PASS (B) | 26 Aug 2026 EO, guidance within 120 days (= 24 Dec 2026). |
| PWX-025 | PASS (B) | "data and technology companies continuing to account for the majority of new offtake agreements" (utility-scale, Q2 2026). Lower bound 0.5 is a fair reading. |
| PWX-026 | PASS (B) | Safe-harbored equipment supports "a large share" of forecast installations. |
| PWX-027 | PASS-with-grade-change B -> C | Quote present; 28/62 = 0.452; 28 x 2.8 MW = 78 MW of ~170 MW (46%). All four qualifiers verified in the capture: "none of the emergency backup generators appear to have been delivered yet"; Weichai and Baudouin "did not import generator sets for data centers, only engines, spare parts and other goods"; "Hunterbrook Capital is long $GNRC and short a basket of comparable securities at the time of publication"; IGSA "may be supplying at least some of the 28 Baudouin units ... potentially through an intermediary". One secondary source with a disclosed financial position and the primary permit uncaptured: C until the TCEQ permit is on file. |
| PWX-028 | PASS (B) | Ownership statement; widely corroborated. |
| PWX-029 | PASS-with-grade-change B -> C | "can stretch as much as 107 weeks" is unattributed in the piece. |
| PWX-030 | PASS (B) | CLS, 22 July 2026: controlled subsidiary J&F Power Systems LLC, US$1.465bn (CNY 9.95bn), 61.33% of 2025 audited revenue, deliveries in batches before Nov 2027, 5-year master contract, US$1.72bn with this customer over 12 months. All in the capture. |
| PWX-031 | PASS (B) | NBD: GenSystems Power Solutions LLC, 6 contracts, 5 US customers, >US$1.1bn, Nov 2025 to the 2025 annual-report date. |
| PWX-032 | PASS (C) | 1.1 + 1.465 = 2.565 -> "at least ~US$2.5bn" is a lower bound from two press copies of filings; the two windows do not overlap (GenSystems to the annual-report date; J&F on 22 Jul 2026). Jiemian's series (Nov 2025 to Feb 2026: >US$0.1bn, >CNY 0.1bn, CNY 1.484bn, CNY 0.742bn, then US$341m) is consistent with >US$1.1bn. C is right. |
| PWX-033 | PASS (B) | CLS: "自2025年11月以来...五家北美高端客户...应用领域均为数据中心" (reporter's compilation of filings). |
| PWX-034 | PASS (B) | Local North American assembly; prices raised several times in 2026 on undersupply. |
| PWX-035 | PASS (B) | Jiemian, phone call to the securities office: DC genset orders only since Nov 2025. |
| PWX-036 | PASS (A) | ">200 MW to >1.7 GW", ">900 MW to >4.6 GW". 0.2/1.5 = 0.13 is a derived single-firm ratio (treat as C where it feeds gate0). |

### Comtrade claims PWX-101..137
Every value reproduces exactly from the raw JSON (China value / World value; weight and quantity shares where reported). All PASS at the stated grade (A; B for the mixed rare-earth lines 122-125). Specific checks:

| Check | Recomputed | Researcher | Verdict |
|---|---|---|---|
| 8504.21-23 US imports, China, 2026 Jan-Aug / 2025 / 2024 | 4.73% / 3.61% / 3.42% | 4.7% / 3.6% | PASS |
| 8504.23, 2026 YTD / 2025 / Jul 2026 | 4.72% / 2.18% / 10.25% (Feb 2026: 0) | 4.7% / 2.2% / 10.3% | PASS |
| 8504.90 US, 2026 / 2025 | 10.99% / 9.63% | 11.0% / 9.6% | PASS |
| GOES US direct, 2026 / 2025 | 0.28% / 0.73% (1.03% by weight) | 0.3% / 0.7% | PASS |
| Li-ion 8507.60, 2026 YTD / Q2 / 2025 / 2024 | 39.01% / 40.73% / 59.28% / 69.01% | same | PASS. 2025 weight share 79.0% (China weight not flagged estimated). |
| PV modules 8541.43 China, 2026 / 2025 | 0.09% / 0.17% | 0.09% / 0.2% | PASS |
| PV cells 8541.42 China, 2026 | 0.04% | 0.04% | PASS |
| African partners, modules / cells, 2026 | 41.63% / 28.63%; 2024: 0.00% / 0.00% | 41.6% / 28.6% | PASS. Tops 2026 modules: Philippines 27.5, Ethiopia 15.0, Kenya 12.5, Indonesia 11.5, Nigeria 6.7. |
| Switchgear 8537.20, 2026 / 2025 / 2024 | 1.81% / 1.85% / 3.94% | 1.8% / 1.85% | PASS |
| 8538.90, 2026 | 11.89% | 11.9% | PASS |
| HV cable 8544.60, 2026 / 2025 / 2024 | 8.41% / 10.72% / 18.96% by value; 14.2% / 16.2% / 26.2% by (estimated) weight | 8.4% / 11% | PASS; note the weight share is higher. |
| Gensets 8502.11-13 / 8502.13, 2026 | 2.12% / 1.54% | 2.1% / 1.5% | PASS |
| 8411.99, 2026 / 2025 | 5.31% / 4.33% | 5.3% / 4.3% | PASS |
| Chillers 8418.61+69, 2026 / 2025 / 2024 | 6.63% / 13.88% / 20.48% | 6.6% / 13.6% / 20% | PASS (2025 is 13.9%, not 13.6%; immaterial) |
| 2846.90, 2026 / 2025 / 2024 | 67.98% / 58.56% / 74.52% | 68% / 59% / 75% | PASS |
| Mexico GOES China share 2025, value / weight | 54.02% / 61.11% (105.4 kt of 172.4 kt) | same | PASS |
| Mexico GOES 2026 Jan-Jul, value / weight | 39.42% / 46.49% (38.3 kt of 82.3 kt) | same | PASS |
| Mexico GOES monthly weight share, 7225.11+7226.11 | 63 / 42 / 42 / 41 / 37 / 45 / 52% | "65, 43, 47, 42, 40, 48, 55" | The researcher's series is 7225.11 alone (64.6 / 43.2 / 47.1 / 42.5 / 40.3 / 48.1 / 55.2); the narrative calls it the combined line. Combined range is 37-52%, not 40-55%. Minor; correct the label. |
| Mexico 8504.90 China share 2025 / 2026 monthly | 40.63% / 26.7-51.9% | 40.6% / 27-52% | PASS |
| Korea GOES 2025, value / weight | 84.63% / 88.93% | same | PASS. 2026 months: six calls, 0 rows each (ct_fetch log). |
| Mexico -> US 8504.21-23, 2024 / 2025 / 2026 | US$1,626.8m / 1,751.3m / 1,213.0m; 8504.23 missing 202603 and 202606 | same | PASS |
| "Japan filled most of the gap" (narrative) | Japan 58.3 kt in 2025 vs 32.8 kt in Jan-Jul 2026 (56 kt annualised): flat. Korea 0.2 -> 6.3 kt (10.8 annualised), USA 5.5 -> 4.9 kt (8.4 annualised). Total Mexican GOES imports fell from 172 kt to 141 kt annualised (-18%). | "Japan filled most of the gap, with Korea adding some in June" | FAIL as worded. Japan's share rose (34% -> 40%) only because the total fell; its tonnage did not. The Chinese drop (-39 kt annualised) was about one-third replaced (Korea +11, USA +3) and two-thirds not replaced in the seven months. Reword in the article (section 4). |

## 2. Arithmetic and conversions
- PWX-009: 6.1 years (122/20); 6.5 at 130 GW. OK.
- PWX-010: 2.87. OK.
- PWX-027: 28/62 = 0.452; 78/170 = 0.46. OK.
- PWX-032: 2.565. OK as a lower bound.
- PWX-036: 0.2/1.5 = 0.133; 1.7/4.6 = 0.37. OK.
- Transformer share of supply: 4.7% x 0.25-0.80 import reliance = 1.2-3.8%; LPT-class (8504.23, 80% imported per GAO) 4.7% x 0.8 = 3.8%. The researcher's "~1-4%" holds.
- Battery: 0.60-0.665 x 2/3 = 0.40-0.44. OK. P3S-016 (evidence.csv) is 66.5% of import tonnage in Q2 2026, with ESS/non-EV 193,370 of 215,942 t (90% of tonnage). So the tonnage series is the storage-cell series and the value series (39%) is diluted by EV and consumer packs from Japan and Korea; the value fall is not evidence about storage cells (see row below).
- GOES scaling: 0.18-0.27 x 46/61 = 0.14-0.20. OK (researcher wrote 0.14-0.21).
- Yttrium price ratio: 900/12 = 75x to 3,000/8 = 375x. OK.
- 120 days from 26 Aug 2026 = 24 Dec 2026. OK.
- Jereh order as share of revenue: 61.33% as quoted; US$1.465bn / 0.6133 = US$2.39bn 2025 revenue, consistent with CNY 9.95bn at 6.79.

## 3. Rows (`row_checks.csv`, 29 rows)
"Current" is `params/west.csv` as it stands. The researcher's table lists some current values that are not what west.csv holds: `west.supply_slack` is 1/1.5/2 (not 0.9/1.15/2), `west.pv.stock_months` 2/6/24 (not 2/6/18), `west.pv.dc_share` 0.02/0.3/0.6, `west.transformer.resp_lag_q` 4/8/20, `west.transformer.outbid` 0/0.4/1, `west.yttrium.pre_cut` 0.3/0.45/0.95, `west.src.gas.share` 0.1/0.3/0.6, `west.transformer.supply_own` 0.65/0.85/1.05, `west.goes.supply_own` 0.65/0.9/1.5, `west.yttrium.china_share` 0.5/0.9/1.0. The switchgear, hvcable, genset, gtpart, chiller, transformer.reroute and transformer.pre_cut rows do not yet exist in west.csv.

| Row | Current | Researcher | Verdict | Values (low/central/high) | Grade | Reason |
|---|---|---|---|---|---|---|
| west.transformer.china_share | 0.01/0.04/0.2 | 0.01/0.03/0.10 | ADJUST | 0.01/0.035/0.10 | B | Narrowing the high is allowed: Comtrade (A) x GAO import reliance (A). Central: 2025 gives 0.029, 2026 YTD 0.038 for LPT-class units and the trend is up (8504.23 at 10% in July). 0.035 sits between; 0.03 is also defensible. |
| west.transformer.reroute | new | 0/0.2/0.5 | ACCEPT | 0/0.2/0.5 | C | New row, wide. The parts channel (11% US, 41% Mexico) is A but does not measure the share of a cut that still arrives. |
| west.transformer.supply_own | 0.65/0.85/1.05 | 0.70/0.85/0.95 | ACCEPT | 0.70/0.85/0.95 | B | Mini's WoodMac deficits (B) plus filings showing orders above sales and backlog growing 46-60% (A): supply at or above demand is excluded on the record. |
| west.transformer.resp_lag_q | 4/8/20 | 4/9/14 | ACCEPT | 4/9/14 | B | Mini's lead-time and plant-timing evidence (B); GAO 2023 is consistent. GAO's "1 to 7 years" is a lead time at a small buyer, not a supply-response lag. |
| west.transformer.outbid | 0/0.4/1 | 0.2/0.4/0.7 | ADJUST | 0/0.4/1 | C | GAO's small-vs-large contrast is qualitative. Narrowing on C is not allowed; keep the current range with 0.4 as mode. |
| west.transformer.pre_cut | new | 0/0.3/0.9 | ACCEPT | 0/0.3/0.9 | D | Only the EO date is confirmed (PWX-024, B); the share is judgement. |
| west.goes.china_share | 0.05/0.15/0.35 | 0.10/0.16/0.30 | ADJUST | 0.05/0.16/0.35 | C | The 2026 Mexican data are A, but the embedded-share chain (Mexico's and Korea's shares of US transformer imports, weights) is C. Range rule: widen-only union, researcher's central as mode. |
| west.goes.reroute | 0/0.4/0.8 | 0.1/0.4/0.7 | ADJUST | 0/0.4/0.8 | C | The 2026 episode is licensing with continued flow, not a cut; it says nothing about third-country arrival of a cut. Keep current. |
| west.goes.supply_own | 0.65/0.9/1.5 | 0.65/0.9/1.3 | ADJUST | 0.65/0.9/1.5 | C | "One US producer" is qualitative. Keep the high. |
| west.battery.china_share | 0.25/0.45/0.9 | 0.25/0.45/0.80 | ADJUST | 0.25/0.45/0.9 | C (quantity); inputs A | Central 0.45 confirmed and the mini's 0.55 rightly rejected. But the high cannot come down on the value series: 90% of import tonnage is ESS/non-EV (P3S-016), so the tonnage share (66.5%) is the storage-cell measure and the value share (39%) is diluted by EV and consumer packs. The 0.9 high rests on LFP (about 98% Chinese) and UPS cells, which the value series does not address. Keep. |
| west.pv.china_share | 0.02/0.3/0.9 | 0.01/0.5/0.85 | ADJUST | 0.01/0.5/0.9 | C | Low 0.01 is a widening (direct share 0.001, A). Central move and the high cut are on C (embedded share by ownership not measured). Union with 0.5 as mode. |
| west.pv.stock_months | 2/6/24 | 2/6/18 | ADJUST | 2/6/24 | C | PWX-026 is qualitative. Keep the high. |
| west.pv.dc_share | 0.02/0.3/0.6 | 0.15/0.3/0.5 | ADJUST | 0.02/0.3/0.6 | C | One secondary (WoodMac "majority" of utility-scale offtake by data and technology companies) measures a looser quantity. Keep. |
| west.pv.sub_cover | 0/0.4/1 | 0.15/0.4/0.7 | ADJUST | 0/0.4/1 | C | 3 GW of cells (B) vs 10.6 GW operational nameplate (SEIA factsheet, Sept 2026, PW-PV-025): both are SEIA figures of the same month; the consistent reading is ~3 GW producing of ~10.6 GW nameplate. "Settles" overstates; nothing here narrows the row. |
| west.yttrium.china_share | 0.5/0.9/1.0 | 0.7/0.9/1.0 | ACCEPT | 0.7/0.9/1.0 | B | USGS (A, mini) plus S&P 98% separation (B): low 0.7 is supported. |
| west.yttrium.sub_end_yr | 2029/2031/2034 | same | ACCEPT | 2029/2031/2034 | B | S&P full text (B, draft) plus the mini's PW-YTT-041..046. Mark the S&P report as a draft in the evidence note. |
| west.yttrium.outbid | 0/0.5/1 | 0.2/0.5/0.9 | ADJUST | 0/0.5/1 | C | A 75-375x price gap shows willingness to pay, not the share of lost supply recovered from other buyers. Keep. |
| west.yttrium.pre_cut | 0.3/0.45/0.95 | 0.4/0.6/0.9 | ADJUST | 0.3/0.45/0.95 | C | The current central is the census-rule value from arrivals data (A, D-HC-66). The 2027 US defence ban is a future US-side measure and does not bear on the share already withheld. Keep. |
| west.switchgear.china_share | new | 0.008/0.025/0.12 | ACCEPT | 0.008/0.025/0.12 | B | Boards 1.8%, all lines 5.5%, parts 11.9% of imports (A); import reliance unknown, so the range spans it. |
| west.switchgear.supply_own | new | 0.7/0.9/1.1 | ACCEPT | 0.7/0.9/1.1 | C | Backlog growth (A) shows direction, not the ratio. |
| west.hvcable.china_share | new | 0.01/0.03/0.08 | ADJUST | 0.01/0.03/0.12 | B | 8.4% by value but 14% by weight in 2026 and 10.7% by value in 2025; import reliance for HV/EHV cable is unknown and may be high. A new row should not have its high below last year's import share. |
| west.genset.china_share | new | 0.005/0.04/0.2 | ACCEPT | 0.005/0.04/0.2 | C | 2.1% of finished-genset imports (A); engine route not in trade data; Abilene permit (C) anchors the high. |
| west.gtpart.china_share | new | 0.01/0.04/0.12 | ACCEPT | 0.01/0.04/0.12 | B | 5.3% of 8411.99 imports (A). |
| west.gtpart.resp_lag_q | new | 6/10/16 | ACCEPT | 6/10/16 | C | GEV backlog of ~6 years is an order-book length, not a capacity-response lag; the range is a judgement consistent with slots booked to 2030. |
| west.chiller.china_share | new | 0.02/0.07/0.2 | ACCEPT | 0.02/0.07/0.2 | B | 6.6% (2026), 13.9% (2025), 20.5% (2024) of imports (A). |
| west.supply_slack | 1/1.5/2 | 0.9/1.15/1.5 | ADJUST | 0.9/1.15/2 | C | The mini graded this D; the filings (A) show tightness, not a supply/demand ratio for every input. Range rule: union of 1/1.5/2 and 0.9/1.15/1.5 with 1.15 as mode. The researcher's "current 0.9/1.15/2" is not what west.csv holds; check whether the handoff apply already ran before changing it. |
| west.gate0 | 0.08/0.13/0.2 | 0.07/0.12/0.20 | ACCEPT | 0.07/0.12/0.20 | C | Low widens; central 0.13 -> 0.12 is within noise; CoreWeave (one firm) gives 0.13. |
| west.gate_growth | -0.02/0.03/0.13 | 0.00/0.04/0.09 | ADJUST | -0.02/0.04/0.13 | C | LBNL (A) describes queue times, not the growth rate of the gate. Union with 0.04 as mode. |
| west.src.gas.share | 0.1/0.3/0.6 | 0.1/0.3/0.5 | ADJUST | 0.1/0.3/0.6 | C | "Gas is the only queue category that grew" (A) is directional; keep the high. |

Superseding and upgrading claims:
- PWX-015 supersedes PW-YTT-047 (C -> B): ACCEPT, with "draft" in the note.
- PWX-036 upgrades PW-GATE-028 (B -> A): ACCEPT (EDGAR copy of the same release).
- PWX-008 puts PW-GATE-039 on an EDGAR copy: ACCEPT.
- PWX-032 corrects PW-NEWB-018's total: ACCEPT the ">US$2.5bn" lower bound; PW-NEWB-018 itself (US$1.72bn with one customer) is correct and is not superseded, the "~US$2.2bn" was the mini's SUMMARY arithmetic.
- PWX-020 "settles" PW-PV-025: REJECT the word. Both figures are SEIA; read as 3 GW producing of 10.6 GW nameplate.

## 4. Article lines

1. Transformers, switchgear, cable, generators, turbine parts: **reword**. The finished-equipment shares in 2026 are 4.7% (transformers), 1.8% (MV/HV switchgear boards), 8.4% (HV cable), 2.1% (gensets), 5.3% (turbine parts), 6.6% (chillers); "1-6%" is wrong for cable and chillers, and parts lines run 11-12%.
   Safe: "In US import data for January-August 2026, China supplies well under a tenth of the finished grid and data-centre power equipment America buys from abroad: about 5% of large transformers, 2% of medium- and high-voltage switchgear, 8% of high-voltage cable, 2% of generator sets and 5% of gas-turbine parts. Its leverage sits further upstream, in the transformer steel inside Mexican- and Korean-built units and in the yttrium coatings inside turbines."

2. Mexico GOES and solar: **reword** (Japan did not fill the gap; the Philippines, not Africa, is the largest module source; causality is not shown).
   Safe: "Even there, 2026 shows how quickly flows shift. After China began licensing exports of transformer steel in January, its share of Mexico's imports fell from about three-fifths in 2025 to under half in the first seven months of 2026, with Korean and American steel taking part of the gap and Mexico's total intake falling; Mexican transformer exports to the United States held up. US solar imports, meanwhile, now come as much from Ethiopia, Kenya and Nigeria, none of which shipped a material volume in 2024, as from Southeast Asia."
   (If a shorter line is wanted: drop the clause after the semicolon; do not restore "Japan filled the gap".)

3. GE Vernova and the queue: **safe with two small changes**: "backlog and slot reservations" and "from interconnection request to operation".
   Safe: "The tighter constraint is the West's own order book. GE Vernova reported 122 GW of gas-power equipment backlog and slot reservations at the end of September 2026 while shipping about 5 GW a quarter, and the median US power plant that came online in 2025 took about five years from its interconnection request to operation."

4. Baudouin and Jereh: **safe with attribution** (permit figure from Hunterbrook, which disclosed a long position in Generac; generators not yet delivered at publication; Jereh total is a lower bound from press copies of its filings).
   Safe: "Chinese firms are already inside the build-out. A January 2026 air permit for Stargate's Abilene campus, reported by Hunterbrook, lists 28 of the site's 62 backup generators as units from Baudouin, a French engine brand owned by China's Weichai (the units had not been delivered when the report ran). Jereh, a Chinese oilfield-equipment maker, has announced roughly US$2.5 billion or more of gas-turbine generator orders from North American data-centre customers since November 2025, assembled in North America on Western turbine cores."

Other narrative points to fix before anything is quoted from `MINI_FOLLOWUP.md`:
- "Japan filled most of the gap": not supported by tonnage (section 1).
- Monthly Mexico series is 7225.11 only; combined is 63/42/42/41/37/45/52%.
- "Settles PV-025's 10.6 GW conflict": overstated.
- "Current" column errors listed in section 3.
- "The drop began when MOFCOM's GOES export licensing started on 1 January 2026": January itself was 63% by weight (near the 2025 level); the drop shows from February. Say "after".

## 5. Process checks
- Bright Data: `docs/writeup/v3/tonight/research/credits.log` shows 5 + 1 + 2 = 8 MINI unblock requests, as stated.
- Comtrade calls: no file at the 500-row cap; Korea 2026 months returned 0 rows (six calls).
- No capture was re-fetched by me; everything was checked against the stored payloads.
