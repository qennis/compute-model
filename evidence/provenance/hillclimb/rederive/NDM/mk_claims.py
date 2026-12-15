"""Block NDM (2026-11-01 night): write claims.csv. Run from the repo root: python docs/hillclimb/rederive/NDM/mk_claims.py"""
import csv, pathlib
COLS = "claim_id,quantity,item,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,source_type,provenance,grade,derivation,depends_on,verifier_status,verifier_notes,supersedes,notes,corpus_sha256,capture_id".split(",")
R = []
def c(**k):
    k.setdefault("verifier_status", "unverified"); R.append(k)

# ---------- west.nd_magnet.supply_own: capacity over output, sintered NdFeB ----------
c(claim_id="RNDM-001", quantity="Zhenghai Magnetic: sintered NdFeB capacity over output in 2025 (one maker), from its stated capacity and utilisation by plant",
  item="Yantai Zhenghai Magnetic Material (300224.SZ), sintered NdFeB magnets", value="1.17", low="1.14", high="1.19", unit="dimensionless",
  uncertainty_type="derived", as_of="2025", source_title="Yantai Zhenghai Magnetic Material, investor relations activity record 2026-002 (2025 results briefing, 3 April 2026)",
  url="http://static.cninfo.com.cn/finalpage/2026-04-03/1225078943.PDF", date="2026-04-03", page_or_figure="Q2 (capacity and utilisation)",
  quote="答：目前，公司总产能 3万吨/年。其中，烟台基地产能",
  quote_en="Answer: at present the company's total capacity is 30,000 t a year; of it, the Yantai base 18,000 t a year at 84% utilisation and the Nantong base 12,000 t a year at 88% utilisation.",
  source_type="IR activity record (exchange filing)", provenance="official", grade="A",
  derivation="Output = 18,000 x 0.84 + 12,000 x 0.88 = 15,120 + 10,560 = 25,680 t; capacity over output = 30,000 / 25,680 = 1.168 (value 1.17). low = 1 / 0.88 = 1.136 (the fuller plant), high = 1 / 0.84 = 1.190 (the emptier plant).",
  notes="Full passage: '目前，公司总产能 3万吨/年。其中，烟台基地产能 1.8万吨/年，产能利用率 84%；南通基地产能 1.2万吨/年，产能利用率 88%。公司基于在手订单情况有序排产，公司原规划南通基地新增的 6,000 吨产能，未来将视市场变化适时调整。' The same answer is in record 2026-05-19 (69f88e8d51f15182) for 2025. One maker (about 7% of China's output); a leader, which runs fuller than the industry (SMM, RNDM-004 to -006). Bears on west.nd_magnet.supply_own (world sintered capacity over world demand, D-HC-32 E6) as one maker's ratio, not the world's.",
  corpus_sha256="55b446dbb5e5095794c1464b53bf9f2f59ba545a2e4f8ee041a76a64722c7265")
c(claim_id="RNDM-002", quantity="JL Mag: actual blank capacity over blank output in 2024 (one maker; utilisation 90% or more)",
  item="JL Mag Rare-Earth (300748.SZ), high-performance NdFeB blanks", value="1.09", low="1.0", high="1.11", unit="dimensionless",
  uncertainty_type="derived", as_of="2024", source_title="JL Mag Rare-Earth, 2024 annual report",
  url="http://static.cninfo.com.cn/finalpage/2025-03-29/1222950582.PDF", date="2025-03-29", page_or_figure="Section III (business review), item (5) projects and capacity",
  quote="产能利用率达 90%以上",
  quote_en="(the year's actual capacity for high-performance rare-earth permanent magnets reached 32,000 t;) capacity utilisation reached 90% or more.",
  source_type="annual report", provenance="official", grade="A",
  derivation="value = actual capacity 32,000 t / blank output about 29,300 t ('高性能磁材毛坯产量约 2.93万 吨', same report, section III) = 1.092; high = 1 / 0.90 = 1.111 (utilisation at its stated floor); low 1.0 (full use).",
  notes="Full sentence: '报告期内，公司在建项目按规划建设并陆续投入使用，全年高性能稀土永磁材料实际产能已达 3.2万 吨，产能利用率达 90%以上。至 2024年底，公司已具备 3.8万吨/年的高...'. The year-end nameplate (38,000 t) over the year's output gives 1.30, an upper reading for a maker still ramping. 2025: blanks about 34,400 t (JL Mag IR record 2026-04-09, d8620160dee72462) against 38,000-40,000 t, 1.10-1.16. One maker (about 9% of China's output), the largest.",
  corpus_sha256="fbdc559f7ecd1b237224a14024395a63e2c5a652e08ef577df7ec5816dd11d59")
c(claim_id="RNDM-003", quantity="JL Mag: blank output in 2025",
  item="JL Mag Rare-Earth (300748.SZ), NdFeB blanks", value="34400", low="", high="", unit="metric_ton",
  uncertainty_type="point", as_of="2025", source_title="JL Mag Rare-Earth, investor relations activity record of 9 April 2026",
  url="http://static.cninfo.com.cn/finalpage/2026-04-09/1225089580.PDF", date="2026-04-09", page_or_figure="Q4 (2025 sales by field)",
  quote="公司共生产磁材毛坯约 3.44 万吨",
  quote_en="The company produced about 34,400 t of magnet blanks (in 2025).", source_type="IR activity record (exchange filing)", provenance="official", grade="A",
  derivation="3.44 万吨 = 34,400 t.", notes="With the 2025 capacity stated by its 2025 annual report (38,000 t actual, 40,000 t nameplate at year end; campaign c12 note on C-733104f4b8b11875), capacity over output 1.10-1.16.",
  corpus_sha256="d8620160dee72462ad8537d49b9356350bdb6601ea7a01b77c690afb61839510")
c(claim_id="RNDM-004", quantity="China's sintered NdFeB industry: capacity over output implied by SMM's survey operating rate, December 2025 (67.3%)",
  item="China, sintered NdFeB blank producers (SMM monthly survey)", value="1.49", low="", high="", unit="dimensionless", uncertainty_type="derived", as_of="2025-12",
  source_title="SMM, '2025 NdFeB Market: Cost Pressures and Export Policy Shifts' (SMM Analysis)",
  url="https://news.metal.com/newscontent/103696189/2025-ndfeb-market-cost-pressures-and-export-policy-shiftssmm-analysis", date="2025-12-29", page_or_figure="opening paragraph",
  quote="China's NdFeB blank production reached approximately 28,700 mt in December 2025, with the average industry operating rate maintained at 67.3%, down 5 percentage points MoM. This brought the total NdFeB production for the full year of 2025 to approximately 330,000 mt.",
  source_type="industry analyst (price reporting agency survey)", provenance="third-party commercial", grade="B",
  derivation="capacity over output = 1 / 0.673 = 1.486 (value 1.49). The November rate is 72.3% (67.3 + 5): 1 / 0.723 = 1.383. Implied monthly capacity on SMM's basis: 28,700 / 0.673 = 42,650 t (about 512 kt a year) against 2025 output of about 330 kt.",
  notes="Operating rate is SMM's survey measure (output over its capacity base); SMM states it for China only. The same SMM series: August 2025 69.24% (RNDM-005), July 2026 74.9% (RNDM-006). SMM's text elsewhere: export licences concentrated at leading firms leave mid-tier and tail firms under-used.",
  capture_id="C-c35f2e81aaf2641f")
c(claim_id="RNDM-005", quantity="China's sintered NdFeB industry: capacity over output implied by SMM's survey operating rate, August 2025 (69.24%), with a 'low-end surplus and high-end shortage'",
  item="China, sintered NdFeB plants (SMM monthly survey)", value="1.44", low="", high="", unit="dimensionless", uncertainty_type="derived", as_of="2025-08",
  source_title="SMM, 'Rising Costs & Decline in Demand, NdFeB Production Declined in August' (SMM Analysis)",
  url="https://news.metal.com/newscontent/103528985-rising-costs-decline-in-demandndfeb-production-declined-in-augustsmm-analysis", date="2025-09-14", page_or_figure="paragraph on operating rate",
  quote="In terms of operating rate, the national average operating rate for sintered NdFeB plants in August 2025 was 69.24%, down 4.69% MoM. By enterprise size, the operating rate for top-tier enterprises was 67.34%, mid-tier enterprises 66.97%, and tail-end enterprises 62.13%",
  source_type="industry analyst (price reporting agency survey)", provenance="third-party commercial", grade="B",
  derivation="1 / 0.6924 = 1.444 (value 1.44). July 2025 (69.24 + 4.69 = 73.93%): 1.353.",
  notes="Same article: 'the rare earth permanent magnet industry is undergoing an adjustment period triggered by the structural contradiction of \"low-end surplus and high-end shortage.\"' and raw material supply 'remains tight due to constraints such as mining quotas'. Same producer as RNDM-004 and -006 (not independent of them).",
  capture_id="C-7909ec0d9e397e94")
c(claim_id="RNDM-006", quantity="China's NdFeB industry: capacity over output implied by SMM's survey operating rate, July 2026 (74.9%)",
  item="China, NdFeB blank producers (SMM monthly survey)", value="1.34", low="", high="", unit="dimensionless", uncertainty_type="derived", as_of="2026-07",
  source_title="SMM, 'NdFeB Production Drops in July 2026, Expected to Rise in August Amid Optimism'",
  url="https://news.metal.com/en/newscontent/104034389-ndfeb-production-drops-in-july-2026-expected-to-rise-in-august-amid-optimism", date="2026-07-31", page_or_figure="opening paragraph",
  quote="in July 2026, the industry-wide blank production of NdFeB was 32,017 mt, with an average operating rate of 74.9%, down 3% MoM and up 1.5% YoY",
  source_type="industry analyst (price reporting agency survey)", provenance="third-party commercial", grade="B",
  derivation="1 / 0.749 = 1.335 (value 1.34). June 2026 (77.9%): 1.284. Implied capacity on SMM's basis 32,017 / 0.749 = 42,750 t a month.",
  notes="The latest reading before t=0 (2027Q1).", capture_id="C-eb01c490622e0668")
c(claim_id="RNDM-007", quantity="China's sintered NdFeB capacity (2025, industry estimate) over China's 2025 NdFeB output (industry estimate)",
  item="China, sintered NdFeB", value="1.10", low="1.09", high="1.12", unit="dimensionless", uncertainty_type="derived", as_of="2025",
  source_title="Skillings Mining Review, 'Rare earths supply chain 2026: magnet capacity reaches 300,000 tonnes'",
  url="https://www.skillings.net/rare-earths-supply-chain-2026-magnet-capacity-reaches-300000-tonnes/", date="2026-09-14", page_or_figure="section on capacity and output",
  quote="Industry estimates indicate that China produced approximately 300,000 tonnes of NdFeB magnets in 2024 , while 2025 output may have reached 340,000–350,000 tonnes . Installed Chinese sintered NdFeB capacity was estimated at approximately 380,000 tonnes in 2025 , rising toward 450,000 tonnes by 2027 .",
  source_type="trade press relaying unnamed industry estimates", provenance="independent", grade="C",
  derivation="380,000 / 350,000 = 1.086 (low 1.09); 380,000 / 340,000 = 1.118 (high 1.12); value 1.10. With SMM's 2025 output of 330,000 t (RNDM-004): 380,000 / 330,000 = 1.15. 2027: 450,000 t capacity.",
  notes="c12-ws-003/004 (campaign c12) filed this as packets; the blind verifier rejected them on population (China, not the West's supply), which D-HC-32 E6 later ruled the right population (world capacity, of which China is about 94%). The article says its figures mix definitions.",
  capture_id="C-fdfdea4a2d974eb5")
c(claim_id="RNDM-008", quantity="China's NdFeB magnet production capacity (interviewer's figure) over a magnet maker's forecast of China's 2025 output",
  item="China, NdFeB magnets", value="1.74", low="1.71", high="1.76", unit="dimensionless", uncertainty_type="derived", as_of="2025",
  source_title="Asian Metal, 'Heavy rare earth-free magnet demand looks promising': interview with Gary Chen, general manager, Zhejiang Sheensen Magnetics Technology",
  url="https://wap.asianmetal.com/interview/2026/interview_garyyanEn.shtml", date="2025", page_or_figure="interview, question on 2025 output",
  quote="China’s NdFeB magnet production capacity already reaches 600,000 tons.",
  quote_en="(The interviewee answers:) 'I predict that China’s NdFeB magnet output will reach 340,000–350,000 tons in 2025 ... low-end capacity is in oversupply, while high-end capacity faces a shortage.'",
  source_type="trade press interview", provenance="independent", grade="C",
  derivation="600,000 / 345,000 = 1.739 (value 1.74); 600,000 / 350,000 = 1.714 (low); 600,000 / 340,000 = 1.765 (high).",
  notes="The 600,000 t is the interviewer's, unsourced; probably nameplate with low-grade and possibly bonded lines. The interviewee's 'low-end capacity is in oversupply, while high-end capacity faces a shortage' means the spare is mostly in grades a cooling-motor buyer may not qualify.",
  capture_id="C-256c4a48ff5207b2")
c(claim_id="RNDM-009", quantity="World PrNd oxide supply over demand (broker estimate), 2025E-2027E: the magnets' light-rare-earth feed near balance",
  item="world PrNd oxide", value="1.005", low="0.953", high="1.005", unit="dimensionless", uncertainty_type="derived", as_of="2025-2027",
  source_title="China Merchants Securities (招商证券), JL Mag (300748.SZ) company report, 30 June 2025, table 4",
  url="https://pdf.dfcfw.com/pdf/H3_AP202507011700782583_1.pdf", date="2025-06-30", page_or_figure="Table 4: world PrNd oxide supply and demand (万吨)",
  quote="0.07、-0.45、-0.78 万吨",
  quote_en="0.07, -0.45, -0.78 (10,000 t): from the sentence '2025 至 2027 年镨钕氧化物的供需平衡为 0.07、-0.45、-0.78 万吨', we expect the world PrNd oxide supply-demand balance in 2025 to 2027 to be 0.07, -0.45 and -0.78 (10,000 t).",
  source_type="sell-side research", provenance="third-party commercial", grade="B",
  derivation="Table 4: supply 12.66 / 14.01 / 15.78, demand 12.59 / 14.46 / 16.56 (10,000 t) for 2025E / 2026E / 2027E. supply / demand = 1.0056 / 0.9689 / 0.9529. value 1.005 (2025E), low 0.953 (2027E).",
  notes="Bears on supply_own through the feed: magnet capacity idle for want of PrNd is not supply the West's buyers can draw. A forecast, one broker.",
  capture_id="C-9b4fc6c35dae5e03")

# ---------- west.nd_magnet.stock_months ----------
c(claim_id="RNDM-010", quantity="Months of rare-earth raw-material inventory automakers typically hold (SMM, June 2025), depleted two months into the April 2025 controls",
  item="automakers outside China, rare-earth magnet raw materials", value="3", low="2", high="4", unit="month", uncertainty_type="range", as_of="2025-06",
  source_title="SMM, 'Rare Earth Export Controls in Place for Over Two Months, Overseas Automakers' Raw Material Inventories are Critically Low' (SMM Commentary)",
  url="https://news.metal.com/newscontent/103361822-rare-earth-export-controls-in-place-for-over-two-months-overseas-automakers-raw-material-inventories-are-critically-low-smm-commentary", date="2025-06-05", page_or_figure="body",
  quote="It is reported that most automakers typically maintain a 2-4 month inventory of rare earth raw materials. Currently, the export controls on rare earths have been in place for over two months, and some overseas automakers' inventories of rare earth raw materials have been depleted.",
  source_type="industry analyst commentary", provenance="third-party commercial", grade="B", derivation="value = midpoint of 2-4.",
  notes="Automakers, not data-centre cooling makers: a neighbouring population (judgement evidence, not covers).", capture_id="C-4f3773ca77ddb141")
c(claim_id="RNDM-011", quantity="Months from China's April 2025 controls to shutdowns of European auto-supplier lines as inventories deplete (CLEPA)",
  item="European automotive suppliers, rare-earth magnets", value="2", low="", high="", unit="month", uncertainty_type="derived", as_of="2025-06-04",
  source_title="CLEPA (European Association of Automotive Suppliers), press release 'Urgent action needed as China's export restrictions on rare earths disrupt European automotive supply chains'",
  url="https://www.clepa.eu/wp-content/uploads/2025/06/Statement_export-restrictions-by-China-rare-earths_PR_June-2025-CLEPA.pdf", date="2025-06-04", page_or_figure="paragraph 1",
  quote="These restrictions have led to the shutdown of several production lines and plants across Europe, with further impacts expected in the coming weeks as inventories deplete.",
  source_type="industry association statement", provenance="official", grade="B",
  derivation="Controls of 4 April 2025 to the statement of 4 June 2025 = 2 months: stocks of the first lines to stop lasted under 2 months, others somewhat longer ('in the coming weeks').",
  notes="Neighbouring population (auto suppliers).", capture_id="C-e6e9b93a23410bef")
c(claim_id="RNDM-012", quantity="Regal Rexnord (US motor maker): shipments hit in Q2 2025 by rare-earth magnet sourcing, the quarter that began three days before China's 4 April 2025 controls",
  item="Regal Rexnord, Automation & Motion Control segment", value="", low="", high="3", unit="month", uncertainty_type="bound", as_of="2025-06-30",
  source_title="Regal Rexnord Corporation, Form 10-Q for the quarter ended 30 June 2025",
  url="https://www.sec.gov/Archives/edgar/data/82811/000008281125000202/rbc-20250630.htm", date="2025-08", page_or_figure="MD&A, Automation & Motion Control segment, net sales",
  quote="The decrease in organic sales reflects weakness in the medical end market, headwinds related to temporary challenges sourcing rare earth magnets, which impacted shipments of certain higher margin products in the defense and medical markets, and project timing in the data center market",
  source_type="10-Q", provenance="official", grade="A",
  derivation="The quarter ran 1 April-30 June 2025 (period ended June 30, 2025) and the controls began 4 April, so the stock of the affected lines lasted under one quarter (high 3 months).",
  notes="The magnet shortfall hit defense and medical products; 'project timing in the data center market' is a separate cause in the same sentence (not a magnet effect: SOURCING_LEADS's 2025 note read it as one). A US motor maker, a neighbouring population of the data-centre cooling chain.",
  capture_id="C-3dddacf972612d92")
c(claim_id="RNDM-013", quantity="Neo Performance Materials (magnet maker): customers required more inventory held through the system after 2025 (qualitative)",
  item="Neo Performance Materials, Q4 2025 call", value="", low="", high="", unit="text", uncertainty_type="", as_of="2025-12-31",
  source_title="Neo Performance Materials, Q4 2025 earnings call transcript", url="https://www.roic.ai/quote/TSX-NEO/transcripts/2025-year/4-quarter", date="2026", page_or_figure="Q&A, on inventory",
  quote="One is customers were requiring more inventory to be available throughout the system just given the geopolitical dynamics.",
  source_type="earnings call", provenance="official", grade="A", derivation="",
  notes="Direction only: after 2025 the magnet chain holds more stock than the 2025 record's 2-4 months, the case for the row's long upper tail at t=0 (2027Q1).",
  corpus_sha256="b22758f076de1b21e8e3a64f2c709571ed399de012cab6279390d6cd7337f7ff")

c(claim_id="RNDM-014", quantity="Months from China's April 2025 controls to the expected exhaustion of Indian automakers' rare-earth magnet inventories (ICRA, June 2025)",
  item="Indian automotive applications, rare-earth magnets", value="3.4", low="", high="", unit="month", uncertainty_type="derived", as_of="2025-06-12",
  source_title="DT Next (IANS), 'Electric vehicle production may be hit as China chokes supply of rare earth magnets' (reporting an ICRA report of 12 June 2025)",
  url="https://www.dtnext.in/news/business/electric-vehicle-production-may-be-hit-as-china-chokes-supply-of-rare-earth-magnets-836843", date="2025-06-12", page_or_figure="opening paragraph",
  quote="The inventories of rare earth magnets may taper off by mid-July 2025 for certain automotive applications, following China imposing export restrictions and delaying clearance of shipments, according to an ICRA report released on Thursday.",
  source_type="wire report of a rating agency's report", provenance="independent", grade="B",
  derivation="4 April 2025 to mid-July 2025 (15 July) = 102 days = 3.4 months (102 / 30.4).",
  notes="Neighbouring population (Indian automotive). A forecast at the time of the report; the stock had lasted at least 2.3 months by 12 June.", capture_id="C-319abe0347ac3763")


# ---------- west.nd_magnet.exposure (from the block's worker; quotes checked by dry-run) ----------
def x(cid, n, quantity, item, url, title, date, pof, quote, quote_en, grade, notes, value="", unit="text", utype="", prov="official", stype="manufacturer document", deriv="", sha=""):
    c(claim_id=f"RNDM-{n:03d}", quantity=quantity, item=item, value=value, low="", high="", unit=unit, uncertainty_type=utype, as_of=date,
      source_title=title, url=url, date=date, page_or_figure=pof, quote=quote, quote_en=quote_en, source_type=stype, provenance=prov,
      grade=grade, derivation=deriv, notes=notes, capture_id=cid, corpus_sha256=sha)
x("C-ee8cabbcdeaa71da", 15, "Trane's data-centre air-cooled chiller (Ascend ACR): compressor and condenser fans on permanent-magnet motors as standard",
  "Trane Ascend ACR chiller", "https://elibrary.tranetechnologies.com/public/commercial-hvac/Literature/Sales/DC-SLB004-EN_02112026.pdf",
  "Trane, 'Ascend Air-Cooled Chillers - ACR', sales brochure DC-SLB004-EN", "2026-02-11", "features",
  "permanent magnet motors", "(ACR chillers' compressor and condenser fans are powered by variable speed,) permanent magnet motors (that require no periodic maintenance); the PDF's two-column layout splits the sentence, so the quote is its contiguous part.", "A",
  "Grade A for the motor type (PM); the magnet material is not stated (a hermetic screw-compressor PM motor is very likely NdFeB, condenser fans may be ferrite). Product family up to about 2 MW, marketed for data centres.")
x("C-3ddcb3fffc850bf1", 16, "Carrier's data-centre air-cooled chiller (AquaForce 30XF): a permanent-magnet compressor motor is an option (329), so the standard machine is not PM",
  "Carrier AquaForce 30XF data-centre chiller", "https://www.carrier.com/commercial/en/vn/media/Carrier%2030XF%20Data%20Center%20Chillers%20301225_tcm193-244180.pdf",
  "Carrier, 'AquaForce 30XF Air-Cooled Variable-Speed Chiller Designed for Data Centers', brochure", "2025-12", "options list",
  "Compressor with permanent magnet", "", "A", "Option 329. Shows NdFeB exposure is a buyer's choice within one product. Date from the file name (301225).")
x("C-47b24993fa3deea3", 17, "YORK YZ magnetic-bearing centrifugal chiller: induction motor (no permanent magnets)",
  "Johnson Controls YORK YZ chiller", "https://www.york.com/commercial-equipment/chilled-water-systems/water-cooled-chillers/yz_ch/yz-magnetic-bearing-centrifugal-chiller",
  "YORK (Johnson Controls), 'YZ Magnetic Bearing Centrifugal Chiller', product page", "2026-11", "features",
  "high-speed, hermetic induction motor", "", "A", "Captured on the unblock tier. A magnetic-bearing chiller need not carry NdFeB.")
x("C-af7b5d400067d438", 18, "Turbocor (now Danfoss) high-speed compressor motor patent: rotor of a solid rare-earth magnet; background names NdFeB",
  "Danfoss Turbocor compressor motor", "https://patents.google.com/patent/US6194852B1/en", "US6194852B1, 'High speed electric motors' (assignee Turbocor; later Danfoss)", "2001-02-27",
  "background and claims", "One form of such a motor uses a rare earth magnet", "", "B",
  "The founding Turbocor motor design; no current Danfoss document names the material (SmCo not excluded).", stype="patent")
x("C-354194d6c80f299a", 19, "Grundfos MGE permanent-magnet pump motors (models H and I): magnets are neodymium",
  "Grundfos MGE motors", "https://www.grundfos.com/content/dam/global/page-assets/solutions/documents/product-end-of-life-mge-mle-modelh-and-i.pdf",
  "Grundfos, 'MGE, MLE, Model H & I End-of-Life Information'", "2021-01-15", "materials list", "Magnets: Neodymium", "(Rotor:) Magnets: Neodymium; magnet are glued to the rotor lamination (the layout splits the second phrase).", "A",
  "The record has Grundfos's CME CDU pump on MGE motors (C-7d4b83beff1eb0d9). Current models J/K not documented; an induction MGE variant exists.")
x("C-5ef2a61cabab3879", 20, "Nidec markets a rare-earth-free IE5 motor (Dyneo+) for coolant distribution units",
  "Nidec Dyneo+ motor for CDUs", "https://acim.nidec.com/motors/usmotors/News-And-Media/Press-Releases/Archive/2026/04/10/DCW-2026",
  "Nidec Motor Corporation, 'Nidec Features Energy-Saving Cooling Solutions at Data Center World' (press release)", "2026-04-10", "product list",
  "synchronous reluctance motors with permanent magnets (without rare earth minerals)", "", "A", "A CDU motor without NdFeB, marketed to data centres.")
x("C-ae4783d764c8a47e", 21, "KSB SuPremE pump motor: magnetless synchronous reluctance (no rare earths), except two small sizes",
  "KSB SuPremE", "https://www.ksb.com/en-fr/lc/SD8C", "KSB, SuPremE product page", "2026-11", "product description",
  "The motor is magnetless which means that so-called rare earths are not used in production.", "", "A", "No data-centre share given.")
x("C-d50184dfbeb95f1a", 22, "ebm-papst RadiPac plug fans (250-1000; AHU, fan wall, CRAH): EC external-rotor motors with magnets containing no rare earths",
  "ebm-papst RadiPac", "https://www.ebmpapst.com/content/dam/ebm-papst/media/tender-specifications/Tenderspecifcation_RadiPac_250-1000_corrosion_protection_EN.doc",
  "ebm-papst, tender specification RadiPac 250-1000", "2026-11", "motor", "magnets with no rare earths", "", "A",
  "Extends P4A-052 (ferrite external rotors) to the large plug-fan line; German version C-c8f816a190a0f6d9.")
x("C-b0dc1e537f42a3a5", 23, "Liquid-cooling penetration among AI chips (TrendForce): 33% 2025, 53% 2026, approaching 60% in 2027",
  "AI chips, liquid cooling share", "https://www.trendforce.com/presscenter/news/20260817-13183.html", "TrendForce press release", "2026-08-17", "body",
  "TrendForce projects liquid cooling penetration among AI chips to reach 53% in 2026 and approach 60% in 2027.", "", "B",
  "Denominator AI chips, not sites or cooling capacity. CDUs (pumps) are on most new AI halls.", value="0.6", unit="dimensionless", utype="point", prov="third-party commercial", stype="industry analyst")
x("", 24, "Ningbo Yunsheng: AI data-centre cooling systems a growing source of demand for high-performance NdFeB (qualitative)",
  "Ningbo Yunsheng (600366.SH)", "http://static.cninfo.com.cn/finalpage/2026-08-18/1225476495.PDF", "Ningbo Yunsheng, 2026 half-year report", "2026-08-18", "section III",
  "数据中心冷却系统、精密伺服电机等环节对高性能钕铁硼的需求持续增长",
  "Demand for high-performance NdFeB from data-centre cooling systems, precision servo motors and the like keeps growing.", "A",
  "A sintered-magnet maker's own statement; no number.", stype="half-year report", sha="c81a16220d40bbe7d631263c16222c8271c732a4fb46e9e882f7ec8ca9beb0ba")
x("C-fded2614dbf07b70", 25, "China: high-performance NdFeB is the core material of maglev compressors' high-speed PM motors; data centres 50% of maglev-compressor demand (2024)",
  "China, magnetic-levitation compressors", "https://pdf.dfcfw.com/pdf/H3_AP202610211830767237_1.pdf", "LeadLeo (头豹), 2025 China magnetic-levitation compressor industry overview", "2025-09",
  "upstream materials", "高性能钕铁硼是磁悬浮压缩机用高速永磁同步电机的核心原材料",
  "High-performance NdFeB is the core raw material of the high-speed permanent-magnet synchronous motors used in maglev compressors.", "C",
  "Market research house; the only source naming NdFeB for maglev compressor motors.", prov="third-party commercial", stype="market research")

out = pathlib.Path(__file__).with_name("claims.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, COLS); w.writeheader()
    for r in R: w.writerow({k: r.get(k, "") for k in COLS})
print(len(R), "claims ->", out)
