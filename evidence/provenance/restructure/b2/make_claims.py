"""Claims for lane B2 (replacement_cost price path), written to claims_b2.csv in the claims template's schema and ingested with
python -m pipeline.evidence.ingest (CONVENTIONS section 1). Every quote was located in its evkit capture (named in notes) or, for the
Epoch chip table, in the archived source raw/sources/S-b2d3844e16/payload.csv. Numbers the derivations read are written out in
`quantity` so pipeline.derivations.methods.computed can check them (writes_number)."""
import csv
from pathlib import Path

COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes"]
SD_OVER = ("Silicon Data, H100 Rental Price Over Time (2023-2025): A Complete Market Analysis (C. Li, 21 Dec 2025)",
           "https://www.silicondata.com/blog/h100-rental-price-over-time", "2025-12-21", "C-a0125f21c12993ea")
SD_H200 = ("Silicon Data, H200 vs H100 rental prices May-July 2026", "https://www.silicondata.com/blog/h200-vs-h100-rental-prices-may-july-2026",
           "2026-08-04", "C-bd65c6f347605e46")
SD_B200 = ("Silicon Data, B200 rental price August 2026 update", "https://www.silicondata.com/blog/b200-rental-price-august-2026-update",
           "2026-09-03", "C-d96a51106592eedd")
SD_CRED = ("Silicon Data, B200 and H100 GPU Rental Curves Agree With the Credit Squeeze Argument (S. Hou, 26 Nov 2026)",
           "https://www.silicondata.com/blog/gpu-rental-curves-credit-squeeze-b200-h100", "2026-11-26", "C-736694c42cc88364")
SD_FWD = ("Silicon Data, GPU Rents Have Outrun Their Own Forward Curve for a Year (S. Hou, 1 Dec 2026)",
          "https://www.silicondata.com/blog/gpu-rents-outrun-forward-curve-h100-b200", "2026-12-01", "C-18d75adc06ff15d5")
IEEE = ("IEEE Spectrum, Price Index Could Clarify Opaque GPU Costs for AI (S. K. Moore, 28 May 2025)", "https://spectrum.ieee.org/gpu-prices",
        "2025-05-28", "C-06ccc0fded29e026")
KR36 = ("36Kr, 10个月内租金猛降50%，英伟达H100为何不香了？丨焦点分析 (21 Oct 2024)", "https://www.36kr.com/p/2997410940481158", "2024-10-21",
        "C-9d55bd1af82ec1a2")
CLS = ("财联社 (Cailian Press), H系列算力租金普涨 (16 Apr 2026)", "https://www.cls.cn/detail/2346374", "2026-04-16", "C-cfad6de54b3e7bb9")
FRED = ("FRED, DEXCHUS: China / U.S. Foreign Exchange Rate (yuan per US$), quarterly averages, Board of Governors H.10",
        "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXCHUS&cosd=2024-01-01&coed=2026-09-30&fq=Quarterly&fam=avg", "2026-12-04",
        "C-8d761bbb7069d57b")
EPT = ("Epoch AI, Trends in GPU price-performance (Hobbhahn and Besiroglu, 2022)", "https://epoch.ai/blog/trends-in-gpu-price-performance",
       "2022-06-27", "C-3b2cf6482e4ad17a")
TOMS = ("Tom's Hardware, Nvidia's Jensen Huang says Blackwell GPU to cost $30,000 - $40,000 (Mar 2024)",
        "https://www.tomshardware.com/pc-components/gpus/nvidias-jensen-huang-says-blackwell-gpu-to-cost-dollar30000-dollar40000-later-clarifies-that-pricing-will-vary-as-they-wont-sell-just-the-chip",
        "2024-03-19", "C-4c5c347bd44b178e")
EPC = ("Epoch AI, AI chip sales dataset: chip types", "https://epoch.ai/data/ai_chip_sales_chip_types.csv", "2026-10-15", "")

rows = []


def add(cid, src, quantity, value, low, high, unit, utype, as_of, quote, grade, stype, prov, notes, quote_en="", locator=""):
    title, url, date, cap = src
    rows.append(dict(claim_id=cid, quantity=quantity, item="AI accelerator price (replacement_cost, lane B2)", value=value, low=low,
                     high=high, unit=unit, uncertainty_type=utype, as_of=as_of, source_title=title, url=url, date=date,
                     page_or_figure=locator, quote=quote, quote_en=quote_en, source_type=stype, provenance=prov, grade=grade,
                     derivation="", depends_on="", verifier_status="unverified", verifier_notes="", supersedes="",
                     notes=(notes + (f" evkit capture {cap}" if cap else "")).strip()))


# --- West rental path: Silicon Data -------------------------------------------------------------------------------------------
add("RC-001", SD_OVER, "H100 rental price by provider tier, 2024-01 to 2024-05, USD per GPU-hour: hyperscaler only, monthly averages "
    "7.37-8.24 (median 7.92); no marketplace or neocloud series yet in Silicon Data's data", 7.92, 7.37, 8.24, "USD/hour", "range",
    "2024-01 to 2024-05", "Still Hyperscaler-only; the monthly average range widens and reaches the low $8s.", "B", "company research note",
    "third-party commercial", "Index publisher's own history table (section 1). Hyperscaler list rates; specialist-provider prices for "
    "this period are not in the table.", locator="section 1, timeline table")
add("RC-002", SD_OVER, "H100 rental price by provider tier, 2024-06 to 2024-12, USD per GPU-hour: marketplace 2.50-3.19 (median 2.58), "
    "neocloud 2.74-3.01 (median 2.99), hyperscaler 8.98-9.39 (median 9.34)", 2.58, 2.50, 3.19, "USD/hour", "range", "2024-06 to 2024-12",
    "A clear tiering appears: Hyperscaler ~$9+, Marketplace/Neocloud ~$2.5–$3.0.", "B", "company research note", "third-party commercial",
    "value/low/high are the marketplace tier (median, low, high). Marketplace series starts 2024-06, neocloud 2024-07.",
    locator="section 1, timeline table")
add("RC-003", SD_OVER, "H100 rental price by provider tier, 2025-01 to 2025-05, USD per GPU-hour: marketplace 2.27-2.46 (median 2.29), "
    "neocloud 3.00-4.19 (median 3.50), hyperscaler 8.73-9.30 (median 8.96)", 2.29, 2.27, 2.46, "USD/hour", "range", "2025-01 to 2025-05",
    "Marketplace continues lower (~$2.3). Neocloud shows a wider spread (up to ~$4.19). Hyperscaler remains near ~$9.", "B",
    "company research note", "third-party commercial", "value/low/high are the marketplace tier.", locator="section 1, timeline table")
add("RC-004", SD_OVER, "H100 rental price by provider tier, 2025-07 to 2025-12, USD per GPU-hour: marketplace 1.92-2.00 (median 1.95), "
    "neocloud 3.01-3.40 (median 3.33), hyperscaler 6.20-6.64 (median 6.26)", 1.95, 1.92, 2.00, "USD/hour", "range", "2025-07 to 2025-12",
    "Post-shift stabilization: Marketplace clusters near ~$2, Neocloud near ~$3.3, Hyperscaler near ~$6.3.", "B", "company research note",
    "third-party commercial", "value/low/high are the marketplace tier.", locator="section 1, timeline table")
add("RC-005", IEEE, "Silicon Data H100 rental index (SDH100RT) around DeepSeek's debut, Jan-Feb 2025: 2.50 at the debut, 2.40-2.60 in "
    "the months before, 2.30 for much of February; USD per GPU-hour", 2.50, 2.30, 2.60, "USD/hour", "range", "2024-11 to 2025-02",
    "On DeepSeek’s debut, the H100 price went up mildly to $2.50 per hour, but that was still in the $2.40 per hour to $2.60 per hour "
    "range from the months before.", "B", "magazine", "independent", "Relays Silicon Data's index (C. Li quoted).")
add("RC-006", SD_H200, "Silicon Data H100 Neo-Cloud rental index, May-July 2026: 2.57 (4 May), 2.73 (end May), series high 2.79 "
    "(5 June), 2.75 (27 July); USD per GPU-hour", 2.75, 2.57, 2.79, "USD/hour", "range", "2026-05-04 to 2026-07-27",
    "$2.57 on May 4, $2.73 by the end of May, and $2.75 on July 27 after a June round trip.", "B", "company research note",
    "third-party commercial", "Series high: 'The H100 ran to its series high of $2.79 on June 5'.")
add("RC-007", SD_B200, "Silicon Data B200 rental index (SDB200RT), 2026: 5.62 entering September, up 27.6% year to date (implies about "
    "5.62/1.276 = 4.40 on 1 Jan 2026); June range 5.26-5.45; July 5.62-6.01; August 5.58-5.69; USD per GPU-hour", 5.62, 5.26, 6.01,
    "USD/hour", "range", "2026-01-01 to 2026-09-01", "entered September at 5.62 dollars per GPU-hour, up 27.6% year to date", "B",
    "company research note", "third-party commercial", "June: 'June ran between 5.26 and 5.45 and ended the month at 5.36'.")
add("RC-008", SD_B200, "Silicon Data B200 term structure on 7 Sep 2026, USD per GPU-hour: spot 5.69; term rates 5.73 (3 months), 5.64 "
    "(6 months), 5.39 (12 months); term-implied forward 5.68 (3 months out), 5.41 (6 months), 5.03 (12 months, i.e. about Sep 2027)",
    5.03, 5.03, 5.69, "USD/hour", "range", "2026-09-07",
    "The term-implied forward rate, the market's price for a B200-hour at a future date rather than a contract running to it, was 5.68 "
    "three months out, 5.41 at six months, and 5.03 at twelve.", "B", "company research note", "third-party commercial",
    "A forward implied by Silicon Data's term curve, not a traded price; the later note (RC-011) shows the curve ran below realised "
    "rents for a year.")
add("RC-009", SD_CRED, "Silicon Data rental curves on 24 Nov 2026, USD per GPU-hour: B200 spot (index) 6.94, 12-month 6.44, 24-month "
    "5.68; H100 spot (index) 3.10, 12-month 2.81, 24-month 2.74; on 29 May 2026: B200 spot 5.41, 12-month 5.28, 24-month 4.99; H100 "
    "spot 2.67, 12-month 2.30, 24-month 2.34", 6.94, 5.68, 6.94, "USD/hour", "range", "2026-05-29 and 2026-11-24",
    "The SD B200 rental index was $6.94/hr on Nov 24, up 28% since late May.", "B", "company research note", "third-party commercial",
    "Term rates from the note's table (B200 24-month 4.99 -> 5.68; H100 spot 2.67 -> 3.10). value = B200 spot; low/high = B200 curve.")
add("RC-010", SD_CRED, "B300 spot rental rate on Silicon Data's curves, Nov 2026: 7.58 USD per GPU-hour", 7.58, "", "", "USD/hour",
    "point", "2026-11-24", "B300 spot rates are already at $7.58/hr on our curves.", "B", "company research note", "third-party commercial", "")
add("RC-011", SD_FWD, "Silicon Data rental indices and forward curve, Nov 2025 to Nov 2026, USD per GPU-hour: H100 index 3.08 and B200 "
    "index 7.21 on 29 Nov 2026 (each up 57% in a year); H100 spot 1.96 in late Nov 2025 with a 12-month forward of 1.58; B200 forward "
    "for Nov 2026 was 3.91; the Nov 2026 curve implies about 2.60 for H100 in Nov 2027; the H100 index came in above the curve in 64 of 68 "
    "comparisons, by a median of 17%", 3.08, 1.96, 3.08, "USD/hour", "range", "2025-11-28 to 2026-11-29",
    "Rents rose instead of falling. The H100 and B200 rental indices are each up 57% over the past year, to $3.08 and $7.21 per GPU-hour.",
    "B", "company research note", "third-party commercial",
    "Forward for Nov 2027: 'Read as forwards, the H100 curve implies about $2.60 for the single month of November 2027, 16% below today'.")
# --- China rental path ------------------------------------------------------------------------------------------------------
add("RC-020", KR36, "H100 rent in China, 8-GPU node per month: 120,000-180,000 yuan at the start of 2024, 75,000 yuan by Oct 2024 (the "
    "article writes 一张卡 but the figure is the 8-card node's monthly rent it describes)", 75000, 75000, 180000, "CNY/month", "range",
    "2024-01 to 2024-10", "一张卡年初的市场报价在12-18万/月之间浮动，如今降到7.5万", "C", "news", "independent",
    "Unit read as per 8-GPU node per month: the same sentence says H100s are rented as 8-card nodes, and 75,000 yuan a month per card "
    "would be about 100 yuan per card-hour, far above every other China quote (Q4-3-028: 14.9 yuan per card-hour in Oct 2026).",
    quote_en="Per unit, the start-of-year market quote ranged between 120,000 and 180,000 a month; it has now fallen to 75,000.")
add("RC-021", CLS, "H100 rent in China, 8-GPU server per month, as told to Cailian Press in Apr 2026: normal rent 50,000-60,000 yuan, "
    "lowest 40,000-50,000 yuan (late 2025), now about 80,000-90,000 yuan including the cabinet; most H100 rents recently a little over "
    "80,000 yuan; rents up 20-30% from Oct 2025 to Apr 2026", 55000, 40000, 90000, "CNY/month", "range", "2025-10 to 2026-04",
    "正常的租赁价是五六万，最低的时候都到四五万了，现在加上机柜以后大概八、九万。", "C", "news", "independent",
    "Industry sources quoted by a financial wire. The 50-60k and 40-50k levels may exclude the cabinet (rack, power), which would make "
    "them lower than a full rental; used only for the low end of a lower bound.",
    quote_en="The normal rent is 50-60 thousand; at its lowest it reached 40-50 thousand; now, including the cabinet, it is about 80-90 thousand.")
add("RC-022", CLS, "Purchase price in China of an 8-GPU H200 server bought in Feb 2025: 2,450,000 yuan; worth close to 3,000,000 yuan "
    "in Apr 2026", 2450000, 2450000, 3000000, "CNY", "point", "2025-02", "一台在2025年2月以245万采购的H200，用了一年多后，目前价值接近300万。",
    "C", "news", "independent", "Read as an 8-GPU server (the unit China's market quotes; a single H200 card is about $27k, RDR-033).",
    quote_en="An H200 bought in Feb 2025 for 2.45 million, after a little over a year of use, is now worth close to 3 million.")
add("RC-023", FRED, "Yuan per US dollar, quarterly averages (Fed H.10 via FRED DEXCHUS): 2024Q1 7.1885, 2024Q2 7.2410, 2024Q3 7.1641, "
    "2024Q4 7.1896, 2025Q1 7.2728, 2025Q2 7.2331, 2025Q3 7.1570, 2025Q4 7.0889, 2026Q1 6.9218, 2026Q2 6.8048, 2026Q3 6.7406",
    6.7406, 6.7406, 7.2728, "CNY/USD", "range", "2024Q1 to 2026Q3", "observation_date,DEXCHUS\n2024-01-01,7.1885", "A", "statistical series", "official",
    "Quarterly averages of daily noon buying rates; every quarter's line is in the capture.")
add("RC-024", EPT, "GPU price-performance (FLOP/s per dollar) doubling time: 2.46 years (95% CI 2.24-2.72) over 470 GPUs 2006-2021; "
    "ML GPUs 2.07 years (1.54-3.13); top GPUs 2.95 years (2.54-3.52). Annual fall in price per unit of compute: 1-2^(-1/2.46) = 0.245; "
    "1-2^(-1/2.07) = 0.285; 1-2^(-1/2.95) = 0.209", 2.46, 2.07, 2.95, "year", "range", "2006-2021",
    "We find that a linear regression through all of our data shows a doubling time of 2.46 years (95% CI: 2.24 to 2.72 years).", "B",
    "research note", "independent", "Hardware list prices at release, not rents; used only for the decline of price per H100e after the "
    "evidence window (2027Q4).")
add("RC-025", TOMS, "Purchase price of an Nvidia Blackwell (B200) GPU per Jensen Huang (CNBC, Mar 2024): 30,000-40,000 USD; partners "
    "sold H100 for 30,000-40,000 USD in 2023 at the peak", 35000, 30000, 40000, "USD", "range", "2024-03",
    "Nvidia plans to sell its Blackwell GPU for AI and HPC workloads for $30,000 to $40,000.", "B", "news", "independent",
    "H100 2023: 'Nvidia's partners used to sell H100 for $30,000 to $40,000 last year when demand for these accelerators was at its peak'.")
# --- Epoch chip table: cost per chip and H100e (archived source S-b2d3844e16) ----------------------------------------------------
for cid, name, line, cost, h in [
        ("RC-030", "H100", "H100,NVIDIA H100 SXM5 80GB,Nvidia,,700,989400000000000,1979000000000000,,80000000000,3350000000000,1.0,25000.0", 25000, "1.0"),
        ("RC-031", "H200", "H200,NVIDIA H200 SXM,Nvidia,,700,989500000000000,1979000000000000,,141000000000,4800000000000,1.0,25000.0", 25000, "1.0"),
        ("RC-032", "B200 (GB200)", "186000000000,8000000000000,2.526528549772612,37000.0", 37000, "2.527"),
        ("RC-033", "B300 (GB300)", "287500000000,8000000000000,2.526528549772612,43000.0", 43000, "2.527"),
        ("RC-034", "Ascend 910C", "128000000000,3200000000000,0.7599797877716018,20000.0", 20000, "0.76")]:
    add(cid, EPC, f"Epoch chip table: approximate cost per chip of {name}, {cost:,} USD; H100e per chip {h} (8-bit dense OP/s / 1979e12); "
        f"cost per H100e {cost / float(h):,.0f} USD", cost, "", "", "USD", "point", "table as of 2026-10-15", line, "B", "dataset",
        "independent", "Epoch's 'Cost per chip (approx.)' column (an estimate; for B200/B300 it uses GB200/GB300 system prices per GPU).",
        locator="payload.csv row " + name)

with open(Path(__file__).with_name("claims_b2.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "claims")
