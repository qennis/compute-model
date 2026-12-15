# Block WSR: claims for west.src.solar_storage.share (worker's web grid, captures verified against the stored payloads). Read by mk_claims.py.
R_SOLAR = []
def S(cid, quantity, item, value, low, high, unit, ut, as_of, title, url, date, quote, grade, derivation, notes, capture, provenance="third-party commercial",
      stype="trade press (relaying an analyst)", depends=""):
    R_SOLAR.append(row(claim_id=cid, quantity=quantity, item=item, value=value, low=low, high=high, unit=unit, uncertainty_type=ut, as_of=as_of,
        source_title=title, url=url, date=date, page_or_figure="article body" if capture else "derivation", quote=quote, source_type=stype,
        provenance=provenance, grade=grade, derivation=derivation, depends_on=depends, notes=notes, capture_id=capture))
S("RWSR-101", "Share of tracked data-centre sites with a co-located resource such as solar or battery storage (Wood Mackenzie)",
  "US data-centre capacity tracked by Wood Mackenzie (over 92 GW)", "", "0", "0.06", "share", "upper bound", "2025-03",
  "PV Tech, 'Overcoming the active constraint of grid capacity in the digital age'", "https://www.pv-tech.org/overcoming-active-constraint-grid-capacity-digital-age/",
  "2025-03-26", "of over 92GW of data centre capacity being tracked by Wood Mackenzie, less than 6% of sites have some sort of co-located resource like solar or battery energy storage",
  "B", "'less than 6%' = an upper bound of 0.06.",
  "A share of sites, not MW; the stock tracked in early 2025, not 2026-30 additions; co-location need not gate energisation (solar or a battery counts). Same article: the largest buyers 'can rarely do it on site ... You still have the full grid burden at that site' (PPAs, outside the quantity). The nearest measure of the row's quantity in the record: an upper bound near the low end.",
  "C-8f3c545ad44947e7")
S("RWSR-102", "Behind-the-meter power's share of US data-centre capacity additions 2026-30 (Enverus), and its gas content",
  "US data centres, capacity additions 2026-2030", "0.36", "", "", "share", "point", "2026-2030",
  "Power Engineering, 'Data centers are skipping the grid queue - and turning to on-site power' (Enverus Intelligence Research)",
  "https://www.power-eng.com/onsite-power/data-centers-btm-enverus-forecast/", "2026-10-05",
  "That represents about 36% of all U.S. data center capacity additions expected during the five-year period, according to Enverus.",
  "B", "22.5 GW of data-centre behind-the-meter demand / 0.36 = about 62.5 GW of additions 2026-30. Same article: 'meeting industrial BTM demand will require 31.6 GW of new generation capacity, including 29.6 GW of natural gas-fired generation': non-gas 2.0 GW of 31.6 (0.063 of BTM generation, fuel cells included), about 0.36 x 0.063 = 0.023 of data-centre additions on non-gas on-site generation.",
  "Original of the record's Enverus lead (SOURCING_LEADS). Bounds the on-site part of the numerator (about 0.02); does not count grid-connected sites whose connection waits on a dedicated solar-plus-storage plant.",
  "C-9b46e78b6402e911")
S("RWSR-103", "Natural gas's share of identified behind-the-meter generation equipment at data centres; renewables planned",
  "US data centres with behind-the-meter generation (Cleanview)", "0.75", "", "", "share", "point", "2026-02",
  "Cleanview newsletter, 'Bypassing the Grid: How Data Centers Are Building Their Own Power Plants'", "https://newsletter.cleanview.co/p/bypassing-the-grid-how-data-centers",
  "2026-02-03", "~ 75% of the generation equipment we could identify (23 GW) was natural gas-powered. Virtually none of the developers planned to build renewables in the short term.",
  "B", "Stated.", "Independent of Enverus (Cleanview tracks sites from permits and announcements). Supports a low on-site solar share.",
  "C-5699042770558d86")
S("RWSR-104", "BNEF: US data-centre capacity installed by 2030, and the most new data-centre demand the grid has connected in one year",
  "US data centres", "118", "", "", "GW", "point", "2030", "BloombergNEF, 'Six Things to Know About BNEF's New US Data Center Capacity Outlook'",
  "https://about.bnef.com/insights/data-centers/six-things-to-know-about-bnefs-new-us-data-center-capacity-outlook/", "2026-07-29",
  "BloombergNEF’s forecasted 2030 installed US data center capacity is now 118 gigawatts (GW)", "B",
  "Stated. Same page: 'The most new data center demand that the US power grid has connected in one year is estimated by BNEF as 10GW'; 124 GW of announced on-site gas.",
  "Denominator cross-check for RWSR-108 (Enverus' about 62.5 GW of additions 2026-30 is consistent with 118 GW installed by 2030). The analyst's own page.",
  "C-1bb21121fb2ab6ff", provenance="third-party commercial", stype="analyst publication")
S("RWSR-105", "BNEF: US on-site data-centre energy storage expected in 2026 (power)", "US data centres, on-site batteries", "4.9", "", "", "GW", "point", "2026",
  "Utility Dive, 'BNEF ups US energy storage deployment forecast by 30%'", "https://www.utilitydive.com/news/bnef-ups-us-energy-storage-deployment-forecast-by-30/872870/",
  "2026-10-27", "on-site data center energy storage is growing quickly, with 4.9 GW/7.4 GWh expected this year — up from 500 MW/1.4 GWh in 2025, BNEF said.",
  "B", "7.4 GWh / 4.9 GW = 1.5 h average duration.",
  "Batteries, not data-centre MW gated on solar: a 1.5-hour average points to ramping and backup (and gas-paired, RWSR-106) rather than solar shifting. Same article: 'Data centers in PJM are more likely to use energy storage for load shifting than behind-the-meter gas'.",
  "C-c1860982c9692b79")
S("RWSR-106", "Share of announced on-site data-centre battery capacity co-located with on-site fossil generation (BNEF)", "world, on-site data-centre batteries",
  "0.32", "", "", "share", "point", "2026-04", "Energy Connects (Bloomberg), 'Data Centers Are Finding a Surprising Way to Deploy Batteries'",
  "https://www.energyconnects.com/news/renewables/2026/april/data-centers-are-finding-a-surprising-way-to-deploy-batteries/", "2026-04-25",
  "BloombergNEF has tracked 4.9 gigawatts of energy storage announcements that are co-located with on-site fossil fuel generation at data centers. That’s about 32% of announced global on-site data center battery capacity.",
  "B", "Stated.", "A third of data-centre batteries sit with gas, which the model's gas source does not tie to cells (mechanism finding in the reading). Same story: DTE plans six storage systems to complement a 1.4 GW Oracle data centre.",
  "C-77e3895ac09257c4", stype="wire relayed by trade press")
S("RWSR-107", "Google's data-centre load on co-located wind and solar, 2027-28 (Cleanview)", "Google, US co-located data centres", "2", "", "", "GW", "point", "2027-2028",
  "Cleanview, 'An In-Depth Analysis of Google's Data Center Power Strategy'", "https://cleanview.co/reports/google-power-strategy", "2026",
  "Google is bringing nearly 2 GW of data center load online in 2027–2028, powered by co-located wind and solar, without entering the large load queue at all.",
  "B", "'nearly 2 GW'.", "Partly wind (one site: 850 MW data centre with 600 MW of solar and 945 MW of wind). A numerator item in RWSR-108. Date: page undated, about Feb-Mar 2026 (worker).",
  "C-fd0fc0c57987040d", stype="analyst publication")
S("RWSR-109", "OpenAI/SB Energy Milam County site powered by new solar and storage", "SB Energy / OpenAI Stargate site, Milam County, Texas", "1.2", "", "", "GW", "point", "2026-01",
  "pv magazine USA, 'SB Energy secures $1 billion from OpenAI and SoftBank for Stargate datacenter expansion'",
  "https://pv-magazine-usa.com/2026/01/12/sb-energy-secures-1-billion-from-openai-and-softbank-for-stargate-datacenter-expansion", "2026-01-12",
  "OpenAI selected SB Energy to build and operate a 1.2 GW data center site in Milam County, Texas, which will be powered by new solar generation and battery storage.",
  "B", "Stated.", "A numerator item in RWSR-108; whether the site is islanded or grid-backed is not stated.", "C-6bc8771572adc7c9")
S("RWSR-110", "Data centres securing faster grid connections by installing storage (Wood Mackenzie, 2025: the first such cases)", "data centres, storage-conditioned interconnection",
  "", "", "", "text", "qualitative", "2025", "ESS News, 'Data centers one of five trends to look for in global energy storage in 2026'", "https://www.ess-news.com/?p=7991", "2026-01-27",
  "Interconnection : 2025 saw the first data centers secure faster grid connections by installing storage to guarantee demand response when requested by utilities.",
  "B", "", "The battery-gated connection route the row's note names exists but was nascent in 2025; no MW share is stated anywhere in the record (worker's grid). Bears on the high end.",
  "C-c988ca9d32d04961")
S("RWSR-108", "Share of US data-centre capacity additions 2026-30 whose energisation depends on new dedicated solar plus storage, from named projects",
  "US data centres, capacity additions 2026-2030", "0.09", "0.05", "0.10", "share", "derived", "2026-2030",
  "Computed from RWSR-102 (denominator) and named projects RWSR-107, RWSR-109, RWSR-106 (DTE/Oracle) and Google's Meitner site (C-8f6732f8b66656fc)", "", "2026-11-02",
  "", "C", "Numerator: Google co-located about 2 GW (RWSR-107), SB Energy Milam 1.2 GW (RWSR-109), DTE/Oracle 1.4 GW storage-firmed (RWSR-106), Meitner 0.5-1 GW (assumed: the data-centre MW is not disclosed), smaller sites 0.1-0.3 GW: about 5.2-5.9 GW; over about 62.5 GW (RWSR-102) = 0.083-0.094 (value 0.09; high 0.10 with rounding). Low 0.05: sites where solar is the main source only (about 3 GW / 62.5).",
  "Graded C: a count of announced projects (incomplete: Cleanview's and BNEF's site lists are paywalled) with one assumed size, over another source's denominator. Excludes battery-conditioned grid connections, which no source quantifies (RWSR-110).",
  "", provenance="independent", stype="derivation", depends="RWSR-102;RWSR-107;RWSR-109;RWSR-106")
