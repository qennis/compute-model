
## Verification of claims_YTT.csv (verifier, 2026-11-13)
Output: work/claims_YTT_verified.csv. **63 claims: 60 accepted, 3 corrected, 0 rejected.** No new rows.

**Checks.** All 63 quotes were found verbatim (whitespace-normalised) in the saved sources/PW-YTT-*.txt. All 28 distinct A/B URLs were re-fetched live into work/verify/: every A claim (USGS MCS 2025/2026, HK TID Ann. 18 text, GE Vernova 10-K) and every B claim, and all quotes were re-found. Snippet-only C claims (047 and 048 S&P; 054 Enverus) were confirmed labelled "VIA WebSearch snippet" in their source files and graded C. 054's split is internally consistent with the B source 053 (7.1+6.2+4.8 = 18.1 GW = 61% of 29.6 GW). The 2015 GE patent (052, 063) is flagged OLD.

**Corrections.**
- PW-YTT-062 (pre_cut 2026): the derivation said **September** was "second-highest since controls". That is wrong. The Reuters/AJOT "second-highest" line (061) refers to **July's 29 t**, and no Aug/Sep China-to-US yttrium tonnage was found (searched). June was 0-8 t (Silverado), not 0. On Jan-Jul data (80 + 0-8 + 29 = 109-117 t in 7 months, so 187-200 t/yr against ~500 t/yr pre-control), the withheld share is ~0.60-0.63, so **central 0.6 holds**. The range changed from 0.45-0.7 to 0.4-0.75 (Aug-Sep at zero gives 0.71; Aug-Sep at ~60 t/month gives 0.39). Oregon Group (Sep 2026) says US yttrium imports from China are "roughly half their 2024 level". The ~500 t/yr baseline (333 t over Aug 2024-Mar 2025) may include front-loading.
- PW-YTT-039 (implied reroute): exact endpoint pairing gives 0.35-0.48 with a 70% China share and 0.51-0.61 with 93%. Value/low/high changed from 0.5/0.3/0.7 to 0.45/0.35/0.6.
- PW-YTT-063 (dc_share): intensity arithmetic corrected (0.11-0.96 t Y2O3/GW before losses, 0.2-1.9 t/GW after; share 0.0003-0.007 of world demand). The D value/range is unchanged.

**Other notes.**
- USGS 93% vs 70% (003 vs 001): the MCS 2025 figure is compounds only, 2020-23, HTS-based. The MCS 2026 figure covers alloys, compounds and metals, 2021-24, from shipping records. MCS 2026 also revised the import series (2022: 1,200 to 818 t). Arithmetic checked: 1-300/457 = 0.34; 300 vs the 2021-24 average of 539.5 = -44%.
- Ann. 18 (2025) / Ann. 58 (2026): confirmed on the live Skillings page. Ann. 58 of 2026 keeps Anns. 55-58 of 2025 and MOFCOM 61/62 of 2025 suspended Nov 11 2026-Jan 10 2027. Ann. 18 (incl. Y) was never suspended. The Ann. 72 of 2025 suspension (US-specific Ga/Ge/Sb ban) is not extended and lapses **Nov 27 2026**, which is relevant to other input rows. MOFCOM primary text not obtained, so it stays B.
- Prices checked: Argus $270/kg (Nov 2025), $1,150 vs $9 (Oct 2026, 128x), Benchmark 196x CIF NA, SMM $7.63-7.90/kg.
- 021 (Sina) is a Global Times item. 005's low/high is a before/after pair, not an uncertainty band.

**Do notes_YTT.md proposed ranges still hold?** Yes, with text fixes:
- pre_cut 0.4/0.6/0.9 still holds, but the notes' "a September figure that was the second-highest since the controls began" must be deleted (it was July). The 200-250 t/yr annualisation should read ~150-250 (Aug/Sep unknown).
- reroute 0.1/0.3/0.6 is consistent with the corrected D derivation (0.35-0.6), though that derivation would support a central nearer 0.4 under TC.
- dc_share 0.001/0.005/0.03 holds.
- outbid: "well under $2M/GW" should read "about $2M/GW or less" (the upper intensity is ~1.9 t/GW).
- Others unchanged.
