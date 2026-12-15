# Power-side inputs: summary (2026-11-13)

Eight researchers collected 411 claims; independent verifiers checked them: 365 accepted, 45 corrected, 1 new superseding row (PW-PV-V01), none rejected. `proposals.csv` has 186 rows: all 101 rows in the brief plus 85 new rows (transformer pre_cut/reroute, gate_growth_early, and full row sets for switchgear, HV cable, gensets, gas-turbine parts and chillers). Verifiers override researchers. Claim ids drop `PW-`.

## Transformers (`west.transformer.*`)
China's direct share is small. In 2025 China was 3.46% of US grid-class transformer imports by value (US$315M of US$9.09bn; 8504.23 2.2%, 8504.22 7.7%; TRF-001..006), and AJOT puts it at 3% for the 12 months to June 2026 (TRF-009). Imports are 25-80% of supply (25-30% of distribution units per CRS, 80% of power transformers; TRF-015, 017), so the direct share of supply is about 1-3%. Proposed china_share is **0.01/0.03/0.10**; the high end allows for Wood Mackenzie's finding that Chinese units go mainly to data centres (TRF-010).

The binding problem is the non-China deficit. Wood Mackenzie puts the power-transformer shortfall at 30% in 2025 and 15% in 2026, with large substation units still 7% short in 2030 (TRF-018..020). supply_own is **0.70/0.85/0.95**. Lead times are 128-160+ weeks, so resp_lag_q is **4/9/14**.

Korean exports to the US doubled in 2025 (TRF-043). sub_start_yr 2027 is well supported (Siemens Charlotte, Eaton, HD Hyundai; TRF-037, 040). DC share is **0.08/0.18/0.35** and outbid **0.2/0.4/0.7**, based on slot reservations and premiums (TRF-026..034).

New rows:
- `pre_cut` **0/0.3/0.9**: EO 14420 lets DOE ban Chinese bulk-power equipment of 69 kV and above. DOE rules are due 24 Dec 2026.
- `reroute` **0/0.2/0.5**: Chinese content inside allied-made units.

Unknowns: Chinese cores inside Mexican and Korean units; China's share of DC-bound supply; whether EO 14420 covers DC substations.

## GOES (`west.goes.*`)
The direct share is about 1% (0.2 kt of 19.9 kt US direct imports in 2025; GOES-001/002). The exposure runs through Mexico, which has no GOES mill and imported 164 kt in 2025, 61% Chinese (GOES-008..011), and Korea, 89% Chinese (GOES-013).

The verifier-corrected embedded derivation gives 0.18-0.27 (GOES-039). Proposed china_share is **0.10/0.20/0.33**. The 0.10 low is a deliberate widening below the arithmetic floor of about 0.15.

MOFCOM Ann. 2025 No. 79 has required export licences for GOES since 1 Jan 2026 (GOES-020/021), so far with no quantity limits and no effect on volumes (GOES-018). It is not a "mineral already controlled", so under TC China would need a new decision; under R4 the lever is directly usable.

Substitution is slow. Cliffs Butler adds about 25% by early 2028 (GOES-026/027), and Big River starts in 2028 or later (GOES-030). Japan is the swap source: replacing China's GOES into Mexico would take about 26% of Japan's exports (GOES-040). Proposed: sub_end_yr **2028/2030/2033**, supply_growth **0.01/0.025/0.05**, reroute **0.1/0.4/0.7**.

Unknowns: US core imports by country (needs DataWeb or a Census key); Mexico's US-bound share; POSCO's GO output.

## Battery cells (`west.battery.*`)
China's share of US Li-ion imports by value was 70.5%, 69.0% and 59.3% in 2023-25 (Comtrade re-pulled by the verifier; BAT-001) and 50% in the 12 months to June 2026 (BAT-002). BESS/LFP cells skew higher (BAT-015) and UPS cells lower (Samsung SDI claims 40% of UPS cells; BAT-046). china_share is **0.35/0.55/0.85**.

MOFCOM No. 58 (2025) controls only cells of 300 Wh/kg and above, so it does not reach LFP or UPS cells (BAT-008). It bites on high-grade LFP cathode, artificial graphite and cell-making equipment (BAT-009). It is suspended only to 10 Jan 2027 (BAT-010).

US cell capacity is ramping: LGES targets more than 50 GWh of North-American LFP ESS capacity by end-2026 and Samsung SDI 30 GWh (BAT-020/022). That capacity is pre-sold (about 140 GWh LGES backlog; BAT-021) and runs on Chinese cathode (BAT-033). Proposed: sub_cover **0.2/0.55/0.9**, sub_end_yr **2028/2030/2033**, resp_lag_q **2/4/10**.

On-site DC storage is about 10% of US installs in 2026 (BAT-041..043), so dc_share is **0.03/0.12/0.35**. Physical stocks are thin: safe-harbored volume is not physical inventory (BAT-051/052), and stock_months is **1/2.5/8**. site_alt is **0.4/0.75/0.95**. VRLA depends on antimony; EO 14421's reach to DC UPS is unsettled.

Unknowns: China share split by BESS and UPS; physical inventory; Chinese cathode and graphite in US-made cells.

## Solar PV (`west.pv.*`)
- **Direct exposure is near zero.** Solar IV AD/CVD final cash-deposit rates are about 147-233% (PV-V01), on top of Sec. 301.
- **Embedded exposure is very high.** China holds more than 99% of wafers and polysilicon (PV-005), and most imports come from Chinese-owned plants in Southeast Asia, MENA and Africa (PV-004, 008, 017).
- **Rerouting is fast.** Laos and Indonesia went from 3% to 40% of module imports in a year, then Philippines/Ethiopia/Africa routes appeared within months of Solar IV (PV-003, 009, 010).

china_share is **0.03/0.5/0.85**: the low end is the direct (TC-type) share and the central and high are embedded (R4). Splitting the row into direct and embedded would help. FEOC caps PFE-made components, not Chinese wafers in non-PFE cells (verifier). Section 232 (from 4 Dec 2026; PV-021) targets country-hopping.

dc_share is **0.15/0.3/0.5**. The verifier lowered the derivation to about 0.3-0.4 because BNEF's 29.5 GW is all US corporate deals, not Big Tech only (PV-039). The central value still fits. Wafers are the binding stage (5.3 GW of US wafers; PV-026), so sub_cover is **0.15/0.4/0.7** and sub_end_yr **2028/2030/2033**. stock_months is **2/6/18**; safe-harbor counts projects, not modules (PV-029).

Unknowns: physical module inventory, including any pre-4-Dec stockpile; wafer origin of Korean, Indian and African cells.

## Yttrium (`west.yttrium.*`, `west.src.gas.*`)
China supplies 70-93% of US imports directly and about 95% including China-processed material (YTT-001..003), so china_share is **0.7/0.9/1.0**. Ann. 18 (April 2025) is live and was never suspended (YTT-007..009).

Direct China-to-US shipments fell 95% in April-December 2025 (YTT-012). In 2026 they partly recovered: 80 t in January-May, 0-8 t in June, 29 t in July (YTT-015..017, 061). pre_cut is **0.4/0.6/0.9** (YTT-062).

reroute under TC is **0.1/0.4/0.6**. Total imports fell less than direct ones, which implies 0.35-0.6 rerouted (YTT-039); under R4 reroute is about 0-0.1.

Stocks lasted through 2025-26 with a trickle of supply (YTT-025..029), so stock_months is **1/8/18** (low cut to the industry floor by the checker). Prices outside China are 100-200x China's (YTT-034/035). The cost per GW is trivial, which supports outbid **0.2/0.5/0.9**. DC turbines are a tiny share of yttrium demand: dc_share **0.001/0.005/0.03** (YTT-063). Non-China separation arrives 2027-31: sub_start_yr 2027, sub_end_yr **2029/2031/2034** (YTT-040..047).

src.gas.input_dep is **0.5/0.7/0.9** (YTT-053..055). Bloom fuel cells use scandium, which is also under Ann. 18 (YTT-060).

Unknowns: OEM and coating-house inventories; end-use discrimination in licensing; yttrium per GW including recoats.

## Switchgear and HV cable (new rows)
**Switchgear.** China is 0.7-8% of US imports across the HS 8535/8537 lines (NEWA-001..007, 052, 053). 8537.20 fell to 1.85% in 2025 (verifier). china_share is **0.008/0.025/0.12**, with the high end anchored on parts: China supplies 11.7% of 8538.90 (NEWA-054) going into Mexican-assembled gear.

The market is in deficit: switchgear lead times average 44 weeks and HV breakers take 125 (NEWA-013/014). supply_own is **0.7/0.9/1.1**. Only the Eaton (H1 2027) and Hitachi (2026) plant dates are firm, so sub_end_yr (**2027/2028/2030**) and resp_lag_q (**4/8/12**) are grade C.

**HV cable.** China's share of 8544.60 imports fell from 23% to 11% over 2023-25 while imports grew (NEWA-009..011). That shift is a natural experiment for substitution: sub_cover is **0.5/0.8/1.0**, china_share **0.01/0.03/0.08**.

Unknowns: Chinese content in vacuum interrupters, contacts (tungsten) and relays; SF6 origin; finished-goods stocks.

## Gensets, gas-turbine parts, chillers (new rows)
**Gensets.** China is 0.6% of US large-genset imports (NEWB-001). However, 28 of the 62 gensets permitted at Stargate Abilene are Baudouin, which is Weichai-owned (NEWB-006). china_share is **0.005/0.04/0.2**, grade C. Western capacity is growing fast (Cummins, mtu, Cat, Generac; NEWB-011..016), so supply_growth is **0.04/0.07/0.12** (C). spare_china is grade D.

**Gas-turbine parts.** China is 4.3% of US turbine-parts imports (NEWB-020), so china_share is **0.01/0.04/0.12**. The chokepoint is non-Chinese: Howmet and PCC blades, with turbines shipping without blades (NEWB-023, 028). stock_months is **0/1/4** (C). Jereh (China) has at least about US$2.2bn of packaged gas-turbine genset contracts with North American DC customers, built on Western turbine cores (NEWB-018, 027). Not yet in any row.

**Chillers.** This is the least binding input. JCI could clear its backlog in 12 months (NEWB-047). China is 11-20% of imported components (NEWB-036..041), and china_share is **0.02/0.07/0.2**. supply_growth (Carrier) is grade B.

## Gate, slack and source mix
Assuming P_W0 is the US AI-only base (about 15-25 GW, a judgement), gate0 is **0.07/0.12/0.20** (GATE-003, 004, 046; high raised by the checker). On an all-DC base it would be about 0.05-0.08.

gate_growth has two values depending on the gate shape:
- Single-rate: **0.00/0.04/0.09**. Checker: with gate0 0.12, 0.04/q compounds to ~12x P_W0 by 2035, above the gate_ceiling high (10).
- Two-phase early rate: a new row `gate_growth_early` at **0.03/0.08/0.25**. The researcher halved Goldman's figures, double-counting a haircut Goldman had already applied. Goldman's own path (about 0.28 per quarter) is flagged as an outlier against BNEF's grid-connection record of 7.1-10 GW per year (GATE-005, 015, 017, 047).

supply_slack is lowered to **0.9/1.15/1.5**: every signal is tight (GATE-009, 039-041).

Source weights: grid **0.45/0.62/0.85** (C; Sightline evidence is global, by project count), gas **0.1/0.3/0.5** (pools GATE and YTT researchers), solar_storage **0.02/0.08/0.3** (GATE and PV researchers disagreed).

chip_margin is kept for the other machine; the evidence here leans positive (GATE-043).

## Cushions overall
**Months of stock?** Mostly no. Transformers, switchgear and gas-turbine hot sections are built to order. Their "stock" is pre-ordered units in a queue, and utility spares are reliability reserves. Battery and PV safe-harbor pipelines are tax-timing devices, not warehouses.

The two real stocks are yttrium (OEM stockpiles plus a licensed trickle carried turbine makers through 2025-26) and PV modules (pre-tariff inventory, now depleting, plus a likely pre-4-Dec build). Central stock is 0.5-2.5 months for most inputs and 6-8 months for PV and yttrium.

**Can data centres outbid?** Largely yes for transformers, switchgear, cable, gensets and chillers. Hyperscalers already reserve production slots and pay premiums, and small utilities lose slots. For PV and yttrium the premium is trivial per GW, but outbidding only reallocates scarce non-Chinese supply. Hot-section castings are the exception: aero and defence hold priority, so outbid is about 0.2.

**How fast does non-Chinese supply grow?** For high-China inputs (battery cathode, PV wafers, yttrium separation, GOES), substitutes arrive in 2027-2031, gated by plants not yet built or financed. Elsewhere it is about 4-7% per quarter (transformers, switchgear, gensets, chillers). For low-China inputs the West's own deficits bind more than China does.

**TC vs R4.** Under TC (licence squeezes on already-controlled minerals), the live exposures are:
- **Yttrium:** Ann. 18 is already live, about 60% of supply is withheld, and stocks are partly drawn.
- **Battery materials:** graphite, cathode and equipment if No. 58 re-arms after 10 Jan 2027.
- **Graphite and antimony:** Ann. 72 lapses 27 Nov 2026.

GOES licensing exists but would need a new decision. Transformers, switchgear, cable, gensets and chillers are barely touched, because direct Chinese shares are 1-5%.

R4 is a different world: embedded PV (0.5-0.85, with almost no non-China wafers before 2028+), Chinese cathode inside US-made cells, GOES inside Mexican and Korean cores, and switchgear parts all bite, and reroute collapses toward zero.

**Short vs long cut.** A cut a deal ends within months (as in 2025) is absorbed mostly by stocks and rerouting for yttrium and PV. Elsewhere it barely registers against 2-3-year lead times. A cut lasting years binds on PV wafers, battery cathode, GOES and yttrium until 2029-31, when announced non-China capacity (Butler, Big River, Lynas, Aclara, Korean LFP cathode) arrives, if it is financed.

## Time-sensitive dates
- **27 Nov 2026:** MOFCOM Ann. 72 suspension lapses (not extended). This restores the US antimony ban (VRLA) and stricter end-user review of graphite exports to the US.
- **4 Dec 2026:** Section 232 solar (polysilicon and derivatives) tariffs and minimum import prices take effect.
- **24 Dec 2026:** DOE rules due under EO 14420 (bulk-power equipment from covered countries) and EO 14421 (BESS, UPS).
- **10 Jan 2027:** end of the truce suspension of the October 2025 controls (Ann. 55-58, including battery No. 58), per MOFCOM/GAC Ann. 2026 No. 58.
