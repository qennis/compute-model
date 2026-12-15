# notes_NEWB: new inputs (item 6, part): gensets, gas-turbine parts other than coatings, chillers/CDUs/heat exchangers

Researcher code NEWB. Claims: `work/claims_NEWB.csv` (PW-NEWB-001..050). Sources: `sources/PW-NEWB-*.txt`.
Today is 2026-11-13. Any claim dated before 2025 is flagged "old" in its notes.

## Bottom line
- **Direct Chinese share is small for all three.** In US-reported 2025 imports, China is 0.6% of large diesel gensets (HS 850213), 4.3% of gas-turbine parts (841199), 1.7% of gas turbines >5 MW (841182), and about 0.3-0.5% of unwrought nickel alloy and cobalt. For rhenium, China does not appear among US import sources. Imports are also only part of US supply: Cat, Cummins, Kohler/Rehlko, Generac, mtu, Trane, Carrier and JCI build mostly in the US or Mexico.
- **The exposure is embedded or emerging, not direct.**
  - Gensets: 28 of the 62 gensets on the Stargate Abilene permit are Baudouin, which is Weichai-owned (PW-NEWB-006).
  - Gas power: Jereh (China) has about USD 1.7bn of gas-turbine genset contracts with US data-centre customers since Nov 2025 (PW-NEWB-018, -027). Chinese press says Western turbine OEMs are bringing in Chinese hot-section suppliers, and Siemens Energy asked Yingliu for a bigger role (PW-NEWB-019, -026).
  - Chillers: Chinese parts reach US makers as 11-20% of imported compressors, heat exchangers and AC parts. US/Mexico assembly hides this content.
- **Chillers look least binding.** JCI says it could deliver its whole backlog in 12 months and that customers' constraint is power, not chillers (PW-NEWB-047). Trane runs mostly two shifts (PW-NEWB-044).
- **Gas-turbine hot sections look most binding**, but not because of China. Howmet and PCC hold most of the market, there is no buffer stock, and turbines are shipping without blades (PW-NEWB-023, -028).

## Proposed new rows
Format: low / central / high. These rows are read only under west_mode: sites. The lever for all three is a placeholder `Z` until a specific Chinese measure is identified.

### Backup gensets (`west.genset.*`): diesel and gas reciprocating standby/prime gensets
| param | low | central | high | unit | grade | claims | method | meaning / reason |
|---|---|---|---|---|---|---|---|---|
| west.genset.china_share | 0.005 | 0.04 | 0.2 | share | B | 001,002,003,004,006,008 | bounding + judgement | **Meaning:** China's share of US data-centre genset supply, direct plus embedded (Chinese-owned brands, Chinese-built engines and parts). Direct imports are 0.6% (2025) of an import pool that is itself small next to US output. The high end allows for Weichai/Baudouin-type supply at hyperscale sites (45% at one site) and sub-tier parts. |
| west.genset.stock_months | 0.5 | 2 | 6 | months | D | 017 | judgement | **Meaning:** Months of genset demand covered by stocks on hand (OEM and dealer inventory, rental fleets used as temporary backup). There is no aggregate data. Bisnow reports sites using temporary gensets when units are late. |
| west.genset.supply_own | 0.75 | 0.9 | 1.05 | ratio | B | 007,015,017 | judgement | **Meaning:** Genset supply capacity over baseline demand. It sits below 1 because Generac describes a "global supply shortfall" and lead times run 70-107 weeks. |
| west.genset.supply_growth | 0.04 | 0.07 | 0.12 | per quarter | B | 011,012,014,015,016 | transformation | **Meaning:** Quarterly growth of non-Chinese genset capacity. Cummins doubled large-engine capacity in about 2 years (≈9%/q). mtu more than doubles Mankato output by 2026. Cat plans to double Lafayette in about 3 years (≈6%/q). Generac plans about 3x from a small base by Q3 2027. |
| west.genset.sub_cover | 0.5 | 0.85 | 1.0 | share of China share | D | 011,012,015 | judgement | **Meaning:** Share of lost Chinese genset supply that non-Chinese OEMs replace by the end of the ramp. It is high because the Chinese share is small and Western capacity is growing fast. |
| west.genset.sub_start_yr | | 2026 | | year | B | 012,015 | judgement | **Meaning:** Year the substitute ramp starts. Expansions are already coming online in 2026. |
| west.genset.sub_end_yr | 2027 | 2028 | 2030 | year | B | 015,016 | judgement | **Meaning:** Year the substitute ramp is complete. Generac's tripling is due by Q3 2027 and Cummins Daventry's doubling by 2028. |
| west.genset.dc_share | 0.25 | 0.4 | 0.65 | share | C | 010,013 | judgement | **Meaning:** Data centres' share of the whole large-genset market. Market reports (not saved; vendor-grade) put DCs at about 28-38% of high-power genset revenue in 2025. For US units of 2 MW and up the share is likely higher. |
| west.genset.outbid | 0.3 | 0.5 | 0.8 | share | C | 015 | judgement | **Meaning:** Share of other buyers' remaining genset supply that DCs can take in a shortage. Hyperscalers sign multi-year capacity deals (Amazon-Generac USD 2.4bn for 2027-28) and DCs are the price-insensitive marginal buyer. |
| west.genset.alpha | 0.3 | 0.6 | 0.9 | share | D | 011,015 | judgement | **Meaning:** Share of lost Chinese supply replaced by extra non-Chinese output after resp_lag_q. |
| west.genset.resp_lag_q | 2 | 4 | 8 | quarters | B | 007,017,050 | bounding | **Meaning:** Lag before that response arrives. Lead times are 12 months to 107 weeks. Plant expansions took 4-8 quarters. |
| west.genset.reroute | 0.1 | 0.4 | 0.7 | share | D | 006 | judgement | **Meaning:** Share of a Chinese cut that still arrives via third countries. For example, Baudouin could build in France instead of China. A cut of Chinese-owned brands (R4) would not reroute. |
| west.genset.spare_china | 0.4 | 0.6 | 0.8 | share | C | 009 | judgement | **Meaning:** Chinese share of world spare genset capacity. China's generator exports rose 50% y/y in Jan-Feb 2026, and its high-capacity diesel exports rose 132%. |

### Gas-turbine parts other than coatings (`west.gtpart.*`): hot-section castings, single-crystal blades/vanes, rotor forgings, superalloys (Ni, Co, Re, W, Ta, Hf)
| param | low | central | high | unit | grade | claims | method | meaning / reason |
|---|---|---|---|---|---|---|---|---|
| west.gtpart.china_share | 0.01 | 0.04 | 0.12 | share | B | 020,021,022,023,026,030,032,033,034,035 | bounding | **Meaning:** China's share of the hot-section parts and alloys in new US gas-turbine power, direct plus embedded. Directly, China is 4.3% of US turbine-parts imports, 1.7% of turbines, about 0.5% of Co/Ni-alloy and 0% of Re. Howmet holds 50% or more of IGT blades. The high end allows for Chinese castings (Yingliu for Siemens) and tungsten (China is 26% of US W imports). This row excludes Chinese packaged turbine gensets (Jereh); see the open question below. |
| west.gtpart.stock_months | 0 | 1 | 4 | months | B | 028 | judgement | **Meaning:** Months of hot-section parts on hand. EPRI reports turbines shipping without rotors or blades, which means essentially no buffer. |
| west.gtpart.supply_own | 0.6 | 0.8 | 1.0 | ratio | B | 019,028,029 | judgement | **Meaning:** Hot-section parts supply over baseline demand. It is below 1: OEM slots are booked to about 2030, and blades and forgings are the named chokepoint. |
| west.gtpart.supply_growth | 0.02 | 0.04 | 0.07 | per quarter | B | 024,025 | judgement | **Meaning:** Quarterly growth of non-Chinese hot-section capacity. Howmet gas-turbine revenue grew 38% y/y (partly price). New Japan casting capacity started in early 2026 and a Europe plant is expanding. Casting houses are cautious about overbuilding. |
| west.gtpart.sub_cover | 0.3 | 0.7 | 1.0 | share of China share | D | 023,025 | judgement | **Meaning:** Share of lost Chinese parts supply replaced at the end of the ramp. Most supply is already non-Chinese, but qualifying a new blade source takes years. |
| west.gtpart.sub_start_yr | | 2026 | | year | B | 025 | judgement | **Meaning:** Year the substitute ramp starts (Howmet Japan capacity, early 2026). |
| west.gtpart.sub_end_yr | 2028 | 2029 | 2032 | year | D | 019,025 | judgement | **Meaning:** Year the substitute ramp is complete. It is tied to the OEM backlog horizon of about 2030. |
| west.gtpart.dc_share | 0.04 | 0.08 | 0.2 | share | C | 024,032 | transformation | **Meaning:** Data centres' share of the whole hot-section castings and superalloy market, which aerospace dominates. Gas turbines are 13% of Howmet revenue (341/2,550, Q2 2026) × an assumed 50-70% DC-driven share of IGT orders. 51% of US cobalt goes to superalloys, mostly aero. |
| west.gtpart.outbid | 0 | 0.2 | 0.5 | share | D | 029 | judgement | **Meaning:** Share of other buyers' remaining supply that turbine makers serving DCs can take in a shortage. Aero and defense hold long-term contracts and priority on the same casting lines (Howmet notes missile programs competing for space). |
| west.gtpart.alpha | 0.1 | 0.3 | 0.6 | share | D | 025 | judgement | **Meaning:** Share of lost Chinese supply replaced after resp_lag_q. |
| west.gtpart.resp_lag_q | 6 | 10 | 16 | quarters | C | 025,028 | judgement | **Meaning:** Lag of that response. New casting capacity takes about 2-3 years from decision, plus part qualification. |
| west.gtpart.reroute | 0.1 | 0.3 | 0.6 | share | D | 035 | judgement | **Meaning:** Share of a Chinese cut on alloys and castings that still arrives via third countries, for example Chinese-refined cobalt or tungsten processed in Finland, Germany or Vietnam. |

### Chillers, CDUs, heat exchangers and cooling (`west.chiller.*`)
| param | low | central | high | unit | grade | claims | method | meaning / reason |
|---|---|---|---|---|---|---|---|---|
| west.chiller.china_share | 0.02 | 0.07 | 0.2 | share | B | 036-043 | bounding + judgement | **Meaning:** China's share of data-centre cooling equipment supply (chillers, CDUs, CRAH, heat exchangers), direct plus embedded (compressors, brazed-plate HX, controls, parts). Finished goods are mostly made in the US or Mexico: Trane >95% US-made, Vertiv "single-digit" China-sourced. In component imports China is 11% of compressors, 12.5% of heat-exchange units, 13.6% of 8418.69 and 19.7% of AC parts, but 0.6% of copper tube. |
| west.chiller.stock_months | 1 | 2 | 4 | months | D | | judgement | **Meaning:** Months of cooling equipment and components on hand at OEMs and integrators. No source. |
| west.chiller.supply_own | 1.0 | 1.2 | 1.6 | ratio | B | 044,047 | judgement | **Meaning:** Cooling supply capacity over baseline demand. JCI says it could ship its whole backlog in 12 months and that power is the constraint. Trane runs mostly two shifts. |
| west.chiller.supply_growth | 0.03 | 0.06 | 0.1 | per quarter | A | 045 | transformation | **Meaning:** Quarterly growth of non-Chinese cooling capacity. Carrier more than doubled Americas chiller capacity in about 3 years (≈6%/q). Trane and JCI report larger multiples (not saved). |
| west.chiller.sub_cover | 0.4 | 0.75 | 1.0 | share of China share | D | 039,040 | judgement | **Meaning:** Share of lost Chinese components replaced at the end of the ramp. Japan, Korea and Mexico already supply most compressors and heat exchangers. |
| west.chiller.sub_start_yr | | 2026 | | year | D | | judgement | **Meaning:** Year the substitute ramp starts. |
| west.chiller.sub_end_yr | 2027 | 2028 | 2030 | year | D | 047 | judgement | **Meaning:** Year the substitute ramp is complete. |
| west.chiller.dc_share | 0.1 | 0.2 | 0.4 | share | A/B | 046,049 | transformation | **Meaning:** Data centres' share of the whole cooling market. DCs are 15% of Carrier's global commercial HVAC (USD 1.0bn / 6.5bn, 2025) and 25% of Trane's ~400 megaprojects. The share is rising (Carrier DC +50% guided for 2026). |
| west.chiller.outbid | 0.2 | 0.5 | 0.8 | share | C | 044 | judgement | **Meaning:** Share of other buyers' remaining supply that DCs can take in a shortage. DCs use capacity reservations and master purchase agreements (Trane, JCI). |
| west.chiller.alpha | 0.3 | 0.6 | 0.9 | share | D | 047 | judgement | **Meaning:** Share of lost Chinese supply replaced after resp_lag_q. |
| west.chiller.resp_lag_q | 2 | 4 | 8 | quarters | B | 047,048 | bounding | **Meaning:** Lag of that response. JCI can stand up new plant capacity in 12 months, and in quarters through lean methods. Quoted lead times are 12-18 months. |
| west.chiller.reroute | 0.2 | 0.5 | 0.8 | share | D | 036,039 | judgement | **Meaning:** Share of a Chinese component cut that still arrives via third countries (Mexico, Thailand, Vietnam). Chinese-owned tube and HX plants operate there, for example Hailiang in Thailand and Vietnam (not saved). |

## Method notes
- Trade shares come from US-reported imports via the UN Comtrade public preview API, HS6, by value. The Census API now needs a key, which would mean signing up, so it was not used, and USITC DataWeb needs a login. HS6 codes mix DC and non-DC goods: 841869 includes residential heat pumps and 841590 is AC parts. Treat these as sub-tier proxies.
- Direct imports are a small slice of US supply for all three inputs, so the direct share of US *supply* is lower than the import share.

## Biggest unknowns
1. Chinese content inside US/Mexico-built gensets (alternators, castings, controllers, radiators) and chillers (compressors, brazed-plate HX, VFD electronics). No source found.
2. How many Baudouin/Weichai units are going into US DCs beyond Abilene. Hunterbrook says shipments "soared" but gives no numbers.
3. Whether Jereh's packaged gas-turbine gensets (about USD 1.7bn plus) should count as Chinese supply of gas power. The core turbines may be Western (Jereh has Siemens and Baker Hughes agreements), so this should be modelled under west.src.gas or a new `west.gtpkg` row.
4. Yingliu's and other Chinese foundries' actual share of Siemens/GE/MHI blade volumes.
5. Tungsten, tantalum and hafnium flows into US superalloy melters, and whether MOFCOM tungsten controls bind for PCC/Howmet.

## Interview questions
- Genset OEMs and dealers: what share of a 3 MW DC genset's bill of materials by value is Chinese-sourced (alternator, castings, electronics)? How long could you run if Chinese parts stopped?
- Hyperscaler procurement: how many Chinese-owned (Baudouin/Weichai, Jereh) gensets or turbine packages are on order for 2026-28?
- Howmet, PCC, CPP and Siemens Energy: do any IGT blades or vanes come from Chinese foundries? What are the requalification lead times for a new source?
- Superalloy melters (ATI, Haynes, Carpenter): share of Chinese-origin W, Ta and Hf? Stock months held?
- Chiller OEMs (Trane, Carrier, JCI, Vertiv): Chinese share of compressors, brazed-plate HX and drives by value? Months of safety stock?

## LOG
- Read RESEARCHER_BRIEF.md and MACMINI_BRIEF.md.
- Census API (api.census.gov intltrade): needs a key (302 to missing_key). Dead end. I did not sign up.
- UN Comtrade public preview API: worked for about 36 calls, then hit the rate limit and quota (403 "Out of call volume quota"). Source files for the Comtrade claims hold the cached API JSON re-serialized one record per line, with a note in the header. A raw re-fetch is possible after the quota resets.
- Saved OK: Hunterbrook (Stargate permits), CBP N351449 (via usebase), China Daily HK, Cummins Q3 2025 call (Fool), Cummins Q4 2025 PR (not used), Rolls-Royce PR 3 Jun 2025, HeavyQuip (Cat), DCF (Generac), Earthmovers (Cummins Daventry), Bisnow (Oct 2026), POWER x2, BNEF insight, CLS via QQ (Jereh), Jiemian (Jereh), Guojin and Soochow broker PDFs (dfcfw), Howmet Q3 2025 and Q2 2026 calls (Fool), USGS MCS 2026 (Re, Co, W, Ni), Vertiv Q1 2025 (allmind; bullfincher copy also matched), Trane Q1 2026 and JPM Mar 2025 transcripts, Carrier Q2 2025 corrected transcript, ACHR (JCI, Nov 2026).
- Blocked or failed: caterpillar.com (403), marketbeat (403), SCMP (403), gurufocus, alphaspread and roic (403), insidermonkey (paywall stub), USGS hafnium 2026 PDF (404).
- Not found: aggregate China share of US DC chiller components; Weichai US shipment volumes; PCC IGT capacity numbers; a primary source for Cummins Fridley USD 150m (seen only in a market report snippet, not used); a primary source for the DC share of the genset market (only vendor market reports, not used as claims).
