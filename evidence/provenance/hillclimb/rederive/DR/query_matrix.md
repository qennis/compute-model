# DR query matrix (block DR task 1, evidence worker, 2026-10-29)

Mechanism: Beijing's rationing of licensed NVIDIA purchases (fill_prob, kappa, lag L), and the response of rented and smuggled compute to a
shortfall (e_rented, e_smuggled). Claims: `wt/docs/hillclimb/rederive/DR/claims.csv` (RDR-001..012, 020..042; 35 rows, dry-run 35 valid,
0 errors, 0 warnings). Captures: 20 http-tier (18 usable; C-178b8f85b7164c4d geo.tv empty, C-209e89dfbd9a445e benzinga 403). Unblock
credits: 0.

## Gate A (held before the first query)

- evidence.csv: Q6-2-001..040 (licensed: Nvidia guide 0, H200 <1%, 20k delivered, HK routing, NDRC sign-off, 400k approval, CAC summons
  Q6-2-025, CAC 6000D order Q6-2-033, state-funded DCs Q6-2-024/Q4-3-030, MIIT purchase plans Q6-2-023, Lutnick quote Q6-2-006);
  Q6-1-001..039 and Q6-V/Q6-D (rented: FT offshore relays Q6-1-016/018, DayOne Johor series Q6-1-009/010, Tencent-Oracle Q6-1-002/037,
  ByteDance USD 7B Q6-1-022, Malaysia permits Q6-1-008, BIS May 2026 guidance Q6-1-025); Q6-3-001..032 (smuggling prices/cases);
  B9b-009/012/013/020 (Nvidia H20/H200 revenue episodes; Epoch H20 units 362k/153k/17k/0 by 2025 quarter); RQA-001 (no H20 to China,
  Q2 FY26); RFL-014 (H200 'restricted by the PRC government'); Q5-R1-013/014/035 (US H20 reversal Jul 2025, 15% deal); RENF-028;
  RBILLS-037; RWEBRE-010..015; RCC-001..030; RTT-010..014.
- SOURCING_LEADS.md lines 34, 134-151, 165 (prior "not found": Nvidia China unit volumes, in-China/offshore split, 2026 smuggling).
- evkit store: C-ae23c4295fbc0681 (Tom's HW customs crackdown, not yet a claim before DR), C-00da01b50c57d80f (FT grey-market prices
  doubled, Jun 2026), C-396da6c835aef38f (ChinaTalk H20 pull-forward), C-af94ba1155c909ca (SCMP H200 <1%).
- Corpus: Nvidia 10-Q/10-K/8-K/call transcripts FY2025-FY2027 (all opened for RDR-001..012).

Who would know: Nvidia (filings, calls); the PRC regulators (CAC, NDRC, MIIT, MOFCOM, GACC: no primary text found; press only); buyers
(ByteDance, Alibaba, Tencent: no disclosure of H20/H200 rationing found); wires (Reuters, Bloomberg, FT, The Information); trade press
(Tom's HW, TrendForce, DigiTimes); Chinese/TW/KR/JP press.

## Section B grid

| Class | Lang | Queries (world vocabulary) | Result |
|---|---|---|---|
| Firm filings, calls | en | corpus: "H20", "China (including Hong Kong)", "no H20 sales", "purchase orders", "Chinese government", "H200 China", "geopolitical issues", "8.0 billion", "2.5 billion" (nvidia, 2025-26) | HIT: RDR-001..012 |
| Firm filings | zh | corpus 投资者关系 for buyers' NVIDIA purchase restrictions (none run beyond Tansun, held by CC) | SKIPPED (CC covered Tansun; hyperscalers file in HK/US, no rationing disclosure found in the en corpus search) |
| Government | zh | CAC/NDRC/MIIT/GACC primary text on H20/H200 guidance | EMPTY: no published text; all guidance is unpublished window guidance known via press (held Q6-2-025 is the only CAC primary relay) |
| Government | en | BIS H200 rule (held RBILLS-037), Lutnick remarks (held Q6-2-006) | held, not re-collected |
| Wires and major press | en | "China urges firms avoid Nvidia H20 notices"; "summoned Tencent ByteDance explain H20 purchases"; "Nvidia halts H20 production Foxconn Amkor"; "customs crackdown Nvidia ports October 2025"; "H200 approval conditions domestic chips ratio"; "H200 buyers explain why domestic providers cannot"; "customs agents told H200 not permitted"; "Beijing allow Nvidia purchases domestic supply shortage"; "$16 billion H20 Q1 2025"; "300,000 H20 TSMC"; "train AI models Southeast Asia H20 ban FT"; "Johor leasing surge after H20 ban"; "ByteDance overseas rental 2026"; "middle-ground solution training bottleneck SCMP" | HIT: RDR-020..035, 038..042. EMPTY: SCMP original of 'middle-ground solution'; FT original of 'justify domestic' (Dec 2025); any Johor/SE Asia lease quantity tied to a shortage |
| Trade press | en | Tom's HW (Lutnick/addiction; customs crackdown), The Decoder, Silicon UK, AI Weekly, Startup Fortune | HIT: RDR-026, 028..031, 039, 040 |
| Trade/major press | zh (mainland) | "H20 采购 窗口指导 暂停 国产算力"; "网信办 约谈 英伟达 H20 后门 国内企业 暂停 采购"; "H200 进口 审批 国产芯片 配比 发改委 工信部"; "国产算力 供不应求 放行 H200 昇腾 产能不足"; "H200 获批 字节 阿里 腾讯 40万颗 附条件 财联社/第一财经/21世纪"; "国家资金 数据中心 国产AI芯片 30%"; "工信部 RTX PRO 5500 采购计划" | EMPTY for rationing content in 财新/第一财经/21世纪/36kr/集微/cls.cn (only the CAC-summons notice, held Q6-2-025; and Tansun 5500 items, held by CC). Mainland press does not report the guidance |
| Trade press | zh-TW | "陸 勸阻 H20 採購 經濟日報 工商時報"; H200 approval relays | HIT: RDR-037 (工商時報). 經濟日報: empty |
| Trade press | ko | "중국 당국 엔비디아 H200 수입 승인 조건 국산 칩 구매" | HIT: RDR-036 (디지털데일리); Herald, Hankyung, SBS relays seen (same Bloomberg/Reuters content) |
| Trade press | ja | "中国当局 エヌビディア H20 購入 自粛 要請 国産半導体" | EMPTY of new content (東洋経済 relays FT 6000D, held Q6-2-033) |
| Industry analysts | en/zh | TrendForce H200 cap (<200k) relay seen; DigiTimes H20 Aug 2025 seen | relay only (same The Information report as RDR-038); not captured |
| Sell-side | zh/en | none run | SKIPPED (no sell-side note on Beijing's rationing expected; IFP/Epoch hold the quantities) |
| Think tanks | en | IFP (held RWEBRE-010..015, RCC-023..027), Epoch (held Q6-3-010..015, Q4-4-036), CNAS cap (held via B9b) | held, not re-collected |
| Firm's own events | zh/en | Huawei Connect (held Q6-2-026/027) | held |
| Academic | any | none | SKIPPED |
| Procurement | zh | state-funded DC domestic-only (held Q6-2-024) | held |
| Trade data | n/a | none (no customs line isolates H20/H200; HS 847150 by partner held Q6-3-016/017) | SKIPPED |
| Prediction markets | en | Manifold H20 (held Q5-R3-039) | held |

Contradiction searches: Reuters' sources said firms were not ordered to stop H20 buying (RDR-023) vs The Information's 'suspend
altogether' (RDR-024); H200 approvals 400k (Reuters, Jan) vs <200k (The Information, Jul) - both recorded. Recency sweep: Jul-Oct 2026
(RDR-038..040; CC's Sep-Oct 2026 RTX PRO 5500 / MIIT items held).
