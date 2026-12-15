# Block HFE query matrix (SEARCH_CHECKLIST.md sections A-B), 2026-10-29

Quantities: CXMT's DRAM wafers allocated to HBM (2025-2027); HBM core-die front-end yield vs commodity; dies per wafer; DRAM wafers per
stack; CXMT's reach under MATCH and its service exposure.

## Gate A (what we already hold)
- evidence.csv: Q7-A-034..055, Q7-A-092..095, Q7-A-039 (Epoch wafers), Q2-C-010 (CTS die/yield), C4-P02, Q3-D-011/013, RWEBRE-006,
  RHBM2-008, RMISS-013, B13b-022 (the HBM rows); SOURCING_LEADS lines 7-8, 38-39, 306-312, 870; readings HBM2, HB, HH, FE1 (M5, M7).
- Old absence re-run: "a current CXMT HBM wafer capacity" (SOURCING_LEADS line 61): still no primary figure; Hana (2026-07-03) gives
  "a few thousand" at end-2025 from IPO documents (RHFE-004).
- Who would know: CXMT (prospectus, H1 report: no 'HBM', Q7-A-102, RHB-016/017); its packagers (Tongfu: IDMs package, RHB-018);
  Korean brokers (Hana); analysts (SemiAnalysis, TrendForce, MK sources); teardown (Tom's/unofficial die).

## Section B cells run
| Class | Language | Query | Result |
|---|---|---|---|
| Sell-side | ko | CXMT HBM 웨이퍼 월 2027 창신메모리 HBM 생산능력 | hit: Hana 2026-07-03 PDF (C-d612f2d2314e8637, already in the store, never cited) -> RHFE-001..008; newsis, hankyung, smarttoday (relays) |
| Trade press | zh | 长鑫存储 HBM 产能 万片/月 2027 晶圆 分配 | hit: TechNews 2026-02-11 (MK relay, C-8a5cb738b83b2beb) -> RHFE-012/013; 17173 relay (same MK figure, not captured); DigiTimes 2026-04-10 (paywalled, 12-high HBM by 2027 only) |
| Industry analysts | en | TrendForce 2026-09-29 press release | read: no CXMT content (not captured) |
| Teardown | en | CXMT HBM3 core die size mm2 TechInsights; CXMT 16Gb DRAM density | no HBM die; DDR5 die 68.06 mm2 (Tom's, C-4963feebde3e4473) -> RHFE-009 |
| Industry analysts / wires | en | CXMT US equipment engineers withdraw service 2025 | hit: TrendForce report preview 2025-02-14 (C-ca3e686243b2a6e6) -> RHFE-010/011 |
| Trade press | zh | 长鑫 HBM3 良率 前道 晶圆 每片 颗 堆叠 2026 | hits restate ChosunBiz/SemiAnalysis yields (in record); one TechNews line gives '30 萬片 HBM by end-2026', contradicted by the same outlet's 5,000 and by MK's 60k of 300k: a misreading of total capacity, not recorded |
| Firm filings | zh | (gate A) CXMT prospectus and H1 report | no HBM figure (Q7-A-102, RHB-016/017) |

## Cells skipped (named, not empty)
Japanese press (no Japanese firm measures CXMT's front end); Dutch press; procurement/EIA records for CXMT's Shanghai HBM plant
(Q7-A-100 covers the planning permit); think tanks beyond CTS/Epoch/SemiAnalysis (CSIS, CNAS, RAND not searched this block); the
recency sweep was the searches above (all within 2026).
