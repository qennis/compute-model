# Mac mini brief: West power-side inputs to China-side depth (run tonight; zip the folder for the morning)

Paste this whole file into Claude Code on the Mac mini, in an empty folder (e.g. ~/match_power). That machine has no copy of the MATCH repo, so everything needed is here. Work in that folder only.

## Context (read once)
MATCH is a model of how US export-control bills (MATCH Act, RASA, Chip Security Act, AI OVERWATCH) delay China's AI compute, net of what Chinese retaliation costs the West. On the West side it models the US AI data-centre build-out: new compute = the smaller of finished sites and power, and each site or power source needs inputs. Chinese retaliation cuts China's share of each input; the delay depends on "cushions": stocks on hand, rerouting via third countries, non-Chinese substitute supply and how fast it ramps, how far data centres can outbid other buyers, data centres' share of each input market, spare supply at the start, and how essential each input is. Tonight's goal: give every West row the same sourcing depth as the China side. The other machine covers optics, magnets, electronics, HBM/packaging/fab materials and the chips-vs-power margin. **This brief covers the power side.**

Two retaliation cases to keep in mind: TC (truce collapses: China re-imposes licence squeezes on minerals already controlled) and R4 (broad cutoff: every Chinese input to new US AI data centres cut in full, including via Chinese content in allied goods). Also two durations: a deal ends the cut within months (as in 2025) vs the cut lasts years.

## Question
For each power-side input below, find sourced evidence for every row listed (current placeholder values are given; many are ungraded "placeholders" or ranges "widened for the robustness phase"), and propose a sourced range. Inputs:
1. **Large power transformers and distribution transformers** (`west.transformer.*`): China's share of US supply directly and embedded (e.g. Chinese cores/GOES inside Mexican/Korean units), US import data (HTS 8504.21-.23, 8504.31-.34), lead times 2024-26, stocks, data centres' share of demand, whether DCs can outbid utilities, non-Chinese capacity additions (Hitachi Energy, Siemens Energy, HD Hyundai, Hyosung, Prolec GE, WEG, Eaton...) and dates.
2. **Grain-oriented electrical steel** (`west.goes.*`): China's share direct and embedded, Cleveland-Cliffs, Japanese/Korean supply (86% of direct US imports per a prior note), stocks, ramp.
3. **Battery cells for UPS and BESS** (`west.battery.*`): China's share of US cell imports and of UPS/BESS cells; non-Chinese cell capacity (US, Korea, Japan) and dates; China's 2025 export controls on battery cathode/lithium-processing tech and graphite; stocks.
4. **Solar PV** (`west.pv.*`) where it feeds data-centre power (solar+storage): China share incl. SEA-assembled modules, AD/CVD, stocks.
5. **Yttrium for gas-turbine coatings** (`west.yttrium.*`, `west.src.gas.*`): China share, 2025-26 export data (US imports fell ~45%, Japan's ~99%), turbine makers' stocks (GE Vernova reported stockpiling with the US government), non-Chinese yttrium supply and dates, turbines' share of new DC power.
6. **NEW inputs not yet in the model** (propose rows in the same style): switchgear and breakers, HV cable, backup diesel generators/gensets, gas-turbine parts other than coatings, chillers/CDUs/heat exchangers. For each: China's share direct and embedded, US dependence, stocks, substitutes and ramp, DC share and outbidding.
7. **Cross-cutting**: the non-China "gate" on new power (`west.gate0`, `west.gate_growth`: how fast US data-centre power can grow absent China), and `west.supply_slack`. Any evidence on idle/unpowered GPUs vs power waiting for chips (Nadella late-2025 remark; neocloud delivery delays; trackers) is welcome but the other machine leads on it.

## Current rows (from params/west.csv; value low/central/high; note truncated)

| param | low | central | high | unit | note |
|---|---|---|---|---|---|
| west.P_W0 |  | 1 |  | power | Normalized. |
| west.gate0 | 0.08 | 0.13 | 0.2 | share of P_W0 per quarter | Non-China gate on new power at t=0. [Overnight cycle 0: range was 0.03/0.04/0.06; widened for the robustness phase.] [2026-10-11 research: r |
| west.gate_growth | -0.02 | 0.03 | 0.13 | per quarter | [Overnight cycle 0: range was 0.02/0.03/0.04; widened for the robustness phase.] [2026-10-11 research: range was 0.01/0.03/0.05; widened onl |
| west.chip_margin | -0.2 | 0 | 0.2 | ratio | N_W*p_W over baseline P_W*eta_W: the West is mildly power-bound. [Overnight cycle 0: range was 0/0.05/0.15; widened for the robustness phase |
| west.transformer.china_share | 0.015 | 0.04 | 0.2 | share | Direct share only, since GOES is now its own input (2026-10-09): China is 2.2% of >100 MVA units and at most 6.5% of any grid-class line (P3 |
| west.transformer.stock_months | 1.0 | 3 | 12.0 | months | [Overnight cycle 0: range was 1/3/6; widened for the robustness phase.] |
| west.transformer.lever |  | Z |  | lever |  |
| west.transformer.q |  | 1 |  | units/unit power | Normalized: per unit of power in either segment. |
| west.transformer.e |  | 0 |  | units/quarter | Other drains on the stock; none in the toy. |
| west.transformer.supply_ratio0 | 0.6 | 1.2 | 1.8 | ratio | Baseline supply capacity over gate demand at t=0. Below 1 means the input binds before the gate. Set so the gate binds about half the time.  |
| west.transformer.supply_growth | 0.02 | 0.05 | 0.07 | per quarter | [Overnight cycle 0: range was 0.03/0.04/0.05; widened for the robustness phase.] [2026-10-11 research: range was 0.02/0.04/0.06; primary: Ce |
| west.transformer.sub_cover | 0.0 | 0.5 | 1.0 | share of China share | Substitution s_j at the end of the ramp. [Overnight cycle 0: range was 0.25/0.5/0.75; widened for the robustness phase.] |
| west.transformer.sub_start_yr |  | 2027 |  | year |  |
| west.transformer.sub_end_yr | 2028.0 | 2029 | 2033.0 | year | [Overnight cycle 0: range was 2028/2029/2031; widened for the robustness phase.] |
| west.battery.china_share | 0.25 | 0.45 | 0.9 | share | China's share of US cell *supply*, revised 2026-10-09: 66.5% of import tonnage (Q2 2026, S&P; P3S-016, A) x imports' ~2/3 of supply in 2025  |
| west.battery.stock_months | 1.0 | 2 | 12.0 | months | No aggregate inventory exists. Ledger proxies (P3S-065, C-grade, derived): 3-12 months of national installs; one developer's safe-harbored s |
| west.battery.lever |  | Z |  | lever | MOFCOM No. 58 (suspended). |
| west.battery.q |  | 1 |  | units/unit power | Normalized: cells per unit of storage/UPS power. |
| west.battery.e |  | 0 |  | units/quarter |  |
| west.battery.supply_ratio0 | 0.6 | 1.2 | 1.8 | ratio | Baseline cell supply capacity over storage-segment demand at t=0. [Overnight cycle 0: range was 1/1.05/1.3; widened for the robustness phase |
| west.battery.supply_growth | 0.02 | 0.03 | 0.06 | per quarter | [Overnight cycle 0: range was 0.02/0.03/0.04; widened for the robustness phase.] |
| west.battery.sub_cover | 0.0 | 0.5 | 1.0 | share of China share | Share of the Chinese supply replaced at the end of the ramp, revised 2026-10-09. US cell capacity ~20 GWh (Mar 2026) heading to ~50 GWh by e |
| west.battery.sub_start_yr |  | 2027 |  | year |  |
| west.battery.sub_end_yr | 2028.0 | 2029 | 2033.0 | year | Balance around 2028 per Benchmark (P3S-067); FEOC sourcing effects for 'two to four years' from 2026 (P3S-064). [Overnight cycle 0: range wa |
| west.goes.china_share | 0.05 | 0.15 | 0.35 | share | Sub-tier: Chinese share of the GOES inside US-bound transformers = Mexico's share of large-transformer imports (630 of 2,268 units, 28%; P3S |
| west.goes.stock_months | 1.0 | 2 | 12.0 | months | Mexican core-steel inventory is unknown (P3 memo, dispute 1). Placeholder. [Overnight cycle 0: range was 1/2/6; widened for the robustness p |
| west.goes.lever |  | Z |  | lever | Placeholder. |
| west.goes.q |  | 1 |  | units/unit power | Placeholder. |
| west.goes.e |  | 0 |  | units/quarter | Placeholder. |
| west.goes.supply_ratio0 | 0.6 | 1.2 | 1.8 | ratio | Placeholder. [Overnight cycle 0: range was 1/1.05/1.3; widened for the robustness phase.] [2026-10-10: range was 0.5-1.5; now a multiplier o |
| west.goes.supply_growth | 0.02 | 0.03 | 0.06 | per quarter | Placeholder. [Overnight cycle 0: range was 0.02/0.03/0.04; widened for the robustness phase.] |
| west.goes.sub_cover | 0.0 | 0.5 | 1.0 | share of China share | Placeholder. Cliffs DLA contract ~11 kt/yr; Japan and Korea supply 86% of direct US GOES imports (P3S-026). [Overnight cycle 0: range was 0. |
| west.goes.sub_start_yr |  | 2027 |  | year | Placeholder. |
| west.goes.sub_end_yr | 2028.0 | 2029 | 2033.0 | year | Placeholder. [Overnight cycle 0: range was 2028/2029/2031; widened for the robustness phase.] |
| west.src.grid.share | 0.3 | 0.55 | 0.75 | weight | Used only with west_mode: sites. Grid interconnection as a share of new data-centre power (weights are normalised over sources). No survey s |
| west.src.gas.share | 0.2 | 0.35 | 0.6 | weight | Used only with west_mode: sites. On-site or dedicated gas. Turbine backlog sits in the gate (P3A-020); no China input coded (yttrium coating |
| west.src.solar_storage.share | 0.02 | 0.12 | 0.4 | weight | Used only with west_mode: sites. Power that depends on new grid-scale storage (solar plus storage, or storage that makes an interconnection  |
| west.catchup | 0.0 | 0.3 | 1.0 | share of gate | Used only with west_mode: sites. How far above its gate a layer can build while it has a backlog. 0 means lost quarters are never made up. N |
| west.battery.q_site | 0.005 | 0.04 | 0.5 | units/unit power | Used only with west_mode: sites. UPS cells per unit of site power, relative to cells per unit of solar-plus-storage power (minutes of backup |
| west.transformer.dc_share | 0.05 | 0.15 | 0.4 | share | Used only with west_mode: sites. Data centres' share of this input's whole market. Placeholder. |
| west.transformer.outbid | 0.0 | 0.3 | 1.0 | share | Used only with west_mode: sites. Share of other buyers' remaining supply that data centres can take in a shortage. 0 is proportional rationi |
| west.transformer.alpha | 0.0 | 0.3 | 1.0 | share | Used only with west_mode: sites. Response: share of the lost Chinese supply replaced by extra non-Chinese supply after resp_lag_q. Mirrors t |
| west.transformer.resp_lag_q | 4.0 | 8 | 20.0 | quarters | Used only with west_mode: sites. Lag of that response. No source. [2026-10-11 research: range was 2/6/12; primary: announced plants take 4-5 |
| west.goes.dc_share | 0.05 | 0.15 | 0.4 | share | Used only with west_mode: sites. Data centres' share of this input's whole market. Placeholder. |
| west.goes.outbid | 0.0 | 0.3 | 1.0 | share | Used only with west_mode: sites. Share of other buyers' remaining supply that data centres can take in a shortage. 0 is proportional rationi |
| west.goes.alpha | 0.0 | 0.3 | 1.0 | share | Used only with west_mode: sites. Response: share of the lost Chinese supply replaced by extra non-Chinese supply after resp_lag_q. Mirrors t |
| west.goes.resp_lag_q | 2.0 | 6 | 12.0 | quarters | Used only with west_mode: sites. Lag of that response. No source. |
| west.battery.dc_share | 0.02 | 0.2 | 0.5 | share | Used only with west_mode: sites. Data centres' share of this input's whole market. Placeholder. [2026-10-11 research: range was 0.05/0.2/0.5 |
| west.battery.outbid | 0.0 | 0.3 | 1.0 | share | Used only with west_mode: sites. Share of other buyers' remaining supply that data centres can take in a shortage. 0 is proportional rationi |
| west.battery.alpha | 0.0 | 0.3 | 1.0 | share | Used only with west_mode: sites. Response: share of the lost Chinese supply replaced by extra non-Chinese supply after resp_lag_q. Mirrors t |
| west.battery.resp_lag_q | 2.0 | 6 | 12.0 | quarters | Used only with west_mode: sites. Lag of that response. No source. |
| west.pv.dc_share | 0.02 | 0.1 | 0.6 | share | Used only with west_mode: sites. Data centres' share of this input's whole market. Placeholder. [2026-10-11 research: range was 0.02/0.1/0.3 |
| west.pv.outbid | 0.0 | 0.3 | 1.0 | share | Used only with west_mode: sites. Share of other buyers' remaining supply that data centres can take in a shortage. 0 is proportional rationi |
| west.pv.alpha | 0.0 | 0.3 | 1.0 | share | Used only with west_mode: sites. Response: share of the lost Chinese supply replaced by extra non-Chinese supply after resp_lag_q. Mirrors t |
| west.pv.resp_lag_q | 2.0 | 6 | 12.0 | quarters | Used only with west_mode: sites. Lag of that response. No source. |
| west.pv.china_share | 0.02 | 0.3 | 0.9 | share | Used only with west_mode: sites. Solar modules and inverters for solar-plus-storage: direct Chinese share is small after tariffs, the sub-ti |
| west.pv.stock_months | 2.0 | 6 | 24.0 | months | Used only with west_mode: sites. Placeholder. [2026-10-11 research: range was 2/6/18; high end widened only: safe-harboured pipeline 216-240 |
| west.pv.lever |  | Z |  | lever | Placeholder. |
| west.pv.q |  | 1 |  |  | Placeholder. |
| west.pv.e |  | 0 |  |  | Placeholder. |
| west.pv.sub_start_yr |  | 2027 |  |  | Placeholder. |
| west.pv.supply_ratio0 | 0.6 | 1.2 | 1.8 | ratio | Used only with west_mode: sites. Placeholder. [2026-10-10: range was 0.5-1.5; now a multiplier on west.supply_slack under west_mode: sites ( |
| west.pv.supply_growth | 0.02 | 0.03 | 0.06 | per quarter | Used only with west_mode: sites. Placeholder. |
| west.pv.sub_cover | 0.0 | 0.5 | 1.0 | share of China share | Used only with west_mode: sites. Placeholder. |
| west.pv.sub_end_yr | 2028.0 | 2029 | 2033.0 | year | Used only with west_mode: sites. Placeholder. |
| west.battery.upkeep | 0.01 | 0.03 | 0.06 | share of installed per quarter | Used only with west_mode: sites. Replacement demand of running sites, as a share of the installed amount per quarter. UPS battery strings la |
| west.transformer.upkeep | 0.0005 | 0.002 | 0.006 | share of installed per quarter | Used only with west_mode: sites. Replacement demand of running sites, as a share of the installed amount per quarter. Transformer failures a |
| west.supply_slack | 1.0 | 1.5 | 2.0 | ratio | Used only with west_mode: sites. Common factor on every input's supply capacity over baseline demand (x the input's own supply_ratio0). With |
| west.transformer.supply_own | 0.65 | 0.8 | 1.05 | ratio | Used only with model.west_supply own or own_net. Transformer supply capacity over baseline demand, in place of supply_slack x supply_ratio0. |
| west.goes.supply_own | 0.65 | 0.9 | 1.5 | ratio | Used only with model.west_supply own or own_net. Electrical steel supply over baseline demand. Wide: the evidence is qualitative (NLR: one U |
| west.battery.supply_own | 0.8 | 1.8 | 3.0 | ratio | Used only with model.west_supply own or own_net. Cell supply over baseline demand. Wide: world capacity is 2-2.5 x demand (IEA, read as snip |
| west.pv.supply_own | 1.0 | 1.9 | 2.5 | ratio | Used only with model.west_supply own or own_net. PV supply over baseline demand. Wide: one 2026 secondary puts Chinese module capacity at ab |
| west.battery.spare_china | 0.6 | 0.9 | 1.0 | share | Used only with model.west_supply own or own_net. Chinese share of spare cell capacity, in place of west.spare_china_share. China has about 8 |
| west.pv.spare_china | 0.6 | 0.9 | 1.0 | share | Used only with model.west_supply own or own_net. Chinese share of spare PV capacity. China holds over 80% of every PV stage and about 95% of |
| west.src.grid.input_dep | 0.1 | 0.3 | 0.6 | share | Used only with model.west_grid_inputs. Share of new grid-served power that needs new cells and PV, at the solar-plus-storage rates. Solar an |
| west.src.gas.input_dep | 0.3 | 0.6 | 1.0 | share | Used only with model.west_gas_inputs. Share of new gas power that is turbines with yttria coatings; the rest is engines and fuel cells. Enve |
| west.yttrium.china_share | 0.5 | 0.9 | 1.0 | share | Used only with model.west_gas_inputs. Yttrium for thermal-barrier coatings on turbine blades. China is nearly the only source of yttrium oxi |
| west.yttrium.stock_months | 3.0 | 9 | 24.0 | months | Used only with model.west_gas_inputs. GE Vernova is building yttrium stocks with the US government and had inventory into 2026 (Reuters via  |
| west.yttrium.lever |  | Z |  | lever | Used only with model.west_gas_inputs. MOFCOM Announcement 18 (April 2025), live and outside the truce. |
| west.yttrium.q |  | 1 |  |  | Used only with model.west_gas_inputs. Placeholder. |
| west.yttrium.e |  | 0 |  |  | Used only with model.west_gas_inputs. Placeholder. |
| west.yttrium.supply_ratio0 | 0.6 | 1.2 | 1.8 | ratio | Used only with model.west_gas_inputs. Placeholder (x west.supply_slack). |
| west.yttrium.supply_growth | 0.02 | 0.03 | 0.06 | per quarter | Used only with model.west_gas_inputs. Placeholder. |
| west.yttrium.sub_cover | 0.0 | 0.5 | 1.0 | share of China share | Used only with model.west_gas_inputs. Placeholder. |
| west.yttrium.sub_start_yr |  | 2028 |  | year | Used only with model.west_gas_inputs. No new non-Chinese yttrium oxide before 2028 (press, snippets). |
| west.yttrium.sub_end_yr | 2029.0 | 2030 | 2034.0 | year | Used only with model.west_gas_inputs. Placeholder. |
| west.yttrium.dc_share | 0.005 | 0.03 | 0.15 | share | Used only with model.west_gas_inputs. Data-centre turbines' share of the yttrium market (phosphors, ceramics and other coatings take most of |
| west.yttrium.outbid | 0.0 | 0.3 | 1.0 | share | Used only with model.west_gas_inputs. Share of other buyers' remaining supply that turbine makers can take in a shortage. Placeholder. [2026 |
| west.yttrium.alpha | 0.0 | 0.3 | 1.0 | share | Used only with model.west_gas_inputs. Share of the lost Chinese supply replaced after resp_lag_q. Placeholder. |
| west.yttrium.resp_lag_q | 4.0 | 8 | 14.0 | quarters | Used only with model.west_gas_inputs. Placeholder. |
| west.yttrium.pre_cut | 0.3 | 0.7 | 0.95 | share | Used only with model.west_gas_inputs. Share of the Chinese supply already withheld: US yttrium imports reported down about 95% in 2026 (pres |
| west.yttrium.reroute | 0.0 | 0.3 | 0.8 | share | Used only with model.west_gas_inputs. Share of a cut that still arrives through third countries. Placeholder. |
| west.yttrium.design_out | 0.0 | 0.3 | 0.8 | share | Used only with model.west_gas_inputs. Alternative coatings; GE Vernova says it is evaluating them. Placeholder. |
| west.yttrium.design_lag_q | 4.0 | 8 | 16.0 | quarters | Used only with model.west_gas_inputs. Placeholder. |
| west.battery.site_alt | 0.2 | 0.7 | 1.0 | share | Used only with model.west_site_alt. Share of a site's UPS cell need (new sites and replacements) that can be met without Chinese exposure on |
| west.battery.site_alt_lag_q | 0.0 | 2 | 8.0 | quarters | Used only with model.west_site_alt. Time before sites can switch. VRLA strings are catalogue items for existing UPS designs (a quarter or tw |
| west.transformer.stock_own | 0.0 | 0.5 | 3.0 | months | Read under model.west_stock: own (default since debate 23), in place of west.transformer.stock_months (1 / 3 / 12, no source). Buffer stock  |
| west.goes.reroute | 0.0 | 0.4 | 0.8 | share | Read under model.west_even_rows (default since the stack debate, 2026-10-11). Share of a Chinese cut on electrical steel that still arrives  |
| west.gate_ceiling | 3.8 | 6.4 | 10.3 | multiple of P_W0 | Used only with model.west_gate_shape: ceiling. Highest planned energized AI power at the end of the run (2035Q4) over the installed base at  |
| west.gate_break_yr | 2029.0 | 2031 | 2034.0 | year | Used only with model.west_gate_shape: two. Decimal year from which west.gate_growth is multiplied by west.gate_late_share (2031 = from 2031Q |
| west.gate_late_share | 0.0 | 0.33 | 1.0 | share | Used only with model.west_gate_shape: two. Share of west.gate_growth that applies from west.gate_break_yr on. 1 is one constant rate for the |

## Process (use subagents; you have the whole machine)
1. **Researchers** (one per input, in parallel): collect candidate claims. Each claim = one quantity from one source. Search English, Chinese, Japanese and Korean sources where relevant. Prefer filings, customs/trade data (US Census, USITC DataWeb, China customs), official statistics, regulator documents (DOE, FERC, EIA, NERC), company calls and 10-K/20-F, then credible trade press.
2. **A verifier** who did not collect them re-opens every source and marks each claim accepted / corrected / rejected with notes.
3. **A checker** traces each proposed range to its claims and re-opens a sample of high-weight sources.

## Rules
- **Claims schema** (CSV, exactly these columns): `claim_id,quantity,item,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,source_type,provenance,grade,derivation,depends_on,verifier_status,verifier_notes,supersedes,notes`. Claim ids `PW-<input>-NNN`. Numbers only in value/low/high; verbatim quote (original language) in `quote`, translation in `quote_en`.
- **Grades:** A primary, recent, specific (filings, official data, regulations); B credible secondary citing primary data; C weak/vague/old/inferred; D assumption or judgement (say what it rests on in `depends_on`/`derivation`). Every A or B claim with a URL needs a verbatim quote.
- **Save the source text** for every URL you cite as `sources/<claim_id>.txt` (page text as fetched, with URL and fetch date at the top) so the other machine can re-check quotes.
- Record evidence against expectations with the same care. No prior.
- Never sign in anywhere; respect robots.txt; no spoofed user agents; if a site wants a contact in the User-Agent, use a generic client name, not a personal email. Do not use paid scraping services.
- Dates: today is 2026-11-13. Mark anything older than 2025 as such.

## Deliverables (in the working folder)
1. `claims.csv` (schema above), verified.
2. `proposals.csv`: `param_id, low, central, high, unit, grade, evidence_ids (claim ids), method (transformation/bounding/pooling/judgement), reason` for every row in the table above, plus proposed NEW rows for item 6 (same columns, with a short `meaning` column).
3. `SUMMARY.md` (under 2,000 words): per input, what was found, the proposed ranges with claim ids, and the biggest remaining unknowns; a short section on what the evidence implies for the cushions overall (does the West have months of stock? can data centres outbid? how fast does non-Chinese supply grow?).
4. `interview_questions.md` for what documents cannot settle.
5. `LOG.md`: sources opened, dead ends, verifier and checker findings.
6. `sources/` folder.
Then: `cd .. && zip -r match_power_$(date +%Y%m%d).zip <folder>`. Quinn will bring the zip over in the morning.
