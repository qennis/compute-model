"""Block TT: write claims.csv. Part 1 numbers come from out/*.csv written by tools_mirror.py and comtrade_tools.py; Part 2 rows are
web captures (evkit). Run: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/TT/mk_claims.py (cwd = repo root)"""
import csv
from pathlib import Path

HERE = Path.cwd() / "docs" / "hillclimb" / "rederive" / "TT"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "corpus_sha256", "capture_id"]
CN = ("China customs (GACC) monthly imports by origin, 8-digit, the SME tool lines 8486.10, 8486.20 and 8486.40 (all 8-digit lines under "
      "each): UN Comtrade tariff-line 2019-01..2024-12 and GACC portal 2025-01..2026-09, spliced in "
      "trade_data/clean_v2/china_monthly_spliced.parquet (docs/hillclimb/readings/TR.md)")
CEN = ("US Census Bureau, US exports by Schedule B 10-digit (8486100000, 8486200000, 8486400010/20/30) to China and Hong Kong, monthly "
       "2019-01..2026-08, trade_data/clean_v2/census_us_v2.parquet (docs/hillclimb/readings/TR.md)")
JP = "Japan Ministry of Finance trade statistics (e-Stat), exports of 8486.10/.20/.40 to China, monthly, trade_data/clean_v2/estat_japan_v2.parquet"
NL = "Eurostat Comext, Netherlands exports of 8486.10/.20/.40 to China, monthly, trade_data/clean_v2/comext_v2.parquet"
WINS = ("Windows (yyyymm, sums annualised to USD m a year), as block MIRROR: B19 = 2019-01..2019-12; B = 2021-10..2022-09 (12 months before "
        "the US rule of 7 Oct 2022); P1 = 2022-10..2023-09; P2 = 2023-10..2024-11 (US rule of 17 Oct 2023); P3 = 2024-12..2025-11 (US rule of "
        "2 Dec 2024); P4 = 2025-12..2026-08 (after the BIS Affiliates rule of 29 Sep 2025, suspended 10 Nov 2025, and the end of the "
        "Samsung/SK hynix/Intel VEU authorisations on 31 Dec 2025).")
GQ = '"202606","84862021","制造半导体器件或IC的化学气相沉积装置","502","美国","20","台","445603","千克","13,671,701",'
GQ_EN = ("2026-06, HS 84862021 (chemical vapour deposition apparatus for making semiconductor devices or ICs), origin United States: "
         "20 units, 445,603 kg, USD 13,671,701")
GQ_FILE = "Quote: one raw GACC record (raw/trade_v2/gacc/gacc_Q02_imp_tools_A_items3-7_2026.csv)."
SCR = "Script docs/hillclimb/rederive/TT/tools_mirror.py; tables in docs/hillclimb/rederive/TT/out/."
SCR2 = "Script docs/hillclimb/rederive/TT/comtrade_tools.py; tables in docs/hillclimb/rederive/TT/out/."
US_M = "US-origin tools, China M, USD m a year: B19 2,485.7; B 3,542.2; P1 2,700.6; P2 3,395.2; P3 2,396.8; P4 1,565.9."
US_X = "US exports to China (Census), USD m a year: B19 3,114.0; B 4,847.1; P1 3,051.7; P2 4,023.6; P3 2,032.2; P4 661.9."
JPM = "Japan-origin tools, China M: B19 4,302.0; B 8,473.3; P1 8,281.4; P2 11,088.9; P3 11,453.7; P4 9,197.2."


def row(**k):
    r = {c: "" for c in COLS}
    r.update({"uncertainty_type": "range of values", "source_type": "official statistics", "provenance": "official", "grade": "A",
              "verifier_status": "unverified", "date": "2026-10"})
    r.update(k)
    return r


P1 = [
    row(claim_id="RTT-001",
        quantity="China's imports of US-origin SME tools (HS 8486.10/.20/.40) after the US rules, as a share of a counterfactual that grows the pre-rule US-origin flow at the rate of Japanese-origin tools",
        item="China imports, HS 848610*/848620*/848640*, origin USA, against a Japan-origin benchmark", value="0.35", low="0.29", high="0.41",
        unit="ratio of actual to counterfactual US-origin flow", as_of="2025-12..2026-08 (P4)", source_title=CN, url="local:raw/trade_v2/gacc",
        page_or_figure="flow M, freq M, hs_code 848610*/848620*/848640*, partner USA and JPN, value_usd summed by window", quote=GQ, quote_en=GQ_EN,
        derivation=(WINS + " " + US_M + " " + JPM + " Counterfactual = US(base) x JP(post)/JP(base). B19 base: P3 6,617.9 -> 0.362; P4 5,314.1 -> 0.295. "
                    "B base: P3 4,788.2 -> 0.501; P4 3,844.9 -> 0.407. value = mean of the two P4 ratios (0.35), low = B19->P4 0.29, high = B->P4 0.41; "
                    "P3 0.36-0.50; P1-P2 0.53-0.78. US share of China's tool imports from all origins: B19 0.169, B 0.131, P2 0.088, P3 0.059, P4 0.042. "
                    + SCR + " " + GQ_FILE),
        notes=("Origin basis: US-made tools consigned from a third country count as US. The shortfall is the bite of the rules plus demand shifts "
               "(domestic tools, Japanese and Dutch tools, US firms' tools made in Singapore and Malaysia, which China records under those origins).")),
    row(claim_id="RTT-002",
        quantity="US exports of SME tools to China (HS 8486.10/.20/.40, US-reported) after the US rules, as a share of a counterfactual grown at the rate of Japanese-origin tools into China",
        item="US exports to China, Schedule B 8486.10/.20/.40", value="0.11", low="0.10", high="0.13",
        unit="ratio of actual to counterfactual US direct exports", as_of="2025-12..2026-08 (P4)", source_title=CEN, url="",
        page_or_figure="flow X, partner CHN, hs 8486100000/8486200000/8486400010-30, value_usd summed by window",
        derivation=(WINS + " " + US_X + " Counterfactual = X(base) x JP-origin growth (RTT-001). B19 base: P4 6,657.4 -> 0.099; P3 8,290.8 -> 0.245. "
                    "B base: P4 5,261.3 -> 0.126; P3 6,552.1 -> 0.310. value = mean of P4 (0.11). " + SCR),
        depends_on="RTT-001",
        notes="Direct US exports fell much further (to 0.10-0.13 of the counterfactual) than the US-origin flow China records (0.29-0.41): the difference arrives from third countries (RTT-003)."),
    row(claim_id="RTT-003",
        quantity="US-origin SME tools reaching China through third countries after the US rules, as a share of the US-origin flow that direct US exports no longer carry (lost recorded flow)",
        item="HS 8486.10/.20/.40, US origin: China imports against US exports to China", value="0.27", low="0.16", high="0.32",
        unit="share of the lost US-origin flow (transit = M - a X, a = base-window M/X)", as_of="2024-12..2026-08 (P3-P4)",
        source_title=CN + "; " + CEN, url="",
        page_or_figure="China: flow M, partner USA; Census: flow X, partner CHN; tools_substitution.csv",
        derivation=(WINS + " " + US_M + " " + US_X + " Before the rules the US booked more tool exports to China than China recorded as US-origin: "
                    "a = M/X = 0.798 (B19), 0.731 (B); additive indirect M - 1.05 X was negative (B19 -784, B -1,547 a year). Transit = M(post) - a X(post) "
                    "(zero in the base window by construction): P3 774.7 (B19 a) / 911.8 (B a); P4 1,037.6 / 1,082.2 USD m a year. Lost = counterfactual M "
                    "(RTT-001) - a X(post): P3 4,995.8 / 3,303.1; P4 4,785.8 / 3,361.2. Share: P3 0.155 / 0.276; P4 0.217 / 0.322. value = mean of P4 (0.27), "
                    "low = P3 B19 (0.16), high = P4 B (0.32). P1-P2: 0.06-0.38 (the B-base P1 0.38 rests on a 0.98 Japanese growth factor). "
                    "Additive form (M - 1.05 X): indirect share of US-origin M P3 +0.11, P4 +0.56. " + SCR),
        depends_on="RTT-001;RTT-002",
        notes=("Upper bound on transit evasion: the flow includes lawful re-exports (US-origin tools from regional stock, licensed supply of foreign-owned "
               "fabs consigned from the parent's country, second-hand tools). The lost flow includes demand shifts, so the share of a denied flow "
               "could be higher or lower. Taiwan does not report to Comtrade, so the consigning countries cannot all be named (RTT-007, RTT-008).")),
    row(claim_id="RTT-004",
        quantity="Rise in the US-origin tool flow arriving through third countries as a share of the fall in US direct exports to China, six months after each US control step against the six months before",
        item="HS 8486.10/.20/.40, US origin, monthly; steps Oct 2022, Oct 2023 (effective Nov), Dec 2024, Sep 2025 (Affiliates rule), Dec 2025 (VEU end)",
        value="0.15", low="-0.26", high="0.36", unit="share (transit rise / recorded direct fall)", as_of="2022-04..2026-06",
        source_title=CN + "; " + CEN, url="", page_or_figure="tools_monthly.csv, tools_step_leak.csv",
        derivation=("Monthly means, USD m, 6 months after / 6 before. China M US-origin / US X to China: Oct 2022 294.3->196.4 / 361.5->205.6; "
                    "Nov 2023 270.9->309.8 / 350.6->385.8 (exports rose: no step); Dec 2024 266.1->226.9 / 270.4->197.6; Oct 2025 210.9->97.8 / 179.5->56.6; "
                    "Jan 2026 157.3->128.9 / 107.4->51.5. Transit = M - a X with a = 0.731 or 0.798 (RTT-003). Rise in transit / (a x fall in X): "
                    "Oct 2022 0.14-0.21; Dec 2024 0.26-0.33; Oct 2025 -0.26 to -0.15 (transit fell); Jan 2026 0.30-0.36. value = mean of the four steps' "
                    "midpoints (0.175, 0.295, -0.205, 0.33 -> 0.15); low = Oct 2025 (-0.26), high = Jan 2026 (0.36); the three steps with a rise: "
                    "0.14-0.36, mean of midpoints 0.27. Additive form (M - 1.05 X): "
                    "0.40, 0.49, 0.12, 0.52. Monthly transit (additive) in 2026: Jan-Apr mean 74, May-Aug mean 80 USD m a month (no trend within the year). " + SCR),
        depends_on="RTT-003",
        notes="The third-country channel rose at each step that cut direct exports and stayed level between steps: a share of each cut, not a flow growing with time."),
    row(claim_id="RTT-005",
        quantity="Share of China's Japan-origin SME-tool imports not booked by Japan as exports to China, before and after the Japanese rule of 23 Jul 2023 and the US rules",
        item="HS 8486.10/.20/.40, Japan origin: China imports vs Japan exports to China", value="0.01", low="-0.10", high="0.10",
        unit="share of Japan-origin imports (indirect = M - 1.05 X)", as_of="2019-01..2026-08", source_title=CN + "; " + JP, url="",
        page_or_figure="China flow M partner JPN; e-Stat flow X partner CHN; tools_mirror_by_window.csv",
        derivation=(WINS + " Japan-origin tools China M / Japan X to China, USD m a year: B19 4,302.0 / 3,705.8 (0.10); B 8,473.3 / 7,509.7 (0.07); "
                    "P1 8,281.4 / 7,454.7 (0.05); P2 11,088.9 / 11,646.5 (-0.10); P3 11,453.7 / 9,952.7 (0.09); P4 9,197.2 / 8,682.7 (0.01). value = P4, low/high = range over all windows. " + SCR),
        notes="No third-country channel for Japanese tools appears after Japan's own rule; Japan's ledger and China's agree within 0.1 throughout."),
    row(claim_id="RTT-006",
        quantity="Share of China's Netherlands-origin SME-tool imports not booked by the Netherlands as exports to China, before and after the Dutch rules",
        item="HS 8486.10/.20/.40, Netherlands origin: China imports vs Dutch exports to China (Comext)", value="0.34", low="-0.05", high="0.34",
        unit="share of NL-origin imports (indirect = M - 1.05 X)", as_of="2019-01..2026-08", source_title=CN + "; " + NL, url="",
        page_or_figure="China flow M partner NLD; Comext reporter NLD flow X partner CHN; tools_mirror_by_window.csv",
        derivation=(WINS + " NL-origin tools China M / NL X to China, USD m a year: B19 1,611.3 / 1,272.4 (0.17); B 3,074.8 / 2,592.9 (0.11); P1 5,322.1 / 4,780.8 (0.06); "
                    "P2 9,292.5 / 9,296.8 (-0.05); P3 8,966.3 / 7,836.8 (0.08); P4 8,921.9 / 5,650.4 (0.34). value = P4. Comext NL 8486.20 exports to China in Jan, Apr and May 2026 "
                    "are 14, 32 and 36 USD m against China's NL-origin 479, 102 and 275. " + SCR),
        notes="P4 only, and driven by three months of implausibly low Dutch export entries (provisional Comext data, or declarations in another member state); not read as transit until revised data confirm it."),
    row(claim_id="RTT-007",
        quantity="US exports of SME tools (HS 848610+848620+848640) to China and to the hubs, 2024 and 2025",
        item="US exports HS 848620 to China (partner 156), 2025", value="1871.4", low="", high="", unit="USD m (FOB), three subheadings summed",
        uncertainty_type="point", as_of="2025",
        source_title="UN Comtrade public preview API, reporter 842 (USA), flow X, HS 848610, 848620, 848640, annual, every partner, 2025",
        url="https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=842&period=2025&cmdCode=848610,848620,848640&flowCode=X",
        page_or_figure="data[52] record with partnerCode 156 (China), reporterCode 842, flowCode X, cmdCode 848620, customsCode C00, motCode 0",
        quote="$.data[52].primaryValue: 1798840005.0",
        derivation=("848620 1,798.8 + 848610 12.5 (data[7]) + 848640 60.0 (data[119]) = 1,871.4 USD m in 2025, against 3,583.3 in 2024 (capture C-dde51e2197f18ca7: "
                    "848620 3,450.4 + 848610 30.2 + 848640 102.7). Other partners 2024 -> 2025, USD m: Taiwan (490) 2,109.6 -> 3,802.8; Korea 2,428.5 -> 2,845.3; "
                    "Singapore 694.5 -> 1,017.8; Japan 750.4 -> 1,009.1; Malaysia 442.7 -> 217.6; World 12,011.4 -> 12,174.5. China's share of US world exports: "
                    "0.29-0.31 in 2019-2021 and 2024, 0.154 in 2025. " + SCR2),
        notes=("The hubs that took more US tools in 2025 (Taiwan +1.7B, Korea +0.4B, Singapore +0.3B, Japan +0.26B) all had lawful capex reasons; "
               "the 2025-26 US-origin transit into China (about 1.0B a year, RTT-003) is small against these flows, so the partner data cannot name its route."),
        capture_id="C-bae36610048cc1af"),
    row(claim_id="RTT-008",
        quantity="Hong Kong's imports of US-origin SME tools (HS 848610+848620+848640), 2023-2025 (Hong Kong records imports by origin)",
        item="Hong Kong imports HS 848620 from the USA (partner 842), 2025", value="6.0", low="", high="", unit="USD m, three subheadings summed",
        uncertainty_type="point", as_of="2025",
        source_title="UN Comtrade public preview API, reporter 344 (Hong Kong), flow M, HS 848610, 848620, 848640, annual, every partner, 2025",
        url="https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=344&period=2025&cmdCode=848610,848620,848640&flowCode=M",
        page_or_figure="data[22] record with partnerCode 842 (USA), reporterCode 344, flowCode M, cmdCode 848620, customsCode C00, motCode 0",
        quote="$.data[22].primaryValue: 3845959.505",
        derivation=("848620 3.85 + 848610 0.17 (data[6]) + 848640 1.98 (data[39]) = 6.0 USD m in 2025; 2024 36.4 (C-18f80542929f9936), 2023 46.1 (C-b6df1bd1a985aec2). "
                    "Hong Kong's total tool imports 2025: 3,472 USD m, of which China 2,001 (round trip), Singapore 843, Japan 261. " + SCR2),
        notes="Hong Kong is not a route for US-origin tools: its US-origin tool imports are a few million dollars a year and fell.",
        capture_id="C-67247400e5eef9d6"),
    row(claim_id="RTT-009",
        quantity="China's imports of Malaysian-origin SME tools (HS 8486.10/.20/.40) against Malaysia's own reported exports of those lines to China",
        item="HS 8486.10/.20/.40, Malaysia origin", value="3058.0", low="208.1", high="3892.7", unit="USD m a year (China M, Malaysian origin)",
        as_of="2019-01..2026-08", source_title=CN + "; UN Comtrade tariff-line, reporter MYS, flow X, partner CHN (trade_data/clean_v2/comtrade_tl_v2.parquet)", url="",
        page_or_figure="tools_china_m_by_origin_all.csv; hub_tools.csv",
        derivation=(WINS + " Malaysian-origin tools into China, USD m a year: B19 208.1; B 1,303.5; P1 1,111.1; P2 1,938.0; P3 3,892.7; P4 3,058.0. Malaysia's own exports "
                    "of these lines to China: 50-200 a year (Comtrade annual 2019 50, 2025 121). value = P4, low = B19, high = P3. " + SCR),
        notes=("Re-origination by assembly site (US firms' Malaysian plants), not transit: it belongs to the reach of a US lever over US firms' foreign-made tools "
               "(the model's reach_of, the ODD question), not to cut_effectiveness.tool (block SC2, FE6 F10).")),
]


def main(extra=()):
    rows = P1 + list(extra)
    with open(HERE / "claims.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    print(len(rows), "claims")


if __name__ == "__main__":
    import sys; sys.path.insert(0, str(HERE))
    try:
        from mk_claims_p2 import P2  # noqa: E402  (Part 2 rows, written after the search)
    except ImportError:
        P2 = []
    main(P2)
