# Pair 3 reconciler memo: US grid and power equipment

`ledger_combined.csv` holds 129 rows: 67 S and 62 A. No rows were retracted. Rows marked ↓ are downgraded; treat them as C.

## Bottom line
- **Finished grid gear.** China's direct share is too small to set the buffer: about 2% of >100 MVA transformer units and ≤6.5% in every grid-class line. The US is already cutting this inflow itself through EO 14421 and the FCC listing.
- **Real exposure.** The one majority-China flow is Li-ion cells for BESS/UPS, about two-thirds of both imports and 2025 supply. A secondary channel is sub-tier inputs to non-China OEMs: Mexican GOES, and possibly OLTCs and bushings.
- **Non-China gates.** The buildout is already gated by 30–36 month transformer leads, about 6 years of turbine backlog against output, and interconnection queues of more than 5 years. A China cutoff therefore bites mainly where those gates aren't binding: onsite storage and UPS.

## Parameter table
| Item | Stock | Flow / cadence | Substitution ramp | China lever | Status |
|---|---|---|---|---|---|
| LPT >100 MVA | Emergency spares (A034, C); hyperscaler deals 30–40% (S055, C) | 2,268 units/yr imported; China 2.2% (S001/A001) | 30–36 mo lead (S010); Korean US plants +50–100% by 2027–28 (A059↓, A060); domestic output modelled, not measured (A008↓) | Direct, negligible | Agreed |
| Mid-size/distribution | Unknown | China 1.7–4.9% (2023; S044–046, A039); China >10 MVA to US +48% (2025) (S006) | Chinese 3–12 mo vs 2–3 yr (S009) | Direct, small | Agreed, but on stale data |
| GOES | Mexican inventory unknown | Mexico: China ≥28.8% (2024, S060) or 58% (2023, S042↓) | Japan 23–31%; Cliffs DLA ~11 kt/yr (A029) | Sub-tier | **Disputed** |
| OLTC/bushings | Unknown | Huaming 57% of world OLTC volume; US reach unshown (S029↓, S056, A044) | 80–90 / ~130 wk; Hitachi Alamo mid-2027 (A038, A048) | Sub-tier, unproven | Agreed unknown |
| Switchgear | Unknown | China ~6% (S023, S047) | ~44 wk | Direct, small | Agreed |
| BESS/UPS cells | Safe-harbored, GWh unknown (S063; A062, see verification) | China 66.5% of import tonnage Q2-26 (S016); demand 60–70 GWh/yr (S054) | ~20 GWh (Mar-26, S066); LGES 44 GWh nameplate end-26 (A018); Benchmark deficit to 2028 (S067) | Direct (MOFCOM No. 58, suspended) | Level agreed; balance **disputed** |
| Inverters | Grandfathered | n/a | n/a | US self-cut (S015) | Agreed |
| Gas turbines | GEV 116 GW; SE 69; MHI 35 (A020, A021) | GEV 20 → 24 (2028) → 30 GW/yr (2030) | Same | Coded "none"; see blind spots | Agreed |
| Interconnection | 2,060 GW queued (A022) | Median >5 yr | n/a | None | Agreed |

## Competing bottlenecks
- **Transformers.** Lead times are 30–36 months (S010), so an LPT ordered now lands in 2029. China's 3–12 month quotes were the relief valve, and the US has closed it itself.
- **Turbines.** GE Vernova has 116 GW booked against ~20 GW/yr of output (A020). 63 GW of that is slot reservations, not firm orders.
- **Grid and capacity.**
  - Interconnection takes more than 5 years (A022).
  - PJM is 6.8 GW short for 2028/29 (A026).
  - 30–50% of 2026 data-center MW is already slipping (S034, A024).
- **Implication.** A China cutoff moves the pace only on items not already queued behind these gates.

## Live disputes
1. **Mexico GOES: is China's share 29% or 58%?** $151M of 2024 origins is unattributed.
   - *Settles it:* the full DataMexico/customs origin split for 2024–25, Prolec core-steel inventory days, and whether Mexico's 2026 non-FTA steel tariff reaches 7225.11 under IMMEX (S059).
2. **Balance of FEOC-compliant cells in 2026.** Intertek's surplus assumes 100% utilization (A055↓); WoodMac/ACP and Benchmark show a deficit (S064, S067).
   - *Settles it:* realized Q3–Q4 output from LGES, Tesla Nevada, SDI and AESC, plus cell origin from Tesla's Oct 21 10-Q.
3. **Tariff wedge, Korea vs China (~15–20% vs ~40–45%).** Rows A049↓, A058, S051↓.
   - *Settles it:* the Section 232 Annex III text and CBP rulings on 8504.23.
4. **When MOFCOM No. 58 expires** (raised during verification). The sources give Jan 10, 2027 vs Nov 10, 2026, and A019 still carries Nov 10.
   - *Settles it:* MOFCOM primary text.

## Unknowns ranked by leverage
1. **Battery stock physically on hand, in GWh.** Safe harbor is a tax status, not a warehouse stock.
2. **Share of 2026–28 data-center MW gated by new BESS/UPS rather than grid or turbines.** This is the denominator. No survey splits delays by origin (A052).
3. **HS 850440 (static converters, UPS, server PSUs).** This line is 65% of 8504 imports ($17.9B; A005) and was never split by origin. Data-center power electronics may carry more China exposure than grid transformers. **Shared blind spot.**
4. **Chinese sub-tier content in Korean and USMCA OEMs.** Covers GOES days-of-cover, OLTCs, bushings and insulation.
5. **Turbine inputs.** Both sides code turbines as having no China lever. Yttrium, used in thermal-barrier coatings, was on the April 2025 rare-earth list, and no one checked OEM exposure. **Shared blind spot**; this is a lead, not a finding.
6. **EO 14421 subcomponent scope.** DOE rules are due around December 2026.
7. **The threshold behind ">8,000 Chinese units"** (S003↓/A057). Low leverage.

**Other shared biases**
- **Bilateral framing.** Both sides measure exposure as the US-bound origin of finished goods. A *global* Chinese cutoff would pull Korean and EU swing capacity toward the Middle East and Europe. Only 14% of China's $9.3B in transformer exports go to the Americas (A035). That allocation and price channel is unmodelled.
- **Stale baselines.** Mid-size shares are 2023 data, which predates the Chinese surge.
- **No natural experiment.** The pair has no observed case of a Chinese grid-gear or battery cutoff.

## Verification results
| Row | Result |
|---|---|
| **S001/A001, S010** (NextMSC) | **Confirmed.** 2,268 units, China 2.2%, Mexico 630 / Brazil 343 / Korea 323, and 2,901 TTM all match, as do all the lead times. Caveats: ~50 China units is derived, not stated; GSU is given as both 143 and 144 wk; the source is secondary and Census was not checked. |
| **S016/A016** (S&P, Aug 24 2026) | **Confirmed.** 66.5% / 60.3% / 77%, 215,942 t, 193,370 t ESS, H1 −31%. The 84.8% Q1-25 figure in A016 is not on the page. |
| **A020/S035** (GEV 8-K, Jul 22 2026) | **Confirmed.** 116 GW = 53 firm + 63 slot reservations; ≥125 GW by YE26; 20/24/30 GW/yr. "Most 2030 slots sold, >half of 2031" is **not in the 8-K** (it comes from call commentary), although the advocate's final cites the 8-K. |
| **A062** (WoodMac, Jun 23 2026) | **Mismatch.** WoodMac gives no depletion timeline; its 2–4 yr window covers the safe-harbor and FEOC bottleneck jointly. "Two years" is Battery Technology's own unattributed framing. The jointly agreed "~2 yr depletion" therefore has no analytic source. |
| **S019/A019** (HSF Kramer, Nov 18 2025) | **Partly confirmed.** No. 58 (Oct 9 2025) and No. 70 (Nov 7 2025, to Nov 10 2026) match. The **Jan 10, 2027 extension is absent** from the cited source; S019 cites a MOFCOM Sep 28 read-out with no URL. If it is wrong, the lever reactivates in about a month. |
| **S060** (DataMexico) | **Confirmed.** $340M total; China $97.8M, Japan $78.3M; Nuevo León $166M; Jul 2026 $26M. Shares are computed; the $151M remainder is genuinely unattributed. |
