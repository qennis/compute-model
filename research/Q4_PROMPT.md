# Research brief Q4 + Q6: China's AI chip stock, how it changes, and non-fab compute flows

## Context
You're supporting a ChinaTalk analysis of the MATCH Act (S. 4281). The project lives in `~/Projects/MATCH`; its Monte Carlo model estimates how far China's AI compute falls behind under the bill.

The bill slows the flow of new Chinese-made AI chips. How much that delays China depends on the **stock** those new chips add to. The four parameters that now top the model's sensitivity ranking all describe that stock, and all are grade C or unsourced:
- **Starting stock** (`conv.N_Z0_quarters`, Sobol 0.31): China's AI chip stock, expressed as quarters of current output.
- **Retirement** (`conv.rho`, 0.34): how fast chips leave the stock.
- **Compute growth per chip** (`conv.chip_growth_q`, 0.22): how fast each new chip generation outperforms the last.
- **Old chips kept under scarcity** (`conv.keep_share`, 0.22): how much retirement slows when new chips are scarce.

Your job is to source these, **with one change in definition: the stock that matters is frontier-usable compute**, not every AI chip in China. Chips scattered across small provincial or government data centres, in clusters too small or too remote to train or serve frontier models, should be counted separately and excluded from the headline stock.

Read first (read only; don't re-pull what's there):
- `sourcing/B9*` and `sourcing/B9b*`: non-fab compute (licensed imports, smuggled chips, the stockpile of foreign-made dies, rented compute abroad).
- `sourcing/B7*`: data-centre power and occupancy (24–40 GW fleet, AI halls over 70% full).
- `sourcing/B8*`: compute to capability.
- `ASSUMPTIONS.md`: the `conv.*` rows and the use-share and idle rows (`conv.use_share`, `conv.idle_usable`), which overlap with the frontier-usable definition.
- `research/Q3/`, if it exists by the time you run: Q3 covers fab-level output that feeds new chips.

## What you may touch
- **Write only inside `~/Projects/MATCH/research/Q4/`.** Everything else is read-only.
- Don't open, print or copy any `*apikey.txt` file.
- Chrome, the web and Chinese-language sources are fine. You may write and run Python inside `research/Q4/`.

## Team structure
**Two groups.** The stock team is **one Opus 5.5 verifier supervising four Sonnet 5.5 researchers** (below). The Q6 flows group (three verifier-led sub-teams) is described after it. The verification protocol is the same as Q1–Q3:
- Researchers push every notable claim to the verifier.
- The verifier opens the source, checks the quote and number, grades the claim (A/B/C/D) and tags its provenance.
- A search snippet is not a source.

Suggested split:
- **R1: stock and inflow by vintage.** Ascend output by generation and year (910B, 910C, 950 and successors). Nvidia China shipments by model and year (A100, A800, H800, H20, H200, and any later licensed parts). Smuggled-chip estimates. The stockpile of foreign-made dies. Build a **vintage table** of the stock, 2020 to today.
- **R2: frontier-usable vs scattered.** Split the stock by **owner and cluster type**. See "How to find the frontier-usable share" below.
- **R3: retirement, separately by mechanism.** Retirement has two mechanisms, and **both must be sourced and modelled separately**:
  - **Physical failure:** GPU/accelerator failure and attrition rates in large clusters (e.g. published failure rates from large training runs, data-centre reliability studies), and HBM and board failure.
  - **Economic retirement:** replacement when power, space or cost per FLOP makes an old chip uneconomic. Sources: depreciation policies in Chinese cloud and AI company filings (Alibaba, Tencent, Baidu, ByteDance where disclosed) and Western comparators (hyperscaler server lives). Also evidence on refresh cycles.

  Then the **scarcity response**: evidence that economic retirement slows or stops when new chips are scarce (A100s and older chips kept running in China after 2022; secondary markets in old GPUs; rental prices of old chips). This sources `keep_share`.
- **R4: compute growth per chip.** Performance per chip (dense BF16/FP16 and FP8 FLOPS, memory bandwidth, interconnect) across Ascend generations and Huawei's announced roadmap, with the dates each generation reached volume. Compare with Nvidia's generations. Also look at effective performance at cluster level (e.g. CloudMatrix-type system results) where reported.

### Q6: non-fab compute flows (three sub-teams, each one Opus 5.5 verifier supervising three Sonnet 5.5 researchers)
Same verification protocol. **Each stream below (Q6-R1 rented, Q6-R2 licensed, Q6-R3 smuggling) is its own verifier-led sub-team.** Concession linkage and projections are shared across the three; the Q6-R1 verifier owns the final `nonfab_flows.csv` and resolves conflicts. This team covers **forward flows and growth** of compute China gets from outside its own fabs. R1 above covers the **historical stock** of those streams; the two teams share `research/Q4/shared/` and log cross-team questions in `shared/THREAD.md`, so nothing is pulled twice.

In the model, the growth of rented compute (`nonfab.rented.growth_q`, Sobol 0.20), licensed-import growth (`nonfab.licensed.growth_q`, 0.10) and the rented share (`nonfab.rented.share`, 0.09) are among the top drivers. All are unsourced. Read `sourcing/B9b*` first.

- **Q6-R1: rented compute abroad** (the top priority).
  - Chinese labs' use of clusters outside China: Malaysia, Singapore, Indonesia, the Gulf, other hosts. Cover size, growth, renters, cloud providers, and contract terms where reported.
  - The rules governing remote access, current and pending: US rules on cloud and remote access, host-country rules, and provider policies. For each, record how fast access could be cut.
  - **Count rented compute as frontier-usable, but flag it as the most revocable stream.** Record the evidence on how quickly it could be switched off.
- **Q6-R2: licensed imports going forward.** The model uses two states: Beijing rations purchases, or the licence cap fills. Gather:
  - what decides which state holds: Beijing's guidance on buying Nvidia, domestic-preference policy, Huawei supply;
  - volumes after each licensing decision (H20 2025, H200 2026), with dates;
  - Nvidia's China revenue by quarter.
- **Q6-R3: smuggling.** Enforcement cases (DOJ, BIS), seizure volumes, reported routes and intermediaries, price premiums, and whether the flow is growing or shrinking.
- **Linkage to concessions:** for every stream, how volumes responded to past US–China deals and concessions. Share this with `research/Q5/` via its folder if it exists (read only), or log it in `shared/` for Q5 to use.
- **Projections:** for each stream, give **near-term rates** (to about 2027, evidence-based) and a separate **long-run range** to about 2034 (wide, with the reasoning stated), rather than a single constant growth rate.

## How to find the frontier-usable share
This is the hardest part and nobody has done it cleanly. Try these routes in parallel and reconcile:
1. **Procurement tenders.** Chinese public and SOE procurement and bidding sites (中国政府采购网, provincial bidding platforms, SOE procurement portals) publish AI server tenders with buyer, quantity and chip type. Aggregate them by buyer type: frontier labs and hyperscalers vs provincial, government, SOE and smart-city buyers.
2. **Lab and cloud disclosures.** Cluster sizes reported by or about DeepSeek, Moonshot, Zhipu, MiniMax, Alibaba, ByteDance, Tencent and Baidu; Huawei Cloud and CloudMatrix deployments; capex disclosures.
3. **Idle and under-used capacity reports.** MIIT, NDRC and press reports on idle intelligent-computing centres (智算中心), occupancy rates, and the 东数西算 (East Data West Computing) hubs. Western reporting on idle Chinese data centres.
4. **Analyst estimates.** Epoch, SemiAnalysis, and Chinese brokerage reports on the AI server market by customer segment.

Define "frontier-usable" explicitly. A suggested starting definition: chips in clusters of at least N accelerators (propose N with a rationale) owned or rented by organisations that train or serve frontier-class models. Report the share under **two or three thresholds**, so the model can treat the definition as a parameter.

## Outputs (in `research/Q4/`)
- **`claims.csv`**: the same schema as Q1–Q3.
- **`vintage_stock.csv`**: by year and chip model: units low/central/high; performance per unit; source stream (domestic, licensed, smuggled, foreign-made die, rented); `claim_id`s and grade.
- **`stock_split.csv`**: the stock by owner and cluster type, with the frontier-usable share under each threshold, low/central/high.
- **`retirement.csv`**: physical failure rate and economic retirement rate per quarter, separately, low/central/high; plus the scarcity response (how much economic retirement slows when new supply is cut), with the evidence for each.
- **`chip_growth.csv`**: performance per chip by generation and date, and the implied growth per quarter.
- **`nonfab_flows.csv`** (Q6 team): per stream (rented, licensed, smuggled, foreign-made dies) and per year, the volume and the near-term growth rate low/central/high, plus the long-run range, the revocability flag and evidence, and the response to past concessions.
- **`remote_access_rules.md`** (Q6 team): the current and pending rules on rented compute abroad, and how fast each could cut access.
- **`model_handoff.md`**: also covers the `nonfab.*` rows (from the Q6 team) and how the two licensed-import states should be drawn. It explains how these replace `conv.N_Z0_quarters`, `conv.rho` (to be split into physical and economic), `conv.keep_share`, `conv.chip_growth_q`, and the use and idle rows, with values, ranges and grades. Propose the functional form for the two retirement mechanisms and the scarcity response. Don't edit the model.
- **`interview_questions.md`**: what only insiders can answer.
- **`SUMMARY.md`**, under two pages: what's known by grade, the frontier-usable share and how sensitive it is to the threshold, and the biggest remaining uncertainties.
- **`LOG.md`**.

## Rules
- **No prior.** Don't steer toward a large or small stock.
- **Every number is traceable** to a quote and an opened source, or derived with its steps shown.
- **Ranges over points.** Keep conflicting estimates side by side.
- **Checkpoint** outputs incrementally.
