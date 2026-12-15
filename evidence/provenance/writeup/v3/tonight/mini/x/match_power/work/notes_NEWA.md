# NEWA notes: new inputs (a) switchgear & circuit breakers (MV/HV, incl. GIS/SF6) and (b) MV/HV power cable

Claims: `work/claims_NEWA.csv` (PW-NEWA-001 ... ). Sources: `sources/PW-NEWA-NNN.txt`.
Today 2026-11-13. "Old" = data dated before 2025 (flagged in claim notes).

## Scope and naming

- `west.switchgear.*` covers medium- and high-voltage switching and protection gear for US data-centre power: MV switchgear lineups (HS 8537.20), circuit breakers above 1 kV (HS 8535.21/.29), disconnectors (8535.30), GIS and dead-tank breakers at the utility or on-site substation. It leaves out low-voltage (<=1 kV) switchboards (HS 8537.10). They matter in data halls, but the trade line mixes them with industrial control panels. If the model wants them, add a separate `west.lvswitch.*` row later.
- `west.hvcable.*` covers insulated power cable above 1 kV (HS 8544.60): MV feeders (5-35 kV) inside and around campuses, and HV/EHV underground cable (69-345 kV) for substation ties. Overhead conductor is out of scope.

## Proposed new rows

Format: param | low / central / high | unit | grade | evidence | method | reason. Each row is followed by a **Meaning** sentence.

### (a) Switchgear and breakers: `west.switchgear.*`

| param | low | central | high | unit | grade | evidence | method |
|---|---|---|---|---|---|---|---|
| west.switchgear.china_share | 0.01 | 0.03 | 0.12 | share | B | 001, 003, 004, 005, 006, 007, 023, 025, 051, 052, 053, 054 | transformation + bounding |
| west.switchgear.stock_months | 0.5 | 2 | 6 | months | D | (none direct); 013-017 | judgement |
| west.switchgear.stock_own | 0 | 0.5 | 2 | months | D | as above | judgement |
| west.switchgear.lever | | Z | | lever | D | none | placeholder |
| west.switchgear.q | | 1 | | units/unit power | | | normalised |
| west.switchgear.e | | 0 | | units/quarter | | | normalised |
| west.switchgear.supply_ratio0 | 0.6 | 1.0 | 1.5 | ratio (x supply_slack) | C | 013-017, 026 | judgement |
| west.switchgear.supply_own | 0.7 | 0.9 | 1.1 | ratio | B/C | 013-017, 023, 026 | bounding |
| west.switchgear.supply_growth | 0.02 | 0.04 | 0.07 | per quarter | C | 027-033, 046 | judgement |
| west.switchgear.sub_cover | 0.3 | 0.7 | 1.0 | share of China share | C | 001-008, 022, 025 | judgement |
| west.switchgear.sub_start_yr | | 2026 | | year | B | 028 | transformation |
| west.switchgear.sub_end_yr | 2027 | 2028 | 2030 | year | B | 027, 029, 030 | pooling |
| west.switchgear.dc_share | 0.1 | 0.25 | 0.4 | share | B/C | 018, 019 | bounding |
| west.switchgear.outbid | 0.2 | 0.5 | 0.8 | share | C | 020, 021, 022 | judgement |
| west.switchgear.alpha | 0.2 | 0.5 | 0.9 | share | C | 027-033, 022 | judgement |
| west.switchgear.resp_lag_q | 4 | 8 | 12 | quarters | B/C | 027, 029, 030 | transformation |
| west.switchgear.reroute | 0.1 | 0.3 | 0.6 | share | D | 002, 008 | judgement |
| west.switchgear.upkeep | 0.001 | 0.003 | 0.008 | share of installed per quarter | D | none | judgement |

Reasons:
- **china_share**: Comtrade shows China is a small share of US import value for MV/HV switching gear. It was 5.1% of HS 8535 in 2025 (001), 1.5% of MV automatic breakers 8535.21 (003), 0.7% of disconnectors 8535.30 (004) and 3.9% of >1 kV boards 8537.20 in 2024 (005). For HV/EHV breakers 8535.29 it is 0.9% (052; Korea 34%, Canada 28%), and for the other >1 kV apparatus basket 8535.90 it is 8.3% (053). For the broad 8537 heading it was 6.5% in 2024 and 5.6% in 2025 (006, 007). NLR assumes 25-75% of HV breakers are imported (023), so China's direct share of total US supply works out to about 0.01-0.04. The high value of 0.12 allows for R4 with embedded Chinese content: parts and components (HS 8538, vacuum interrupters, castings, relays and electronics) inside Mexican-assembled units. Mexico supplies about 41% of 8535 and 8537 imports (002, 008), and no source quantifies the Chinese content of those units. The best proxy is that China supplies 11.7% of US-imported switchgear parts, HS 8538.90 (054), with Mexico at 31%. That line covers parts for all voltages, low-voltage included. China sends only about 6.3% of its $37.4bn power-equipment exports to the US (051).
  **Meaning:** the share of new US MV/HV switchgear and breaker supply, by value, that would be lost if Chinese-origin finished gear (and, toward the high end, Chinese components inside non-Chinese gear) were cut off.
- **stock_months**: switchgear is engineered to order and not held as finished stock. Lead times of 44-125 weeks (013-017) mean the "stock" is the pipeline of units already built or in final assembly for specific projects, plus utility spares. I found no source for this, so the value is judgement.
  **Meaning:** months of new-build switchgear demand that could be met from finished units already on hand in the US (warehouse, spares, units built but not yet installed) if new supply stopped.
- **stock_own**: this mirrors `west.transformer.stock_own` for the `west_stock: own` mode. It counts only the free buffer that is not already committed to a project.
  **Meaning:** months of uncommitted switchgear buffer stock available to a data centre facing a cut, used in place of stock_months under model.west_stock own.
- **supply_ratio0 / supply_own**: the market is short but less short than for transformers. Average switchgear lead time was 44 weeks in Q2 2025, against 128-143 weeks for transformers (013). HV breakers took 125 weeks in H2 2025, up from 77 in 2023 (014). MV switchgear runs 52-80 weeks in 2026 (016), and data-centre-class gear 52 weeks to 2-3 years (017). WoodMac expects larger deficits as data centres grow (015). MV switchgear prices are up about 50% since 2021 (026). I place supply_own a little above transformers (0.65/0.8/1.05).
  **Meaning (supply_own):** switchgear supply capacity available to the US over baseline demand at t=0, where a value below 1 means switchgear binds before the power gate.
  **Meaning (supply_ratio0):** the same ratio expressed as a multiplier on west.supply_slack under the shared-slack mode.
- **supply_growth**: announced additions are many but each is small. They include Hitachi Energy PA (>$70M, full production 2026, 028), GE Vernova Charleroi ($138M, hiring to 2028, 029), the Siemens Energy MS HV switchgear plant (030), Siemens Energy Jackson at +100% throughput (033), MEPP PA at $86M (031), Schneider's $700M multi-product program (032) and Eaton Nebraska at $30M with output in H1 2027 (027). WoodMac counts under $0.9B of announced 2023-25 investment for all non-wire categories combined (046). 0.04/quarter is about 17%/yr.
  **Meaning:** quarterly growth rate of non-Chinese switchgear supply capacity in the baseline, absent a Chinese cut.
- **sub_cover**: the Chinese share is small and the substitute pool is broad: Mexico, Canada, Germany, Korea, Switzerland and Japan (002, 005, 025). Korean makers' order books are full for 4-5 years (022), so the substitutes are available but already pre-sold.
  **Meaning:** the share of the lost Chinese switchgear supply that non-Chinese producers replace by the end of the substitution ramp.
- **sub_start_yr / sub_end_yr**: Hitachi reaches full production in 2026 (028). Eaton Nebraska starts output in H1 2027 (027). GE Vernova and Siemens Energy MS run to about 2028 (029, 030).
  **Meaning (sub_end_yr):** the year by which non-Chinese substitute switchgear capacity has fully ramped.
- **dc_share**: WoodMac puts data centres at about 2% of electrical-equipment demand in 2020 and up to 40% in an accelerated scenario (018). Schneider's data centres and networks vertical was 30% of 2025 orders (019), but Schneider is a DC-heavy supplier and that figure includes cooling and UPS. 0.25 is a 2026 midpoint.
  **Meaning:** data centres' share of the whole US MV/HV switchgear and breaker market.
- **outbid**: OEMs favour large DC frameworks over other buyers in the UK (020). Buyers pay upfront to get earlier slots, and smaller utilities lack the scale for long-term agreements (021). The evidence is qualitative and points well above proportional rationing.
  **Meaning:** the share of other buyers' (utilities', industry's) remaining switchgear supply that data centres can take in a shortage, where 0 means proportional rationing.
- **alpha / resp_lag_q**: plants announced in 2026 deliver in about 4-8 quarters: Eaton from April 2026 to H1 2027, and Siemens Energy from February 2026 to about 2028.
  **Meaning (alpha):** the share of lost Chinese switchgear supply replaced by extra non-Chinese output after resp_lag_q.
  **Meaning (resp_lag_q):** quarters before that extra non-Chinese switchgear output arrives.
- **reroute**: Mexico, Vietnam and Korea already assemble gear, and Chinese parts could keep flowing in through Mexico unless an R4 rule targets content. No source found.
  **Meaning:** the share of a Chinese cut on switchgear that still arrives as Chinese content inside third-country gear.
- **upkeep**: switchgear lasts 30-40 years and failures are rare. No source found.
  **Meaning:** replacement demand from running sites, as a share of installed switchgear per quarter.

### (b) MV/HV power cable: `west.hvcable.*`

| param | low | central | high | unit | grade | evidence | method |
|---|---|---|---|---|---|---|---|
| west.hvcable.china_share | 0.01 | 0.03 | 0.08 | share | A/B | 009, 010, 011, 034, 035, 048, 055 | transformation |
| west.hvcable.stock_months | 1 | 2 | 6 | months | C/D | 049 | judgement |
| west.hvcable.stock_own | 0 | 1 | 3 | months | D | 049 | judgement |
| west.hvcable.lever | | Z | | lever | D | none | placeholder |
| west.hvcable.q | | 1 | | units/unit power | | | normalised |
| west.hvcable.e | | 0 | | units/quarter | | | normalised |
| west.hvcable.supply_ratio0 | 0.6 | 1.0 | 1.5 | ratio (x supply_slack) | C | 013, 037 | judgement |
| west.hvcable.supply_own | 0.75 | 0.9 | 1.1 | ratio | C | 013, 034, 037 | judgement |
| west.hvcable.supply_growth | 0.02 | 0.035 | 0.06 | per quarter | C | 039, 041, 043, 044, 045, 046 | judgement |
| west.hvcable.sub_cover | 0.5 | 0.8 | 1.0 | share of China share | B | 009-012, 035, 036 | transformation (natural experiment) |
| west.hvcable.sub_start_yr | | 2026 | | year | B | 009-011 | transformation |
| west.hvcable.sub_end_yr | 2027 | 2028 | 2030 | year | B | 039, 041, 042, 045 | pooling |
| west.hvcable.dc_share | 0.1 | 0.2 | 0.4 | share | C | 018, 037, 047 | bounding |
| west.hvcable.outbid | 0.2 | 0.5 | 0.8 | share | C | 021, 047 | judgement |
| west.hvcable.alpha | 0.3 | 0.6 | 0.9 | share | B/C | 009-012 | transformation |
| west.hvcable.resp_lag_q | 2 | 6 | 10 | quarters | C | 009-011, 039-045 | judgement |
| west.hvcable.reroute | 0.1 | 0.3 | 0.6 | share | D | none | judgement |
| west.hvcable.upkeep | 0.001 | 0.003 | 0.008 | share of installed per quarter | D | none | judgement |

Reasons:
- **china_share**: China was 10.7% by value, and 16.2% by weight (055), of US imports of >1 kV insulated conductors (HS 8544.60) in 2025, down from 19.0% in 2024 and 23.3% in 2023 (009-011). Imports met about 23% of all US insulated cable demand in 2024 (034), and CRU puts China at 12% of imported insulated cable (035). Assuming 25-50% of MV/HV cable is imported, China's direct share of supply is about 0.03-0.05. Embedded exposure through copper is small: China is not a named source of US refined copper imports, at most 3% (048). I have no data on XLPE compound or semicon shield (unknown; probably Dow, Borealis and other Western suppliers). The high of 0.08 covers the case where the import share of MV/HV cable runs above the all-cable 23%.
  **Meaning:** the share of new US MV/HV power-cable supply that would be lost if Chinese-origin cable (and Chinese content such as copper rod or compounds inside non-Chinese cable) were cut off.
- **stock_months**: MV cable is partly a stocked distributor item (reels of standard 15/35 kV) and partly made to order. HV/EHV cable is made to order. The US held about 450 kt of refined copper at the end of 2025, roughly 2.5 months of national use (049). That is a raw-material buffer for cable makers, not finished cable.
  **Meaning:** months of new-build MV/HV cable demand that can be met from cable already in US distributor, contractor or project stock if new supply stopped.
- **stock_own**: as for switchgear, this counts only uncommitted stock.
  **Meaning:** months of uncommitted cable buffer available to data centres under model.west_stock own.
- **supply_own**: Southwire calls MV cable "the biggest constraint today" for data centres (037). WoodMac recorded steady lead-time increases for wire and cable in Q2 2025 (013). Van Meter's contractor guide (August 2026) reportedly gives 36+ weeks for 15 kV and up to 52 weeks for 35 kV, but I could not fetch the page (JavaScript), so that figure is not used as a claim. Cable is tight but less so than transformers.
  **Meaning (supply_own):** MV/HV cable supply capacity over baseline US demand at t=0.
  **Meaning (supply_ratio0):** the same ratio as a multiplier on west.supply_slack.
- **supply_growth**: wire was the largest category of announced capacity investment, about $1.7B of $2.6B (046). Plants coming online include Prysmian McKinney MV (2027, 039), Southwire Heflin MV (late 2027, 041), the LS Cable Tarboro MV line (~2027, 043), Gaon/LSCUS doubling (044) and the Hellenic Baltimore land-cable plant (~2027, 045). Prysmian's widely reported "$1B US expansion" is fibre, not power cable (040), so it does not count here.
  **Meaning:** quarterly growth rate of non-Chinese MV/HV cable supply in the baseline.
- **sub_cover / alpha**: a natural experiment supports these. From 2023 to 2025, China's share of US 8544.60 imports fell from 23% to 11% while total imports grew from $1.54bn to $2.11bn (009-011). Korea, Mexico, Poland and India filled the gap (012, 036), and nobody reported a cable-specific shortfall from the shift. Non-Chinese supply therefore replaced most of the Chinese supply within about 2 years.
  **Meaning (sub_cover):** the share of lost Chinese cable supply replaced by non-Chinese producers by the end of the ramp.
  **Meaning (alpha):** the share replaced by extra non-Chinese output after resp_lag_q.
- **sub_end_yr**: pooled from the plant dates above, 2027-2028, with 2030 for slippage.
  **Meaning:** the year by which non-Chinese substitute cable capacity has fully ramped.
- **resp_lag_q**: imports can be reallocated within a few quarters (the 2023-25 shift). New plants take 6-10 quarters.
  **Meaning:** quarters before extra non-Chinese cable output arrives.
- **dc_share**: WoodMac's all-electrical-equipment figure is about 2% in 2020 and up to 40% in an accelerated scenario (018). Southwire's quote points to DCs as the marginal MV buyer (037). Gaon expects its DC and solar cable exports to the US to double (047).
  **Meaning:** data centres' share of the whole US MV/HV power-cable market.
- **outbid**: the evidence is the same as for switchgear (021), plus hyperscaler framework contracts reported in Korean press (multi-year busduct deals at LSCUS, not cable; noted, not claimed).
  **Meaning:** the share of other buyers' remaining cable supply that data centres can take in a shortage.
- **reroute**: no source.
  **Meaning:** the share of a Chinese cut on cable that still arrives through third countries (e.g. Chinese cable re-labelled or Chinese-plant output in Southeast Asia).
- **upkeep**: no source.
  **Meaning:** replacement demand for cable from running sites as a share of installed cable per quarter.

## Overall read

- On direct dependence, both inputs are much less China-exposed than batteries, PV or yttrium. China supplies roughly 1-6% of imported MV/HV switchgear value and about 11% of imported >1 kV cable (falling), and imports are only part of US supply. The binding issue for both is the non-China capacity shortage (lead times of 44-125 weeks), which belongs in supply_own and the gate, not in China cushions.
- Embedded exposure is the main unknown. Chinese parts inside Mexican-assembled switchgear, vacuum interrupters (three of the ~11 named major producers are Chinese: Xuguang, Baoguang, Pinggao, per market-report snippets, not claimed), copper-tungsten and silver-tungsten breaker contacts (China ~80% of tungsten, under export licensing since Feb 2025) and SF6 gas all lack public quantification. Under R4 these could matter more than the finished-goods share.

## Biggest unknowns

1. Chinese content (by value and by critical part) inside Mexican-, US- and Korean-built MV switchgear and breakers: vacuum interrupters, epoxy/cast-resin insulators, CuW/AgW contacts, protection relays and electronics.
2. Whether China's tungsten licensing (Feb 2025) has hit breaker-contact supply. No reporting found.
3. SF6 supply origin for US GIS and dead-tank breakers. No reliable import-by-country figure found (HS 2812.90 is a basket line).
4. The import share of MV/HV cable specifically (CRU's 23% is all insulated cable).
5. Finished-goods stocks: no data at all on switchgear or cable inventories.
6. 2026 Comtrade values for 8537.20 and 8535 (2024) were blocked by the API quota. Re-pull if needed.

## Interview questions (documents can't settle)

- For a US/Mexican MV switchgear OEM: what share of bill-of-materials value is Chinese-origin, and which single parts (vacuum interrupters, contacts, CTs/VTs, relays) have no qualified non-Chinese second source? How long does requalification take?
- For a breaker maker: where do you source CuW/AgW contact material, and have Chinese tungsten export licences delayed deliveries since Feb 2025?
- For hyperscaler procurement: what share of your MV switchgear and cable is under capacity-reservation frameworks? Have you paid premiums to jump utility orders?
- For a utility procurement lead: have you lost switchgear or cable production slots to data-centre buyers, and by how many weeks?
- For a cable maker (Southwire, Prysmian, Okonite, LS): what is the current lead time for 15/35 kV and 138-345 kV cable? How much finished MV cable sits in distributor stock (weeks)? Any Chinese-origin XLPE compound, semicon shield or copper rod?
- For a GIS supplier: SF6 origin, and how long a US buyer would wait for SF6-free (vacuum/clean-air) alternatives.

## LOG

Integrity: after the coordinator's note about a duplicate researcher, I rebuilt every sources/PW-NEWA-*.txt from my own scratch copies. A script then checked that each file's URL header matches the claim URL and that each quote appears in its file. All 55 pass.


Opened and saved:
- World Bank WITS pages (US-reported Comtrade, no key) for 2025 HS 853529, 853590, 853890 and 854460 (claims 052-055). These confirm the duplicate researcher's figures, and the WITS 854460 value matches the Comtrade API value exactly.
- UN Comtrade public preview API (no key). US imports for 8535 (2025), 8535.21 (2025), 8535.30 (2025), 8537 (2024, 2025), 8537.20 (2024), 8544.60 (2023-25) and 8544.49 (2025, not used). The rate limit and then the hourly quota blocked 8535 (2024), 8537.20 (2025), 8535.29 (2025), 8538 and the Mexico-reporter pulls. Partner codes 699 = India, 757 = Switzerland, 116 = Cambodia, 579 = Norway.
- Wood Mackenzie "Making the connection" executive summary PDF (via POWER), Reuters 2026-07-09 via AJOT, Foley & Lardner (Sept 2026), Giga Energy blog, NLR transmission components supply summary (Jan 2026), USGS MCS 2026 copper, CRU cable imports article, Utility Dive (NEMA/backlogs, May 2025; Schneider results; Schneider $700M), DataCentreNews UK, Daum (Korean), Herald Business, Korea Times, CRU Aluminum Market Update, IIR, company releases (Hitachi Energy, GE Vernova, Prysmian Encore, NC Commerce), Plant Services, Energy Tech, Power Technology, Caixin (summary only; paywalled), MTN and Asiae (Korean; read, not claimed).

Dead ends:
- The US Census international trade API now requires a key ("Missing Key" page), so it was not used (no sign-up). USITC DataWeb requires a login, so it was not used.
- The SEC EDGAR Eaton 10-K returned 403 to the generic UA (SEC wants a contact UA), so it was skipped.
- The McKinsey "$7 trillion data center build-out" page timed out in both curl and WebFetch. A search snippet says hyperscalers "reserve production slots earlier and pay premiums" and quotes MV switchgear lead times up to 80 weeks, but it is not claimed.
- The Van Meter construction market update is JavaScript-only (empty), so its MV cable lead times are not claimed.
- Counterpoint Research and Data Centre Magazine (Southwire $2bn) returned 403. DataMexico (economia.gob.mx) is a JS page with no data in the HTML.
- Prysmian "$1B US high-voltage" (metal.com) is wrong: the investment is fibre/glass (claim 040).
- I found no US plant investments by Nexans or Sumitomo Electric for power cable. Sumitomo's investment is in Germany (Südkabel). The ABB US switchgear plant search found only product launches.
- I found no reliable figures for vacuum-interrupter country shares or for SF6 imports by country.
