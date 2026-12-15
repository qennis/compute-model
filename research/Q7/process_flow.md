# HBM back-end process flow: tools, model groups, bottlenecks (Q7)

Claim IDs refer to `claims.csv`; Q3-D-### IDs refer to Q3's verdict files. Revised 2026-10-16 after `work/CHECK.md`. Grades: A primary document; B two independent secondaries or one strong secondary; C single secondary or derivation; D rumour. **CN-obs** marks what is observed at a Chinese site. **Analogue** marks Korean/US practice (capped at C as a China estimate).

## 1. The flow, step by step (HBM2e / HBM3 / HBM3E, TSV-middle)

| # | Step (`step`) | What happens | Tool type | Model group | Where it runs | Evidence |
|---|---|---|---|---|---|---|
| 1 | `tsv_etch` | Bosch deep-Si etch of blind vias in the DRAM wafer (front side, after FEOL) | Deep-Si ICP etcher (Lam Syndion, SPTS Rapier, AMEC Primo TSV, NAURA) | `hbm_tsv` | DRAM fab | Flow: Q7-A-068 (B, analogue), Q7-A-073 (C). Vendors: Q7-A-075, Q7-C-033, Q7-C-011. **CN-obs: none.** Tongfu's line has no TSV etcher; TSVs arrive formed (Q7-A-001). |
| 2 | `tsv_liner` | Oxide liner | CVD/ALD (AMAT Producer InVia; NAURA D-ALD; Piotech PE-ALD) | `hbm_depo` | DRAM fab | Q7-A-077 (B), Q7-C-012, Q7-C-001 |
| 3 | `tsv_barrier_seed` | Barrier and Cu seed | PVD (AMAT Endura Ventura; NAURA packaging PVD) | `hbm_depo` | DRAM fab | Q7-A-077, Q7-C-009 |
| 4 | `tsv_fill` | Cu electroplating of high-aspect-ratio vias ("the hardest step", C) | ECP (Lam SABRE 3D; ACM Ultra ECP 3d, up to 8 chambers) | `hbm_depo` | DRAM fab | Q7-A-058 (A), Q7-A-073 (C), Q7-C-034 |
| 5 | `cmp` | Cu overburden removal | CMP (AMAT, Ebara; Hwatsing) | unmodelled | DRAM fab | Q7-A-066 (C), Q7-C-027 |
| 6 | `bump` | Front micro-bumps: PI, UBM sputter, litho, Cu-pillar / SnAg plating, strip, etch | Coater/developer, stepper, sputter, plating, wet etch | unmodelled (`hbm_depo` for plating, by analogy) | DRAM fab or OSAT | **CN-obs:** Tongfu has 8 tools for these steps; a plating tool is in the text but not in the table (Q7-A-005, Q7-A-105, A) |
| 7 | `temp_bond` | Bond the wafer face-down to a glass carrier | Temporary bonder (EVG, SUSS, TEL; KingSemi/NAURA) | unmodelled | OSAT / stacking line | **CN-obs:** Tongfu has 1 (Q7-A-003, A). EVG >40 bonds/debonds per hour (Q7-A-059, B) |
| 8 | `thinning` | Back-grind and stress-relief polish to ~25-50 um, stopping 5-10 um short of the TSVs | Grinder / grind-polish (DISCO, Accretech; Hwatsing) | `hbm_thin` | stacking line | **CN-obs:** Tongfu has 1 (Q7-A-004, A). Accretech 20 WPH at 25 um (Q7-A-056, A) |
| 9 | `via_reveal` | Selective Si dry etch to reveal Cu, then PECVD passivation, then CMP | Dry etcher, PECVD, CMP | `hbm_tsv` / `hbm_depo` (3B001.c.3 reveal etch) | stacking line | **CN-obs:** Tongfu's text has dry etch (SF6/CF4) and PECVD, but neither has a table row (Q7-A-005, A). SPTS reveal flow (Q7-A-076, C) |
| 10 | `bump` (backside) | Backside bumps/pads | Litho, plating | unmodelled | stacking line | Tongfu step 18 (Q7-A-009, A) |
| 11 | `debond` | Remove the carrier | Laser or mechanical debonder | unmodelled | stacking line | **CN-obs:** Tongfu has 1 UV-laser debonder (Q7-A-003, A) |
| 12 | `dicing` | Singulate the core dies | Stealth/laser dicer, blade dicer (DISCO, Accretech; GL Tech) | unmodelled | stacking line | **CN-obs:** Tongfu has 2 stealth dicers and 1 resin saw (Q7-A-008, A) |
| 13 | `die_bond` | Stack 8 (HBM3) or 8-12 (HBM3E) core dies on a base die or wafer. **TC-NCF** (Samsung/Micron): each die thermocompressed with non-conductive film. **MR-MUF** (SK hynix): place/tack, then mass reflow and molded underfill. **TC-CUF**: flux dip, TC bond, capillary underfill | TC bonder (Hanmi, Hanwha, SEMES, ASMPT, Shinkawa, K&S, Besi); placement + reflow oven | `hbm_bond` | stacking line | Trade-offs Q7-A-069 (B), Q7-A-072 (C). Supplier map Q7-A-061, Q7-A-066 (C). **CN-obs:** Tongfu has 5 '热压键合机' with flux tack + reflow + underfill and **no NCF** in its materials list, so the line is not TC-NCF (Q7-A-104, text A / reading C); TC-CUF is a mature alternative at >1,000 UPH per dual-head tool (Q7-A-115, C) |
| 14 | `mold_underfill` | Underfill or MUF; wafer-level mold; mold grind | Mold press or compression molder; underfill dispense; mold-grinder | unmodelled | stacking line | **CN-obs:** Tongfu has 3 mold-pressure ovens, uses underfill glue and mold compound, and runs a mold grind (Q7-A-008, Q7-A-104, A). MUF compound is Namics, JP (Q7-A-071, C). NCF film is Resonac, JP (Q7-A-074, A) |
| 15 | `metrology` / `inspection` | Bump, stack, AOI 2D/3D, X-ray, ultrasonic (voids), film thickness | AOI, X-ray, SAT, optical metrology (KLA, Onto, Camtek, Nova; Skyverse) | `hbm_metro` | both | **CN-obs:** Tongfu has 29-33 units, about 29% of its tools (Q7-A-006, A) |
| 16 | `test` | KGD wafer test, stack test, burn-in (KGSD) | Memory testers (Advantest; Jingzhida) | unmodelled | both | SK hynix flow includes KGSD test (Q7-A-068, B). **CN-obs:** Tongfu has 1 IC tester (Q7-A-008); test is mainly in-house at CXMT (Q7-A-101) |

**By generation:**
- **HBM2e / HBM3 8-high**: the flow above. CXMT's HBM3 8-high is in trial production at ~21-25% overall yield (Q7-A-092, Q7-A-095, C).
- **HBM3E 8/12-high**: same flow with thinner dies and tighter warpage control. CXMT is reported to have started small-volume HBM3E (Q3-D-023, C), and Hana thinks CXMT may skip HBM3 for HBM3E (Q7-A-042, C).
- **HBM4**: logic base die from a foundry, >2,000 TSVs (SK hynix HBM4 >20K TSVs per part; Q7-A-070, B). Hybrid bonding is positioned for >=16-20-high (Q7-A-070). For China this is development only:
  - domestic D2W hybrid bonders are in validation (Q7-C-002, Q7-C-103) or "industrialised" on the vendor's wording (Q7-C-014);
  - SJ Semi's hybrid bonding is at full-flow verification for heterogeneous 3D, not memory (Q7-A-110, Q7-A-031).

## 2. What is China-observed vs analogue

- **Tongfu Nantong 高带宽存储芯粒 line (A).** This is the only Chinese HBM back-end line with a public tool table.
  - Status and size: in trial production at the Nov 2024 report date (current status unknown); 100 tools; 36,000 wafers/yr design (A), read as ~3,000 DRAM wafers/month (C derivation; about 2M blocks/yr).
  - Steps it covers: temp bond, thin, CMP, backside dry etch + PECVD (TSV reveal), backside bumps, dicing, flux/reflow die stacking, underfill/mold, mold grind, debond.
  - What it does not show: front-side TSV formation (upstream at the DRAM maker), any customer, and any vendor (Q7-A-001..009, Q7-A-104, Q7-A-105).
- **XMC (B, planned).** A retrofit adding about 16 tools for >=3,000 stacked wafers/month of **wafer-to-wafer multi-wafer stacking**. This is a different route from die stacking; tool types are not stated (Q7-A-026).
- **SJ Semi (A).**
  - Interposer TSV reveal and temp bond/debond at mass production (Q7-A-030).
  - States it has not entered HBM-type 3D homogeneous stacking (Q7-A-110).
- **CXMT (A).**
  - Packaging is wholly outsourced through 2025; zero HBM/TSV pages in the Dec 2025 draft (Q7-A-010) and the May 2026 registration draft (Q7-A-101/102), and in the final prospectus and 1H26 report checked by Q3 (Q3-D-017; Q3 D1-105..109).
  - Its HBM stacking site is either a contract house or a Pudong entity outside the listed group (Q7-A-098, Q7-A-100, Q7-A-103, Q7-A-106; C/A).
- **Analogues (B/C).** SK hynix flow and TC-NCF/MR-MUF trade-offs (Q7-A-068..070); Samsung's MR-MUF test (Q7-A-072); OEM per-tool specs (Q7-A-056..059, Q7-A-114).

## 3. Bottleneck steps: evidence for and against

| Step | For "bottleneck" | Against | Net (grade) |
|---|---|---|---|
| Front-end core-die acceptance (DRAM wafer, TSV-middle) | Both yield stories put the largest loss before stacking: SemiAnalysis 35% front vs 70% back (Q7-A-095); ChosunBiz ~30% vs ~70% (Q7-A-092). ChosunBiz blames HBM-grade die acceptance AND TSV and stacking know-how. TSV etch, deposition and CMP are back-end steps in this brief. SK hynix reported 40-60% TSV-only yield in 2024 (analogue, in Q7-A-092) | ChinaTalk judges TSV formation not a bottleneck for CXMT (Q7-A-084, opinion; not re-opened) | **Largest yield loss, C.** The front/back split is the verifier's reading of the sources, not a statement that the back end is slack |
| Die stacking / bonding | Bond time limits throughput (no HBM TC-NCF UPH published; Q7-A-052). Stacking loses ~30% of good dies (Q7-A-095). No domestic TC bonder is on an HBM line (Q7-C-016). A 2025 Hanmi export-halt 'issue' (Q7-A-042, C; rumour Q7-A-080, D) | Tongfu sized 5 bonders for 36k wafers/yr (Q7-A-002). Hanmi claims 420/yr capacity (Q7-A-062, C). TC-CUF reaches 'UPH >1000' on a dual-head tool, and 1,700-3,500 UPH is quoted for NCF with separate gang tacking (2018 K&S talk, single relay; Q7-A-115). The Tongfu-implied rate is 400-600/h (Q7-A-007). Korean imports in 2025 were at most 40-190 TCB-equivalents (Q7-A-091), an upper bound: adequacy unknown | **Contested; UPH unsourced (D)** |
| Thinning / handling | Thin-die warpage drives the choice of bonding method (Q7-A-069). Domestic supply is short: Hwatsing's delivery capacity 'no longer supports existing orders' (Q7-C-096, A) | Foreign grinders do 20 WPH, one per ~3-12k wpm (Q7-A-056, Q7-A-004) | **Not a tool-count bottleneck on foreign tools (C); domestic thinning supply is constrained (A)** |
| TSV Cu fill | "Hardest step" (Q7-A-073, C); slow plating (Q7-A-105: ~7 min per pillar step at Tongfu) | Multi-chamber ECP (up to 8 chambers; Q7-A-058) | **Unknown** (no WPH) |
| Metrology / inspection | Most numerous tool group at Tongfu (29%; Q7-A-006) | Sampling rates can be cut at a yield cost (Team C reasoning, C) | **Count-heavy, not shown binding** |
| Test (KGD/KGSD) | Domestic HBM test is still at development (Q7-C-052, Q7-C-053) | CXMT tests in-house and is building a RMB 10.8bn test/module base (Q7-B-133) | **Unknown** |
