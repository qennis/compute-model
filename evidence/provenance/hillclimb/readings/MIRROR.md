# MIRROR: does the SME-parts flow reach China through third countries after controls? (2026-10-28)

Task (MISS.md section 8): an 8486.90 mirror-trade test for parts leakage, the only route in the record to a rate for
`scenario.cut_effectiveness.part`, the top variance row. Claims `docs/hillclimb/rederive/MIRROR/claims.csv`, RMIRROR-001 to -011
(dry-run: 11 valid, 0 errors; the 11 warnings are text units). Proposals `proposals.csv` (4 rows). Scripts in the same folder:
`mirror.py` (all tables, written to `out/`), `tools_contrast.py`, `mk_claims.py`, `mk_proposals.py`. USD, current prices.

## Answer in one paragraph

After the US rules (Oct 2022, Oct 2023, Dec 2024), China's imports of US-origin 8486.90 parts fell to **0.23-0.35 of a
counterfactual** grown at the rate of Japanese-origin parts, a shortfall of USD 1.5-2.2B a year. **Almost none of it came back
through third countries.** US-origin parts consigned through third countries fell faster than the direct flow, which is the reverse
of what transshipment would show. Hub-origin parts (Korea, Taiwan, Singapore, Malaysia) replaced **-0.02 to 0.13** of the lost
flow beyond the Japanese benchmark. Every non-US/JP/NL origin together replaced **at most 0.18-0.31**, and that upper bound counts
those makers' own growth. Measured cross-border substitution is **about 0.1 of the lost flow, at most about 0.3**. That supports a
binding share well above the current central of 0.5. Proposal: move the central to **0.7** and keep both ends (0.1 | 0.7 | 1;
confidence low). The fallback is a re-base at 0.5 if the verifier holds that a measurement of one channel cannot move the
central. The test cannot see hand-carry or smuggling, and it cannot see how buyers would react to a country-wide denial, which
past rules never imposed on parts.

## Data

- **China (origin basis):** `trade_data/clean_v2/china_monthly_spliced.parquet`, flow M, all four 8486.90 lines (84869010,
  84869020, 84869091, 84869099), re-imports (partner CHN) left out. Comtrade tariff line to 2024-12, GACC from 2025-01 to 2026-09.
  China records imports by country of **origin**. A US-made part shipped from Singapore is US to China but a US export to
  Singapore.
- **Partners (destination basis):**
  - US Census exports of 8486900000 to CHN and HKG, monthly to 2026-08 (`census_us_v2.parquet`).
  - Japan e-Stat, Comext (NL, DE) and Comtrade (KOR, SGP, MYS), as in TR.md.
- **New pull: US exports of HS 848690 to every partner, annual 2019-2025.** These come from UN Comtrade's public preview API, one
  evkit capture per year: C-87e4f0cf998de9fa (2019), C-a54e2257ac9aae79 (2020), C-39fa05b551ebf395 (2021), C-5cf7664c5c8ba0d4
  (2022), C-20008afdd4baef6d (2023), C-1b0ad51d057098e1 (2024) and C-7414fc1b2e054e90 (2025).
  - The Census API now refuses keyless calls (capture C-7af2244fa73e094f is its "Missing Key" page), so monthly US exports to all
    destinations were not pulled.
  - One malformed preview call failed with HTTP 400 (C-f4fb230d9c31e271).
- **Windows** (annualised):
  - B19: 2019, before the 2020-22 stockpiling.
  - B: Oct 2021-Sep 2022, the 12 months before the Oct 2022 rule, inside the stockpiling.
  - P1: Oct 2022-Sep 2023.
  - P2: Oct 2023-Nov 2024, after the Oct 2023 rule and after the JP Jul 2023 and NL Sep 2023 rules.
  - P3: Dec 2024-Nov 2025, after the Dec 2024 rule.
  - P4: Dec 2025-Aug 2026.

## Results

**1. The US-origin flow (RMIRROR-001).** USD m a year:

| | B19 | B | P1 | P2 | P3 | P4 |
|---|---|---|---|---|---|---|
| US | 1,547 | 2,668 | 1,162 | 1,423 | 809 | 638 |
| Japan | 1,047 | 1,411 | 1,078 | 1,232 | 1,577 | 1,480 |
| Hubs (KR, TW, SG, MY) | 1,580 | 2,002 | 1,518 | 1,694 | 2,511 | 2,197 |
| All origins | 4,362 | 6,518 | 4,227 | 4,963 | 5,619 | 5,304 |
| US share of all | 0.36 | 0.41 | 0.27 | 0.29 | 0.14 | 0.12 |

- **Against the counterfactual.** The counterfactual grows the base-window US flow at Japan's rate. Against it, US-origin was
  0.57-0.78 in P1-P2 and **0.23-0.35 in P3-P4**. Holding the US share of all origins fixed gives 0.29-0.41.
- **Parts per installed tool.** The ratio of US-origin parts to US-origin tools, relative to Japan's ratio, fell from about 3.0 in 2021
  to about 1.3 in 2025 (trailing three years of tools; `out/parts_per_installed_tool.csv`).

**2. Transit: US-origin parts not booked as US exports to China (RMIRROR-002).** Indirect = China's US-origin imports − 1.05 × US
exports to China:

| | B19 | B | P1 | P2 | P3 | P4 |
|---|---|---|---|---|---|---|
| Indirect, USD m a year | 1,030 | 1,483 | 394 | 820 | 387 | 233 |
| Share of US-origin | 0.67 | 0.56 | 0.34 | 0.58 | 0.48 | 0.37 |

- **Before the rules**, two-thirds of US-origin parts reached China from regional stock (OEM and distributor hubs) rather than
  straight from the US.
- **After the rules**, that indirect flow fell more than the direct one. In P3-P4 it was USD 1.2-1.3B a year below its
  counterfactual.
- **US exports of the heading to the hubs did not rise:**
  - Korea, Taiwan, Singapore and Hong Kong held or fell from 2021 to 2025. US exports to China fell from 0.149 to 0.057 of US world
    exports (RMIRROR-004/005).
  - The one exception is Malaysia, up 6.1x (RMIRROR-006). That flow feeds tool assembly: Malaysian-origin tools into China rose
    8.6x, while Malaysian-origin parts into China stayed at USD 30-215M a year.

**3. Re-origination (RMIRROR-003).** This is the growth of other origins beyond Japan's, as a share of the lost US-origin flow:

| | Hubs (KR, TW, SG, MY) | Every non-US/JP/NL origin (upper bound) |
|---|---|---|
| B19 base | 0.09 (P3), -0.02 (P4) | 0.27 (P3), 0.31 (P4) |
| B base | 0.13 (P3), 0.05 (P4) | 0.18 (P3), 0.21 (P4) |

- **Korea** is the largest hub, up from 921 to 1,408. Its own exports to China match China's Korean-origin record at a ratio of
  0.92-1.04 after the rules. Japan's ledger also agrees, at 0.80-1.12 (RMIRROR-011). So hub growth is real hub exports, not
  relabelled US goods.
- **Austria and Czechia** grow fastest (Austria from 5 to 287 a year; Czechia to 81 in Jan-Sep 2026). Which firms' plants are
  behind this is not in customs data.

**4. Episodes (RMIRROR-007, -008).** Six months after each rule against the six months before:

| Rule | US-origin | Japanese-origin | Hub-origin | US direct exports |
|---|---|---|---|---|
| Oct 2022 | 0.39 | 0.85 | 0.86 | 0.73 |
| Oct 2023 | 1.07 | 1.16 | 1.02 | 0.93 |
| Dec 2024 | 0.80 | 1.08 | 1.13 | 0.71 |

- **The 2023 run-up.** Before the Oct 2023 rule took effect (17 Nov 2023), US-origin arrivals climbed to USD 298M in Nov 2023,
  against US direct exports of USD 40-56M a month. That is USD 0.74B through third countries in 2023Q3-Q4, and it fell to 95 in
  December. So the third-country channel can carry volume when the goods are legal and wanted. It did not carry the lost flow after
  the rules.

**5. Misdeclaration ceiling (RMIRROR-010).** Neighbouring US-origin lines rose USD 525M a year from B19 to P4: valves 8481.80
+220, static converters 8504.40 +286 and flow meters 9026.10 +19. That is at most 0.34 of the lost flow even if all of it were
misdeclared SME parts. These lines have other drivers, and the closest lines (8543.70 and 9031.49) fell.

**6. Tools are different (RMIRROR-009).** The share of China's US-origin 8486.20 tools that the US did not book as exports to
China:

| | B19 | B | P3 | P4 |
|---|---|---|---|---|
| Indirect share | −0.36 | −0.52 | +0.10 | **+0.58** |

In P4 China recorded USD 1.50B a year of US-origin tools against USD 0.59B that the US booked as exports to China. For whole
tools, the third-country channel grew after the Dec 2024 rule. For parts, it did not.

## Confounders and how each was handled

- **Stockpiling.**
  - 2020-22 inflates the B window (US-origin parts 2,668 against 1,547 in 2019). Both bases are reported. B19 gives the less
    extreme shortfall.
  - The 2023H2 pre-rule surge sits in P2. P3-P4 are the cleanest windows.
- **Domestic substitution and demand shifts.** Part of the US shortfall is demand: Chinese parts makers, and US tools' falling share
  of new installations (US/JP tool imports went from 0.77 in 2019 to 0.24 in 2025). This inflates the "lost flow", so the
  substitution ratios understate leakage per unit of wanted-but-denied parts. That is one reason the proposal adds an allowance
  above the measured 0.1.
- **Uncontrolled parts within 8486.90.** The line mixes controlled and uncontrolled parts, and the past rules denied only part of
  it (end-use and facility rules before Dec 2024). So the shortfall is not the cut, and the residual flow is not the leak. What
  the test does measure is whether lost flow re-appears through other routes. It did not, at scale.
- **Reclassification.** The neighbouring-line ceiling is in item 5. US-origin unit values in 8486.90 are flat at USD 730-800/kg
  through P3, then 576 in P4, so there is no sign of high-value parts leaving the line. Japanese, Korean and Taiwanese unit
  values roughly tripled, a general composition shift.
- **Origin against consignment.** China's side is origin and the partners' side is destination. Point 2 depends on this, and the
  5% CIF/FOB allowance is stated. Booking-month differences wash out in 12-month windows.
- **Japan as benchmark.** Japan's controls of Jul 2023 cover equipment, not spares for installed tools (PL). Japan-origin parts
  rose 1.41x from B19 to P4. A benchmark that grew faster, for example all non-US origins, would make the US shortfall larger and
  the substitution shares smaller.

## How the model uses it, and what the record does not state

- **Where the row bites.** `model/china.py` `bite0()`: under `leak_scope: class` (`configs/toy.yaml:63`), a lever's cut on parts
  is multiplied by `scenario.cut_effectiveness.part`, for good. Under `ally_leak_scope: part` (`:71`), the allied levers' parts
  read the same row.
- **Which channels it carries.** Part imports are cut country-wide by default (`service_scope: fleet`). So the row's leak is what
  crosses the border anyway: transit, re-origination, misdeclaration, hand-carry and smuggling. In-China diversion between fabs is
  not a route here. Customs data measure the first two and bound the third.
- **Not stated: leakage under a country-wide denial of parts.** No past rule imposed one. Would settle it:
  - BIS/DOJ case records on SME parts after Dec 2024.
  - Applied, Lam and KLA China parts-and-service revenue after a rule.
  - Korean, Singaporean and Malaysian imports of US-origin 8486.90 against their exports to China (national data by origin).
  - US Census exports of 8486.90 to every destination, monthly (needs the Census key).
- **Not stated: hand-carried parts and parts that enter as OEM service stock without a customs declaration.**

## Proposals (4)

| Row | Action | Values | Basis |
|---|---|---|---|
| `scenario.cut_effectiveness.part` | move central | 0.1 \| 0.5 \| 1 → **0.1 \| 0.7 \| 1** (low confidence) | 1 − (0.1 measured cross-border substitution + 0.2 allowance for unseen channels and the stronger incentive under a country-wide denial). Ends kept: the Russia analogue for the low end, full stops on record for the high end. |
| `scenario.cut_effectiveness` (single row, variant) | keep | 0.2 \| 0.7 \| 1 | Parts evidence added to its ids; it is consistent with 0.7. |
| `scenario.cut_effectiveness.tool` | flag | values kept | The tools transit test (RMIRROR-009) and the Malaysia assembly shift (RMIRROR-006) point to a growing cross-border channel for tools. A tools mirror against US exports to every destination should test the 0.85 central. |
| `ally.leakage.JP` | keep | unchanged | Japanese parts kept flowing directly. Under the default they read the class row. |

## Mechanism findings (no code change)

- **The parts row and the tools row now point in opposite directions on the same test.** Parts are under-leaking against the 0.5
  central, and tools may be over-binding against 0.85. The class split (D239) is what lets the model carry both; the single-row
  variants cannot.
- **Malaysia: re-origination of whole tools.** US parts exports to Malaysia rose 6.1x and Malaysian-origin tools into China rose
  8.6x. This is re-origination of whole tools by assembly site. If the model's tool levers count only US-origin tools, a
  Malaysian-assembled US-firm tool is outside the US lever unless the foreign-direct-product reach (the `reach_of` factor) covers
  it. Worth a check by the lead.

## Not done

- Monthly US exports to every destination (Census needs the key).
- Dutch and Japanese exports of 8486.90 to every destination (Comext and e-Stat would allow it).
- A firm-level attribution of the Korean, Austrian and Czech rises.
