# Verify log: PV (verifier pass, 2026-11-12)

Output: work/claims_PV_verified.csv (49 original rows + 1 new row PW-PV-V01).

## Counts
- accepted: 43
- corrected: 6 (PW-PV-015, 020, 021, 026, 039, 045)
- rejected: 0
- new: 1 (PW-PV-V01, supersedes PW-PV-020 for modelling)

## What was checked
- All 49 quotes were found verbatim (whitespace/ligature-normalised) in sources/PW-PV-*.txt.
- All 31 unique live URLs were re-fetched into work/verify/ (100% of claims), and every quote is still present live.
- Derivations re-computed: 013, 015, 032, 033, 035, 044, 020, V01. Arithmetic is correct except that 015's 55.4 GW denominator is unsourced.
- Extra primary sources opened: ITA final-determination fact sheet (trade.gov), FR doc 2026-22824 (CVD orders, published 2026-11-09), FR 2026-18941 (Indonesia final CVD, 2026-09-16), BNEF press release (2026-02-19), Anza Sec. 232 blog, TaiyangNews ES Foundry piece, carboncredits.com. seia.org (factsheet, SMI Q3 2026) and the Sheppard blog were still blocked (403/429).

## Notable problems and resolutions
1. **AD/CVD conflict (020) resolved against the primary sources.** 249/268/219% are nominal maxima: the max AD margin plus the max (AFA) CVD rate. 234% for India is the cash-deposit basis: AD adjusted for the subsidy offset (107.17) plus CVD (126.09) = 233.26. The 178% and 103% figures for Indonesia and Laos are **preliminary** combined rates and should not be used. The all-others cash-deposit combined rates are India 233%, Indonesia 168% and Laos 147%. These are in V01 (grade A).
2. **US cell capacity (025/026/027).** The three figures don't contradict each other once dates and definitions are lined up. 3 GW is InfoLink's end-2025 figure. 3.2 GW is ING's early-2026 figure (TaiyangNews also gives 3.2 GW for end-H1 2026, with 25 GW under construction). 10.6 GW is the SEIA factsheet of Sept 2026, which counts nameplate including lines still ramping (ES Foundry 3 GW plus Qcells Cartersville ~3.3 GW and others). The SEIA primary could not be opened. 026 as_of was corrected to end-2025.
3. **BNEF 29.5 GW (039).** The BNEF press release says the US was "hosting a record 29.5GW of deals", so 29.5 GW is **all US corporate** deals, not Big Tech only. TaiyangNews' wording was a paraphrase error. BNEF publishes no solar split, so the solar-by-tech estimate should be shaded down about 10-20%.
4. **7.1 vs 10 GW.** This conflict is not in the PV file. It belongs to GATE (grid-connection record year, BNEF 10 GW vs Tom's Hardware 7.1 GW; notes_GATE.md line 30) and was left to the GATE verifier.
5. **Section 232 (021).** Confirmed: proclamation signed 2026-08-06 and effective 2026-12-04. MIPs are $21/kg poly, $100/kg ingot/wafer, $0.22/W cells, $0.38/W modules. The 15% ad valorem applies to ingots, wafers, cells and modules, not to raw polysilicon. Correction: the action is **not fully origin-neutral**. The EU, Japan, Korea, Taiwan, Switzerland and Liechtenstein are capped at 15% combined, and the UK pays 10%. Entries priced below the MIP owe a gap tariff. The duties stack on AD/CVD. CdTe falls outside the covered HTS codes.
6. **FEOC Notice 2026-15 (023).** Confirmed: qualified facilities 40% in 2026, rising 5pp a year (45% in 2027, up to 55% in 2029, 60% after). Storage (EST) is 55% in 2026, rising 5pp a year. For 45X solar components the threshold is 50% in 2026, rising 10pp a year to 80% in 2029, then 85%. The claim's high of 0.55 is the EST threshold. Caveat: the MACR counts PFE-produced manufactured products and components from the Notice 2025-08 tables (module, cells, inverter, tracker). Wafers and polysilicon are not listed, so FEOC does **not** directly cap Chinese wafer content in cells made by non-PFE firms.
7. **045.** The 0.75 gas share is not on the Cleanview page; it comes from 046. 045 was re-valued to 90 GW of BTM-planned DC capacity.
8. **015.** The 55.4 GW denominator is not in the source, so the derived 0.42 is now marked D-grade.
9. Pre-2025 data is flagged in 019 (2024 imports). 047 is dated Oct 2025 and is also flagged.

## Do the notes_PV.md proposed ranges still hold?
- **china_share 0.03/0.5/0.85:** holds. Solar IV final rates (V01) confirm the India/Indonesia/Laos route is shut. The notes' line "FEOC MACR thresholds already cap Chinese content" overstates the effect: FEOC caps PFE-made components, not Chinese wafers inside non-PFE cells. That supports keeping the embedded (R4) high end at about 0.85.
- **dc_share 0.15/0.3/0.5:** holds, but the 0.35-0.45 contracted-share derivation should drop to about 0.3-0.4, because 29.5 GW is all US corporate deals, not tech only. The central 0.3 is still fine.
- **alpha / sub_cover / sub_end_yr:** hold. Use 10.6 GW as Sept-2026 nameplate and about 3 GW as producing capacity. Wafers (5.3 GW) are still the binding stage.
- **lever (Z):** holds. Sec. 232 should be described as "largely origin-neutral except treaty-partner caps".
- **stock_months, supply_own, spare_china, outbid, resp_lag_q, src shares:** unaffected by the corrections.
