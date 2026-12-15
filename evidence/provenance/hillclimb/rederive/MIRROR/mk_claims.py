"""Block MIRROR: write claims.csv (numbers from out/*.csv written by mirror.py and tools_contrast.py).
Run: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/MIRROR/mk_claims.py (cwd = repo root)"""
import csv
from pathlib import Path

HERE = Path.cwd() / "docs" / "hillclimb" / "rederive" / "MIRROR"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "corpus_sha256", "capture_id"]
CN = ("China customs (GACC) monthly imports by origin, 8-digit, all four 8486.90 lines (84869010, 84869020, 84869091, 84869099): "
      "UN Comtrade tariff-line 2019-01..2024-12 and GACC portal 2025-01..2026-09, spliced in "
      "trade_data/clean_v2/china_monthly_spliced.parquet (docs/hillclimb/readings/TR.md)")
CEN = ("US Census Bureau, US exports by Schedule B 10-digit to China and Hong Kong, monthly 2019-01..2026-08, "
       "trade_data/clean_v2/census_us_v2.parquet (docs/hillclimb/readings/TR.md)")
WINS = ("Windows (yyyymm, sums annualised to USD m a year): B19 = 2019-01..2019-12 (before the 2020-22 stockpiling); B = 2021-10..2022-09 "
        "(the 12 months before the US rule of 7 Oct 2022, inside the stockpiling); P1 = 2022-10..2023-09; P2 = 2023-10..2024-11 "
        "(US rule of 17 Oct 2023; after JP 23 Jul and NL 1 Sep 2023); P3 = 2024-12..2025-11 (US rule of 2 Dec 2024); P4 = 2025-12..2026-08.")
GQ_US = '"202512","84869099","品目8486所列设备用未列名零件及附件","502","美国","82714","千克","0","?","51,618,418",'
GQ_US_EN = "2025-12, HS 84869099 (parts and accessories n.e.s. of heading 8486 machines), origin United States: 82,714 kg, USD 51,618,418"
GQ_KR = '"202512","84869099","品目8486所列设备用未列名零件及附件","133","韩国","421462","千克","0","?","104,793,120",'
GQ_KR_EN = "2025-12, HS 84869099 (parts and accessories n.e.s. of heading 8486 machines), origin Korea: 421,462 kg, USD 104,793,120"
GQ_FILE = "Quote: one raw GACC record (raw/trade_v2/gacc/gacc_Q11_imp_narrow_A_items1-2_17-22_2025_10-12.csv)."
SCR = "Script docs/hillclimb/rederive/MIRROR/mirror.py; tables in docs/hillclimb/rederive/MIRROR/out/."
CT = "UN Comtrade public preview API, reporter 842 (USA), flow X, HS 848690, annual, every partner"


def row(**k):
    r = {c: "" for c in COLS}
    r.update({"uncertainty_type": "range of values", "source_type": "official statistics", "provenance": "official", "grade": "A",
              "verifier_status": "unverified", "date": "2026-10"})
    r.update(k)
    return r


rows = [
    row(claim_id="RMIRROR-001",
        quantity="China's imports of US-origin SME parts (HS 8486.90) after the US rules, as a share of a counterfactual that grows the pre-rule US-origin flow at the rate of Japanese-origin parts (uncontrolled for spares of installed tools)",
        item="China imports, HS 848690*, origin USA, against a Japan-origin benchmark", value="0.29", low="0.23", high="0.35",
        unit="ratio of actual to counterfactual US-origin flow", as_of="2019-01..2026-08", source_title=CN, url="local:raw/trade_v2/gacc",
        page_or_figure="flow M, freq M, hs_code 848690*, partner USA and JPN, China (re-imports) left out, value_usd summed by window",
        quote=GQ_US, quote_en=GQ_US_EN,
        derivation=(WINS + " US-origin 8486.90, USD m a year: B19 1,546.7; B 2,668.0; P1 1,162.3; P2 1,422.6; P3 808.8; P4 638.0. "
                    "Japan-origin: 1,047.2; 1,410.8; 1,077.6; 1,231.5; 1,576.6; 1,479.8. All origins: 4,362.0; 6,517.7; 4,227.2; 4,963.4; 5,619.2; 5,304.3. "
                    "Counterfactual = US(base) x JP(post)/JP(base). B19 base: P3 2,328.6 -> 808.8/2,328.6 = 0.347; P4 2,185.6 -> 638.0/2,185.6 = 0.292. "
                    "B base: P3 2,981.5 -> 0.271; P4 2,798.5 -> 0.228. value = B19->P4 0.29, low = B->P4 0.23, high = B19->P3 0.35. "
                    "Share benchmark (US share of all origins held at base): 0.29-0.41 for P3-P4. P1-P2 (before the Dec 2024 rule): 0.57-0.78. "
                    "US share of all origins: B19 0.355, B 0.409, P1 0.275, P2 0.287, P3 0.144, P4 0.120. " + SCR + " " + GQ_FILE),
        depends_on="RSC-016",
        notes=("Origin basis: US-made parts consigned from a third country still count as US. The line mixes controlled and uncontrolled parts; "
               "the fall is the bite of the rules plus demand shifts (domestic substitution, a falling US share of new tools), so the ratio bounds "
               "the flow that kept coming, it is not the binding share of a denial.")),
    row(claim_id="RMIRROR-002",
        quantity="Share of China's US-origin SME-parts imports (HS 8486.90) not booked by the US as exports to China (consigned through third countries), before and after the US rules",
        item="HS 8486.90, US origin: China imports vs US exports to China", value="0.37", low="0.34", high="0.58",
        unit="share of US-origin imports (indirect = M - 1.05 X)", as_of="2019-01..2026-08",
        source_title=CN + "; " + CEN, url="",
        page_or_figure="China: flow M, partner USA, hs 848690*; Census: flow X, hs 8486900000, partner CHN (and HKG)",
        derivation=(WINS + " China's US-origin imports M and US exports to China X (Census), USD m a year: B19 1,546.7 / 492.3; B 2,668.0 / 1,128.2; "
                    "P1 1,162.3 / 731.3; P2 1,422.6 / 574.0; P3 808.8 / 401.3; P4 638.0 / 385.4. Indirect = M - 1.05 X (5% for CIF over FOB): "
                    "B19 1,029.8 (0.666 of M); B 1,483.4 (0.556); P1 394.4 (0.339); P2 819.9 (0.576); P3 387.4 (0.479); P4 233.4 (0.366). "
                    "value = P4, low = P1, high = P2 (post-rule windows); before the rules 0.56-0.67. US exports to Hong Kong 11-17 a year throughout. "
                    "Against the Japan-origin benchmark (RMIRROR-001) the indirect flow is 1,160-1,320 a year below its counterfactual in P3-P4: "
                    "the third-country channel shrank more than the direct one. " + SCR),
        depends_on="RMIRROR-001",
        notes=("Timing (booking month) differences wash out over 12-month windows. The indirect flow before the rules is mostly US-made parts "
               "shipped from the OEMs' and distributors' regional stock (Singapore, Korea, Taiwan, Japan); if controlled parts were being "
               "transshipped to evade the rules, this share would have risen after them. It fell.")),
    row(claim_id="RMIRROR-003",
        quantity="Share of the lost US-origin SME-parts flow into China (HS 8486.90) that reappears as parts of other origins (re-origination at hubs or elsewhere), beyond the Japan-origin benchmark",
        item="HS 8486.90 China imports by origin: hub and other-origin excess over the US-origin shortfall", value="0.05", low="-0.02", high="0.31",
        unit="share of the lost US-origin flow", as_of="2019-01..2026-08", source_title=CN, url="local:raw/trade_v2/gacc",
        page_or_figure="flow M, freq M, hs_code 848690*, all partners, grouped",
        quote=GQ_KR, quote_en=GQ_KR_EN,
        derivation=(WINS + " Lost US-origin flow = counterfactual (RMIRROR-001) - actual: B19 base P3 1,519.8, P4 1,547.6; B base P3 2,172.7, P4 2,160.5 USD m a year. "
                    "Hubs (KOR, TWN, SGP, MYS), USD m a year: B19 1,580.1; B 2,001.7; P3 2,511.1; P4 2,196.6. Excess over the Japan-origin growth: "
                    "B19->P3 +132.2 (0.087 of the lost flow), B19->P4 -36.1 (-0.023), B->P3 +274.0 (0.126), B->P4 +97.0 (0.045). "
                    "Every origin other than US, JP, NL (hubs plus AUT, DEU, VNM and the rest): excess B19->P3 415.6 (0.273), B19->P4 485.5 (0.314), "
                    "B->P3 382.4 (0.176), B->P4 454.3 (0.210). value = hubs B->P4 0.045 (rounded 0.05); low = hubs B19->P4 -0.023; high = all other origins B19->P4 0.314. "
                    "Korea alone: 920.6 (B19) -> 1,407.8 (P4), Japan-benchmark excess +107; Korean exports to China (Comtrade) match China's Korean-origin record "
                    "(ratio 0.92-1.04 after the rules). Austria 4.9 -> 286.6 and Czechia 0.2 -> 80.7 (2026 Jan-Sep) are the fastest growers. " + SCR + " " + GQ_FILE),
        depends_on="RMIRROR-001",
        notes=("Upper bound in the high: it counts all growth of every non-US, non-JP, non-NL origin beyond Japan's as substitution for US parts, "
               "although Korean, Austrian and German toolmakers' own installed bases grew too. Which firms' plants ship these parts is not in "
               "customs data.")),
    row(claim_id="RMIRROR-004",
        quantity="US-reported exports of SME parts (HS 848690) to China, 2021, and China's share of US world exports of the heading",
        item="US exports HS 848690 to China (partner 156), 2021", value="1087.4", low="", high="", unit="USD m (FOB)",
        uncertainty_type="point", as_of="2021", source_title=CT + ", 2021", url="https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=842&period=2021&cmdCode=848690&flowCode=X",
        page_or_figure="data[20] record with partnerCode 156 (China), reporterCode 842, flowCode X, cmdCode 848690, customsCode C00, motCode 0",
        quote="$.data[20].primaryValue: 1087440244.0",
        derivation=("1,087,440,244 USD = 1,087.4 USD m. World (partnerCode 0) 7,303,564,287 -> China share 0.149. Same capture, USD m: Korea 1,654.0 (0.226), "
                    "Taiwan (490) 1,138.4 (0.156), Singapore 866.2 (0.119), Malaysia 140.1 (0.019), Hong Kong 16.2 (0.002). " + SCR),
        capture_id="C-39fa05b551ebf395"),
    row(claim_id="RMIRROR-005",
        quantity="US-reported exports of SME parts (HS 848690) to China, 2025, and China's share of US world exports of the heading",
        item="US exports HS 848690 to China (partner 156), 2025", value="406.7", low="", high="", unit="USD m (FOB)",
        uncertainty_type="point", as_of="2025", source_title=CT + ", 2025", url="https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=842&period=2025&cmdCode=848690&flowCode=X",
        page_or_figure="data[17] record with partnerCode 156 (China), reporterCode 842, flowCode X, cmdCode 848690, customsCode C00, motCode 0",
        quote="$.data[17].primaryValue: 406705255.0",
        derivation=("406,705,255 USD = 406.7 USD m. World (partnerCode 0) 7,081,657,475 -> China share 0.057 (0.149 in 2021, RMIRROR-004). Same capture, USD m: "
                    "Korea 1,336.1 (0.189), Taiwan 1,035.1 (0.146), Singapore 789.4 (0.111), Malaysia 855.0 (0.121), Hong Kong 13.3 (0.002). "
                    "US exports to the hubs other than Malaysia fell or held from 2021 to 2025 while exports to China fell 0.63. " + SCR),
        depends_on="RMIRROR-004", capture_id="C-7414fc1b2e054e90"),
    row(claim_id="RMIRROR-006",
        quantity="US-reported exports of SME parts (HS 848690) to Malaysia, 2025",
        item="US exports HS 848690 to Malaysia (partner 458), 2025", value="855.0", low="", high="", unit="USD m (FOB)",
        uncertainty_type="point", as_of="2025", source_title=CT + ", 2025", url="https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=842&period=2025&cmdCode=848690&flowCode=X",
        page_or_figure="data[58] record with partnerCode 458 (Malaysia), reporterCode 842, flowCode X, cmdCode 848690, customsCode C00, motCode 0",
        quote="$.data[58].primaryValue: 854999593.0",
        derivation=("854,999,593 USD = 855.0 USD m, against 140.1 in 2021 (RMIRROR-004 capture): 6.1x. Over the same years China's imports of Malaysian-origin "
                    "tools (8486.20, china_monthly_spliced.parquet) rose from 402 to 3,452 USD m, and of Malaysian-origin parts (8486.90) from 100 to 216. " + SCR),
        depends_on="RMIRROR-004",
        notes="US parts into Malaysia feed tool assembly there (Malaysian-origin tools into China), not a parts flow to China: Malaysian-origin parts into China stay small.",
        capture_id="C-7414fc1b2e054e90"),
    row(claim_id="RMIRROR-007",
        quantity="US-origin SME parts (HS 8486.90) reaching China through third countries in the run-up to the US rule of 17 Oct 2023 (effective 17 Nov 2023)",
        item="HS 8486.90, US origin, indirect flow (China M - 1.05 x US X to China), 2023Q3-Q4", value="736", low="", high="",
        unit="USD m over two quarters", uncertainty_type="point", as_of="2023-07..2023-12", source_title=CN + "; " + CEN, url="",
        page_or_figure="monthly, China flow M partner USA hs 848690*; Census flow X hs 8486900000 partner CHN",
        derivation=("Quarterly, USD m (China US-origin M / US X to China / indirect): 2023Q1 190.6 / 200.1 / -19.5; Q2 231.4 / 171.5 / 51.4; "
                    "Q3 444.4 / 138.7 / 298.8; Q4 581.9 / 137.8 / 437.2; 2024Q1 278.4 / 138.0 / 133.6. value = 298.8 + 437.2 = 736.0. "
                    "Monthly China US-origin: Jun 2023 111.1, Jul 153.5, Aug 137.9, Sep 153.0, Oct 188.6, Nov 298.1, Dec 95.1; US direct exports 40-56 a month "
                    "except Jun 2023 86.7. " + SCR),
        notes=("Shows the capacity of the third-country channel when buyers want more US-origin parts before a rule: the surge came entirely "
               "outside US direct exports to China, then stopped in the month after the rule took effect.")),
    row(claim_id="RMIRROR-008",
        quantity="US-origin, Japanese-origin and hub-origin SME parts into China (HS 8486.90) and US direct exports to China, six months after each control date against the six months before",
        item="HS 8486.90 episode ratios (6 months after / 6 before)", value="0.80", low="0.39", high="1.07",
        unit="ratio of monthly means", as_of="2022-04..2025-05", source_title=CN + "; " + CEN, url="",
        page_or_figure="monthly means; 'after' starts in the rule's month",
        derivation=("China US-origin / China JP-origin / China hub-origin (KOR, TWN, SGP, MYS) / China all origins / US X to China: "
                    "US 7 Oct 2022 (from 2022-10): 0.39 / 0.85 / 0.86 / 0.67 / 0.73; US 17 Oct 2023 (from 2023-11): 1.07 / 1.16 / 1.02 / 1.06 / 0.93; "
                    "US 2 Dec 2024 (from 2024-12): 0.80 / 1.08 / 1.13 / 1.03 / 0.71. value = Dec 2024 US-origin, low = Oct 2022, high = Oct 2023 "
                    "(the Oct 2023 'before' window holds the pre-rule surge, RMIRROR-007). " + SCR),
        depends_on="RMIRROR-007",
        notes="The Dec 2024 rule (parts and components, new FDP rules) cut US direct exports to China by 0.29 and US-origin arrivals by 0.20, while hubs rose 0.13, about Japan's 0.08 plus noise."),
    row(claim_id="RMIRROR-009",
        quantity="Share of China's US-origin fab-tool imports (HS 8486.20) not booked by the US as exports to China, before and after the US rules (contrast with parts)",
        item="HS 8486.20, US origin: China imports vs US exports to China", value="0.58", low="0.10", high="0.58",
        unit="share of US-origin imports (indirect = M - 1.05 X)", as_of="2019-01..2026-08", source_title=CN.replace("8486.90 lines (84869010, 84869020, 84869091, 84869099)", "8486.20 lines") + "; " + CEN,
        url="", page_or_figure="China flow M partner USA hs 848620*; Census flow X hs 848620* partner CHN",
        derivation=(WINS + " US-origin 8486.20, China M / US X to China, USD m a year: B19 2,298.3 / 2,982.7 (indirect share -0.36); B 3,238.3 / 4,673.1 (-0.52); "
                    "P1 2,468.8 / 2,964.8 (-0.26); P2 3,231.1 / 3,868.7 (-0.26); P3 2,290.6 / 1,956.6 (+0.10); P4 1,496.9 / 593.7 (+0.58). "
                    "value = high = P4, low = P3. Script docs/hillclimb/rederive/MIRROR/tools_contrast.py; out/tools_vs_parts_transit.csv."),
        notes=("Before the Dec 2024 rule the US booked more tool exports to China than China recorded as US-origin (tools of US firms finished "
               "abroad, or timing); after it China records 2.5 times what the US books. For tools, the third-country channel grew after a rule; "
               "for parts (RMIRROR-002) it did not.")),
    row(claim_id="RMIRROR-010",
        quantity="China's imports of US-origin goods in lines neighbouring 8486.90 that could carry misdeclared SME parts, 2019 against Dec 2025-Aug 2026",
        item="China imports, origin USA: 8481.80, 8504.40, 9026.10, 8543.70, 9031.49, 9032.89, 8414.10", value="525", low="0", high="525",
        unit="USD m a year (sum of the rises)", as_of="2019-01..2026-08", source_title=CN.replace("all four 8486.90 lines (84869010, 84869020, 84869091, 84869099)", "families 848180, 850440, 902610, 854370, 903149, 903289, 841410"),
        url="", page_or_figure="flow M, partner USA, by family, windows B19 and P4",
        derivation=(WINS + " US-origin, USD m a year, B19 -> P4: 8481.80 (valves) 586 -> 806 (+220); 8504.40 (static converters, incl. RF and DC power supplies) 272 -> 558 (+286); "
                    "9026.10 (flow meters, incl. MFCs) 71 -> 90 (+19); 8543.70 442 -> 296; 9031.49 234 -> 137; 9032.89 584 -> 576; 8414.10 31 -> 25. "
                    "Sum of the rises 525, against the lost US-origin 8486.90 flow of 1,548 (B19 base, P4; RMIRROR-001): at most 0.34 of it even if every rise were "
                    "misdeclared SME parts. value = high = 525, low = 0. " + SCR),
        depends_on="RMIRROR-001",
        notes="A ceiling on reclassification, not an estimate: these lines serve many industries (8504.40 includes power supplies for data centres and EVs), and two of the closest lines (8543.70, 9031.49) fell."),
    row(claim_id="RMIRROR-011",
        quantity="China's imports of Japanese- and Korean-origin SME parts (HS 8486.90) against Japan's and Korea's own exports of the heading to China, after the controls",
        item="HS 8486.90 mirror ratios, Japan and Korea", value="0.90", low="0.80", high="1.12",
        unit="ratio China M / partner X", as_of="2022-10..2026-08",
        source_title=CN + "; Japan e-Stat exports 848690000 (trade_data/clean_v2/estat_japan_v2.parquet); Korea exports via UN Comtrade tariff line (trade_data/clean_v2/comtrade_tl_v2.parquet)",
        url="", page_or_figure="by window; partner X to CHN",
        derivation=(WINS + " China M / partner X to China, USD m a year: Japan B19 1,047 / 1,252 (0.84); B 1,411 / 1,447 (0.98); P1 1,078 / 1,341 (0.80); "
                    "P2 1,232 / 1,403 (0.88); P3 1,577 / 1,411 (1.12); P4 1,480 / 1,653 (0.90). Korea B19 921 / 526 (1.75); B 971 / 837 (1.16); P1 820 / 827 (0.99); "
                    "P2 1,033 / 1,124 (0.92); P3 1,345 / 1,384 (0.97); P4 (Dec 2025 only) 1.04. value = Japan P4; low = Japan P1; high = Japan P3. " + SCR),
        notes="The Japanese and Korean ledgers agree with China's within about 0.2 in every post-rule window and show no gap opening at any control date: Korean-origin growth is Korea's own exports, not relabelled third-country goods."),
]

with open(HERE / "claims.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "claims")
