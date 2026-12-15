# Classification notes for the GACC pull: dicing blades and SiC focus/edge rings

Corpus agent TR, 2026-10-26. Data: Japan Customs 9-digit exports to China (e-Stat, `trade_data/clean_v2/estat_japan_v2.parquet`), China's imports from Japan by 8-digit line (Comtrade tariff line to 2024-12, Quinn's GACC files from 2025-01: `trade_data/clean_v2/china_monthly_spliced.parquet`), Japan's 2026 export statistical schedule (`raw/trade_v2/customs_jp/`), and three US CBP rulings. Script: `trade_data/scripts/classify_v2.py`; table: `trade_data/clean_v2/classification_candidates.csv`.

**Does the GACC table miss a family?** Not for either item. Every line where dicing blades or SiC rings are likely to be declared is already in `gacc_pull_2026-10-26.csv`: 6804.21 (row 9), 6804.22 (row 10), 8202.39 (row 11), 8207.90 (row 12), 8486.90 (row 2), 6903 (row 17), 6914 (row 18) and 6909 (row 19). One neighbouring family is missing, but it does not cover SiC: **8547.90 (insulating fittings)**. CBP puts insulating quartz rings for etch chambers there (N034941). If the model needs insulating quartz or alumina chamber rings as well as SiC rings, add 8547.90. China imported $87M of it in 2025 ($23M from Japan; Comtrade annual, pulled for this note).

## (a) Dicing blades for semiconductor wafers

**Most likely line: China 6804.2110** (粘聚合成或天然金刚石制砂轮, wheels of agglomerated synthetic or natural diamond). On Japan's side this is **6804.21-100** (切断用のもの, diamond wheels for cutting). Confidence: **moderate to high** for the heading, **moderate** that most blade value sits in this one line.

Evidence:
- **Legal.** CBP ruling N342165 (12 September 2024) classifies five hub and hubless dicing blades in 6804.21. The blades are nickel-bonded diamond on an aluminium plate, 55.6 mm across, and are used in semiconductor dicers. CBP's reason is that "the cutting is achieved solely by the abrasive material". So the blades are agglomerated-diamond cutting wheels, not saw blades of 82.02 and not interchangeable tools of 82.07. The HS text that decides this is the same in China and Japan.
- **Japan's schedule.** It splits 6804.21 into -100 for cutting, -200 for grinding and -900 other, in kg only. Dicing blades belong in -100. Back-grinding wheels, the HBM wafer-thinning consumable, belong in -200.
- **Volumes and unit values.** China's imports of 6804.21 from Japan were $98M in 2023, $146M in 2024, $160M in 2025 and $140M in January–September 2026. The value per kg rose from $491 (2023) to $654 (2024), $718 (2025) and $754 (2026). Monthly 6804.2110 imports from Japan climbed from about $6–7M a month in early 2024 to $12–15M a month in mid-2026. 6804.21 is the only candidate line that grows like this and whose value per kg points to small, light, high-value articles.
- **The two customs records disagree.** Japan reports only $44–49M a year of 6804.21 exports to China (all three sub-lines), against China's $98–160M from Japan. China records by origin and Japan by destination, so Japanese blades shipped from regional stock outside Japan count on China's side only. Japanese exporters may also declare some blades under another line, for example as parts of 84.86 machines; China's 8486.90 imports from Japan exceed Japan's own 8486.90 exports in 2025 ($1.60B against $1.43B). Either way, **the Chinese line is the better measure of blades reaching China**.
- **The alternatives are small and flat.** China 8202.3910 (diamond or CBN circular saw blades) runs $17–28M a year from Japan; all of 8202.39 from Japan averages $160–190/kg, which looks like conventional diamond saw blades. China 8207.9010 (interchangeable tools with a superhard working part) runs $9–16M a year from Japan. Japan's 8207.90-200 (diamond-tipped interchangeable tools, counted in units) averages $100–270 a unit, about the price of a dicing blade. But it is only $2M a year to China and weighs 0.2–0.4 kg a unit, which is too heavy for hub blades of 10–20 g.
- **The weak point.** 6804.2110 also holds back-grinding wheels and other diamond wheels; China has no 8-digit split between cutting and grinding wheels. The Japanese sub-lines help here. In 2025 Japan exported $13M of -100 (cutting) and $30M of -200 (grinding) to China, so on Japan's books grinding wheels are more than half of this heading.

What to pull from GACC: **6804.2110 and 6804.2190 by origin, monthly**, as the dicing and grinding consumables series, with **8202.3910** and **8207.9010** as checks. All four are already in rows 9, 11 and 12.

## (b) Silicon-carbide focus and edge rings for etch tools

**Most likely line: China 8486.9099** (parts and accessories of 84.86 machines n.e.s.) for CVD-SiC rings, the type used in current dielectric and conductor etch. Confidence: **moderate**. The heading is clear for CVD SiC, but the data cannot isolate the rings. They are a small share of a $5.4B line.

**Second line: China 6909.1200** (ceramic wares for technical uses, Mohs hardness 9 or more) for sintered or reaction-bonded SiC rings. Confidence: **low to moderate**.

Evidence:
- **Legal.** CBP ruling N277379 (11 August 2016) classifies a CVD silicon-carbide plate in 8486.90. The plate is Applied Materials' showerhead part for a dielectric etch chamber, the plasma-facing piece, made only for that chamber. CVD SiC is deposited rather than shaped and fired, so it is arguably not a "ceramic product" of Chapter 69 at all. As a part used solely with 84.86 machines it goes to 8486.90. A sintered SiC ring is a fired ceramic, and SiC's Mohs hardness of about 9.5 puts it in 6909.12 if it is classed as a technical ceramic rather than a machine part. The Section XVI parts rule (Note 2(b)) favours 8486.90 whenever the part is solely for an 84.86 machine and is not itself an article of Chapter 84 or 85. Quartz insulating rings are such articles, of 85.47 (N034941), which is why they leave 8486.90. A conductive SiC ring is not.
- **Japan's schedule** has a single 8486.90 line (8486.90-000) and single lines for 6909.12, 6903.90 and 6914.90, so nothing finer can be had on that side.
- **Data.** Japan reports $133M (2024) and $158M (2025) of 6909.12 exports to China at about $330/kg. China records only $56M (2024) and $87M (2025) of 6909.12 from Japan. That gap of roughly $70–75M a year fits Japanese-declared SiC ceramic parts entering China under another line, most plausibly 8486.9099. On 8486.90 itself, China records more than Japan from 2025 ($1.60B against $1.43B), having recorded less in every year from 2019 to 2024 except 2021. Japan's 6914.90 and 6903.90 exports to China are small ($29M and $7M in 2025) and flat.
- **What the data cannot show.** Ring volumes cannot be separated inside 8486.9099. The only line-level SiC signal is **6909.1200 from Japan, the US and Korea**. It is worth pulling monthly with origin, beyond the "2025-12 and 2026-09 only" now asked for in row 19.

What to pull from GACC: **8486.9099** (already row 2) and **6909.1200** by origin. Row 19 currently asks for two months only; a full 2025-01 to 2026-09 run for 6909.1200 alone would be one more small download. Keep 6914.9000 and 6903.9000 (rows 17 and 18) as checks.

## Sources

- CBP ruling N342165 (2024-09-12), dicing blades → 6804.21.0090: <https://rulings.cbp.gov/ruling/N342165>
- CBP ruling N277379 (2016-08-11), CVD SiC plate for a dielectric etch chamber → 8486.90.0000: <https://rulings.cbp.gov/ruling/N277379>
- CBP ruling N034941 (2008-09-04), fused-quartz insulating and coupling rings for an etch chamber → 8547.90.0010: <https://rulings.cbp.gov/ruling/N034941>
- Japan Customs, export statistical schedule as of 2026-01-01, chapters 28, 68, 69, 82 and 84 (stored in `raw/trade_v2/customs_jp/`): <https://www.customs.go.jp/yusyutu/2026_01_01/data/j_68.htm>
- Japan Customs' advance-ruling database (事前教示回答) may hold Japanese rulings on ダイシングブレード or フォーカスリング. Its search is an interactive form and was not queried.

## GACC follow-up pulls (Quinn, 2026-10-26 evening)
- 854790 imports: 85479010 and 85479090, 2025-01..2026-09 (Q39, Q40). 2025: $86.6M ($11.2M + $75.4M); 2026 Jan-Sep: $86.8M, already
  above all of 2025. This fills the gap the TR reading flagged (8547.90 was missing from the GACC table).
- 37071000 imports 2025, re-pulled (Q41): $47.59M, identical to the first pull. The first file was not truncated; the 18% gap to
  Comtrade's China 2025 figure ($58.3M) is between the sources, not a download fault. Japan $30.7M, Taiwan $11.9M, China (re-import) $1.7M.
