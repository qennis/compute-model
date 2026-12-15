# Research brief Q7: China's HBM back end — tools, origins, legal reach and domestic substitutes

## Context
You're supporting a ChinaTalk analysis of the MATCH Act (S. 4281). The project lives in `~/Projects/MATCH`; its Monte Carlo model estimates how far China's AI compute falls behind under the bill.

**When China prioritises its AI lines, the HBM back end is one of the two places where the bill still bites.** These are the steps that turn DRAM wafers into stacked HBM: TSV etch, deposition (liners, barriers, seed), CMP, wafer thinning and grinding, temporary bonding and debonding, die-to-wafer / thermocompression and hybrid bonding, and metrology and inspection. Unlike the front end, there is almost no donor pool: 70–90% of the gap goes unfilled from year one. `hbm.headroom` also ranks in the model's sensitivity analysis.

Yet almost nothing is sourced. From B21 (grade C): no source counts the tools; TSV etch, deposition and metrology are roughly half US-origin; thinning is Japanese (Disco, Tokyo Seimitsu); bonders are Korean (Hanmi, plus others), on a lever no bill text names.

**Your job is to build the most complete public picture of this chain at CXMT and the Huawei-linked HBM consortium.**

Read first (read only; don't re-pull):
- `sourcing/B21*` (HBM back end), `sourcing/B6*` (alternative memory, CXMT HBM roadmap), `sourcing/B14*`, `sourcing/B15*`.
- `sourcing/CTS_DUV_2026.pdf`, Appendix D (HBM throughput) and Appendix E (CXMT installations).
- `TEXT_DIFF.csv` and `sourcing/B1*` (bill texts).
- `research/Q3/` (**already running**): you may read its files at any time, especially `tools_by_fab.csv`, `fabs.csv` and anything under `shared/`. Post HBM-specific findings that would help Q3 to `research/Q3/shared/FROM_Q7.md`; that one file is the only place outside your folder you may write.
- `ASSUMPTIONS.md`: the `hbm.*` rows and how the HBM groups sit in the AI subfleet.

## What you may touch
- **Write inside `~/Projects/MATCH/research/Q7/`**, plus the single file `research/Q3/shared/FROM_Q7.md`. Everything else is read-only.
- Don't open, print or copy any `*apikey.txt` file.
- Chrome, the web, Chinese- and Korean-language sources are fine. You may write and run Python inside `research/Q7/`.

## Team structure
**Three sub-teams, each one Opus 5.5 verifier supervising three Sonnet 5.5 researchers.** The verification protocol is the same as Q1–Q6: every notable claim to the sub-team's verifier, who opens the source, checks the quote and number, grades it (A/B/C/D) and tags provenance. A search snippet is not a source. Sub-teams share `research/Q7/shared/` and log cross-team questions in `shared/THREAD.md`. The Team A verifier owns the final synthesis.

### Team A: inventory and process flow
- **Process flow:** the HBM back-end process step by step, for the HBM generations CXMT and the consortium make or target (HBM2e, HBM3, HBM3e), and which tool types each step needs. Which steps are throughput bottlenecks.
- **Tool counts by fab and step:** CXMT (Hefei, Beijing, any dedicated HBM/packaging sites), the Huawei-linked consortium (e.g. XMC/Wuhan Xinxin, SwaySure, JHICC and others named in reporting), and OSATs doing HBM stacking (e.g. Tongfu, JCET) where relevant. Vendor and country of origin per tool. Sources: EIA filings (环评), prospectuses (CXMT 2025), local project approvals, customs data by HS code and province, tool vendor disclosures, press and analyst reports.
- **Capacity and headroom:** HBM wafer starts (current and planned), stacking capacity, and whether the back end or the front-end DRAM binds (this sources `hbm.headroom`).
- **Consumables and parts** specific to the back end (grinding wheels, bonding films, CMP slurries for TSV) and their origins.

### Team B: legal reach and foreign vendors
- **Does S. 4281 reach each foreign back-end tool?** For each key tool type and vendor (especially **Korean bonders** — Hanmi, Hanwha, SEMES — and **Japanese thinning/dicing** — Disco, Tokyo Seimitsu), determine whether the bill's foreign-made-item clause (any US content) or its other provisions bring it under control. Trace the US content where public (US-made components, software, technology). Do the same for the other three bill texts (`TEXT_DIFF.csv`).
- **Current controls already in force** on HBM tools and on HBM itself (the Dec 2024 BIS rules on HBM and on related equipment; Japanese and Korean measures), so the baseline is right.
- **Servicing:** who services each back-end tool in China, and whether the bill's servicing provisions reach them.
- Output a **reach matrix**: tool type × vendor × bill text → controlled (yes / no / ambiguous), mechanism, section reference, grade.

### Team C: domestic substitutes
- For each back-end step, the **Chinese toolmakers** (e.g. NAURA, AMEC, Piotech, Hwatsing, and bonding/thinning makers named in reporting): products, qualification status at CXMT or the consortium, volumes shipped, and performance gaps against the foreign tools.
- **Readiness by step:** in production / qualified / sampling / development, with dates and evidence. Estimate how fast domestic share could rise if foreign supply and servicing were cut (low / central / high, with the reasoning).
- Note where back-end substitutes are further along than front-end ones, and why.

## Outputs (in `research/Q7/`)
- **`claims.csv`**: the same schema as Q1–Q6, with a `team` column.
- **`process_flow.md`**: the back-end flow by HBM generation, with tool types per step and the bottleneck steps.
- **`tools_by_fab_step.csv`**: fab × step × tool type × vendor × origin, count low/central/high, `claim_id`s, grade.
- **`capacity.csv`**: HBM wafer starts and stacking capacity by fab over time; headroom of back end vs front end.
- **`reach_matrix.csv`**: tool type × vendor × bill text → controlled?, mechanism, section, grade.
- **`domestic_substitutes.csv`**: step × Chinese vendor → readiness, qualification evidence, volumes, gap, projected domestic share (low/central/high).
- **`model_handoff.md`**: how these should replace the model's HBM rows (tool counts, vendor/lever shares, headroom, domestic substitution, donor reach), including any new lever if Korean or Japanese tools are reached through the US-content clause. Don't edit the model.
- **`interview_questions.md`**.
- **`SUMMARY.md`**, under two pages: what's known by grade, whether the bill reaches the bonders and thinning tools, how ready China's substitutes are, and the biggest remaining uncertainties.
- **`LOG.md`**.

## Rules
- **No prior.** Don't steer toward "the HBM back end is a chokepoint" or "it isn't".
- **Every number traceable** to a quote and an opened source, or derived with steps shown.
- **Ranges over points.** Keep conflicting estimates side by side.
- **Checkpoint** outputs incrementally.
