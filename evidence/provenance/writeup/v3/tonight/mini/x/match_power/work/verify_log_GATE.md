
## Verification of claims_GATE.csv (verifier, 2026-11-13)
Output: work/claims_GATE_verified.csv (47 rows, same header). Re-fetches saved in work/verify/.

**Counts:** accepted 41, corrected 6 (005, 017, 026, 035, 036, 047), rejected 0. No new V rows: no claim was wrong in a way that needed a replacement figure.

**Quote checks:** all 45 sourced quotes were found in sources/<id>.txt after whitespace/hyphen normalisation. 024 failed the automatic match only because of a 'non-/simultaneous' line break. Split ' ... ' quotes (013, 022, 026) were checked by hand against the PDFs. Each one bridges a column/line interleave inside a single sentence. No words are dropped and the meaning is unchanged.

**Sources re-opened live (35 of 39 A/B claims; all 8 A claims):** Goldman Sachs (001-007), DCF/CBRE (008-010), Grid Strategies PDF (011-013, 045), BNEF summary (014-016), Tom's Hardware (017), Epoch (019-020), ERCOT Senate/Jan/Aug/Batch Zero PDFs (023-026), Fool AMZN transcript (027), CoreWeave via WebFetch (028; curl 403), HL (029-030), Cleanview report (031-032), Latitude (035-036), EIA (038), GE Vernova (039), WoodMac (040), PJM (041). Also fetched the Bloomberg News article on the BNEF outlook (energyconnects syndication): work/verify/PW-GATE-V-bbg.txt.

**Notable problems**
1. **Goldman/Aterio additions (005, 047): material correction.** The 13.6 GW (2026) and 36.3 GW (2027) figures are Goldman's forecast path to 95 GW, and they already include the risk adjustment. Evidence: 2.2 realized + 11.5 risk-adjusted = 13.7 ≈ 13.6; 95 − 13.6 − 36.3 = 45.1 GW end-2025 ≈ 31/0.7; 41/0.7 = 58.6 ≈ 45.1 + 13.6. The researcher halved 36.3 again (→ ~18 GW, +7%/qtr), which double-counts the haircut. Goldman's own path implies additions grow ~28%/qtr from 2026 to 2027. Also, the Q2-Q4 2026 pace of 3.8 GW/qtr (~15 GW/yr) already exceeds BNEF's grid-connection record of 7.1-10 GW/yr, so Goldman is the optimistic end.
2. **7.1 vs 10 GW grid-connection record (015, 017):** both figures are genuine and both come from BNEF. BNEF's own summary says "most new data center demand ... connected in one year ... 10GW" (with 48 GW of on-site gas needed by 2035). Bloomberg News' article on the same report says "record for the amount of data center capacity that can get connected ... 7.1 gigawatts" (with a 19 GW shortfall even with the on-site gas pipeline). Tom's Hardware copied Bloomberg accurately, so 017 moves from C to B. The conflict cannot be resolved without the paywalled report; the two may measure different things (demand vs capacity, or different years). Treat the record as 7.1-10 GW/yr. Goldman's realized 8.5 GW total additions in 2025 (incl. ~1 GW BTM) falls between the two.
3. **Sightline scope (035, 036):** the figures are global (140 projects; 16 GW globally in 2026), not US. The quantity labels now say so.
4. **ERCOT Batch Zero (026):** 6,608 MW is the 5-year peak demand of the 17 paused loads, not 6.6 GW of load blocked now. The unit is corrected.
5. Minor: 014's low/high mix different quantities (documented in the unit field, so left unchanged). 027's "double it again by '27" is ambiguous, and the transcript is auto-generated. 039's derivation cites ~20 GW/yr turbine output with no source.

**Do the notes_GATE.md proposed ranges still hold?**
- gate0 0.07/0.12/0.18: holds; none of its inputs changed.
- gate_growth, single-rate 0.00/0.04/0.09: still defensible as a 10-year average, given BNEF/Grid Strategies flatness. The notes' description of "2026→27 ~+7%/qtr (Goldman risk-adjusted)" is wrong, though: Goldman's own path is ~28%/qtr.
- gate_growth, two-phase early rate 0.03/0.07/0.12: **the high end does not hold.** Goldman's 2026-27 path implies ~0.28/qtr. Suggest high ≈0.25 (or explicitly call Goldman an outlier against BNEF's 118 GW by 2030 and the 7.1-10 GW/yr grid record). PW-GATE-047's high is now 0.25.
- gate_break_yr / gate_late_share / gate_ceiling: hold. The 7.1-10 GW/yr grid record supports an early break; if 7.1 is right, the ceiling low end is a little more plausible.
- src.gas.share 0.1/0.25/0.45: holds for 2026-27. Over 2026-35, the long-run on-site share needed is ~0.33 if the grid record is 10 GW/yr and ~0.5 if it is 7.1 GW/yr, so a high of ~0.5 is better supported.
- src.grid.share: holds, but the Sightline evidence is global and counts projects, so it is weaker than it looks.
- supply_slack, catchup, src.solar_storage.share, chip_margin: hold.
