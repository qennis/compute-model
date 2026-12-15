# Research brief Q3: China's AI-relevant fabs, what's in them, and how fast production can shift to AI chips

## Context
You're supporting a ChinaTalk analysis of the MATCH Act (S. 4281). The project lives in `~/Projects/MATCH`; its Monte Carlo model estimates how far China's AI compute falls behind under the bill.

The model splits China's fab fleet into an **AI subfleet** and the **rest**, and lets China **reallocate** parts, servicers, whole tools and product mix from the rest to the AI subfleet. Reallocation is now the largest single swing in the model: full priority takes about 7.5 months off China's delay at 16 quarters. Idle tools are among the largest swing mechanisms.

Almost all of this rests on grade-C estimates. Your job is to replace them with sourced numbers.

What we already have (read these; don't re-pull them):
- `sourcing/B14*`: fab-level installed base.
- `sourcing/B15*`: reallocation evidence.
- `sourcing/B16*`: value of the rest's output.
- `sourcing/B20*`: AI-fab inflow 2023–25. Finding: the AI fabs' share of new imports fell from about 30% to 11%, and SMIC's advanced lines are **etch-bound with scanners in slack**.
- `sourcing/B21*`: HBM back end.
- `sourcing/CTS_DUV_2026.pdf`, Appendix E (pp. 87–107): per-fab scanner estimates, province customs method, Jiufu foundation lists.
- `trade_data/`: our customs pulls, including the Dutch litho import vintages.
- `research/Q1/` and `research/Q2/`: scanner service behaviour and yield sensitivity. Reuse their claims by `claim_id`.
- `ASSUMPTIONS.md`, sections "Phase 4" and "Phase 5": how the model currently defines the fleet split, idle tools and reallocation channels.

## What you may touch
- **Write only inside `~/Projects/MATCH/research/Q3/`.** Everything else is read-only.
- Don't open, print or copy any `*apikey.txt` file.
- You may use Chrome and the web freely, read Chinese-language sources, and write and run Python inside `research/Q3/` (e.g. to parse customs data from `trade_data/`).

## Team structure
**Two teams that talk to each other.** Each is **one Opus 5.5 verifier supervising three Sonnet 5.5 researchers.** The verification protocol is the same as Q1/Q2:
- Researchers push every notable claim to their verifier.
- The verifier opens the source, checks the quote and number, grades the claim (A/B/C/D) and tags its provenance (official / independent / third-party commercial / unclear or leaked).
- A search snippet is not a source.

**Communication:** the teams share `research/Q3/shared/`.
- Team I posts fab and tool facts the dynamics team needs: which fabs are AI-relevant, tool counts, idle tools.
- Team D posts reallocation evidence that bears on fab membership or idle status.
- Each team reads the other's `shared/` posts at least at every checkpoint, and logs cross-team questions and answers in `shared/THREAD.md`.

### Team I: inventory (static)
For every Chinese fab that could be AI-relevant, plus the major rest-of-fleet fabs that act as donor pools, record:
- owner and entity; location; node and product (logic, DRAM, HBM, NAND, mature, power/analog); wafer capacity (wafers per month), over time if possible;
- **whether it is AI-relevant**, and on what evidence (Ascend dies, HBM, Entity List designation, Huawei links);
- whether it is foreign-owned and pre-existing (and so exempt);
- **tool counts by type**:
  - immersion scanners by model;
  - dry scanners;
  - **etch** (conductor/dielectric, by vendor where possible);
  - **deposition** (CVD/ALD/PVD);
  - metrology/inspection;
  - tracks;
  - HBM back end (TSV etch, thinning, bonding);
- vendor mix and country of origin;
- **idle tools, tracked separately by kind:**
  1. **warehoused / not installed** (imported but sitting in storage);
  2. **installed but not qualified** (in the fab but not yet in production);
  3. **running below capacity** (utilisation under 100%).

  For each kind, give counts or shares by fab where possible, and the evidence.

Sources to prioritise:
- **Chinese environmental impact assessment filings (环评报告 / 环境影响报告书)** for fab projects. These often list equipment by type and count. Search provincial and municipal environment bureau sites and EIA disclosure platforms. This is likely the best per-fab tool-count source available. Treat it as a core task, not a side search.
- Prospectuses and filings: CXMT's 2025 IPO prospectus, SMIC, Hua Hong, Nexchip, YMTC, and others where public.
- Local-government project approvals and investment announcements.
- Customs data by province and port (`trade_data/` plus CTS's method), to bound tool arrivals by region.
- CTS Appendix E, Jiufu foundation lists, BIS Entity List designations, TechInsights/SemiAnalysis public pieces, SEMI public extracts.
- Utilisation disclosures (SMIC and Hua Hong quarterly utilisation), and reports of warehoused tools or delayed fab ramps.

Reconcile everything to the countrywide totals: CTS's 312/343/383 Chinese-owned DUVi imports, and the Dutch import vintages.

### Team D: reallocation dynamics
How fast and how far China can shift production from the rest of the fleet to AI chips, channel by channel:
1. **Product mix inside AI fabs:** how fast SMIC's advanced lines can shift from phone or other chips to AI chips, and CXMT from commodity DRAM to HBM. Gather evidence on Huawei priority, capacity allocation, and SMIC customer mix over time.
2. **Parts cannibalisation:** documented cases of stripping tools for parts in China; part compatibility across scanner generations (NXT:1980i vs earlier NXT, 1980i vs 2050i/2100i, dry vs immersion) and across etch tool generations.
3. **Moving whole tools:** relocating and requalifying scanners, etch and deposition tools between fabs or lines. Gather typical requalification times and CTS's "diversion in place" cases (lines upgraded to new nodes, e.g. SMIC 14→12nm, CXMT's line upgrades).
4. **Moving servicers and consumables:** evidence of field service and consumables being prioritised to strategic lines.
5. **Line qualification times** for a new product or node on existing tools.

**Analogues are allowed as a backup** when China-specific evidence is thin, clearly labelled as analogues:
- TSMC, Samsung, UMC and GlobalFoundries reallocating capacity during the 2021 shortage;
- memory makers (SK hynix, Samsung, Micron) moving capacity to HBM in 2023–25;
- Russian and other sanctioned fleets cannibalising tools.

For each, record the speed (quarters), the share of capacity moved, and the constraints.

## Outputs (in `research/Q3/`)
- **`claims.csv`**: the same schema as Q1 (value, low, high, unit, uncertainty type, source title, URL, date, page/figure, verbatim quote, source type, provenance, grade, derivation, verifier status and notes). Include a `team` column.
- **`fabs.csv`** (Team I): one row per fab, with all the fields above and `claim_id` references.
- **`tools_by_fab.csv`** (Team I): fab × tool type × vendor, with count low/central/high, `claim_id`s and grade.
- **`idle_tools.csv`** (Team I): fab × idle kind (warehoused / unqualified / under-utilised), with count or share low/central/high, evidence and grade.
- **`fleet_split.md`** (Team I): the AI-subfleet vs rest split by tool group (scanners, etch, deposition, tracks, HBM back end), reconciled to the countrywide totals. Show where the reconciliation fails and why.
- **`reallocation.csv`** (Team D): one row per channel (product mix, parts, whole tools, servicers, consumables), with reachable share, lag, ramp and ceiling (low/central/high), plus China-specific vs analogue evidence and grade.
- **`reallocation.md`** (Team D): the narrative behind each channel, what binds it, and where analogues were used and why they fit or don't.
- **`model_handoff.md`**: how these results should replace the model's current fleet-split, idle-tool and reallocation rows (named as in `ASSUMPTIONS.md`), with values, ranges and grades. Don't edit the model.
- **`interview_questions.md`**: what only insiders can answer (e.g. real idle counts, requalification times at SMIC, how Huawei priority works in practice).
- **`SUMMARY.md`**, under two pages: what's known by grade, the biggest remaining uncertainties, and the implications for the model.
- **`LOG.md`**: the running log, one per team, or one with team tags.

## Rules
- **No prior.** Don't steer toward "China can easily reallocate" or "it can't". Report what the sources support.
- **Every number is traceable** to a quote and an opened source, or derived with its steps shown.
- **Ranges over points.** Where sources conflict, keep both.
- **Etch and deposition get the same care as scanners.** The record says etch binds at SMIC.
- **Checkpoint** outputs incrementally.
