"""Block WSR (night 2026-11-01/02): claims for west.dy_magnet.supply_growth (and, appended later, west.src.solar_storage.share).
Writes claims.csv beside this file. Run: python docs/hillclimb/rederive/WSR/mk_claims.py"""
import csv, os

COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "corpus_sha256", "capture_id"]

def row(**k):
    r = {c: "" for c in COLS}
    r.update({"verifier_status": "unverified"}, **k)
    return r

R = []
# ---- China's sintered NdFeB output (all grades): official/association series relayed in makers' filings ----
R.append(row(claim_id="RWSR-001", quantity="China sintered NdFeB blank output, 2018 (all grades), and growth on 2017",
    item="China, sintered NdFeB blanks (industry output)", value="155000", low="", high="", unit="t", uncertainty_type="point",
    as_of="2018", source_title="Ningbo Yunsheng (600366.SH), 2018 annual report", url="http://static.cninfo.com.cn/finalpage/2019-04-26/1206102024.PDF",
    date="2019-04-26", page_or_figure="Section III, industry situation 1.1 (MIIT statistics)",
    quote="硼毛坯产量约15.5万吨，同比增长5%", quote_en="(In 2018, sintered NdFeB) blank output about 155,000 t, up 5% year on year.",
    source_type="annual report", provenance="official", grade="A",
    derivation="15.5万吨 = 155,000 t.",
    notes="The sentence opens '...部数据统计，2018年... 2018年，烧结钕铁硼毛坯产量约15.5万吨，同比增长5%' (the ministry's statistics as relayed by the maker). All grades, output (not capacity), China (about 90% of world output per the same makers' filings). Start point of the output growth rate in RWSR-009.",
    corpus_sha256="a4d7f7aab35a2487fdd04669375e80e90e731f8027ec67a7e0a6a2587f0b51e7"))
R.append(row(claim_id="RWSR-002", quantity="China sintered NdFeB blank output, 2020 (all grades), and growth on 2019",
    item="China, sintered NdFeB blanks (industry output)", value="178500", unit="t", uncertainty_type="point", as_of="2020",
    source_title="China Northern Rare Earth (600111.SH), 2020 annual report", url="http://static.cninfo.com.cn/finalpage/2021-04-15/1209692774.PDF",
    date="2021-04-15", page_or_figure="2020 年国内稀土功能材料产量统计表 (table of China's rare-earth functional material output, 2020)",
    quote="烧结钕铁硼磁体（毛坯） 178500 5.0%", quote_en="Sintered NdFeB magnets (blanks): 178,500 t, growth 5.0%.",
    source_type="annual report", provenance="official", grade="A",
    derivation="Table row: output 178,500 t, year-on-year growth 5.0%.",
    notes="The report attributes the table to the China Rare Earth Industry Association's data. All grades; output, not capacity.",
    corpus_sha256="d01ba4ea8989cc287b3e12f5163df33413466a20929c9100f67796ceb4d4cf46"))
R.append(row(claim_id="RWSR-003", quantity="China sintered NdFeB blank output, 2021 (all grades), and growth on 2020",
    item="China, sintered NdFeB blanks (industry output)", value="207100", unit="t", uncertainty_type="point", as_of="2021",
    source_title="Ningbo Yunsheng (600366.SH), 2021 annual report (revised)", url="http://static.cninfo.com.cn/finalpage/2022-04-07/1212826304.PDF",
    date="2022-04-07", page_or_figure="Section III, industry situation during the reporting period",
    quote="工信部发布数据，2021年我国稀土烧结钕铁硼毛坯产量20.71万吨，同比增长16%",
    quote_en="According to data published by MIIT, China's sintered rare-earth NdFeB blank output in 2021 was 207,100 t, up 16% year on year.",
    source_type="annual report", provenance="official", grade="A",
    derivation="20.71万吨 = 207,100 t. The same figure is in China Northern Rare Earth's 2021 annual report table (fce38942b8a482f2, '烧结钕铁硼毛坯 20.71 万吨 16.0%').",
    notes="All grades; output, not capacity.",
    corpus_sha256="bf179d242ab08e8f83041b6c92ea53f81726017344aba2631c02f33534189098"))
# ---- China's heavy rare-earth feed: ion-adsorption (medium/heavy) mining quota flat ----
R.append(row(claim_id="RWSR-004", quantity="China's mining quota for ion-adsorption (medium and heavy) rare earths, 2024, and its change on 2023",
    item="China, ion-adsorption rare-earth mining quota (REO)", value="19150", unit="t", uncertainty_type="point", as_of="2024",
    source_title="China Northern Rare Earth (600111.SH), 2024 annual report", url="http://static.cninfo.com.cn/finalpage/2025-04-19/1223149085.PDF",
    date="2025-04-19", page_or_figure="Section III (四) 行业经营性信息分析 1: issuance and allocation of the 2024 mining and separation quotas (text and table)",
    quote="中重稀土未变；公司获得分配量188,650吨，占轻稀土指标总量的75.20%，",
    quote_en="(The 2024 mining quota rose from 255,000 t to 270,000 t, an increase of 15,000 t, all light rare earths, up 5.88%;) the medium and heavy rare earths unchanged; the company was allocated 188,650 t, 75.20% of the light rare-earth quota.",
    source_type="annual report", provenance="official", grade="A",
    derivation="The quota table in the same section gives 离子型稀土 (中重稀土) 19,150 t (China Rare Earth Group, the only holder; total line '合计 250,850 19,150 254,000'). Growth of the heavy quota on 2023: 0.",
    notes="MIIT and MNR issue the quota; the maker relays it. Preceding line: '标由 25.50 万吨增至 27 万吨，增加 1.50 万吨（均为轻稀土），增幅 5.88%，'. The 2022 (d28a70434215f7eb: '幅 25%，中重稀土未变' and '小 计 190,850 19,150 202,000') and 2023 (953ea67947c188c5: '21.43%，中重稀土未变') reports say the same: the ion-adsorption quota has been 19,150 t through 2022-24 while the light quota rose 25%, 21% and 6%. The 2025 report (401eba062f09132e) gives no quota numbers (quotas no longer published). China's heavy rare-earth feed also comes from Myanmar ore imports (not measured here). Bears on the Dy feed that bounds Dy-grade magnet output.",
    corpus_sha256="0c023a86594428f83509b60963d9b3837d949eb57e8f53e886973820029dde20"))
# ---- Grain-boundary diffusion's Dy savings ----
R.append(row(claim_id="RWSR-005", quantity="Reduction in Dy/Tb addition from grain-boundary diffusion in JL Mag's high-performance products",
    item="JL Mag (300748.SZ), grain-boundary diffusion (GBD)", value="", low="0.5", high="0.7", unit="share", uncertainty_type="stated range",
    as_of="2023-07", source_title="JL Mag Rare-Earth, investor relations activity record of 13-14 July 2023", url="http://static.cninfo.com.cn/finalpage/2023-07-18/1217321946.PDF",
    date="2023-07-18", page_or_figure="Q2 (GBD technology)",
    quote="品中，利用晶界渗透技术来显著减少镝、铽等中重稀土的添加量约50%-70%，并获得各领",
    quote_en="(In inverter air-conditioner, NEV drive-motor and some 3C high-performance) products, grain-boundary diffusion significantly reduces the addition of medium and heavy rare earths such as dysprosium and terbium by about 50%-70%.",
    source_type="IR activity record (exchange filing)", provenance="official", grade="A",
    derivation="Stated range 50%-70% = 0.5-0.7.",
    notes="One maker's own process; the next answer in the record: 2023Q1 GBD output 2,719 t, 86.82% of the firm's output, so the further saving available to the leader is small. GBD decouples Dy-grade magnet output from the Dy feed only until it is universal.",
    corpus_sha256="5c988119351532bdaa3ed0a4726ce999e1460f9ac7eacbff851b40b9ee0ff374"))
# ---- Analysts: supply-side growth and non-Chinese heavy supply ----
R.append(row(claim_id="RWSR-006", quantity="Forecast growth of global magnet rare-earth oxide consumption (supply-constrained), 2023-2040, against demand",
    item="world, magnet rare earths (NdPr, Dy, Tb oxides)", value="0.052", low="", high="", unit="per year", uncertainty_type="point",
    as_of="2023-2040", source_title="MINING.COM, 'Undersupply of magnet rare earths to hit 60,000 tonnes by 2030' (Adamas Intelligence report)",
    url="https://www.mining.com/supply-of-rare-earth-magnets-wont-keep-with-demand-by-2040-report/", date="2023-05-05",
    page_or_figure="article body",
    quote="total magnet rare earth oxide consumption forecasted to increase at a CAGR of 5.2% versus a higher 7% for demand",
    source_type="trade press (relaying an analyst report)", provenance="third-party commercial", grade="B",
    derivation="5.2% a year = 1.052^(1/4) - 1 = 0.0128 a quarter (demand 7% a year = 0.0171 a quarter).",
    notes="Adamas: consumption is held below demand by feed supply ('Dysprosium and terbium oxides ... seem to follow a similar pattern given the lack of new primary and secondary supply sources from 2023 onward'; Dy and Tb undersupply 1,800 t and 450 t a year by 2040). Same article: NdFeB demand CAGR 7.5% 2023-2040. A supply-side growth rate of the magnet rare-earth feed, all grades together; below the row's low end of 0.02 a quarter.",
    capture_id="C-cdb4afb2c6dd54a1"))
R.append(row(claim_id="RWSR-007", quantity="Forecast growth of demand for key rare earth elements to 2030, and of non-Chinese output",
    item="world, key rare earth elements (magnet rare earths)", value="0.07", unit="per year", uncertainty_type="point", as_of="2026-2030",
    source_title="MINING.COM (Bloomberg), 'New rare earth supply falls short of rising global demand from EVs and defense, BI says'",
    url="https://www.mining.com/web/new-rare-earth-supply-falls-short-of-rising-global-demand-from-evs-and-defense-bi-says", date="2026-03-02",
    page_or_figure="article body",
    quote="expects demand for key rare earth elements to climb about 7% annually through 2030",
    source_type="wire relayed by trade press (Bloomberg Intelligence report)", provenance="third-party commercial", grade="B",
    derivation="7% a year = 1.07^(1/4) - 1 = 0.0171 a quarter.",
    notes="Same article: 'Output from non-Chinese producers, meanwhile, is projected to more than quadruple' and 'shortages will persist'. Demand, not supply; independent of Adamas (RWSR-006). Supply short of demand means supply growth below 0.017 a quarter on BI's view.",
    capture_id="C-08aae5ee2317322c"))
R.append(row(claim_id="RWSR-008", quantity="Share of the West's heavy rare-earth needs met from China, 2030 forecast (2024: 99%)",
    item="the West, heavy rare earths (Dy, Tb)", value="0.91", unit="share", uncertainty_type="point", as_of="2030",
    source_title="MINING.COM (Reuters), 'West scrambles to fill heavy rare earth gap as China rivalry deepens'",
    url="https://www.mining.com/web/west-scrambles-to-fill-heavy-rare-earth-gap-as-china-rivalry-deepens", date="2025-11-19",
    page_or_figure="article body (Benchmark Mineral Intelligence)",
    quote="the West will still rely on China for 91% of its heavy rare earths needs by 2030, down only slightly from 99% in 2024",
    source_type="wire relayed by trade press (analyst forecast)", provenance="third-party commercial", grade="B",
    derivation="Non-Chinese share of the West's heavy needs 0.01 (2024) to 0.09 (2030).",
    notes="Same article (Adamas): 'Magnet production capacity outside of China and Japan is expected to hit 70,000 metric tons a year by 2030, which would need 1,650 tons a year of dysprosium oxide'; Lynas to 250 t Dy and 50 t Tb a year (no timeline); Iluka Eneabba up to 750 t a year of heavy rare earths, commissioning 2027; MP 200 t a year Dy+Tb; CRU: mines outside China meet only 29% of heavy rare earths consumed outside China in auto and wind by 2035, and a Dy+Tb oxide deficit of 2,920 t by 2035. Bears on where the West's Dy-grade supply comes from (china_share, sub_cover), not on the growth of its total.",
    capture_id="C-e0a6347980180c65"))
R.append(row(claim_id="RWSR-011", quantity="JL Mag's magnet capacity plan: 40,000 t a year built at end-2025, about 60,000 t a year expected by end-2027 (one maker)",
    item="JL Mag Rare-Earth (300748.SZ), sintered NdFeB capacity", value="0.052", unit="per quarter", uncertainty_type="derived", as_of="2025-12 to 2027-12",
    source_title="JL Mag Rare-Earth, investor relations activity record of 7 April 2026", url="http://static.cninfo.com.cn/finalpage/2026-04-07/1225083303.PDF",
    date="2026-04-07", page_or_figure="passage 1 (capacity)",
    quote="产能将分批逐步释放，预计2027年底公司磁材产能有望达到6万吨/年。",
    quote_en="Capacity will be released in batches; the company's magnet capacity is expected to reach 60,000 t a year by the end of 2027.",
    source_type="IR activity record (exchange filing)", provenance="official", grade="A",
    derivation="Same passage: '公司在2025年底如期建成了4万吨/年磁材产能' (40,000 t a year built at end-2025). (60,000 / 40,000)^(1/8) - 1 = 0.0520 a quarter.",
    notes="One maker, the largest (about 10% of China's output); a planned rate, all grades, mostly high-performance (GBD) grades. Bears on the high end as one leader's expansion rate, not the market's.",
    corpus_sha256="adb92ec8ef212565141380d89ca3240df49962b1d24c392b21b616d8333ca467"))
# ---- Computed rates ----
R.append(row(claim_id="RWSR-009", quantity="Growth a quarter of China's sintered NdFeB output (all grades), 2018 to 2025",
    item="China, sintered NdFeB blanks (industry output)", value="0.0274", low="0.0244", high="0.0296", unit="per quarter", uncertainty_type="derived",
    as_of="2018-2025", source_title="Computed from RWSR-001 (MIIT via Yunsheng, 2018: 155,000 t), RWSR-003 (MIIT via Yunsheng, 2021: 207,100 t) and RNDM-004 (SMM, 2025: about 330,000 t)",
    url="", date="2026-11-02", page_or_figure="derivation", quote="", source_type="derivation", provenance="independent", grade="B",
    derivation="2018-2025: (330,000 / 155,000)^(1/28) - 1 = 0.0274; 2018-2021: (207,100 / 155,000)^(1/12) - 1 = 0.0244 (low); 2021-2025: (330,000 / 207,100)^(1/16) - 1 = 0.0296 (high). The 2018-20 points (RWSR-002, 178,500 t in 2020) ran slower, 0.018 a quarter; the sub-period band 0.024-0.030 is the spread.",
    depends_on="RWSR-001;RWSR-003;RNDM-004",
    notes="Graded B: the 2025 end point is SMM's survey (B), the 2018 and 2021 points official. Output of all grades, not capacity of Dy grades; China is about 90% of world output. A rate the West's total supply of all-grade magnets has grown at, measured."))
R.append(row(claim_id="RWSR-010", quantity="Growth a quarter of China's installed sintered NdFeB capacity, 2025 to 2027 (estimate)",
    item="China, sintered NdFeB capacity", value="0.0214", unit="per quarter", uncertainty_type="derived", as_of="2025-2027",
    source_title="Computed from RNDM-007 (Skillings Mining Review: about 380,000 t installed in 2025, rising toward 450,000 t by 2027)",
    url="", date="2026-11-02", page_or_figure="derivation", quote="", source_type="derivation", provenance="independent", grade="C",
    derivation="(450,000 / 380,000)^(1/8) - 1 = 0.0214.", depends_on="RNDM-007",
    notes="Grade C as RNDM-007 (an industry-estimate relay that mixes definitions). All grades."))

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "claims.csv")
extra = os.path.join(os.path.dirname(os.path.abspath(__file__)), "claims_solar.py")
if os.path.exists(extra):
    ns = {"row": row}
    exec(open(extra).read(), ns)
    R += ns["R_SOLAR"]
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(R)
print(len(R), "claims ->", out)
