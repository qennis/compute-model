# R3 — retirement by mechanism, and the scarcity response
Files: `work/r3/candidates.jsonl`, `work/r3/notes.md`, `work/r3/draft_retirement.csv`, excerpts `work/sources/R3-###.txt`.

Retirement has two mechanisms; source and model them **separately**: (a) **physical failure/attrition** (chips or boards that die and are not repaired), (b) **economic retirement** (a working chip removed because power, space or cost per FLOP make it uneconomic). Then (c) the **scarcity response**: how much (b) slows or stops when new chips are scarce (sources `conv.keep_share`). The record already has (SOURCING_LEADS, grep `conv.rho`): NCSA Delta, Meta HPCA 2025, Blue Waters, Titan, Azure/Google retirements, Llama 3 via DCD, Western depreciation lives, Alibaba 3-5 / Kingsoft 3-4 (search extracts), SMM/FT A100 prices, AutoDL (snippet). Cite those; fill the gaps:

(a) Physical:
- **Open the Llama 3 paper itself** (arXiv 2407.21783, §3.3.4, Table 5: 466 interruptions in 54 days on 16,384 H100; GPU 30.1%, HBM3 17.2%…). Distinguish interruption, repair, replacement.
- **Chinese large-cluster reliability papers** (primary, opened): Shanghai AI Lab "Characterization of LLM development in the datacenter" (Acme, arXiv 2403.07648); ByteDance MegaScale (2402.15627) and ByteRobust / later ByteDance fault papers; Alibaba C4 (2406.04594), Alibaba PAI/Lingjun reliability studies; Huawei CloudMatrix384 (arXiv 2506.12708) and Pangu Ultra on 8,192 Ascend NPUs (2504.07866) on NPU/HBM/optical faults; any Ascend failure-rate report (incl. press on 910B/910C failure rates, yield-related field failures).
- HBM and board failure studies (field data), GPU field failure from Microsoft/Google/ORNL/NERSC/TACC where measured and not already recorded.
- Convert every figure to **unrepaired loss per quarter** and say what fraction of faults end in replacement.

(b) Economic:
- **Chinese filings (primary):** useful lives for servers/computer equipment in Alibaba 20-F (FY2025, FY2026; did it change?), Baidu 20-F, Tencent annual report, JD, Kingsoft Cloud 20-F, GDS, VNET, Chindata, Kuaishou; A-share 算力租赁/AIDC firms that depreciate GPU servers (e.g. 润泽科技, 协创数据, 宏景科技, 中贝通信, 并行科技, 云赛智联, 利通电子, 首都在线, 鸿博股份/英博数科) — record the 折旧年限 and 残值率 for 电子设备/服务器/算力设备. Chinese tax floor (企业所得税法实施条例 第六十条: electronic equipment ≥3 years; any accelerated-depreciation rule).
- **Observed service life in China:** Alibaba Cloud / Tencent Cloud / Baidu Cloud / Huawei Cloud GPU instance end-of-life (下线/停售) notices for P100/V100/T4/A10/A100 instance families (gn5, gn6v, GN7, GN8…): launch and retirement dates = observed life (primary). These are the China analogue of the Azure table.
- **Western comparators:** only changes since the record (e.g. Amazon's 2025 shortening to 5 years, Meta 5.5, any 2026 change), and refresh-cycle evidence.
- Propose a functional form: hazard by age; how economic retirement depends on power cost and performance gap.

(c) Scarcity response:
- Evidence that China kept A100/V100/older chips after Oct 2022 (cloud instances still sold, 二手 A100/V100/4090 prices 2023-26, 算力租赁 rental prices of old chips relative to new, repair market volumes (Reuters Jul 2025 in record: extend), refurbishment, chips moved from retired sites; Beijing's Nov 2025 rule removing foreign chips from state-funded sites (counter-evidence).
- Any rental price index series (e.g. 算力租赁 价格指数, AutoDL / 恒源云 price lists over time) — open them at source with dates.
- Quantify: share of economic retirement deferred (and for how long) when new supply is cut; relative value of an old chip.

Draft columns for `draft_retirement.csv`: `mechanism(physical|economic|scarcity),chip_class,metric,per_quarter_low,per_quarter_central,per_quarter_high,life_quarters_low,life_quarters_central,life_quarters_high,analogue,cand_ids,notes`.
