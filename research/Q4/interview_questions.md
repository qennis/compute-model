# Q4 interview questions: what only insiders can answer

Each question names the parameter it would move and the model's current assumption, so the answer can be checked against it.

## Stock and vintages (`conv.N_Z0_quarters`)
1. **Huawei, SMIC, or analysts with fab data:** How many Ascend packages were shipped in 2025 and in 2026H1, by model (910B, 910C, 950PR)? What share used TSMC dies? We have Epoch 800k for 2025, Bloomberg-implied ~300k 910C, and the US Commerce figure of 200k "advanced chips".
2. **IDC:** Which products make up the 2.2M "Nvidia" accelerator cards shipped into China in 2025, and the 678k in H1 2026? (RTX 4090D/5090D, L20/L40, RTX Pro 6000D, H20, grey-market Hopper/Blackwell?) Epoch's China-market Nvidia, licensed plus smuggled, is ~0.8M.
3. **Cambricon:** What do the 857,057 片 of inventory at end-2025 count: dies, chips or boards? Who are the top five customers (88.7% of sales)?
4. **Cloud operators:** Roughly how many A100/A800/H800/H20 does your fleet hold, and how many V100/T4 are still in service?

## Frontier-usable split (`conv.fu_threshold`, `conv.fu_share_new`)
5. **Huawei Cloud / sales:** Of the >1,000 Atlas 900 A3 SuperPoDs deployed, how many went to (a) internet firms and AI labs, (b) telecom operators, (c) government or SOE centres? Are they fully populated with 384 NPUs?
6. **Telecom operators:** What share of your wanka clusters' capacity is rented by frontier labs (DeepSeek, Moonshot, Zhipu, MiniMax, ByteDance, Alibaba)? Is the >90% in-network utilisation by card-hours or by racks?
7. **AI labs:** What is the largest single cluster you can train on today, at home and abroad? Which share of your compute is owned, rented in China, or rented abroad? Has any frontier run used smuggled Blackwell hardware?
8. **Local government / 智算中心 operators:** How many accelerators sit in centres below 1,000 cards, and what is their card-hour utilisation? We assume 0.2-0.4, after CAICT's 36.8%.
9. **Smuggling intermediaries / grey-market lessors:** How are smuggled servers clustered after delivery: single servers to SMEs, or aggregated into 1k+ clusters for labs? This is the largest judgement in the FU share (0.2-0.65 at N = 2k).

## Retirement (`conv.rho_phys`, `conv.life_econ_q`)
10. **Ascend operators:** What are the field failure and replacement rates of 910B/910C NPUs and their HBM, per year, compared with A100/H100 in the same halls? No public number exists.
11. **Cloud operators:** When an instance family is marked 停售 (gn5, ebmgn7vx, GN6), what happens to the chips: kept for internal use, resold, scrapped? At what age are GPUs physically decommissioned?
12. **Lessors (莲花, 宏景, 青云 and others):** What fleet age do you assume for economic break-even of A100/H800 servers, and has it moved since the 2025 price trough?

## Scarcity response (`conv.keep_share`)
13. **Lessors and secondary-market dealers:** Since 2025, how many A100/V100 servers did you keep past their planned refresh because new chips were unavailable? What volumes of used A100/H100 servers trade each quarter, and at what prices?
14. **Repair firms:** How many accelerators are repaired per month across the trade, and what share of failed cards is recovered?

## Per-chip growth (`conv.chip_growth_q`)
15. **Huawei / teardown firms:** How many compute dies does the 950PR/950DT use, and on what SMIC node? The product pages show lower BF16 per package than the 910C. Is the 960 single- or dual-die?
16. **Huawei:** Is the 970's FP4 rating 8 PF (HC2025) or 14 PF (Epoch's report of a revision)? Which number formats will 970/980 training use?
