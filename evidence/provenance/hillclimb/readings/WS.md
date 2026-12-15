# WS: the elicitation's West module (D-HC-03)

T34 (`west.src_flex_lag_q`, data-centre power) and T35 (`west.nd_magnet.soften_full_q`, magnets) are now a separate West module,
put to grid / data-centre power and rare-earth magnet experts and scored on calibration seeds from their own fields. This block
wrote those seeds, gave every question a module, and made the package build and score the two modules apart. No parameter,
derivation, evidence row, model code or target text changed. Status stays "draft, not sent"; nothing was sent to anyone.

## What changed

- `validation/elicitation/questionnaire.yaml`: every question has `module: equipment | west` (T34, T35 west; the other eight
  targets and S1 to S12 equipment); a `modules` block (each module's experts; `uses_scenario`: the West copy has no shared
  scenario, since T34 and T35 each state their own conditions and the MATCH Act scenario is about tools); eight new seeds S13 to
  S20 (module west), each with `captures` (evkit capture ids) and `source` (the record and the exact figures quoted). The West
  seeds carry no evidence ids: they are calibration seeds, not evidence. Version stays 5, with a header note.
- `pipeline/validation/elicitation_package.py`: `build` writes one experts' copy, answer sheet and key per module. The equipment
  module keeps the old file names; the West's have a `_west` suffix. It refuses, writing nothing, if a question has no known module or
  if any seed answer of either module appears in either copy, as stored or with thousands separators. `collect DIR --module M`
  uses the module's key and writes `answers.csv` / `answers_west.csv`.
- `pipeline/validation/cooke.py`: `--module M` scores one module's experts on that module's seeds only and writes
  `expert_scores[_west].csv` and `decision_maker[_west].csv`. A smoke run on synthetic answers gave 8 seeds and 2 targets for the West;
  its outputs were deleted.
- Rebuilt: `docs/elicitation/questionnaire_for_experts.md` (equipment, now 20 questions: 12 seeds and 8 targets; codes reshuffled
  because T34 and T35 left), `answer_sheet.csv`, `validation/elicitation/question_key.csv`; new `questionnaire_for_experts_west.md`
  (10 questions: 8 seeds, T34, T35), `answer_sheet_west.csv`, `question_key_west.csv`.
- `workflow/Snakefile` (rule elicitation_package lists the West files as outputs), `docs/elicitation/protocol.md` (materials,
  seeds, experts, procedure).
- Tests (`tests/test_validation.py`): the copies test now checks each module's key and copy; a new test checks that the West module
  holds exactly T34 and T35 and 6 to 8 seeds, each with captures and a source; and a new test checks that the package refuses a seed
  answer of either module in either copy (with separators), refuses a question without a known module, writes nothing on refusal,
  and gives the scenario only to the equipment copy.

## The seeds

Every answer is quoted from a record captured with evkit into the main checkout's store (`evidence/evkit/store`, no campaign).
Where the record gives months or tariff lines, the answer is the sum of the rows named in `source`. All are dated after their
reference period and well before the module could be sent. Four are on magnets and four on data-centre power.

| id | quantity | answer | source | capture |
|---|---|---|---|---|
| S13 | China's exports of rare-earth permanent magnets (8505.1110) to all destinations, 2025 | 57,401.342 t | GACC, via `trade_data/out/C1_gacc_china_magnet_exports_monthly.csv`, `to_world_tonnes`, sum of the twelve 2025 months | C-4ed6cd2c4ac647ac (manual) |
| S14 | US imports of sintered NdFeB magnets (HTS 8505.11.0070), all countries, 2025 | 6,141.276 t | Census API pull `trade_data/clean/census_us_imports.csv`, partner WORLD, `qty2` 6,141,276 kg over 202501-202512; restated in `C1_census_ndfeb_tonnes_monthly.csv` and `tables.md` ("2025 \| 5,548 \| 6,141") | C-07743c61dd284e35, C-9d465a9e8a95de40 (manual) |
| S15 | Average NdPr oxide (99% min., FOB) price, 2025 | 69 USD/kg | USGS Mineral Commodity Summaries 2026, Rare Earths, salient statistics (Argus): "92 124 75 55 69" for 2021 to 2025e | C-95431c9bfa536488 |
| S16 | MP Materials' NdPr oxide production, 2025 | 2,599 t | MP Materials FY2025 10-K: "NdPr Production Volume (MTs) 2,599 1,294 200" | C-85d3ab082dea4bab |
| S17 | US imports of liquid-dielectric transformers 650 kVA-10 MVA (HTS 8504.22), all countries, 2025 | 2,110.1 USD m | Census API pull, partner WORLD, lines 8504220040 (811,401,243) and 8504220080 (1,298,696,684), 202501-202512 | C-07743c61dd284e35 (manual) |
| S18 | US utility-scale solar capacity added, 2025 | 27.2 GW | EIA Today in Energy, 20 Feb 2026: "in 2024 (30.8 GW) and in 2025 (27.2 GW)" | C-fb92962eeed8494a |
| S19 | US electricity sales to the commercial sector, 2025 | 1,493.486 TWh | EIA Electric Power Monthly (24 Sep 2026), Table 5.1: "2025 1,514,993 1,493,486 1,042,217 7,311 4,058,007" (thousand MWh; preliminary) | C-952efcacac1e6c83 |
| S20 | ERCOT large-load interconnection queue, 26 Mar 2026 | 410 GW | ERCOT board, 20-21 Apr 2026, Item 9, slide 3: "approximately 410 GW of Large Loads seeking interconnection, of which ~87% are data centers" | C-aa9911d7edd840fb |

Scales: log for all except S19, which is linear because experts' ranges will be narrow relative to its level.

### Why an expert could estimate each one but would not know it exactly

- **S13.** Magnet-supply analysts track China's magnet exports and know the order (about 5,000 t a month). 2025 includes the
  April-June licensing trough (1,239 t in May), so the annual total depends on how deep and how long they think the dip was. Nobody
  quotes the 2025 total to two significant figures.
- **S14.** US magnet buyers and analysts know the US imports a few thousand tonnes of sintered magnets a year, mostly from China.
  The 2025 total is in the Census data but is rarely published as a single figure.
- **S15.** Magnet and rare-earth people follow NdPr prices weekly. A yearly average is still a judgement about the path through a
  volatile year (55 USD/kg in 2024 on the same series), and the USGS figure is an Argus FOB series, not the Chinese domestic
  price most people quote.
- **S16.** The industry follows MP Materials' ramp of separated NdPr. The 2025 tonnage (double 2024's 1,294 t) is in the 10-K.
  People remember quarterly figures and the ramp's direction, not the annual sum.
- **S17.** Transformer and data-centre electrical people know medium-voltage transformer imports surged. The 2025 dollar value of
  the 650 kVA-10 MVA class is in Census data only, not in trade press.
- **S18.** Grid and power-development experts know the EIA additions series. 2025 solar fell from 2024's record, and by how much is
  what an expert has to judge.
- **S19.** Utility and data-centre load analysts know commercial sales are about 1,400-1,500 TWh and rising with data centres.
  The exact 2025 level and its growth (2.9% over 2024) are not commonly known.
- **S20.** ERCOT's large-load queue is widely discussed (about 230 GW at end-2025: the same slide says the queue grew by 178 GW
  since then). Its March 2026 level, after a quarter of 198 new requests, tests how fast an expert thinks it grew. The answer is ERCOT's own rounded figure
  ("approximately 410 GW").

### Kept away from the model's evidence

None of the eight quantities is a derivation's evidence for a parameter (`evidence/tables/derivations.csv`, checked by evidence
id and by figure), so no expert answer to a seed can feed back into the model. Seed answers only weight experts, and only target
answers can become proposed ranges. Near-misses deliberately avoided:
- US imports of >100 MVA transformers (HTS 8504.23.0080, 2025 units) are TD-010, evidence for `west.transformer.china_share` and
  `supply_growth`, so S17 uses the 650 kVA-10 MVA class (HTS 8504.22) instead.
- LBNL's interconnection-queue totals (end-2025, 2,060 GW) are P3S-037 / P3A-022, so no queue seed comes from LBNL.
- GE Vernova's gas backlog (Q2 2026) underlies `west.src.gas.share` (P3A-020-c1), so no gas-turbine seed was used.
- China's rare-earth mine output (USGS, 270,000 t) equals the published quota that experts know exactly, so S15 takes the price
  line instead.
- `west.nd_magnet.origin_share` uses the China share of US 8505.11 imports (TD-017). S14 is the all-country total, not the share.
- The magnet backtest (pipeline/validation/episodes.py) uses the depth of the April-June 2025 trough. S13 is the annual total.

## Captures (evkit, store of the main checkout, no campaign)

| capture | what | used |
|---|---|---|
| C-4ed6cd2c4ac647ac | manual: trade_data/out/C1_gacc_china_magnet_exports_monthly.csv | S13 |
| C-9d465a9e8a95de40 | manual: trade_data/out/C1_census_ndfeb_tonnes_monthly.csv | S14 |
| C-07743c61dd284e35 | manual: trade_data/clean/census_us_imports.csv (16 MB; the project's Census API pull of 2026-10-08) | S14, S17 |
| C-95431c9bfa536488 | http: USGS MCS 2026, rare earths (PDF) | S15 |
| C-85d3ab082dea4bab | http: MP Materials FY2025 10-K (SEC EDGAR) | S16 |
| C-fb92962eeed8494a | http: EIA Today in Energy, id 67205 | S18 |
| C-952efcacac1e6c83 | http: EIA Electric Power Monthly, Table 5.1 | S19 |
| C-aa9911d7edd840fb | http: ERCOT board, Item 9, April 2026 (PDF) | S20 |
| C-8f18ecde7db528b2 | manual: trade_data/out/B1_us_transformers.csv | not used (its all-country totals are summed from Comtrade tariff lines and differ by about 1.4% from Census's WORLD rows; S17 uses Census) |
| C-1879de4bcc48715d | http: Census International Trade API query | not used (the API now redirects keyless requests to its missing-key page; the capture holds that page) |

All with `--no-unblock`. `index.jsonl` in the main checkout gained these ten lines; the lead commits it.

## For the lead at merge

- Commit the main checkout's `evidence/evkit/store/index.jsonl` (ten new captures, above).
- If another block changes the questionnaire (re-selection, target texts), keep the `module` field on every question: `build`
  refuses a question without one. Rebuild with `python -m pipeline.validation.elicitation_package build`.
- No deviation, no FIX entry: no model, parameter, plan or scenario change (the questionnaire is a draft, not sent).
