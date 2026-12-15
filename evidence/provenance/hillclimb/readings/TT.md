# TT: tools through third countries, and smuggling growth (2026-10-29)

Brief: `docs/hillclimb/briefs/TT.md`. Claims `docs/hillclimb/rederive/TT/claims.csv` (RTT-001 onward; dry-run 0 errors), proposals
`proposals.csv`, verifier output `verdicts.csv` and `claim_verdicts.csv` (Fable 5.1). Scripts in the same folder: `tools_mirror.py`
(windows, quarters, substitution, episodes, step leak), `comtrade_tools.py` (the Comtrade captures), `mk_claims.py`, `mk_proposals.py`;
tables in `out/`. USD, current prices.

## Part 1. Tools transit

### Answer

After the US rules, US direct exports of SME tools to China fell to **0.10-0.13** of a counterfactual grown at the rate of
Japanese-origin tools (Dec 2025-Aug 2026). China's recorded US-origin arrivals fell less, to **0.29-0.41**. The difference is a
third-country channel for US-origin whole tools that opened after the Dec 2024 rule: USD 0.8-0.9B a year in 2025, **1.0-1.1B a year in
Dec 2025-Aug 2026**. That is **0.16-0.32 of the US-origin flow that direct exports stopped carrying**. The channel rose at each rule that
cut direct exports (by 0.14-0.36 of the direct fall) and stayed level between rules. Within 2026 it was USD 74M a month in Jan-Apr and
80M a month in May-Aug. So it behaves as a share of each cut, not as a flow growing with time. Hong Kong is not the route.
Japanese tools show no such channel after Japan's own rule.

If every third-country dollar were evasion, the US lever's whole-tool bite in 2025-26 was 0.68-0.84. Proposal:
`scenario.cut_effectiveness.tool` central **0.85 -> 0.8**, ends kept (0.2 | 0.8 | 1), confidence low. **No model change**: a constant
leak share on the cut is the right form on this record.

### Data

- **China (origin basis):** `trade_data/clean_v2/china_monthly_spliced.parquet`, flow M, every 8-digit line under 8486.10, 8486.20 and
  8486.40, the lines the tool groups map to; 8486.30 (flat panel) is left out. Sources: Comtrade tariff line to 2024-12, GACC from
  2025-01. The splice is clean (TR.md), and the Japanese mirror stays flat across it. The US series turns in 2025Q3, not at the splice.
- **Partners (destination basis):** US Census (Schedule B 8486100000, 8486200000, 8486400010-30), e-Stat (Japan), Comext (NL, DE),
  Comtrade tariff line (KR, SG, MY), as in TR.md.
- **New Comtrade preview captures** (http tier, no credits, no key):
  - **US exports of 848610/20/40 to every partner:** 2019 C-b364afdf268661fb, 2020 C-86372416b136603b, 2021 C-621bcf03ab256efc,
    2022 C-c949fea27d2e0555, 2023 C-d684609b271dc12f, 2024 C-dde51e2197f18ca7, 2025 C-bae36610048cc1af.
  - **Hub reporters' imports from the US and exports/re-exports to CN/HK:** KR, SG, MY, JP, TH, VN, AE and HK, 2019 and 2021-2025.
    48 captures, listed in `comtrade_tools.py`.
  - **Hong Kong's imports by origin:** 2023 C-b6df1bd1a985aec2, 2024 C-18f80542929f9936, 2025 C-67247400e5eef9d6.
  - **Probe:** China's Comtrade record carries no consignment country (C-4efe7753094ce90d), so the route cannot be read from China's side.
- **Windows:** as MIRROR. B19 is 2019, B the 12 months before Oct 2022, P1-P4 the rule windows. P4 is Dec 2025-Aug 2026.
- **Credits:** none used (the http tier only).

### Results

**1. Direct and recorded US-origin flows (RTT-001, RTT-002).** HS 8486.10+.20+.40, USD m a year:

| | B19 | B | P1 | P2 | P3 | P4 |
|---|---|---|---|---|---|---|
| China M, US origin | 2,486 | 3,542 | 2,701 | 3,395 | 2,397 | 1,566 |
| US X to China (Census) | 3,114 | 4,847 | 3,052 | 4,024 | 2,032 | 662 |
| M / X | 0.80 | 0.73 | 0.89 | 0.84 | 1.18 | 2.37 |
| China M, Japan origin | 4,302 | 8,473 | 8,281 | 11,089 | 11,454 | 9,197 |
| US share of China's tool imports | 0.169 | 0.131 | 0.101 | 0.088 | 0.059 | 0.042 |

- **Against a Japan-origin counterfactual:**
  - US-origin arrivals were 0.53-0.78 of the counterfactual in P1-P2, 0.36-0.50 in P3 and **0.29-0.41 in P4**.
  - US direct exports were 0.25-0.31 of their counterfactual in P3 and **0.10-0.13 in P4**.

**2. Transit (RTT-003).** Before the rules the US booked more tools to China than China recorded as US-origin (M/X 0.73-0.80; the
additive indirect M - 1.05X was negative). The likely causes are US exports of goods China records under another origin, and
valuation. So transit is measured as M - aX, with a the base window's M/X.

| | P3 (Dec 2024-Nov 2025) | P4 (Dec 2025-Aug 2026) |
|---|---|---|
| Transit, USD m a year (a = 0.80 / 0.73) | 775 / 912 | 1,038 / 1,082 |
| Share of the lost recorded US-origin flow | 0.16 / 0.28 | 0.22 / 0.32 |
| Additive indirect share of US-origin M (MIRROR's measure) | +0.11 | +0.56 |

MIRROR's RMIRROR-009 (8486.20 only, additive) is reproduced: P3 +0.10, P4 +0.58.

**3. Steps (RTT-004).** Six months after each control date against the six months before; monthly means, USD m:

| Step | US-origin M | US X to CN | Transit rise / direct fall (a = 0.73-0.80) | Japan-origin M (ratio) |
|---|---|---|---|---|
| Oct 2022 | 294 -> 196 | 362 -> 206 | 0.14-0.21 | 0.92 |
| Oct 2023 (effective Nov) | 271 -> 310 | 351 -> 386 | (exports rose) | 1.24 |
| Dec 2024 | 266 -> 227 | 270 -> 198 | 0.26-0.33 | 1.04 |
| Sep 2025 Affiliates rule (suspended 10 Nov) | 211 -> 98 | 180 -> 57 | -0.26 to -0.15 | 0.78 |
| Dec 2025, VEU end (Samsung, SK hynix, Intel China fabs) | 157 -> 129 | 107 -> 51 | 0.30-0.36 | 0.71 |

- **Monthly transit (additive) in 2026:** Jan 77, Feb 2, Mar 55, Apr 163, May 60, Jun 91, Jul 107, Aug 64 (USD m).
- **No trend after the last step.** The channel steps up with cuts and stays level between them.

**4. Where it comes from (RTT-007, RTT-008).**

- **US exports by destination, 2024 -> 2025, USD m:** China 3,583 -> 1,871; Taiwan 2,110 -> 3,803; Korea 2,429 -> 2,845; Singapore
  695 -> 1,018; Japan 750 -> 1,009; Malaysia 443 -> 218; world flat at about 12,000.
  - Each hub had lawful capex reasons to take more tools.
  - The hub increases are large against a transit channel of about 1.0B a year, so the partner data cannot pin the route.
- **Hong Kong (records imports by origin)** imported only 46, 36 and 6 USD m of US-origin tools in 2023-25, so it is not the route.
  - Its 5.3B of tool exports to China in 2025 are Chinese round-trips (2.0B), Singaporean and Japanese goods.
- **Korea** shipped less to China than China recorded as Korean-origin in 2025 (Korean data end 2025-12).
- **Singapore** consigns USD 1.3-2.5B a half-year of non-Singaporean-origin tools to China, every half-year since 2023H2. It
  ran USD 1.3-2.3B in 2025H1 and H2. Singapore's 2026 data cover only Jan-Mar. It is the most likely consignor, together with Taiwan,
  which does not report to Comtrade.
- **Plausible lawful sources:** licensed supply of the Korean-owned China fabs after their VEU status ended (annual licences),
  uncontrolled US-origin tools from regional stock, and second-hand tools. The mean unit value of China's US-origin 8486.20 fell from
  USD 1.86M (2025H1) to 1.32M (2026H1).

**5. Allied origins (RTT-005, RTT-006).**

- **Japan:** Japan's exports and China's Japanese-origin record agree within 0.1 in every window, before and after Japan's 23 Jul 2023
  rule. There is no transit.
- **Netherlands:** in P4 China recorded USD 8.9B a year against Dutch exports of 5.7B (0.34; -0.05 to 0.17 before).
  - It is carried by three months of implausibly low Comext entries (Jan, Apr and May 2026: 14, 32 and 36M against China's 479, 102
    and 275M). Flagged, not read as transit.

**6. Re-origination (RTT-009).**

- **Malaysian-origin tools into China:** 208 (2019) -> 3,893 (P3) and 3,058 (P4) USD m a year, while Malaysia reports 50-200M a year of
  these lines to China. That is US firms' assembly in Malaysia. Singaporean-origin tools rose too: 1,589 -> 8,332.
- **Against the Japan benchmark**, other origins grew far more than the lost US flow (hub excess 2.1-2.4x the loss in P4). So the
  re-origination test of MIRROR's kind cannot separate substitution from demand for tools.
- **This is reach, not leakage.** Which foreign-made tools the US lever reaches is the model's `reach_of` (the ODD; blocks ST, SC2,
  FE6 F10), so none of it is counted in the tool row.

### How the evidence maps to the model

`model/china.py` `bite0('tool')` multiplies the US lever's whole-tool cut by `scenario.cut_effectiveness.tool` for good, under
`leak_scope: class` (`configs/toy.yaml:63`). The allied levers' whole tools read `ally.leakage.<L>` with its window. Tool imports are
cut country-wide, so the row is what crosses the border anyway. US-origin tools consigned through third countries are its measurable
part, and China's origin-basis customs data show them.

The ratio measured is transit over lost recorded flow under past rules. Two corrections cannot be sized, and they pull opposite ways:

- **Lawful flows** inside the channel raise the bite.
- **Demand inside the lost flow** (the denied flow is smaller than the lost flow) lowers it.

0.8 takes the measured share at face value (leak 0.2). It is consistent with D-HC-55's leak-generous choice for parts.

### Does the model need a separate transit channel?

No, on this record. A constant leak share on the cut holds what was measured:

- **The channel stepped up with each rule** that cut direct exports, by roughly a fixed fraction (0.14-0.36).
- **It was flat between rules.** It did not grow in the eight months after the last step.

A time-growing channel would show transit rising between rules. It did not.

**What would change this:** if the 2026H2 data show the monthly transit rising with no new rule, a form like
eff(t) = 1 - leak0 - (leak1 - leak0) min(t / N, 1) (leak rising from leak0 to leak1 over N quarters after a cut) would be needed.
Watch item: re-run `tools_mirror.py` when GACC and Census add 2026-09 onward.

### Not done / would settle

- **Taiwan's re-exports to China by origin** (Taiwan customs; not in Comtrade).
- **Singapore's re-exports by origin** (SingStat).
- **Monthly Census exports of 8486 to every destination** (needs the Census key; not used).
- **BIS/DOJ tool re-export cases after 2024.**

## Part 2. Smuggling growth

### Answer

No one has published a smuggling volume for 2026 or 2027 newer than IFP's (Oct 2026), which is already in the record. The new
evidence is prices and enforcement, and it points to unit counts flat or falling in 2026, not rising at IFP's +13.6% a quarter:

- **Prices rose several-fold while demand rose.**
  - China's spot price for a B300 server went from 1.5-1.9x the US factory price (April 2026) to over 4.6x (10 Oct 2026;
    Caijing, RTT-010).
  - The FT reports DGX B300 doubling to over CNY 8M in the six months to June, and A100 servers tripling (RTT-011).
  - Demand had nowhere legal to go: licensed H200s were under 1% of NVIDIA data-centre revenue when they first shipped (RTT-013), and
    licence-free RTX PRO 5500 orders are filled at 5-10% (RTT-014).
  - A rising price with rising demand means the supplied quantity did not grow.
- **Routes tightened.** The MY/SG server route fell 82% (RWEBRE-019). NVIDIA's whitelist was still in force in October. There were
  charges in Singapore (July), Taiwan (May-August) and the SDNY. Routes moved to Japan, Hong Kong and Thailand rather than closing.
- **Grunewald (Feb 2026, B)** put 2026 at about 20k B300-equivalents (2k-100k), below 2025 (RTT-012). His premise that H200s would
  meet demand failed, so this claim is read for direction only.
- **Per chip, the H100e content of a smuggled chip rises** as the mix moves to B200/B300, by about +0.04 to +0.085 a quarter (Q6-P19).
  That offsets a falling unit count.

### Proposals

| Row | Action | Before | Proposed | Basis |
|---|---|---|---|---|
| `nonfab.smuggled.growth_q_near` | widen high | -0.1 \| -0.02 \| 0.06 | **-0.1 \| -0.02 \| 0.14** | IFP's 2027 central implies +0.136 a quarter, a stated value outside the range (widening carries). It sits at the high end, not the centre, because it is a geometric mean of a flat low and a constant-share-of-US-production high that IFP itself doubts. Central kept: no A row or two independent B rows give a different 2027 growth, and the 2026 evidence (falling units, rising H100e per chip) fits a central near zero. |
| `nonfab.smuggled.growth_q_late` | re-base | -0.12 \| -0.02 \| 0.08 | unchanged | No source projects past 2027. The reason is rewritten. |

### Query grid (search worker; full log in the scratchpad notes, summarised)

The worker ran 32 queries.

- **Hits:**
  - Wires and FT relays (EN).
  - Caijing, Gelonghui, NetEase and wallstreetcn (ZH).
  - The Substrate and Chip Briefing (EN).
  - Expansión relaying IFP (ES): 276k chips in 2026, 4% of US production. The original was not found, so no claim was made.
  - SCMP, and Reuters via BNN (EN).
  - Korean relays (KO).
  - Gigazine (JA): the Japan route.
- **No hit:**
  - Epoch: no 2026 update (its CSV has no 2026 rows).
  - CNAS, CSIS, RAND, Silverado: no new estimate. CSET says the volume is unknown.
  - DOJ and BIS: no tally of cases.
  - Malaysia MITI: no 2026 data.
  - PRC customs: no seizures.
  - Chinese trade press (集微, 21世纪, 36氪): nothing.
  - Forecasts: none for 2027 smuggling.
- **Not captured:** RANE's Singapore page (robots.txt), so the Singapore charges are not a claim.
- **Not used:** Motley Fool's misreading of the RTX PRO orders.
- **Not made claims:** Bloomberg's "over 115,000 processors" cumulative (US officials, via Chip Briefing C-ef48b13c398dafb2) and
  SemiAnalysis's "hundreds of thousands". Both are cumulative lower bounds with no trend.

### What the record does not state

- **The smuggled volume in 2026 or 2027 from observed flows.** Would settle it:
  - an Epoch or IFP update built on customs or case data;
  - China's server imports by origin after June 2026;
  - the Chip Security Act's fate (passed HFAC 42-0 in June; no floor vote found).

## Verification (Fable 5.1)

- **Totals.** `verdicts.csv`: 3 accept, 2 amend, 0 reject. `claim_verdicts.csv`: 12 accept, 2 amend, 0 reject.
  `claims_verified.csv` holds the corrected rows and is the file to ingest. `claims.csv` from `mk_claims.py` still has the two errors.
- **RTT-001.** The quoted GACC line was China's *export* record (gacc_Q36). The verifier replaced it with the import record for the same
  month and line (raw/trade/gacc/gacc_import_D_2026.csv). The numbers were unaffected.
- **RTT-011.** The source title is now the Tencent News page carrying NetEase's relay of the FT.
- **`scenario.cut_effectiveness.tool` 0.2 | 0.8 | 1 (amended reason).**
  - The verifier added that most of the "lost" US-origin flow is US firms relocating production to Singapore and Malaysia origin. That
    flow was never denied, which pushes the bite down.
  - It also added a sensitivity on a. With a = 1.05 (a plain mirror), the P4 transit share is 0.19-0.28, so the 2026 reading is
    robust. The P3 share falls to 0.06, so the 2025 reading depends on a.
- **`nonfab.smuggled.growth_q_near` -0.1 | -0.02 | 0.14 (amended).** The Epoch series in the reason is corrected to 131k -> 96k
  (about -0.14 a quarter).
- **No model change: agreed.** The verifier notes the test has low power (eight months after the last step), so the watch item stands.
- **Process gap.** The ingest dry-run does not check quotes from "local:" sources. A check that the quoted record exists in the named
  file, in the right flow, would have caught RTT-001.
