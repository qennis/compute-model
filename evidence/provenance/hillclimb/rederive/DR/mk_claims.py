"""Write DR claims.csv (block DR evidence worker, 2026-10-29)."""
import csv, sys

OUT = sys.argv[1]
COLS = ("claim_id,quantity,item,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,"
        "source_type,provenance,grade,derivation,depends_on,verifier_status,verifier_notes,supersedes,notes,corpus_sha256,capture_id").split(",")

NV = {
    "q1fy26cfo": ("5dad71a9bc9535f7f860a25bcbeb6177e312719c7d2125d20f9121cb8824df50",
                  "https://www.sec.gov/Archives/edgar/data/1045810/000104581025000115/q1fy26cfocommentary.htm",
                  "NVIDIA, CFO Commentary on First Quarter Fiscal 2026 Results (EX-99.2)", "2025-05-28"),
    "q1fy26call": ("22cb530f2e7b3ee72c4fa6bd369ffc6dc687b263eef121b4305d5762a48c0c21",
                   "https://s201.q4cdn.com/141608511/files/doc_financials/2026/q1/NVDA-Q1-2026-Earnings-Call-28-May-2025-5_00-PM-ET.pdf",
                   "NVIDIA Q1 FY2026 earnings call, corrected transcript (28 May 2025)", "2025-05-28"),
    "q2fy26q": ("7951e99b75dd8ef4f407c8bc17777b2af400e735224b130eeb8a10431e3d0da3",
                "https://www.sec.gov/Archives/edgar/data/1045810/000104581025000209/nvda-20250727.htm",
                "NVIDIA Corp., Form 10-Q for the quarter ended 27 Jul 2025 (Q2 FY2026)", "2025-08-27"),
    "q2fy26call": ("2db59fe168a6194f55516d873935c7bd22f5b00bca4370c1c9e35135dd8ce67d",
                   "https://s201.q4cdn.com/141608511/files/doc_financials/2026/q2/NVDA-Q2-2026-Earnings-Call-27-August-2025-5_00-PM-ET.pdf",
                   "NVIDIA Q2 FY2026 earnings call, corrected transcript (27 Aug 2025)", "2025-08-27"),
    "q3fy26q": ("029cf0d071b1d2c81c72e66af680a3b2bab2719d0fc81318733e72fed05921bd",
                "https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm",
                "NVIDIA Corp., Form 10-Q for the quarter ended 26 Oct 2025 (Q3 FY2026)", "2025-11-19"),
    "q3fy26call": ("4933728a5e4de598cfc7229f3b2e2f09b33ee0d018d587da9073434fb6f97666",
                   "https://s201.q4cdn.com/141608511/files/doc_financials/2026/q3/NVDA-Q3-2026-Earnings-Call-19-November-2025-5_00-PM-ET.pdf",
                   "NVIDIA Q3 FY2026 earnings call, corrected transcript (19 Nov 2025)", "2025-11-19"),
    "fy26k": ("6e8f3865904b1995cb33bee9656091e49171b6da1fb4482830898e1f76708835",
              "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm",
              "NVIDIA Corp., Form 10-K for the fiscal year ended 25 Jan 2026", "2026-02-25"),
    "q1fy27q": ("5caf7c51193e3407da668fd9de6dfb4fb4ec0654e55375b51b20aefaa223cbf5",
                "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000052/nvda-20260426.htm",
                "NVIDIA Corp., Form 10-Q for the quarter ended 26 Apr 2026 (Q1 FY2027)", "2026-05-20"),
}

rows = []


def nv(cid, key, quantity, item, value, unit, as_of, page, quote, derivation, notes="", low="", high="", stype="company filing (10-Q)"):
    sha, url, title, date = NV[key]
    rows.append(dict(claim_id=cid, quantity=quantity, item=item, value=value, low=low, high=high, unit=unit,
                     uncertainty_type="range" if (low or high) else "point", as_of=as_of, source_title=title, url=url, date=date,
                     page_or_figure=page, quote=quote, source_type=stype, provenance="official", grade="A",
                     derivation=derivation, notes=notes, corpus_sha256=sha))


def web(cid, cap, url, title, date, quantity, item, value, unit, as_of, page, quote, grade, derivation, notes="", low="", high="",
        quote_en="", stype="press (wire relay)", prov="independent"):
    rows.append(dict(claim_id=cid, quantity=quantity, item=item, value=value, low=low, high=high, unit=unit,
                     uncertainty_type="range" if (low or high) else "point", as_of=as_of, source_title=title, url=url, date=date,
                     page_or_figure=page, quote=quote, quote_en=quote_en, source_type=stype, provenance=prov, grade=grade,
                     derivation=derivation, notes=notes, capture_id=cap))


X = "x = nonfab.x_unit_mh100e = 0.30M H100e a quarter"
H20 = ("H20 = 0.15 H100e (296/1,979 dense FP8, the licensed row's basis, RCC-003); H20 unit price about USD 12.7k "
       "(USD 4.6B / Epoch's 362k H20 units in 2025Q1, B9b-013; calendar and fiscal quarters differ by about one month)")

# ---------------- Nvidia filings and calls (grade A) ----------------
nv("RDR-001", "q1fy26cfo", "NVIDIA H20 sales and unshipped H20 revenue, Q1 FY2026 (Feb-Apr 2025), before and at the US licence requirement",
   "NVIDIA H20 to China, Q1 FY2026", "4600", "USD million", "2025-01-27/2025-04-27", "CFO commentary, revenue section (passage #1)",
   "Sales of our H20 products were $4.6 billion for the first quarter of fiscal 2026 prior to the new export licensing requirements. We were unable to ship an additional $2.5 billion of H20 revenue in the first quarter.",
   f"Shipped 4.6B; demand at the quarter's rate 4.6 + 2.5 = 7.1B. {H20}: 4.6B / 12.7k = 0.36M chips x 0.15 = 0.054M H100e = 0.18 x a quarter; "
   f"7.1B -> 0.56M chips = 0.084M H100e = 0.28 x ({X}). An unrationed (by Beijing) licensed-class flow inside the model's fill range "
   "(share_fill 0.1|0.4|0.83) and above the ration range (0.005|0.03|0.15).",
   notes="The flow was ended by the US (9 Apr 2025 licence requirement), not by Beijing; it measures purchases when neither government rations. "
   "Chinese H20 buying in this quarter was also pulled forward ahead of a feared ban (C-396da6c835aef38f ChinaTalk), so it may overstate a steady unrationed rate.",
   stype="company filing (8-K EX-99.2)")
nv("RDR-002", "q1fy26call", "H20 orders NVIDIA had planned for Q2 FY2026 (May-Jul 2025), lost to the US licence requirement",
   "NVIDIA H20 to China, planned Q2 FY2026", "8000", "USD million", "2025-04-28/2025-07-27", "Q&A, CFO answer to V. Arya (passage #23)",
   "amount of orders that we had planned for H20 in Q2, and that was $8 billion.",
   f"8.0B / 12.7k = 0.63M chips x 0.15 = 0.094M H100e = 0.31 x a quarter ({X}; {H20}). The order book Chinese buyers held for one quarter when "
   "neither government restricted the H20.",
   notes="Same figure in the CFO commentary outlook: 'a loss in H20 revenue of approximately $8.0 billion' (5dad71a9 passage #6). Orders, not deliveries.",
   stype="earnings call transcript")
nv("RDR-003", "q2fy26call", "H20 revenue NVIDIA said it could ship in Q3 FY2026 (Aug-Oct 2025) if 'geopolitical issues' receded, after US licences in Aug 2025",
   "NVIDIA H20 to China, Q3 FY2026 potential", "", "USD million", "2025-07-28/2025-10-26", "CFO prepared remarks (passage #5)",
   "If geopolitical issues reside, we should (sic) [could] ship $2 billion to $5 billion in H20 revenue in Q3.",
   f"2-5B / 12.7k = 0.16-0.39M chips x 0.15 = 0.024-0.059M H100e = 0.08-0.20 x a quarter ({X}; {H20}). The flow on offer once the US licensed it; "
   "realised: about USD 50M (RDR-004), i.e. 1-2.5% of it.", low="2000", high="5000",
   notes="Same call: 'While a select number of our China-based customers have received licenses over the past few weeks, we have not shipped any H20 based on those licenses.'",
   stype="earnings call transcript")
nv("RDR-004", "q3fy26call", "H20 revenue realised in Q3 FY2026 (Aug-Oct 2025) under US licences, and NVIDIA's stated reason",
   "NVIDIA H20 to China, Q3 FY2026", "50", "USD million", "2025-07-28/2025-10-26", "CFO prepared remarks (passage #7)",
   "H20 sales were approximately $50 million. Sizable purchase orders never materialized in the quarter due to",
   f"50M / 12.7k = about 3.9k chips x 0.15 = 0.0006M H100e = 0.002 x ({X}; {H20}). Against RDR-003's 2-5B on offer: 1-2.5%. "
   "The ration level under Beijing's 2025 guidance (RDR-020..027), below the model's share_ration low 0.005.",
   notes="The sentence continues 'geopolitical issues and the increasingly competitive market in China' (line break in the transcript). The 10-Q (029cf0d0 #50) gives the same 'approximately $50 million in H20 revenue under those licenses'.",
   stype="earnings call transcript")
nv("RDR-005", "fy26k", "Cumulative H20 revenue under the Aug 2025 US licences, to end FY2026 (25 Jan 2026)",
   "NVIDIA H20 to China under licence, Aug 2025-Jan 2026", "60", "USD million", "2025-08/2026-01-25", "Item 7 / risk factors, export controls (passage #35)",
   "We generated approximately $60 million in H20 revenue under those licenses.",
   "60 - 50 (Q3, RDR-004) = about 10M in Q4 FY2026 (Nov 2025-Jan 2026): about 0.0001 x a quarter. Two quarters of near-zero licensed flow after Beijing's guidance.",
   stype="company filing (10-K)")
nv("RDR-006", "q2fy26q", "NVIDIA's description of PRC government action on its products, as of the 10-Q for the quarter to 27 Jul 2025 (filed 27 Aug 2025)",
   "PRC policy on NVIDIA data-centre products, Aug 2025", "", "", "2025-08-27", "Part II, Item 1A risk factors (passage #90)",
   "The Chinese government has and may continue to encourage customers to purchase from our China-based competitors, or impose restrictions on the sale to certain customers of our products",
   "qualitative: the firm's wording before the September 2025 measures (encourage domestic purchases; restrictions possible). Compare RDR-007 (Nov 2025: 'restricted') and RDR-008 (Feb 2026 onward: 'discouraged').")
nv("RDR-007", "q3fy26q", "NVIDIA's description of PRC government action on its data-centre products, 10-Q for the quarter to 26 Oct 2025 (filed 19 Nov 2025)",
   "PRC policy on NVIDIA data-centre products, Nov 2025", "", "", "2025-11-19", "Part II, Item 1A risk factors (passage #107)",
   "The Chinese government has encouraged customers to purchase from our China-based competitors and restricted customers from purchasing, importing, or using our data center products, including any China-specific product designed to comply with U.S. export controls.",
   "qualitative: the firm itself (grade A for what it states) records that Beijing restricted purchase, import and use of its China-specific compliant data-centre parts (H20, RTX Pro 6000D) by Q3 FY2026.")
nv("RDR-008", "fy26k", "NVIDIA's description of PRC government action on its data-centre products, 10-K for FY2026 (filed 25 Feb 2026)",
   "PRC policy on NVIDIA data-centre products, Feb 2026", "", "", "2026-02-25", "Item 1A risk factors (passage #112)",
   "The Chinese government has encouraged customers to purchase from our China-based competitors and discouraged customers from purchasing, importing, or using our data center products, including any China-specific product designed to comply with U.S. export controls.",
   "qualitative: 'restricted' (RDR-007) becomes 'discouraged' in Feb 2026; the same sentence stands in the 10-Qs for Q1 FY2027 (5caf7c51 #97) and Q2 FY2027 (e3423e1d #100), i.e. through 26 Jul 2026.",
   stype="company filing (10-K)")
nv("RDR-009", "q1fy27q", "Whether any H200 had been sold or imported into China under the Feb 2026 US licences, as of 26 Apr 2026",
   "NVIDIA H200 to China, to Q1 FY2027", "0", "USD million", "2026-02/2026-04-26", "Part I, Item 2 / risk factors (passage #43)",
   "To date, we have not generated any revenue under the H200 licensing program, and do not yet know whether any imports will be allowed into China.",
   "Zero licensed H200 revenue for the first quarter after the US licences (Feb 2026), while Beijing's import block held (RDR-034). Q2 FY2027: under 1% of Data Center revenue (Q6-2-002, Q6-2-010).")
nv("RDR-010", "q1fy27q", "NVIDIA revenue from customers headquartered in China (incl. HK), Q1 FY2027 and Q1 FY2026 (HQ basis)",
   "NVIDIA China (incl. HK) revenue, Q1 FY2027 and Q1 FY2026", "4550", "USD million", "2026-01-26/2026-04-26", "Note: Geographic revenue based upon customer headquarters location (passage #36)",
   "China (including Hong Kong) 4,550 9,659",
   "Q1 FY2027 (Feb-Apr 2026) 4,550; Q1 FY2026 (Feb-Apr 2025) 9,659, of which H20 4,600 (RDR-001). Quarterly series on the HQ basis, from RDR-010..012 and RCC-002: "
   "FY2025 Q1+Q2 9,088 (17,230 - 8,142), Q3 8,142, Q4 7,818 (25,048 - 17,230); FY2026 Q1 9,659, Q2 3,985, Q3 2,973, Q4 3,060 (19,677 - 16,617); FY2027 Q1 4,550, Q2 7,880.",
   notes="HQ basis (adopted Q3 FY2026, prior periods recast). Includes gaming, workstation and networking; a revenue figure, not a unit count. The ~6B a quarter fall from Q1 to Q2-Q4 FY2026 is the H20 flow (US ban, then Beijing's guidance); the FY2027 Q2 rise to 7,880 carries no H20 and under 0.9B of H200 (RCC-002), so it is mostly licence-free cards.")
nv("RDR-011", "q3fy26q", "NVIDIA revenue from customers headquartered in China (incl. HK), Q3 FY2026 and FY2025, and nine-month totals (HQ basis)",
   "NVIDIA China (incl. HK) revenue, Q3 FY2026", "2973", "USD million", "2025-07-28/2025-10-26", "Note: Geographic revenue based upon customer headquarters location (passage #42)",
   "China (including Hong Kong) 2,973 8,142 16,617 17,230",
   "Q3 FY2026 2,973; Q3 FY2025 8,142; nine months FY2026 16,617 and FY2025 17,230. H1 FY2026 = 16,617 - 2,973 = 13,644 (matches RCC-002).")
nv("RDR-012", "fy26k", "NVIDIA revenue from customers headquartered in China (incl. HK), fiscal years 2026, 2025, 2024 (HQ basis)",
   "NVIDIA China (incl. HK) revenue, FY2026", "19677", "USD million", "2025-01-27/2026-01-25", "Note: Segment information, geographic revenue based upon customer headquarters location (passage #246)",
   "China (including Hong Kong) 19,677 25,048 12,330",
   "FY2026 19,677, FY2025 25,048, FY2024 12,330. Q4 FY2026 = 19,677 - 16,617 (RDR-011) = 3,060; Q4 FY2025 = 25,048 - 17,230 = 7,818.",
   stype="company filing (10-K)")

# ---------------- 2025: H20 demand before Beijing's guidance ----------------
web("RDR-020", "C-5e775c5f4d185a41", "https://itiger.com/news/2524949171",
    "Reuters (via Tiger Brokers): Chinese firms place $16 billion in order for new Nvidia chips, the Information reports", "2025-04-02",
    "H20 orders placed by ByteDance, Alibaba, Tencent and others in 2025Q1", "Chinese H20 orders, Jan-Mar 2025", "16000", "USD million",
    "2025-01/2025-03", "headline", "Chinese firms place $16 billion in order for new Nvidia chips, the Information reports", "B",
    f"16B / 12.7k = 1.26M chips x 0.15 = 0.19M H100e ordered in one quarter = 0.63 x ({X}; {H20}). Orders, not deliveries; pulled forward ahead of a feared US ban.",
    notes="Body (Reuters, 2 Apr 2025): 'Chinese companies including ByteDance, Alibaba Group and Tencent Holdings have placed at least $16 billion' (the page carries it in a summary attribute only, so the headline is quoted). The Information, two people with direct knowledge.")
web("RDR-021", "C-61d728c97295a51a", "https://www.businessday.co.za/bd/companies/telecoms-and-technology/2025-07-29-nvidia-orders-300000-h20-chips-for-china-boosting-tsmc-production/",
    "Reuters via BusinessDay: Nvidia orders 300,000 H20 chips for China, boosting TSMC production", "2025-07-29",
    "H20 chips NVIDIA ordered from TSMC after the US reversal (Jul 2025), on Chinese demand", "NVIDIA H20 production order, Jul 2025", "300000", "chips",
    "2025-07", "paragraphs 1 and 4",
    "Nvidia placed orders for 300,000 H20 chipsets with contract manufacturer TSMC last week, two sources said, with one of them adding that strong Chinese demand had led the US firm to change its mind about just relying on its existing stockpile.", "B",
    f"300k x 0.15 = 0.045M H100e = 0.15 x ({X}); plus inventory 600-700k chips (same article) = 0.09-0.105M H100e. Demand stood ready in late July 2025; Beijing's guidance (RDR-022..025) followed within 2-4 weeks and NVIDIA asked suppliers to halt H20 work about 22 Aug 2025.",
    notes="Same article: 'The new orders with Taiwan's TMSC would add to an existing inventory of 600,000 to 700,000 H20 chips'.")

# ---------------- 2025: Beijing's guidance against the H20 ----------------
web("RDR-022", "C-c8f40f354a8f5633", "https://www.thestandard.com.hk/world/article/308768/China-urges-firms-not-to-use-Nvidias-H20-chips-Bloomberg-News-reports",
    "The Standard (HK), relaying Bloomberg: China urges firms not to use Nvidia's H20 chips", "2025-08-12",
    "Beijing's guidance discouraging H20 use (notices to firms), Aug 2025", "PRC window guidance on NVIDIA H20", "", "", "2025-08-12", "paragraph 1",
    "Chinese authorities have urged local companies to avoid using Nvidia's H20 processors, particularly for government-related purposes, Bloomberg News reported on Tuesday, citing people familiar with the matter.", "B",
    "qualitative: date of the switch to discouragement. US reversal 14-15 Jul 2025 (Q5-R1-035) -> CAC summons 31 Jul (Q6-2-025) -> notices by 12 Aug: 2-4 weeks, well under one quarter.",
    notes="Same page: notices sent 'to a range of firms', strongest against government or national-security work.")
web("RDR-023", "C-8278a6c6aa6608e6", "https://www.tbsnews.net/worldbiz/china/china-cautions-tech-firms-over-nvidia-h20-ai-chip-purchases-sources-1211071",
    "The Business Standard, relaying Reuters: China cautions tech firms over Nvidia H20 AI chip purchases: sources", "2025-08-13",
    "Stated basis of Beijing's H20 guidance: domestic alternatives available (Aug 2025)", "PRC rationale for discouraging H20 purchases", "", "", "2025-08-12",
    "paragraph 2", "The Chinese officials asked companies why they needed to buy Nvidia chips when they could purchase from domestic suppliers, the sources.", "B",
    "qualitative: the rationale officials gave firms is that domestic supply could substitute (plus information risk). Same article: 'the companies have not been ordered to stop buying H20 chips' (Reuters' three sources).",
    notes="Reuters, three people familiar. Same article: authorities 'expressed concerns over information risks' and over materials NVIDIA asked firms to submit for US licence review.")
web("RDR-024", "C-8278a6c6aa6608e6", "https://www.tbsnews.net/worldbiz/china/china-cautions-tech-firms-over-nvidia-h20-ai-chip-purchases-sources-1211071",
    "The Business Standard, relaying Reuters: China cautions tech firms over Nvidia H20 AI chip purchases: sources", "2025-08-13",
    "The Information's report that CAC ordered the big three to suspend NVIDIA purchases (Aug 2025)", "PRC CAC directive on NVIDIA purchases", "", "", "2025-07-31/2025-08-12",
    "paragraph 10", "In a separate report, The Information reported that ByteDance, Alibaba and Tencent had been ordered by the CAC in the past two weeks to suspend Nvidia chip purchases altogether, citing data security concerns.", "C",
    "qualitative: the stricter account (suspend altogether), communicated at a CAC meeting with over a dozen firms 'shortly after the Trump administration reversed the export curbs on H20 chips'. Reuters could not confirm; its own sources said no order to stop.",
    notes="Conflicting accounts of strictness (RDR-023 vs RDR-024); both agree on the direction and timing.")
web("RDR-025", "C-8278a6c6aa6608e6", "https://www.tbsnews.net/worldbiz/china/china-cautions-tech-firms-over-nvidia-h20-ai-chip-purchases-sources-1211071",
    "The Business Standard, relaying Reuters: China cautions tech firms over Nvidia H20 AI chip purchases: sources", "2025-08-13",
    "Who states that China's domestic supply is adequate (Aug 2025): NVIDIA's own statement", "NVIDIA statement on China's domestic chip supply", "", "", "2025-08-12",
    "paragraph 6", "\"China has ample supply of domestic chips to meet its needs. It won't and never has relied on American chips for government operations, just like the US government would not rely on chips from China,\" the statement said.", "B",
    "qualitative: the 'domestic supply is adequate' sentence in the 2025 record is NVIDIA's statement (the article attributes 'the statement' to NVIDIA, preceding paragraph), not Beijing's. Beijing's stated grounds were security/information risk and that domestic suppliers exist (RDR-023).",
    notes="Same article ends: US sanctions on chipmaking equipment 'have constrained domestic manufacturers' ability to boost production'.", stype="press (wire relay; firm statement)")
web("RDR-026", "C-4b9932a987c1f182", "https://www.tomshardware.com/tech-industry/china-tells-tech-giants-to-halt-nvidia-h20-orders-after-u-s-officials-addiction-remark-chinese-leaders-call-lutnicks-comments-insulting",
    "Tom's Hardware, relaying the Financial Times: China tells tech giants to halt Nvidia H20 orders after U.S. official's 'addiction' remark", "2025-08-21",
    "Agencies tasked to move buyers off the H20, and the trigger (Lutnick's 15 Jul 2025 remark)", "PRC CAC/NDRC/MIIT action on H20, Aug 2025", "", "", "2025-07-15/2025-08-21",
    "body", "China has directed its regulatory bodies, including the Cyberspace Administration of China (CAC), the National Development and Reform Commission (NDRC), and the Ministry of Industry and Information Technology (MIIT), to find ways to force Chinese tech institutions to move away from buying Nvidia H20 chips.", "B",
    "qualitative: the switch was triggered by a US political signal (the reversal and Lutnick's 'addicted' remark), not by a change in domestic supply; FT reports buyers 'holding off on purchases and reducing their orders'.",
    notes="FT original not opened (paywall); relay quoted. Grade B for the event; the FT's sourcing is anonymous.", stype="trade press (FT relay)")
web("RDR-027", "C-dd0571f08d28fd39", "https://www.thestandard.com.hk/china/article/313764/China-tightens-checks-on-Nvidia-AI-chips-at-major-ports-FT-reports",
    "The Standard (HK), relaying Reuters/FT: China tightens checks on Nvidia AI chips at major ports, FT reports", "2025-10-10",
    "Customs enforcement of the purchase guidance at ports (Oct 2025)", "PRC customs checks on NVIDIA H20 / RTX Pro 6000D", "", "", "2025-09/2025-10-10",
    "paragraph 4", "The newspaper said the inspections targeted Nvidia's H20 and RTX Pro 6000D, designed to adhere to U.S. export controls, initially.", "B",
    "qualitative: guidance became border enforcement within about two months of the notices (RDR-022) and three weeks of the CAC 6000D order (Q6-2-033).",
    notes="Tom's Hardware's account of the same FT report (C-ae23c4295fbc0681): 'ByteDance and Alibaba were reportedly told in mid-September to halt further H20 orders'.")

# ---------------- Dec 2025 - Jan 2026: H200 ----------------
web("RDR-028", "C-5522c258a65ca8dd", "https://stocktwits.com/news-articles/markets/equity/china-to-reportedly-restrict-nvidia-h200-chip-use/cLIruVQREZO",
    "Stocktwits, relaying the Financial Times: China To Reportedly Restrict Nvidia H200 Chip Use", "2025-12-09",
    "Beijing's first response to the US H200 decision (8 Dec 2025)", "PRC response to H200 export approval", "", "", "2025-12-09", "body",
    "Beijing is reportedly preparing to curb domestic access to advanced H200 chips from NVIDIA Inc. (NVDA), even though the U.S. government cleared their export to China.", "C",
    "qualitative: a one-day lag from the US supply signal (Trump's 8 Dec announcement) to a reported Beijing restriction plan; a supply opening met with rationing, not filling.",
    notes="FT original (with buyers to explain why domestic providers cannot meet their needs) not opened; Q6-2-013 (TechTimes, Aug 2026) records the NDRC sign-off requiring that justification.", stype="press (FT relay)")
web("RDR-029", "C-7bfe29a0ffe76d9f", "https://www.silicon.co.uk/cloud/datacenter/china-nvidia-h200-2-628265",
    "Silicon UK, relaying The Information/Reuters: China Tells Companies To Halt Nvidia H200 Orders", "2026-01-08",
    "Beijing's halt to H200 orders pending rules (Jan 2026)", "PRC H200 order halt, Jan 2026", "", "", "2026-01-05/2026-01-08", "body",
    "Chinese officials are seeking to discourage local companies from stockpiling H200 chips ahead of formal rules being put in place, the Information report said.", "C",
    "qualitative: Beijing halted orders four weeks after the US decision; stated aim to prevent stockpiling before rules.",
    notes="Same page: officials 'are expected to require companies go buy domestic AI chips' (sentence truncated in the page).", stype="trade press (relay)")
web("RDR-030", "C-d2573e38c18999a9", "https://www.thestandard.com.hk/innovation/article/321103/China-to-approve-H200-import-as-early-as-this-quarter-Bloomberg",
    "The Standard (HK), relaying Bloomberg: China to approve H200 import as early as this quarter", "2026-01-08",
    "Scope of Beijing's planned H200 approval (commercial use only)", "PRC H200 approval scope, Jan 2026", "", "", "2026-01-08", "paragraph 2",
    "Chinese officials are preparing to allow select commercial uses of H200 artificial intelligence chips, while banning the military, sensitive government agencies, and critical infrastructure from using them, citing security concerns, the report said.", "B",
    "qualitative: the approval is partial by use (security carve-outs), the same day as the reported order halt (RDR-029).",
    notes="Same page: 'ByteDance and Alibaba (9988) have asked Nvidia and intend to order over 200,000 H200 chips, respectively.'")
web("RDR-031", "C-8c1c7b5719b49ee6", "https://the-decoder.com/china-reportedly-tightens-nvidia-h200-restrictions-limits-purchases-to-special-cases/",
    "The Decoder, relaying The Information: China reportedly tightens Nvidia H200 restrictions, limits purchases to special cases", "2026-01-13",
    "Beijing's stated view of foreign chips as a stopgap while domestic makers catch up (Jan 2026)", "PRC rationale for H200 rationing", "", "", "2026-01-13", "body",
    "Officials see access to American chips as a stopgap while domestic manufacturers catch up, according to The Information's sources.", "C",
    "qualitative: rationale = industrial policy with foreign chips as a temporary bridge; same page: 'H200 purchases will only be approved under special circumstances, like for university research labs' (The Information, 13 Jan 2026).",
    notes="Same page: Beijing 'was reportedly considering a quota system that would have required Nvidia buyers to also purchase domestic chips'.", stype="trade press (relay)")
web("RDR-032", "C-cda8977cbbc13707", "https://www.thestandard.com.hk/china/article/321575/Chinas-customs-agents-told-Nvidias-H200-chips-are-not-permitted-sources-say",
    "The Standard (HK), relaying Reuters: China's customs agents told Nvidia's H200 chips are not permitted, sources say", "2026-01-14",
    "Beijing's customs block on H200 and instruction not to buy unless necessary (Jan 2026)", "PRC H200 import block, Jan 2026", "", "", "2026-01-13/2026-01-14",
    "paragraphs 1-2", "Chinese government officials also summoned domestic technology companies to meetings on Tuesday where they were explicitly instructed not to purchase the chips unless necessary, two of the people and a third source said.", "B",
    "qualitative: the ration state as of mid-Jan 2026 ('basically a ban for now' per one source). Same article: 'Beijing de facto blocked those sales from around August' (the H20, 2025).",
    notes="Same article: no reasons given by authorities; unclear whether a formal ban, a bargaining tactic or protection of domestic chipmakers.")
web("RDR-033", "C-cda8977cbbc13707", "https://www.thestandard.com.hk/china/article/321575/Chinas-customs-agents-told-Nvidias-H200-chips-are-not-permitted-sources-say",
    "The Standard (HK), relaying Reuters: China's customs agents told Nvidia's H200 chips are not permitted, sources say", "2026-01-14",
    "Chinese H200 orders against NVIDIA's inventory, and price (Dec 2025)", "Chinese H200 orders, Dec 2025", "2000000", "chips", "2025-12",
    "paragraph 13", "Chinese technology companies have placed orders for more than two million H200 chips priced at around $27,000 each, far exceeding Nvidia's inventory of 700,000 chips, sources said last month.", "B",
    f"2.0M chips x 1.0 H100e (H200 dense FP8 = H100's, Q4-4-018) = 2.0M H100e of orders = 6.7 x a quarter's domestic output ({X}), about 2.4x the US cumulative cap central "
    "(nonfab.licensed.cap 0.85M). Inventory 0.7M = 2.3 x. Latent demand far above the cap: under 'fill' the cap, not demand, binds.",
    notes="At USD 27k, 2M chips = USD 54B. Orders, not deliveries.")
web("RDR-034", "C-d523fa1a56318dcc", "https://www.thestandard.com.hk/innovation/article/322910/China-gives-nod-to-ByteDance-Alibaba-and-Tencent-to-buy-Nvidias-H200-chips-says-sources",
    "The Standard (HK), relaying Reuters: China gives nod to ByteDance, Alibaba and Tencent to buy Nvidia's H200 chips, says sources", "2026-01-28",
    "Beijing's stated trade-off in approving H200 purchases (Jan 2026)", "PRC rationale for conditional H200 approval", "", "", "2026-01-28", "paragraph 9",
    "It was unclear in recent weeks whether Beijing would grant approval, as the government wants to balance meeting surging domestic demand for advanced AI chips and nurturing its domestic semiconductor industry.", "B",
    "qualitative: the approval (more than 400k for three firms, Q6-2-032) is described as balancing unmet domestic demand against industrial policy, i.e. the release responds to demand the domestic supply does not meet. Same article: 'Beijing is prioritizing the needs of major Chinese internet companies'.",
    notes="Approval 7 weeks after the US decision (8 Dec 2025) and two weeks after the customs block (RDR-032).")
web("RDR-035", "C-d523fa1a56318dcc", "https://www.thestandard.com.hk/innovation/article/322910/China-gives-nod-to-ByteDance-Alibaba-and-Tencent-to-buy-Nvidias-H200-chips-says-sources",
    "The Standard (HK), relaying Reuters: China gives nod to ByteDance, Alibaba and Tencent to buy Nvidia's H200 chips, says sources", "2026-01-28",
    "Conditions on Beijing's H200 approvals and their effect on orders (Jan 2026)", "PRC H200 approval conditions", "", "", "2026-01-28", "paragraphs 3-4 and 7",
    "A fifth source said that the licenses were too restrictive, and customers were not yet converting the approvals to purchase orders.", "B",
    "qualitative: an approval did not move purchases at once; conditions (domestic-chip bundling discussed: 'require each H200 purchase to be bundled with a set ratio of domestic chips') were still being set. Delivered H200 to mid-Aug 2026: about 20k (Q6-2-003), i.e. 5% of the 400k approved.",
    notes="Same article: 'Chinese government officials have told domestic technology companies in previous meetings that they should only purchase chips when necessary'.")
web("RDR-036", "C-34a96a6e5419bfab", "https://www.ddaily.co.kr/page/view/2026012408403744132",
    "디지털데일리 (Digital Daily, KR), relaying Bloomberg: 중국, H200 빗장 풀고 '두 마리 토끼' 잡기", "2026-01-24",
    "Korean press reading of the H200 approval as a response to insufficient domestic capacity (Jan 2026)", "PRC H200 approval rationale (analysis)", "", "", "2026-01-23/2026-01-24", "last paragraph",
    "SMIC나 화웨이 등 중국 토종 기업들의 생산 능력이 폭발적인 AI 수요를 감당하기엔 역부족인 상황이라며 이번 승인은 중국 정부가 'AI 굴기'를 위해 현실적인 타협을 한 것으로 분석된다.", "C",
    "qualitative: an analysis (unattributed 'industry'), not a statement by Beijing: domestic capacity (SMIC, Huawei) insufficient for AI demand, so the approval is a pragmatic compromise.",
    quote_en="Industry says the production capacity of Chinese firms such as SMIC and Huawei falls short of exploding AI demand, and the approval is read as the Chinese government's pragmatic compromise for its 'AI rise'.",
    notes="Same article (Bloomberg, 23 Jan 2026): in-principle approval to prepare orders; buyers encouraged to buy a set share of domestic chips (Huawei, Cambricon), ratio not fixed.", stype="trade press (Korean, Bloomberg relay)")
web("RDR-037", "C-ac7b55efd66adb50", "https://www.ctee.com.tw/news/20260130701493-430701",
    "工商時報 (Commercial Times, TW), relaying Reuters: DeepSeek買H200已獲准 傳陸國家發改委確認中", "2026-01-30",
    "Agencies approving H200 purchases and setting conditions (Jan 2026)", "PRC H200 approval process", "", "", "2026-01-30", "paragraph 3",
    "消息人士指稱，中國商務部已全部批准這四家陸企購買H200，但依規定還是要附加一些仍在最後確定的條件。據悉，這些條件將由大陸國家發改委(NDRC)來最後定奪。", "C",
    "qualitative: MOFCOM approval for four firms (ByteDance, Alibaba, Tencent, DeepSeek), conditions set by the NDRC.",
    quote_en="Sources say China's Ministry of Commerce has approved all four mainland firms to buy H200, but conditions still being finalised must be attached; the NDRC is said to decide them.",
    stype="press (zh-TW, Reuters relay)")

# ---------------- Jul 2026: limited release under a compute crunch ----------------
web("RDR-038", "C-f445b6489e6f4331", "https://www.nst.com.my/amp/business/corporate/2026/07/1484039/china-plans-let-top-ai-firms-buy-limited-nvidia-h200-chips",
    "New Straits Times, relaying Reuters/The Information: China plans to let top AI firms buy limited Nvidia H200 chips", "2026-07-08",
    "Beijing's planned H200 allocation (Jul 2026) and the stated context (compute crunch)", "PRC H200 allocation, Jul 2026", "", "chips", "2026-07-08",
    "paragraphs 6-7", "Beijing is still determining the exact number of Nvidia chips to approve, and it could amount to fewer than 200,000 in total, the Information said, adding that was less than half of what the companies requested earlier this year.", "B",
    f"< 200k H200 x 1.0 = < 0.2M H100e in total = < 0.67 x a quarter ({X}), i.e. under a quarter of the US cap central (0.85M). Next sentence: 'The potential shift in China's stance underscores the growing computing capacity crunch'. "
    "First deliveries about 20k by mid-Aug 2026 (Q6-2-003) = 0.067 x.",
    notes="Approval six months after the January order halt and customs block, amid grey-market prices doubling in the six months to June (RTT-010/011). The release is partial: a capped allocation, not the fill state.")
rows[-1].update(low="", high="200000", value="", uncertainty_type="range")
web("RDR-039", "C-cbe7725e447e5e55", "https://aiweekly.co/alerts/beijing-to-cap-h200-approvals-for-alibaba-bytedance-deepseek",
    "AI Weekly: Beijing to cap H200 approvals for Alibaba, ByteDance, DeepSeek", "2026-07-08",
    "Use restriction on the Jul 2026 H200 allocation (training only; inference to domestic chips)", "PRC H200 use restriction, Jul 2026", "", "", "2026-07-08", "summary",
    "H200 approvals are restricted to training on public data only; inference workloads and anything touching sensitive customer data must route through Huawei and other domestic chips.", "C",
    "qualitative: the release targets the use domestic chips cannot serve (frontier training); the article itself flags single-sourcing and 'expected' figures.",
    stype="trade press (aggregator)")
web("RDR-040", "C-57a2bb3eeb6ecb03", "https://startupfortune.com/china-finally-lets-its-ai-giants-buy-nvidias-h200-chip-on-its-own-terms/",
    "Startup Fortune: China finally lets its AI giants buy Nvidia's H200 chip on its own terms (relaying SCMP, Bloomberg, The Information)", "2026-07-09",
    "SCMP's description of the Jul 2026 H200 release as a temporary fix for a training bottleneck", "PRC H200 release rationale (SCMP relay)", "", "", "2026-07-08/2026-07-09", "body",
    "The South China Morning Post, citing a source with knowledge of the matter, described the new approach as a \"middle-ground solution\" meant to \"temporarily ease the training bottleneck\" facing China's AI industry.", "C",
    "qualitative: the only record found that ties a Beijing loosening to a domestic shortfall in so many words (via a source to SCMP). Lag from the shortage signals (H200 orders 2M vs block, Jan 2026; B300 prices doubling Dec 2025-Apr 2026, Q6-3-007) to this release: about two quarters.",
    notes="SCMP original not found. The same page: 'Companies seeking approval reportedly have to explain why a domestic chip won't do the job first.'", stype="blog (aggregator)")

# ---------------- Rented compute ----------------
web("RDR-041", "C-d3242ce4e7e1b4b9", "https://www.irishtimes.com/business/2025/11/27/chinas-tech-giants-take-ai-model-training-offshore-to-tap-nvidia-chips",
    "The Irish Times (Financial Times syndication): China's tech giants take AI model training offshore to tap Nvidia chips", "2025-11-27",
    "Response of offshore (rented) training to the H20 restriction (Apr 2025)", "Chinese offshore training in SE Asia after Apr 2025", "", "", "2025-04/2025-11", "paragraph 3",
    "These people said there had been a steady increase in training in offshore locations after the Trump administration moved in April to restrict sales of the H20, Nvidia's China-only semiconductors.", "B",
    "qualitative, direction only: rented training rose after the April 2025 supply cut; no quantity, no rate. Lag: 'steady increase' over the following months (within 1-3 quarters).",
    notes="FT text (copyright line in page). Same article: leases of data centres 'owned and operated by non-Chinese entities'; DeepSeek trains domestically. Held relays: Q6-1-016, Q6-1-018.")
web("RDR-042", "C-d3242ce4e7e1b4b9", "https://www.irishtimes.com/business/2025/11/27/chinas-tech-giants-take-ai-model-training-offshore-to-tap-nvidia-chips",
    "The Irish Times (Financial Times syndication): China's tech giants take AI model training offshore to tap Nvidia chips", "2025-11-27",
    "Limit on substituting rented offshore compute: data cannot leave China", "Constraint on rented substitution", "", "", "2025-11-27", "paragraph 12",
    "One constraint is that Chinese tech giants are not allowed to move private data out of the country.", "B",
    "qualitative: offshore rental substitutes for training on public data, not for customised training on clients' private data or domestic serving; bounds the rented response to a shortfall.")

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in COLS})
print(len(rows), "claims ->", OUT)
