# Prompt for Claude Code: MATCH trade-data pull

You're working in `~/Projects/MATCH`, a research project estimating supply "buffer times" if the US and its allies fully cut China off from chipmaking tools, parts and servicing (the MATCH Act scenario) and China retaliates with minerals and components.

`INDEX.md` and each `pair*/memo.md` explain the open disputes. Read `INDEX.md` first.

Your job: write and run reproducible scripts that pull tariff-line trade data to settle the specific disputes below, then write up the answers.

## Credentials and reference code
- **UN Comtrade premium key:** in `~/Projects/MATCH/comtradeapikey.txt`. The file contains only the key.
  - Read it at runtime.
  - Never print it, log it, commit it, or write it into any output file.
  - Add `comtradeapikey.txt` to a `.gitignore` if you create a repo.
- **Prior working code:** `~/Projects/china-ir-starter` (GitHub: qennis/ChinaCriticalMineralComtrade), a gallium trade project that already pulled UN Comtrade tariff-line data, Eurostat Comext, GACC (China customs), Destatis and KITA. **Read it before writing anything new.** Reuse its API clients, rate-limit handling, reporter/partner code mappings, caching and any existing credentials config (e.g. a US Census key). Match its conventions where sensible.
- **Lessons from that project to carry over:**
  - Comtrade can badly undercount some flows (it undercounted EU gallium by up to 100×). Where it matters, cross-check against the national source (Comext for EU reporters, GACC for China, Census/USITC for the US) and against mirror data (partner-reported).
  - China's self-reported data diverged from partner records after controls were imposed. Report both directions when China is involved.
  - Taiwan appears in Comtrade as "Other Asia, nes" (code 490).
- **US data:** use the Census International Trade API (`api.census.gov/data/timeseries/intltrade/imports/hs`, HS10, monthly, with value and quantity by country) if a key exists in the gallium project or the environment. Otherwise use Comtrade with the US as reporter, and note what's lost. USITC DataWeb is a fallback if a token exists.

## Data to pull
Monthly where available, 2019 through the latest available 2026 month; annual otherwise. Keep both value (USD) and quantity with its unit. Use national tariff lines (8–10 digit) wherever Comtrade tariff-line or national data has them; that is the point of the premium key.

### A. China's imports of fab tools, parts and consumables (Pairs 1 and 2)
- **Reporter:** China. Also pull mirror exports to China from Japan, the Netherlands, the US, Korea, Germany, Singapore, Malaysia and Taiwan (490 as China's partner).
- **HS lines:**
  - 8486.90 (SME parts) and 8486.20, with China's 8-digit sublines. Identify the lithography lines (step-and-repeat / immersion scanners) and keep their **unit counts**.
  - Consumables and subsystems that sit outside 8486. Map each to China's 8-digit lines and document the mapping:
    - 8414.10 (vacuum pumps), 8481.80 (valves), 9026.10 / 9032.89 (mass-flow controllers);
    - RF generators (likely 8504.40 or 8543.70; find the right line);
    - 6909.1x / 6903 / 6914 (technical ceramics), 7020.00 (quartz parts), 4016.93 (O-rings).
  - 3707.90 (photoresist), at the China 8-digit level, by origin. Check whether a semiconductor-specific line exists.
- **Questions:**
  1. Is there a stockpiling signal in parts and consumables imports ahead of these control dates: Oct 2022, Oct 2023, Sep 2024 (Dutch), Dec 2024, and Apr 2026 (MATCH introduced)? Earlier work only checked 8486.90 annually, found no surge (2021 $7.0B → 2023 $4.6B → 2025 $5.7B), and missed the other HS lines.
  2. Origin shares over time, especially Japan vs US vs Netherlands, for the parts lines.
  3. **Litho tool unit counts from the Netherlands** by year, 2019–2026. The goal is to validate the ~343 installed immersion tools figure and the disputed ~90 (2024) / ~89 (2025) annual immersion counts.
  4. **Photoresist from Japan, in tonnes and $/kg by 8-digit line.** Agents disputed whether the ~1,900 t/month figure is chip resist at all. A $/kg split separating high-value semiconductor resist from bulk resist would settle it.

### B. US grid equipment imports (Pair 3)
- **Reporter:** US (Census HS10 preferred), 2023 to latest 2026.
- **HS lines:**
  - 8504.21, 8504.22, 8504.23, with HS10 splits including the >100 MVA line. Keep **units by country**.
  - 8504.31–34.
  - 8504.40, split at HS10 so UPS and power supplies separate from other converters.
  - 8537.10 / 8537.20.
  - 8507.60, value and quantity by country.
- **Also pull:**
  - Mexico's imports of 7225.11 (grain-oriented electrical steel) by origin, 2022–2025. The share from China is disputed: 29% (2024) vs 58% (2023), with $151M unattributed.
  - Mexico's imports of 8504.23 from China.
  - Korea's exports of 8504.23 to the US.
- **Questions:**
  1. **US transformer imports from China by size class and units, 2023–2026.** A Bloomberg/Wood Mackenzie claim of ">8,000 high-power transformers from China through Oct 2025" has no source or size threshold. Find which HS10 line(s) it could correspond to, or show that it can't.
  2. China's share of US 8504.40 at HS10, where UPS and server power supplies sit.
  3. China's share of US Li-ion imports (8507.60), monthly, 2024–2026. Agents had Q2 2026 at 66.5% of volume.
  4. China's share of Mexico's GOES imports, 2022–2025.

### C. US imports of minerals and components, plus the sub-tier (Pair 4)
- **Reporter:** US, 2023 to latest 2026, monthly.
- **HS lines:**
  - 8505.11 (permanent magnets), 2805.30 (rare-earth metals), 2846.90.
  - Gallium and germanium lines (check the HS2022 codes, 8112.92 / 8112.99; the gallium project knows these).
  - 8534 (PCBs), 8532.24 (MLCCs), 8473.30 (computer parts), 8471.50 / 8471.80 (servers).
  - 8504.40, 8536.69 (connectors), 8414.59 (fans), 8413.70 (pumps).
- **Sub-tier mirror:** imports of 8534, 8532.24 and 8505.11 from China by Mexico, Thailand, Vietnam and Malaysia. This measures Chinese content flowing into "non-China" assembly.
- **Japan:** Japan's imports of 2805.30 and 2846.90 (Dy/Tb-relevant lines) from China, monthly 2024–2026. Agents report a zero in Jun 2026; verify it.
- **Questions:**
  1. Magnet tonnage from China to the US, monthly 2024–2026. Check the claims that it fell 93% within about 8 weeks after Apr 2025 and is now running 13–22% below 2024.
  2. Did US gallium imports really double in 2025, and from which origins?
  3. China's share of US imports of PCBs, MLCCs, 8473.30 and servers, 2025–2026. Existing figures are 2023 only.
  4. How large are Chinese PCB, MLCC and magnet flows into Mexico and Southeast Asia, relative to those countries' exports of the same lines to the US?

## Method and outputs
- Put everything in `~/Projects/MATCH/trade_data/`, with these subfolders:
  - `scripts/`: one entry script plus modules;
  - `raw/`: a cached API response per query, so reruns don't re-hit the API;
  - `clean/`: tidy parquet + CSV with columns `reporter, partner, flow, hs_code, hs_level, period, value_usd, qty, qty_unit, source`;
  - `out/`: tables and charts.
- **Do a small test call per source first.** Confirm the endpoint, codes and units before bulk pulls. Respect rate limits; reuse the gallium project's retry/backoff.
- **Document every HS-code mapping decision** in `trade_data/HS_MAPPING.md`, especially national 8–10 digit lines and HS2017→HS2022 changes.
- **Write `trade_data/REPORT.md`.** For each numbered question give:
  - the answer in one or two sentences;
  - the supporting table;
  - the caveats (reporter vs mirror gap, missing months, unit problems).

  Then a section **"Ledger updates"**: rows formatted to the ledger CSV schema in `_shared/PROTOCOL.md`, with ids `TD-001…`, `source_type=primary`, and `helps` set honestly. Each row states which existing ledger row (by id) it confirms, revises or contradicts.
- Keep it lean. Don't build dashboards. Charts only where a time series answers a question (stockpiling, magnet collapse, Li-ion share).
- **Data a key can't unlock:** if something is unavailable (e.g. 2026 months not yet reported, Census key missing), say so in REPORT.md and move on. Don't fabricate or interpolate.
