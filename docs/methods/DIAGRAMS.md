# Methods pack of the ChinaTalk compute model: diagrams (Mermaid source)

**Pre-restructure** (d41bc8fd). Two changes since:
- West compute is the minimum of the power path and the chip-supply path (the West core, D-RS-C2-14);
- part pools wear per `model.fleet_wear: consistent` (D-RS-B4A-05).

The diagrams below do not show either.

Source only. No renderer is installed on this machine (no node/npx, so no mermaid-cli; no Python Mermaid package; no Graphviz),
so no SVGs are included. To render elsewhere: `npx -y @mermaid-js/mermaid-cli@11.4.0 -i DIAGRAMS.md -o diagrams.svg` (one SVG per
fenced block, `diagrams-1.svg` ... `diagrams-5.svg`), or paste a block into any Mermaid viewer.
Code at d41bc8fd; canonical run p6-4199c1bd08bb. Nodes cite the code block that holds the mechanism (block-level ranges); the exact
lines and the equations are in MATH.md.

## D1. Stock-and-flow structure, China and West

```mermaid
flowchart LR
  subgraph CHINA["China block (model/china.py simulate 1414-2394; batch bchina.py / bchina_jit.py)"]
    direction LR
    WT["Western tools by group<br/>N_g,W (imports M_g, cut)<br/>china.py:882-1196"]
    DT["Domestic tools by group<br/>N_g,D (A_g, qual. pipeline)<br/>china.py:323-350 notes A3.7"]
    PARTS["Parts stocks & cohorts<br/>spares pool, consumables,<br/>repairs, servicing fade/brick<br/>china.py:1199-1314, 998-1185"]
    UP["Tools up U_g,v<br/>min over part slots<br/>china.py:2166-2182"]
    ALLOC["Fleet split AI subfleet / rest<br/>reallocation none|mix|floor|full<br/>need on s_ai = s(1-h) (near_need logic, FIX-086)<br/>china.py:1719-1808, 1014-1017"]
    CHAIN["Chain output: litho, etch, HBM steps<br/>bottleneck min|ces|yield, yields/drift<br/>china.py:1326-1411"]
    MADE["Domestic compute made<br/>chip growth, H100e<br/>china.py:2315-2327"]
    LIC["Licensed imports<br/>state fill|ration, US cap<br/>china.py:1972-2028"]
    SMUG["Smuggled<br/>(CSA reach in variants)<br/>china.py:1976-1983, 2030"]
    STOCKP["Stockpile / pull-forward<br/>until end_yr<br/>china.py:1990"]
    COMP["Compliant cards<br/>china.py:1997-1999"]
    RENT["Leased (rented) pool<br/>IFR rule both arms from 2027Q1 (cut_lag 0);<br/>run-off by cohort: wind-down (wind_q 1.04) or<br/>service past day 90 (runoff_gf_prob); RASA variants<br/>china.py:2005-2072, 2211-2219; 135-268"]
    NZ[("Compute stock N_Z<br/>frontier-usable (T2k) cohorts<br/>china.py:1824-1920, 2073-2132")]
    SCAT[("Scattered pool<br/>(non-FU chips)<br/>china.py:2449-2459")]
    PZ["Power P_Z<br/>china.py:2392-2400"]
    CZ["C_Z = compute (eta cohort,<br/>power to best cohorts)<br/>china.py:2401-2448"]
    CZU["C_used_trend / C_used_flat<br/>core.used 1191-1204"]
    WT --> UP
    DT --> UP
    PARTS --> UP
    UP --> ALLOC --> CHAIN --> MADE --> NZ
    LIC --> NZ
    SMUG --> NZ
    STOCKP --> NZ
    COMP --> NZ
    RENT --> NZ
    MADE -.non-FU share.-> SCAT
    LIC -.non-FU share.-> SCAT
    NZ -->|retire: split, stretched life| OUTZ(("retired"))
    NZ --> CZ
    PZ --> CZ
    CZ --> CZU
    SCAT --> CZU
  end

  subgraph WEST["West block (model/west.py _sites 179-691; batch bwest.py 367-837)"]
    direction LR
    INP["Inputs j: transformer, GOES, magnets,<br/>cells, electronics, gallium, Ge, InP,<br/>tungsten, HF, Faraday, optics, v4 inputs<br/>stocks X_j"]
    SUP["Supply: capacity, Chinese share chi_j,<br/>allied nodes, reroute, alpha, design_out,<br/>outbid, soften clock<br/>west.py:653-756"]
    SITE["Sites B_site<br/>west.py:762-782"]
    SRC["Power sources grid / gas / solar+storage<br/>B_k"]
    UPK["Upkeep owed (first call)<br/>dark sites"]
    PW["P_W = min(site - dark, sum B_k)<br/>west.py:595-596"]
    HW["Hardware layers chips / optics /<br/>power electronics (cohorts, lead)<br/>H = essential-weighted min<br/>west.py:598-620, 789-805"]
    CW["C_W = eta_W min(H, P_W)<br/>west.py:811-818"]
    PERF["x (1+perf_growth)^t<br/>phase2.py:94-112, 247, 254"]
    SUP --> INP
    INP --> UPK --> SITE
    INP --> SITE
    INP --> SRC
    INP --> HW
    SITE --> PW
    SRC --> PW
    PW --> HW
    PW --> CW
    HW --> CW --> PERF
  end

  CZ --> DELAY["Delay vs own baseline<br/>phase2.lag 135-170"]
  PERF --> DELAY
  DELAY --> GAP["Gap months = 3 (delay_Z - delay_W)<br/>phase2.py:244-246, 257"]
```

## D2. Per-quarter update order

```mermaid
flowchart TB
  subgraph PRE["Per draw, before the loop"]
    S1["sample(): one stream per row, PERT/tri/split/uniform,<br/>copula groups, ties  (core.py:195-257)"]
    S2["derived(): fold.q mixture, text rows (core.py:407-438)"]
    S3["China setup: with_measures, cert.apply, cut window,<br/>win(lever), relief, leakage, _groups, _parts,<br/>FU weights, starting stock by age (china.py:1465-2155)"]
    S4["West setup: v4_cfg, share/subtier/derisk/v4 rows,<br/>retaliation shape, gates, demand0, capacity, stocks<br/>(west.py:92-567)"]
    S1 --> S2 --> S3
    S2 --> S4
  end
  subgraph CL["China quarter t (china.py:2157-2374)"]
    C1["1 tools up by group & vintage<br/>(cohort parts, flow parts)"]
    C2["2 reallocation (allocate)"]
    C3["3-4 litho throughput, chain output,<br/>bottleneck, chips"]
    C4["5-6 imported HBM, diagnostics"]
    C5["7 leased compute in reach (IFR/RASA run-off)"]
    C6["8 response cap held"]
    C7["9-10 record N_Z(t) (stock before t's additions),<br/>binding group"]
    C8["11 wear: consumables used, cohort exposure"]
    C9["12 non-fab streams: demand response,<br/>licensed cap, smuggled, stockpile, compliant, rented"]
    C10["13 domestic compute made"]
    C11["15 lease drain; 16 response additions"]
    C12["17 retirement & entry (split, stretched life)"]
    C13["18 new tools arrive with parts"]
    C1-->C2-->C3-->C4-->C5-->C6-->C7-->C8-->C9-->C10-->C11-->C12-->C13
  end
  subgraph WL["West quarter t (west.py:567-808)"]
    W1["record & darken: dark_t, P_W"]
    W2["hardware ageing, H_t"]
    W3["asks: plan vs built, catch-up"]
    W4["per input: upkeep owed, order, chi_j, cut x shape,<br/>reroute/alpha/design_out, nodes, outbid,<br/>soften clock, availability, site alt"]
    W5["upkeep first call"]
    W6["build site, then sources; flex shortfall"]
    W7["deferred upkeep"]
    W8["hardware last (pipeline lead)"]
    W9["stock carry X = A"]
    W1-->W2-->W3-->W4-->W5-->W6-->W7-->W8-->W9
  end
  PRE --> CL
  PRE --> WL
  CL --> POST["after loop: P_Z, C_Z (cohort eta), scattered pool, C_used"]
  WL --> POSTW["after loop: N_W, C_W"]
  POST --> M["phase2.series: lag at quarter steps,<br/>slice cut..cut+K, x3 months"]
  POSTW --> M
```

## D3. Where measures, the rule, retaliation and folds act

```mermaid
flowchart LR
  subgraph POL["Policy inputs"]
    MATCHB["MATCH (S.4281) levers US/NL/JP/KR/SG<br/>goods, parts, servicing (service:US)"]
    CERT["Allied certification C-A / C-B-fast /<br/>C-B-slow (canon) / C-B-partial / C-none<br/>cert.py:210-251; lag:, impose_q, deadline_q"]
    LEAK["Allied leakage, grandfather window<br/>(leak_runoff step), ally_leak_scope part"]
    REACH["Servicing reach (R-B)/(1-B), BIS response;<br/>cb_service_compliance drawn (robustness state, D299)<br/>reach.py:161-179, 207"]
    FOLD["US fold: concession_q=fold.q,<br/>fold.u<fold.prob, relief goods/service,<br/>cert_extra; allies follow (ease_*)"]
    IFR["Remote-access rule (IFR, D287; D302-D304)<br/>rented_rule drawn: both arms, step 0,<br/>reach 0.2|0.55|0.9"]
    RASA["RASA (measure, variants)"]
    CSA["CSA (smuggled reach, variants)"]
    OVW["OVERWATCH (licensed, variants)"]
    LCAP["US licensed cap (licensed_cap all),<br/>cap rise with concession"]
    RET["Retaliation TC / TCf / R4 / TCd<br/>retal.TC.depth (+ group rows), cascade, nodes"]
    DEAL["deal.q (TCd, R4d): relief 1"]
  end
  subgraph CH["China stocks"]
    T["Western tool imports M_g"]
    P["Parts / consumables / spares"]
    SV["Servicing (fade or brick)"]
    LIC["Licensed stream"]
    SM["Smuggled stream"]
    RP["Leased pool"]
    ALL["AI subfleet allocation"]
  end
  subgraph WE["West stocks"]
    WI["Input supply chi_j x cut x shape"]
    WN["Allied node supply"]
    WH["Hardware layers"]
  end
  MATCHB --> T & P & SV
  CERT --> T & P & SV
  LEAK --> T
  REACH --> SV
  FOLD -->|relief from fold.q| T & P & SV
  FOLD -->|same draws, fold.retal_relief| RET
  IFR --> RP
  RASA --> RP
  CSA --> SM
  OVW --> LIC
  LCAP --> LIC
  FOLD -->|cap rise| LCAP
  RET --> WI & WN
  RET --> WH
  DEAL --> RET
  ALL -.policy realloc none/mix/floor/full.-> T
```
Notes: in the canonical model block `measures: []`, so RASA, CSA and OVERWATCH act only in variants (rasa_bill, measures_all, ndaa_*). The IFR rule acts in both arms (baseline and scenario) in every draw where `rule_u < rule_prob`. The China block reads no retaliation input; the only link is the shared `fold.u` draw. Retaliation and `deal.q` act on the West only.

## D4. Pipeline: evidence → derivations → params → run → outputs → checks

```mermaid
flowchart LR
  RAW["raw/ (sources, trade, bills)<br/>manifests; verify_raw"]
  EV["evidence/tables/evidence.csv<br/>(8,119 rows, graded A-D)"]
  DER["evidence/tables/derivations.csv<br/>method, function, evidence_ids, args"]
  PR["parameter_rows.csv, parameter_grades.csv"]
  GEN["pipeline.derivations.generate --check<br/>(derive_params: params regenerate byte for byte)"]
  PAR["params/*.csv (1,438 rows; 1,187 ranged)"]
  PRT["params_retal/retal_cost.csv (5,310 rows;<br/>never read by model/)"]
  CFG["configs/toy.yaml (model flags,<br/>variants, scenarios, phases)"]
  PLAN["analysis_plan.yaml + deviations.yaml<br/>(plan_check: frozen hash)"]
  RUN["model.run --steps audit,p6,p6robust,p6sens,<br/>p8bheadline,p8bcounsel,hcdepth,hcheld<br/>runs/p6-4199c1bd08bb (canonical_slices, canonical_run)"]
  OUT["run outputs: headline_grid6, ROBUSTNESS(+_VERDICTS,_FLOORS),<br/>mechanism_effects6, p6_morris/sobol, cert_headline8b,<br/>counsel_*, depth_*, held_slices, RANGE_AUDIT"]
  PQ["pipeline.runs.outputs: draws.parquet,<br/>draw_parameters, draw_info, robustness_draws"]
  CHK["checks: reproduction (runs.compare vs reference run),<br/>replication (first draws, this platform), forecasts,<br/>tests (batch = per-draw), quote_check, secrets"]
  REG["register_run: evidence/tables/runs.csv"]
  REP["reports, decision brief, writeup"]
  RAW --> EV --> DER
  PR --> GEN
  DER --> GEN --> PAR
  GEN --> PRT
  PRT --> RETAL["pipeline.retal.dollar (not in the Snakefile;<br/>see D5)"]
  PAR --> RUN
  CFG --> RUN
  PLAN --> RUN
  RUN --> OUT --> PQ
  OUT --> CHK --> REG
  PQ --> REG
  OUT --> REP
```

## D5. Retaliation dollar step (pipeline/retal/; D288-D297; MATH.md section 13)

```mermaid
flowchart LR
  subgraph SPEC["Fixed inputs (hash-checked, params.py:134-143)"]
    CASES["spec/cases.yaml<br/>TCB, TCB-72, TCB-no72, TAI = TAI-loc + TAI-own,<br/>TAI-n, TAI-n-narrow; instruments -> inputs"]
    INPUTS["spec/inputs.csv<br/>class, magnet-pool role, stockpile"]
    IO["I-O / end-use shares, concordance,<br/>industries (BEA 2017, MIC 2020, ICIO)"]
    KINT["spec/kint_exposure.csv<br/>e_ij at three tau ends (build_kint.py; D297)"]
  end
  PRT["params_retal/retal_cost.csv<br/>rc.depth, rc.share, rc.reroute, rc.stock,<br/>rc.clock, rc.k, rc.kint.tau, rc.price, rc.upva, rc.capg_level"]
  DRAWS["draws.py / devparams.py<br/>PERT / uniform per row, ties (loo twins),<br/>sensitivity-only rows held out"]
  SO["Stock-out per input i, country c (stockout.py)<br/>depth x China share, rerouting clock, cascade,<br/>stock in weeks, substitution clock -> shortfall share sh_ic(w)"]
  MAG["Magnet pool per country (magnets.py)<br/>oxide -> domestic magnet makers + imported magnets,<br/>one shortfall, chained applications"]
  RAT["Rationing over users (dollar.py)<br/>pro rata (all users lose the same share);<br/>named-first under TAI-n"]
  LOSS["Output loss per industry j<br/>registered: f_j = 1 - prod_i (1 - min(1, k_i sh_ij))<br/>kint: f_j = 1 - prod_i (1 - e_ij min(1, k_i sh_ij))"]
  VA["Value added lost = f_j x GO_j x VA/GO_j<br/>(no multiplier); 2025 prices, route A (value.py)"]
  UP["Supplier chain (rc.upva, Leontief)<br/>own line"]
  CAP["Capital goods (rc.capg_level)<br/>delayed investment, own line"]
  TOOL["Toolmakers' revenue at fx2025<br/>(zero under TAI-n: no named row for tool parts)"]
  OUT["dollar_by_country.csv, dollar_unpriced.csv ...<br/>(no committed output; tests/snapshots 40-draw fixture)"]
  BT["Backtests RB1-RB5, frozen bar (5-95% band, within 3x;<br/>4 of 5), leave-one-out twins: NOT IMPLEMENTED"]
  CASES --> SO
  INPUTS --> SO
  PRT --> DRAWS --> SO
  SO --> MAG --> RAT
  SO --> RAT
  IO --> RAT --> LOSS
  KINT --> LOSS
  LOSS --> VA --> OUT
  LOSS --> UP --> OUT
  SO --> CAP --> OUT
  SO --> TOOL --> OUT
  OUT -.-> BT
```
Notes: the main model (`model/`) reads none of this; the toolmakers' knock-on is not wired into the months. Not run by
`workflow/Snakefile` or the Makefile.
