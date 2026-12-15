# Verify log: BAT (battery cells for UPS/BESS), verified 2026-11-12/13

## Counts
53 claims (PW-BAT-001..053; 043 is derived, no source file). **accepted 49, corrected 4, rejected 0.** No new rows (no claim was wrong in a way that needed a superseding figure).
- Corrected: **009** (quantity text overstated No.58's technology scope), **031** (derivation bound 2.35 -> 2.33), **041** (date 2026 -> 2026-10-27; low/high 1.4/8.4 cleared because they are 2025 actual and 2027 forecast, not a 2026 range; moved to notes), **042** (low=59 cleared, it is the 2025 actual; moved to notes).

## What was checked
- Quote verbatim in sources/ for all 52 sourced claims (script, whitespace/quote-normalised): 52/52 found.
- Live re-fetch: 22 URLs re-opened (saved work/verify/PW-BAT-*.live.txt), covering 37 claims including **all 11 A-grade claims**; every quote present live.
- Arithmetic of all derivations (005, 031, 039, 043, 044, 048, 049, 051) re-done.

## Focus items
- **MOFCOM No.58 (2025)** - checked in the Chinese original (Xinhua repost of MOFCOM): 3A001 cells/packs **>=300 Wh/kg** (HS 85076000); 3C901.a.1 LFP cathode **compaction >=2.5 g/cm3 AND >=156 mAh/g**; NCM/NCA precursors, Li-rich Mn cathode; cell, cathode and anode equipment; artificial and blended graphite anode; graphite-anode process tech. Effective 8 Nov 2025. Correction: the only *technology* items are tech for >=300 Wh/kg cells and graphite-anode process tech; LFP cathode prep tech sits in the separate July 2025 technology catalogue (014, checked in Chinese: 3 LFP/LMFP/phosphate points + 5 lithium points; high-end LFP grade >=2.58 g/cc, >=160 mAh/g).
- **9 Nov 2026 extension** - checked on mofcom.gov.cn in the original (商务部、海关总署公告2026年第58号, 发文日期2026-11-09): "自2026年11月11日起至2027年1月10日 ... 2025年第55号、56号、57号、58号，及商务部公告2025年第61号、62号继续暂停实施". Confirmed. Saved work/verify/PW-BAT-010.txt. 010 could be re-cited to the MOFCOM URL and graded A.
- **Antimony / No.72 (2025)** - checked in Chinese original (京报网 repost): No.46 (2024) clause 2 suspended "自即日起至2026年11月27日". The 2026 No.58 notice does not list No.72; no separate extension found by search as of 12 Nov. **New caveat:** clause 2 also imposes *stricter end-user review on graphite exports to the US*, so the 27 Nov lapse also touches Li-ion anode supply, not only VRLA antimony.
- **EO 14421** - checked against the Federal Register public-inspection text (2026-17843): signed 26 Aug 2026, published 31 Aug; equipment list includes "battery energy storage systems; and uninterruptible power supply systems supporting critical infrastructure"; DOE rules "within 120 days" = **24 Dec 2026**. Caveat: scope is equipment used in bulk-power-system substations/control rooms/generating stations (BPS >=69 kV, excludes local distribution); "foreign-produced" = not made/assembled in the US. Whether behind-the-meter data-centre UPS/BESS is covered is Rystad's reading, pending the DOE rule.
- **OBBBA FEOC** - 018 (storage MACR >55% for 2026 starts) consistent with statute (55% rising 5 pp/yr to 75% after 2029). 019 (45X max PFE 40% in 2026 -> 15% in 2030) consistent with statute (MACR 60/65/70/80/85%). Teneo's side text "85% in 2029" is a year early; not used in a claim.
- **China share of US 8507.60 imports** - independently re-pulled from UN Comtrade (US reporter): **70.5% (2023), 69.0% (2024), 59.3% (2025)** of $18.75bn/$23.85bn/$20.08bn, matching CPA's 71/69/59 (CPA's $16.5bn/$23.8bn also checks). Korea 11.4%, Japan 12.7% in 2025, consistent with Rystad's 15%/13% (12m to Jun 2026) and its China 50%. CRS's 69% (004) is the same all-8507.60 series ("energy storage battery" is the HTS term for accumulators), not stationary-only.
- **BNEF DC storage vs US installs (041/042/043)** - BNEF (Utility Dive, 27 Oct 2026): US on-site DC storage 0.5 GW/1.4 GWh 2025, 4.9 GW/7.4 GWh 2026, 6.3 GW/8.4 GWh 2027. SEIA/Benchmark: 59 GWh 2025, 71 GWh 2026 forecast. 043: 7.4/71 = 0.104, 1.4/59 = 0.024; correct. High 0.30 is a generous bound ((7.4+6+10)/71 = 0.33 but those contracts deliver over several years). Caveats: two forecasters mixed; DC storage is short-duration (~1.5 h), so by GW the DC share is about 2x the GWh share; GWh is the right basis for cells.

## Other notes
- 046 (Samsung SDI UPS 40%/BBU 50%) is a company claim with scope unstated; arguably C.
- 006's value (0.4) is the cell share of BESS cost, not a China share.
- 017's rebate cut applies to battery products generally, not only storage.

## Do notes_BAT.md proposed ranges still hold?
Yes. None of the corrections moves a number that the ranges use. china_share 0.35/0.55/0.85 is supported, and the 59% (2025) / 50% (to Jun 2026) value series is now independently confirmed. dc_share 0.03/0.12/0.35 is consistent with the checked 043 arithmetic. The lever note holds, with two refinements:
1. No.58 bites on cathode, graphite and equipment, not on general cell or LFP technology; the technology channel is the July 2025 catalogue.
2. The 27 Nov No.72 lapse also restores stricter graphite end-use review for US-bound exports.
The site_alt note should mention that EO 14421's reach to data-centre UPS is not yet settled.
