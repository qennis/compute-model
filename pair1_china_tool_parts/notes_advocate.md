# Pair 1 advocate: working notes (Round 1)

The WebSearch budget for the turn ran out about 2/3 of the way through Round 1. Later work relied on WebFetch of URLs I already had.

## Items logged (ledger rows)
- Localization rates disagree depending on the measure:
  - Whole-tool localization in 2025: 23% (Yole, P1A-012), 30% (CSIA via 36kr, P1A-001), 35% (CSIA via TrendForce, P1A-026).
  - Parts localization is much lower: the BOCI/ICwise 2022 table (P1A-020) and the 36kr 2026 figures (P1A-002).
  - Do not let the skeptic substitute tool localization for parts localization.
- Jurisdiction map from the BOCI table (P1A-020):
  - US: RF (AE/MKS), O-rings (DuPont/Greene Tweed), gauges (MKS), part of MFC (MKS/Brooks).
  - Japan: ESC (Shinko/TOTO/NGK, 85% of global production), MFC (Horiba/Fujikin), some RF (Kyosan/Daihen).
  - Switzerland: valves (VAT, ~70%).
  - UK/Sweden: pumps (Edwards). Germany: pumps (Pfeiffer, Leybold).
  - Many of the tightest chokepoints are therefore outside US reach without Japan or FDPR. The US-only lever is RF, O-rings and gauges.
- Weeks-scale consumables flow: Si focus rings every 10–12 days, SiC every 15–20 days (P1A-016). Pumps run on a slower cycle (MTBF 17.6k–25k h, i.e. 2–3 yrs; P1A-024).
- Inconvenient evidence logged:
  - YMTC grew to 200k wpm and 11.8% NAND share 3.5 yrs after losing US service (P1A-015).
  - AE 10-K says Chinese customers replaced it with non-US competitors (P1A-022).
  - 中科仪 alone holds ~12.7% of China IC dry pumps (P1A-024).

## Round 2
- The WebSearch budget was exhausted at round start (0 searches). All work was done with WebFetch. Comtrade returned 403.
- Correction: the R1 row-ID references above and in my R1 handback were off by one. The CSV is authoritative: BOCI table = P1A-021, AE = P1A-023, 中科仪 = P1A-025.
- Added P1A-034 to P1A-048.
  - Key new rows: the SMIC Q1 2025 maintenance incident (P1A-034), 珂玛's cumulative ESC output of ~10 units (P1A-039), the 芯谋 13.6% localization figure (P1A-038), and ASML still servicing (P1A-044).
- Still open: ESC lifetime, RF MTBF, pump rebuild intervals; the SMIC/Hua Hong 备品备件 line; Japan's parts coverage; domestic CVD-SiC supply; China's share of CSBG/AGS.

## Gaps / leads (from R1)
- HS 8486.90 annual China imports 2021–2026. Comtrade API was rate-limited (429), statista and tradeint were paywalled. Try the China customs online query (stats.customs.gov.cn) or the USITC mirror of China data, and the CSET/SIA dashboards.
- ESC lifetime and refurbishment cycle: no number found yet. Try Applied/Lam ESC refurbishment programs, Korean sources (정전척 교체 주기), and Shinko IR.
- RF generator MTBF; spares as % of fab opex; Lam CSBG China share (10-K Note 19 not reached).
- SMIC/Hua Hong 2025 annual report inventory: spare-parts line (备品备件) and prepayments for equipment.
- Japan parts controls 2023+ (METI list): does it cover ESCs, ceramics, MFCs as parts? So far nothing found that covers parts.
- MATCH status after Jul 2026 (NDAA vehicle; fab-specific vs countrywide for non-litho parts).
- 菲利华/凯德 quartz and 神工 silicon parts: localization levels and certification with AMAT/Lam/TEL.
- Shengong (神工) silicon parts revenue as a share of the China market; CoorsTek/Tokai SiC rings in China.
- Third-party spares and gray-market evidence; Lam 10-K flags third-party competition.

## Round 3
- 19 WebSearch calls used (cap 24). Added P1A-049 to P1A-058.
- Lifetimes found:
  - ESC replacement 12-24 months; refurbishment 2-4 weeks; OEM lead time 6-12 months (weak source).
  - Etch PM clean monthly to weekly (Lam 2019).
  - Still no RF MTBF number, and no harsh-pump rebuild interval.
- Japan: no evidence its 2023 list or later expansions cover parts or servicing.
- SMIC/Hua Hong 备品备件: still not reachable. The cninfo hit was 沪硅产业, not SMIC; fxbaogao gives a summary only. Next try: the HKEX full annual report PDF for SMIC (0981) and Hua Hong (1347), note "Inventories".
- CVD-SiC domestic supply: nothing found.
- TEL post-2022 servicing of Entity-Listed fabs: unknown. The 2019 statement suggests voluntary compliance.

## Round 4
- 9 WebSearch calls used. Added P1A-059 (Edwards high-k ALD pump service interval: 1 month -> 4-6 months) and P1A-060.
- Dead ends:
  - The HKEX annual reports for SMIC (2026032601294.pdf) and Hua Hong (2026032602730.pdf) both truncate at ~121k characters, before the financial notes.
  - Trumpf and MKS materials disclose no RF MTBF.
- TEL 2019 blacklist statement covers sales only (correction to P1A-055).

## Round 5
- 6 WebSearch calls used, all on TEL service to Entity-Listed fabs (EN/JA/ZH). Unresolved.
- Added P1A-061 (TrendForce Dec 2022 forecast "YMTC out of NAND by 2024", which proved wrong) and P1A-062.
