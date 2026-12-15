# R2 notes (running log)
Format: query/engine -> result. Tab 174387265 is mine.
- arxiv.org/html/2412.19437 (DeepSeek-V3 TR), Chrome page text: HIT. "3.7 days on our cluster with 2048 H800 GPUs" -> R2-001
- Epoch GPU clusters (deprecated, replaced by AI data centers db), https://epoch.ai/data/gpu_clusters.csv fetched in-page: HIT -> R2-003. All 188 China rows anonymised, latest 2025-02. Note: javascript_tool output filter BLOCKS strings that look like key=value (use ':' or spaces).
- Epoch AI data centers db (data_centers.csv, data_centers_chip_quantities.csv), Chrome fetch: HIT -> R2-004..009. Coverage 44% (23-82) of global compute per methodology page.
- arxiv 2402.15627 MegaScale, 2509.16293 ByteRobust: HIT -> R2-010, 011.
- WebSearch 中国移动 AI服务器 采购 中标: results titles only, no snippets (jiemian 10867441, 10jqka 20250909 c670981058, stdaily 2026-03 content_493254, digitimes a20260119VL202). Leads, not opened.
- WebSearch China Mobile AI server procurement: huaweicentral China Mobile buys Huawei AI chips 1.55bn yuan -> BLOCKED (Cloudflare check; not bypassed). Leads: aol 'Kunlunxin wins $139m orders from China Mobile suppliers', rutab.net 1.55bn yuan (Feb 2026).
- Reuters via Yahoo 2026-04-29 (ByteDance/Tencent/Alibaba scramble for Ascend 950PR; DeepSeek V4 runs on Ascend): opened; no quantities; context only.
- WebSearch 百度昆仑芯 P800 三万卡: HIT -> R2-012/013 via ifeng.
- huxiu 4060919 (数智前线 tender tracker, 458 projects 2024) HIT R2-016. yicaiglobal China Mobile Hohhot 20k cards + procurement servers HIT R2-017..019. 10jqka 三大运营商 HIT R2-014/015. IDC press releases p=104194 (H1 2025) and p=104362 (2024) HIT R2-020..022.
- Baidu search in Chrome: CAPTCHA (百度安全验证) -> abandoned Baidu, did not attempt to solve. huaweicentral: Cloudflare check -> blocked. cls.cn/detail/1678572: page would not load.
- Leads unopened: obs.gcy.zfcg.gxzf.gov.cn .doc tender and ggzyfw.beijing.gov.cn .docx (would download; skipped); 36kr p/3183433994378882; chnfund AR91c2f108; merics telcos article; SCMP China Mobile triples Inner Mongolia hub (3370600); SMM Huawei 910B2 exit rent 13,500.
- SemiAnalysis DeepSeek Debates: HIT R2-023 (origin of 50k Hopper: ~10k H800 + ~10k H100 + H20, $1.6bn server capex, shared w/ High-Flyer, geographically distributed). Tom's Hardware relay opened.
- TrendForce ByteDance 2026 capex: HIT R2-024. Moonshot 20k via Alibaba (cryptobriefing relay of Tom's/Bloomberg): R2-025 grade D.
- Huawei Connect 2025 keynote (huawei.com/en/news/2025/9/hc-xu-keynote-speech): >300 Atlas 900 A3 SuperPoDs, >20 customers (ISP, telecom, manufacturing) R2-026.
- arXiv MiniMax-M1 512 H800 (R2-027), Kimi K2 (H800 cluster, size not stated; MP group 256) R2-028, DeepSeek-V3 serving unit 352 GPUs (R2-029). arXiv 2506.12708 CloudMatrix384 paper: no deployment counts.
- TODO cleanup: fix R2-022 derivation (Epoch Huawei 2024-25 = 450k+800k = 1.25M, total ~3.0M) and R2-026 note (three Epoch sites 380k vs 300x384=115k).

## Run 2 (resume) log, 2026-10-15
Candidates: 51 (R2-001..R2-051). Draft split: work/r2/draft_stock_split.csv (script work/scripts/R2_reconcile.py; full arithmetic in work/r2/reconcile_output.txt). Chrome tab 174387317 closed at end.

### Routes and what each gave
1. Disclosures/capex: Alibaba Q2 capex RMB 67.7bn (R2-037), Tencent 2Q RMB 52.8bn (R2-038), ByteDance capex (R2-024), MiniMax USD141M / Z.ai USD216M R&D compute (R2-045). Capex gives money, not chip counts; no lab discloses fleet size. Lab compute rented, not owned (R2-025, R2-027, R2-045).
2. Tenders (ccgp.gov.cn title-keyword census, 30 rows in work/r2/tender_sample.csv: 29 awards + 1 failed): stratum A 23 awards RMB 81.1M (R2-034), stratum B 6 awards RMB 26.9M (R2-035), hospital lease 16 NPU (R2-036). Total RMB 108.0M = 371-1,016 accelerators at RMB 0.85-2.33M per 8-card server. Largest single award <= ~245 accelerators. SELECTION BIAS: title-keyword search surfaces small institutional buyers (universities, hospitals, local government); telecom and hyperscaler purchases are tendered on operator portals or privately, so this sample says "the public tail is below 1k per buyer", not anything about the whole stock. Telecom tenders: R2-014 (>RMB 5bn), R2-018/019/051 (2,454 / 4,175 servers).
3. Idle capacity: CAICT 30-37% card-hour utilisation covers a measured pool of ~434k card-equivalents (R2-047), not the whole stock; China Mobile reports >90% "in-network resource utilisation" (R2-046), a different definition (allocated vs used); a 1,000-card centre below 30% (R2-041). Reconciled as scope + definition difference. No compute-weighted utilisation by owner found.
4. Analyst segments: Epoch DC db China = 4 sites, 320,440 H100e, ~328 EFLOPS FP16 = 15% of MIIT 2,185 EFLOPS (R2-033; coverage stated: Epoch says 44% (23-82) of global compute); IDC H1 2026 2.008M accelerators shipped (R2-042) and IDC 2025 4.0M (R2-013); IDC Internet buyers 65-69% of value (R2-020..022); 42 wanka clusters (R2-031); telecom EFLOPS (R2-043, R2-046, R2-049); wanka share (R2-048).

### Thresholds (evidence ladder in R2-050)
- 1k: serving and post-training fit well below (128 NPU V4-Flash SFT R2-039; 352-GPU V3 serving unit R2-029; 512 H800 MiniMax-M1 RL R2-027). Conservative upper bound for those uses.
- 2k (2-4k): smallest cluster a released Chinese frontier base model trained on: DeepSeek-V3 2,048 H800 (R2-001, grade A). Floor, since V3 is FP8 MoE.
- 10k (wanka): Huawei Pangu Ultra 8,192 NPU (R4-015), ByteDance 12,288 (R2-010), ByteRobust 9,600 (R2-011), Fire-Flyer 10,000 A100 (R2-002), Baidu 32k P800 (R2-012). CAICT says thousand-card clusters are below the wanka bar for large-model training (B13 sec 4).
- Owner-only rule: strict hyperscaler/cloud/lab share 55-65-75%; with telecom/gov user fractions 57/74/96%.

### Reconciliation arithmetic (central; low-high is a corner envelope, NOT a confidence interval)
Owner shares of in-China compute (low/central/high): hyperscaler/cloud/internet incl. labs 55/65/75, telecom 10/14/16, gov/SOE/other 15/21/29. Share of an owner's compute in clusters >= T and frontier-user fraction u are ASSUMPTIONS I set from the anchors above (parameter blocks in R2_reconcile.py), not measured data.
- Frontier-usable share of in-China stock: T>=1k 0.42 / 0.63 / 0.88; T>=2k 0.37 / 0.55 / 0.82; T>=10k 0.11 / 0.20 / 0.36.
- Size-only (no owner rule) share in clusters >= T: 1k 0.51/0.78/1.00 (capped at 1.0); 2k 0.42/0.65/0.94; 10k 0.12/0.22/0.39.
- Denominators side by side (not merged): MIIT 2,185 EFLOPS mid-2026 (~2.19M H100e); Epoch cumulative to Q4 2025 1.82M H100e (R1-027..030); ChinaTalk in-China 1.8M (1.2-3.0M), demand-side min 558k and headline 2.8M (R2-040); IDC ~8.7M cards shipped 2024-H1 2026 (R2-022).
- Including offshore rented/leased 1.03M H100e (treated frontier-usable at every T; most revocable, Q6 owns growth and rules): 77% (T1k) / 72% (T2k) / 49% (T10k), offshore = 36% of the combined 2.83M.
- Cross-checks: Epoch 4 sites 15% of MIIT; named wanka total 17.4%; 42-cluster envelope 19.6-28.8%; floor 7.9%; telecom share 10.6-15.2%; CAICT pool ~9-20% of stock; tender sample 371-1,016 accelerators.

### Conflicts kept side by side
- IDC card shipments (~8.7M over 2.5 yr, R2-022) vs Epoch/ChinaTalk stock ~1.8-3M. Unreconciled (IDC counts accelerator cards incl. inference/low-end, 2x ratio).
- Telecom >90% utilisation vs 30-37% national (definition/scope, see above).
- Epoch Ascend sites 380k packages vs Huawei 300 x 384 = 115k at Sept 2025 (R2-026); Huawei >1,000 pods by Sept 2026 (R4-009) is consistent with Epoch.
- ChinaTalk demand-side 558k floor vs 2.8M headline (R2-040).
- Epoch old cluster dataset (stale to 2025-02, biased to large systems) puts 87% of H100e in systems >= 1k (R2-003): overstates vs my central.

### Blocked / not opened
- huaweicentral (Cloudflare check, not bypassed). ccgp "频繁访问" rate-limit after in-page fetch loop; stopped fetching programmatically and read page by page.
- Unopened leads: ASPI strategist article (qualitative), Bloomberg 2026-02-11 SMIC idle-capacity warning, huxiu 4889543 and 4874555, cls.cn 2416909, technews ByteDance Ascend orders > RMB 40bn, runtimewire Hongjing lessor (AI-generated relay, low quality, skip), The Substrate "Where China's AI chip supply chain stands in 2026".

### Could not find
Per-tender quantities for telecom awards; China Unicom EFLOPS; lab-by-lab fleet sizes; IDC customer-segment unit counts; a primary list of tenants for telecom clusters; compute-weighted utilisation by owner class; any primary disclosure of rented-vs-owned split at ByteDance/Alibaba/Tencent.

### Cleanups applied this run
R2-022 derivation (IDC vs Epoch units), R2-026 note (380k vs 115k), R2-040 "memory note" wording removed, R2-025 depends_on Q6R1-017. Backup at work/r2/candidates.jsonl.bak.
