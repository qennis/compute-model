"""Block HFE claims (written by mk_claims.py so the CSV quoting is right)."""
import csv, sys
COLS = "claim_id,quantity,item,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,source_type,provenance,grade,derivation,depends_on,verifier_status,verifier_notes,supersedes,notes,corpus_sha256,capture_id".split(",")
HANA = dict(source_title="Hana Securities (하나증권) Global Equity, 'CXMT(비상장): 중국 HBM 기술 개발 현황과 기업 History' (analyst 백승혜), 2026-07-03",
            url="https://file.alphasquare.co.kr/media/pdfs/market-report/HBM20260706%ED%95%98%EB%82%98%EC%A6%9D%EA%B6%8C.pdf", date="2026-07-03",
            source_type="sell-side research (broker report)", provenance="third-party commercial", capture_id="C-d612f2d2314e8637")
TOMS = dict(source_title="Tom's Hardware (Anton Shilov), 'China-made DDR5 memory chips use less advanced chipmaking technology — chips are nearly 40% larger than Samsung's DDR5'",
            url="https://www.tomshardware.com/pc-components/dram/china-made-ddr5-memory-chips-are-nearly-40-percent-larger-than-samsungs-ddr5-due-to-less-advanced-chipmaking-technology",
            date="2024-12-31", source_type="trade press (relay of a Chinese researcher's teardown video)", provenance="independent", capture_id="C-4963feebde3e4473")
TF = dict(source_title="TrendForce research report preview, 'CXMT's Rapid Expansions Impacted by US Export Controls; Challenges Arise for Advanced Processes and Market Deployment' (RP250214FZ)",
          url="https://img.trendforce.com/Report/2025/02/20250217_175905_RP250214FZ_preview.pdf", date="2025-02-14",
          source_type="industry analyst report (free preview)", provenance="third-party commercial", capture_id="C-ca3e686243b2a6e6")
rows = [
 dict(HANA, claim_id="RHFE-001", quantity="CXMT total DRAM wafer capacity at end-2026 (SemiAnalysis estimate, relayed by Hana)", item="CXMT DRAM wafer capacity, end-2026",
      value="350000", unit="wafer/month", uncertainty_type="point", as_of="2026-12", page_or_figure="p. 3, '2026년 생산능력은 마이크론 수준으로 확대될 전망'",
      quote="SemiAnalysis는 2026년 말까지 CXMT의 웨이퍼 생산능력은 약 월 35만장에 도달할 것으로", quote_en="SemiAnalysis expects CXMT's wafer capacity to reach about 350,000 a month by the end of 2026",
      grade="C", derivation="35만장 = 350,000 wafers a month.", notes="Relays SemiAnalysis; not independent of Q7-A-094 / EVK32-Q7-A-041. The denominator of the front-end binding check (reading section 2)."),
 dict(HANA, claim_id="RHFE-002", quantity="CXMT total DRAM wafer capacity at end-2027 (Hana's own projection: Shanghai phase 1 early ramp, Hefei and Beijing at 100%)", item="CXMT DRAM wafer capacity, end-2027",
      value="420000", unit="wafer/month", uncertainty_type="point", as_of="2027-12", page_or_figure="p. 3, same section",
      quote="징 공장 100% 램프업 후 CXMT의 연말 기준 생산능력은 월 42만장 수준이 예상되며,", quote_en="[after the Hefei and Bei]jing fabs ramp to 100%, CXMT's year-end capacity is expected at about 420,000 a month,",
      grade="C", derivation="42만장 = 420,000 wafers a month.", notes="Same figure as EVK32-Q7-A-041 (Hana via a relay); this is the report itself."),
 dict(HANA, claim_id="RHFE-003", quantity="CXMT DRAM capacity additions a year through 2028 (Hana's case)", item="CXMT DRAM capacity added per year, 2026-2028",
      value="75000", low="70000", high="80000", unit="wafer/month per year", uncertainty_type="range", as_of="2026-2028", page_or_figure="p. 3, same section; chart 2 (도표 2) shows 50 (만장) for 2028",
      quote="2028년까지 향후 3년간 CXMT가 연간 월 7만~8만장 수준의 Capa를 추가할 경우", quote_en="if CXMT adds about 70,000-80,000 wafers a month of capacity a year over the next three years to 2028",
      grade="C", derivation="7만~8만장 = 70,000-80,000 a month added a year; 420k (end-2027) + 70-80k = 490-500k a month in 2028, the 50 (만장) of chart 2.", notes="Conditional ('if'); used only as the 2028 level of the front end in the binding check, held flat after 2028 (conservative: Hana's text elsewhere puts CXMT at 800k after 2030 per the Korean press, not used)."),
 dict(HANA, claim_id="RHFE-004", quantity="CXMT DRAM wafer capacity allocated to HBM at end-2025 (Hana, from IPO disclosures)", item="CXMT HBM wafer allocation, end-2025",
      value="", low="1000", high="9000", unit="wafer/month", uncertainty_type="range", as_of="2025-12", page_or_figure="p. 3, last paragraph",
      quote="정된 Capa는 수 천장 수준에 불과한 것으로 추정되며, 연간 매출의 98%가 DDR 및", quote_en="[of CXMT's roughly 265,000 a month of capacity at end-2025, the capacity allocat]ed [to HBM] is estimated at only a few thousand wafers, and 98% of annual revenue is DDR and",
      grade="C", derivation="수 천장 = 'a few thousand' wafers a month: read as 1,000-9,000.", notes="Same reading as Q7-A-040 (Hana via relay) and consistent with SemiAnalysis's 5k (Q7-A-094); not independent."),
 dict(HANA, claim_id="RHFE-005", quantity="CXMT's main DRAM node", item="CXMT DRAM node, 2026", value="", unit="text", uncertainty_type="qualitative", as_of="2026-07", page_or_figure="p. 2",
      quote="현재 CXMT의 DRAM 생산 대부분은 1z 상당 DRAM 공정인 Gen 4 공정 노드에서 이뤄지고", quote_en="Most of CXMT's DRAM output is currently made on the Gen 4 node, a 1z-equivalent DRAM process",
      grade="C", derivation="", notes="The HBM yield curve the model uses for CXMT's share of the AI subfleet is G4 (model.curve_hbm g4): consistent."),
 dict(HANA, claim_id="RHFE-006", quantity="Front-end wafer yield of HBM core DRAM dies against commodity DRAM", item="CXMT HBM core-die front-end yield (qualitative)", value="", unit="text", uncertainty_type="qualitative", as_of="2026-07", page_or_figure="p. 2",
      quote="체 성능 요구사항이 범용 DRAM보다 더 까다롭기 때문에 전공정 웨이퍼 수율은 업계 표준", quote_en="[the core DRAM die used in HBM is larger, and its cell and over]all performance requirements are stricter than commodity DRAM's, so the front-end wafer yield [is likely still well below the] industry standard",
      grade="C", derivation="", notes="States that the front-end yield is a wafer (die) yield, i.e. a per-die figure, which is how the reading converts SemiAnalysis's 35% front-end yield into good dies per wafer."),
 dict(HANA, claim_id="RHFE-007", quantity="CXMT HBM3 8-hi front-end and back-end yields (SemiAnalysis via Hana)", item="CXMT HBM3 8-hi yields", value="0.25", low="0.35", high="0.70", unit="share", uncertainty_type="point", as_of="2026-06", page_or_figure="p. 3",
      quote="어려움을 겪고 있어 해당 기술의 전공정/후공정 수율은 약 35%/70%로 전체 수율이 약", quote_en="[CXMT still has] difficulty, so the front-end/back-end yields of that technology are about 35%/70%, an overall yield of about [25%]",
      grade="C", derivation="0.35 x 0.70 = 0.245, about 25%. low = the front-end yield, high = the back-end yield (two quantities in one row).", notes="A relay of SemiAnalysis (Q7-A-095), not independent; in the record for the order of the two yields."),
 dict(HANA, claim_id="RHFE-008", quantity="CXMT's HBM allocation is a choice against higher-margin commodity DRAM, pushed up by the government", item="CXMT HBM allocation (qualitative)", value="", unit="text", uncertainty_type="qualitative", as_of="2026-07", page_or_figure="p. 3, last paragraph",
      quote="만큼 현재의 DRAM 가격 상승 사이클에서 더 높은 마진의 범용 DRAM 양산을 우선시 하는", quote_en="[since CXMT's HBM technology is not yet fully stable,] in the current DRAM price upcycle prioritising higher-margin commodity DRAM [gives the firm higher margins, but under pressure from the Chinese government ... CXMT's HBM output is expected to rise fast]",
      grade="C", derivation="", notes="Why the front end's HBM share is a choice variable, not a tool limit: the binding check lets the share rise to realloc.mix.reach of CXMT's DRAM capacity."),
 dict(TOMS, claim_id="RHFE-009", quantity="Die area of CXMT's 16 Gb DDR5 die", item="CXMT 16 Gb DDR5 die area", value="68.06", unit="mm2", uncertainty_type="point", as_of="2024-12", page_or_figure="table and text",
      quote="CXMT's 16 Gb DDR5 die measures 8.25 × 8.25 mm; therefore, its die size is 68.06 mm^2.", quote_en="",
      grade="C", derivation="8.25 x 8.25 = 68.06 mm2.", notes="From an unofficial teardown (Tom's own caveat). Used as the commodity die in the HBM per-bit yield share (realloc.mix.yield.hbm): CTS's HBM die assumption is 100 mm2 (Q2-C-010), 1.47x."),
 dict(TF, claim_id="RHFE-010", quantity="US equipment makers' service personnel at CXMT's DRAM fabs after the BIS rules of 15 January 2025", item="US OEM field service at CXMT, 2025", value="", unit="text", uncertainty_type="qualitative", as_of="2025-02", page_or_figure="p. 1 (summary)",
      quote="starting in mid-February. TrendForce believes that this will impact CXMT’s", quote_en="[American semiconductor equipment providers began withdrawing their personnel from CXMT's DRAM fabs] starting in mid-February. TrendForce believes that this will impact CXMT's [2025-2026 plans pertaining to process technology, wafer input, and production yield rates.]",
      grade="B", derivation="", notes="Was in hbm.pre_cut.US's note as 'TrendForce, one secondary source, search summary'; now captured. CXMT's US-vendor tools (front end and TSV) were already without US field service at 2027Q1 if the withdrawal held."),
 dict(TF, claim_id="RHFE-011", quantity="Reach of the January 2025 BIS rules at CXMT", item="BIS rules' coverage of CXMT's process nodes", value="", unit="text", uncertainty_type="qualitative", as_of="2025-02", page_or_figure="p. 1, heading",
      quote="Export Controls Implemented by BIS Cover All Process Nodes", quote_en="[Export Controls Implemented by BIS Cover All Process Nodes] at CXMT",
      grade="B", derivation="", notes="Heading continues 'at CXMT; American Equipment Providers Have Been Withdrawing Personnel from CXMT's Fabs Since Mid-February'."),
]
TN = dict(source_title="TechNews 科技新報, 長鑫存儲擬將大量 DRAM 產能轉投 HBM3 (relaying MK, Korea), 2026-02-11", url="https://technews.tw/2026/02/11/cxmt-hbm3-race/",
          date="2026-02-11", source_type="trade press (relay of Maeil Business / MK)", provenance="independent", capture_id="C-8a5cb738b83b2beb")
rows += [
 dict(TN, claim_id="RHFE-012", quantity="CXMT DRAM wafers planned for HBM3 in 2026 (MK via TechNews): about 20% of a planned 300k a month", item="CXMT HBM3 wafer allocation plan, 2026",
      value="60000", unit="wafer/month", uncertainty_type="point", as_of="2026 (plan)", page_or_figure="body, paragraph 2",
      quote="其中約 20% 、即約 6 萬片晶圓將投入 HBM3 生產", quote_en="of which about 20%, i.e. about 60,000 wafers, will go to HBM3 production",
      grade="C", derivation="6 萬片 = 60,000 wafers a month; 20% of 30 萬 (300,000).", notes="Same MK figure as Q7-A-045 (PauseHardware relay); not independent. Twice SemiAnalysis's end-2026 30k: the allocation is a plan and a choice, not a tool limit."),
 dict(TN, claim_id="RHFE-013", quantity="DRAM wafers Samsung and SK hynix each put into HBM (MK via TechNews)", item="Samsung, SK hynix HBM DRAM wafers", value="150000", unit="wafer/month", uncertainty_type="point", as_of="2026-02",
      page_or_figure="body, paragraph 3", quote="三星與 SK 海力士投入 HBM 用 DRAM 的晶圓數量，各約在 15 萬片", quote_en="Samsung and SK hynix each put about 150,000 wafers into DRAM for HBM",
      grade="C", derivation="15 萬片 = 150,000 (a month, by context).", notes="Context for the front-end binding check: the leaders run about a quarter of their DRAM wafers (Hana: SK hynix 595k, Samsung 720k a month) into HBM; CXMT's path reaches 13-20% by 2027-28."),
]
w = csv.DictWriter(open(sys.argv[1], "w", newline=""), fieldnames=COLS)
w.writeheader()
for r in rows:
    w.writerow({k: r.get(k, "") for k in COLS})
