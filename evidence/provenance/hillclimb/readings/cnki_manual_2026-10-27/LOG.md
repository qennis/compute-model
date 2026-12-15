# CNKI manual run, 2026-10-27 (Claude in Chrome, Quinn's logged-in session)

**Status: stopped after search 151.** Re-running search 144 (19 hits earlier in the session) returned an empty page, so CNKI is suppressing results for this session. The zero-hit results for 148–151 are therefore unreliable. Nothing was downloaded.

| # | Query | Hits | Result |
|---|---|---|---|
| 144 | 光刻机 维护 | 19 | mostly policy/econ; candidates below |
| 145 | 光刻机 保养 | 2 | both duplicates of 144 hits |
| 146 | 光刻机 故障 | 10 | SMEE-style dual-stage reliability/FMECA theses (UESTC 2013), no fab: D/C |
| 147 | 套刻 稳定性 | 15 | two fab-engineer theses (below); rest academic device work |
| 148 | 焦面 漂移 | "No Data" | unreliable |
| 149 | 准分子激光 腔体 寿命 | "No Data" | unreliable |
| 150 | 备件 国产化 半导体 | "No Data" | unreliable |
| 151 | 设备 MTBF 晶圆 | "No Data" | unreliable (144 re-run also blank, so treat as throttled) |

## Screened (abstract read)
- **B** 张家锦, 复旦大学 2013 (MEng 集成电路工程, tutors 张卫/陈力钧). "Research on Application of Overlay Optimization Method in Deep Submicron Lithography". Anonymised fab; overlay drift split into equipment stability vs. compensation; overlay grid map and baseline-control methods give >10% overlay improvement. Maps to the drift/recal parameters. **Download candidate.**
- **C** 毛晓明, 上海交通大学 2019 (MEng 集成电路工程). "New Overlay Metrology System of Advanced Node Process". Mass-production fab, ~30% rework cut, ~1% yield gain. Metrology, not tool maintenance.
- **C** 王子征, 华东理工大学 2010 (MBA). Used-litho-tool installation service pricing at "NK精机(中国)" (= Nikon China). OEM-side service economics; possibly relevant to service/reach or 机台 搬迁.
- **C/D** 朱金宇, 大连理工大学 2025 (MBA). Equipment capacity at "I公司", an anonymised wafer fab: OEE, high failure rate, long downtime attributed to long lead times on specialised spare parts. No tool family; numbers unclear from the abstract.
- **D** 刘沛然, 北京建筑大学 2025. Generic lean/smart-factory management.
- Not opened: 麻元照 (复旦 2014) and 莫少文 (上海交大 2013), immersion-litho defect reduction; process-defect work, probably no maintenance numbers.

## Download attempt (later 2026-10-27)
Clicked Download Full-text → PDF on the B thesis (张家锦, 复旦 2013; 54 pp, 39.8 MB). CNKI returned: "The product is not subscribed by your institute or the full text download is not enabled. Please try to use the online reading function." The login is Columbia (哥伦比亚大学-直销); its package doesn't include full-text download from the master's thesis database. Nothing downloaded.

## Wanfang (Columbia login)
- **B, downloaded:** 张家锦, 深亚微米光刻工艺中套刻优化方法的应用研究 (复旦 2013), Wanfang Y2864647 → `B_张家锦_复旦2013_深亚微米光刻工艺中套刻优化方法的应用研究.pdf` (21 MB).
- C, not in Wanfang: 毛晓明 (上海交大 2019), 王子征 (华东理工 2010), 朱金宇 (大连理工 2025). Searched by author plus a keyword, and by author alone; no match.

## Wanfang searches 148–161 (thesis search, relevance sort, page 1 only = top 20)
Deviation: the plan's cap for term-alone queries is 5 pages, but I read only page 1. Wanfang matches loosely (e.g. 焦面 漂移 → 61 pages, mostly infrared-FPA and "concept drift" theses), and relevance falls off after the first page.

| # | Query | Hits | Result |
|---|---|---|---|
| 148 | 焦面 漂移 | 61 pp | **B** 缪小运 (复旦 2006): lens-heating focal-plane drift model fit on production wafers → downloaded |
| 149 | 准分子激光 腔体 寿命 | 1 p | UCAS excimer-laser development theses; no fab: D |
| 150 | 备件 国产化 半导体 | 0 | |
| 151 | 设备 MTBF 晶圆 | 0 | |
| 152 | 设备 MTTR 晶圆 | 0 | |
| 153 | 设备 OEE 晶圆 | 3 | furnace/diffusion capacity at anonymised fabs (王晓斌 SJTU 2015 "T公司"; 刘春华 SJTU 2014; 朱明 DUT 2018 "Y半导体"); no mapped tool family: D |
| 154 | 静电卡盘 寿命 | 2 | irrelevant |
| 155 | 刻蚀机 维护 | 21 pp | **B** 张钱 (SJTU 2016), domestic oxide etcher in volume production: chamber PM interval 80 h → 130 h, +20% capacity → downloaded. **C** 胥恩浩 (SEU 2024), ion-etcher fault prediction from equipment-state data → downloaded. Noted only: 冯艳超 (广西大学 EMBA 2025) "X公司蚀刻设备运维", industry unclear |
| 156 | TSV 减薄 键合 产能 | 0 | |
| 157 | 静电吸盘 寿命 | 0 | |
| 158 | 光刻机 校准 | 18 pp | tool-development and academic only: D |
| 159 | 机台 搬迁 晶圆 | 0 | |
| 160 | 备件 库存 半导体 | 1 p | **C** 严蓓杰 (SJTU 2011), spare-parts inventory control at a wafer fab → downloaded. **C** 周善洪 (SJTU 2011), equipment spare-parts inventory in chip manufacturing → downloaded. Grade C because the abstracts confirm the fab and stock family but show no numbers; upgrade to B if the body has cover/turnaround figures. Noted only: packaging-plant spares theses (张华 SEU 2012, 李国强 SWJTU 2016); 王辉 (DUT 2020 MBA) "Y公司大连分公司", possibly Intel Dalian, unconfirmed |
| 161 | 准分子激光器 寿命 | 2 pp | UCAS/HUST excimer development; no fab: D |

Throttling: none on Wanfang. Downloads: 6 in all this run, under the 10-per-run cap. Copies also remain in ~/Downloads (this session can't delete there).

## Wanfang fab-name combinations (1–143)
Method: strict field syntax, one query per term with the 11 fabs OR'd: `主题:"光刻机" and 主题:"维护" and ("中芯国际" or "华虹" or … or "新凯来")`. That returns the union of the 11 searches in one request. The plain loose search (`光刻机 维护 华虹`) returned noise matched on single characters (e.g. 鑫 in authors' names), so it doesn't reflect the plan. Checked first: 1–9 run one at a time strictly gave 1 hit for #1 and 0 for #2–9; the OR form for term 1 gives the same single hit.

| Terms (# range) | Hits | Result |
|---|---|---|
| 光刻机 维护 (1–11) | 1 | 赵曦梦 (UIBE 2022), EU export controls: D |
| 光刻机 保养 (12–22) | 0 | |
| 光刻机 故障 (23–33) | 0 | |
| 套刻 稳定性 (34–44) | 2 | **A** 贺金鹏 (UCAS 2019, 电子与通信工程): SMIC ≥40 nm production data; etch-tool focus-ring wear degrades contact-resistance stability; screening at PM (initial ring thickness ≥ 2.5 mm); a chapter on hardware service life vs. contact resistance. Wanfang Y3660728, document delivery only, no download. https://d.wanfangdata.com.cn/thesis/Ch1UaGVzaXNOZXdTb2xyOVMyMDI2MDkxNjA5NDMzMhIIWTM2NjA3MjgaCDF1bXB5MXA4 . **A** 何军 (PKU 2013, 软件工程): ASML Twinscan overlay optimisation and tool-to-tool matching on SMIC 65 nm logic (~8 nm overlay spec). Wanfang Y2499119, document delivery only. https://d.wanfangdata.com.cn/thesis/Ch1UaGVzaXNOZXdTb2xyOVMyMDI2MDkxNjA5NDMzMhIIWTI0OTkxMTkaCDF1bXB5MXA4 |
| 光刻机 故障 … 焦面 漂移, 准分子激光 腔体 寿命, 备件 国产化, 设备 MTBF, 设备 MTTR, 静电卡盘 寿命, TSV 减薄 键合 产能 | 0 each | |
| 设备 OEE (100–110) | 1 | 隆海 (UESTC 2016), OEE software system at SMIC's Chengdu packaging/test plant: D |
| 刻蚀机 维护 (122–132) | 1 | 贺金鹏 again (A, above) |

(The earlier Wanfang runs of 148–161 used plain loose search, not this strict syntax; the zero-hit ones are zero either way.)

## CNKI retry (2026-10-28), plain subject search as in CNKI_MANUAL_QUERIES.md
Sanity check every ~12 queries: re-ran 144 (光刻机 维护), which returned 19 each time. One run of blank pages at 36–39 cleared after a 3-minute pause and reload; those four were re-run.
- 1–55: all zero except #1 (2 hits: 刘鑫 重庆理工 2026 on SMIC and tech blockades; 姚子琦 广东技术师范 2026; both D) and #2 (刘鑫 again). Note: CNKI found none of the SMIC overlay/etch theses that Wanfang's strict search turned up; the fab name is in the abstract, and CNKI's 主题 match evidently doesn't reach it.
- 148 焦面 漂移: 10 hits, all optics/astronomy/microscopy: D. (Yesterday's "No Data" was throttling.)
- 149 准分子激光 腔体 寿命: 1 hit, 杨礼昭 USTC 2022 high-power excimer development: D.
- 150 备件 国产化 半导体: 0. 151 设备 MTBF 晶圆: 1 (王晓峰 SJTU 2007, batch scheduling: D). 152 MTTR: 0.
- 153 设备 OEE 晶圆: 9, the Wanfang OEE theses plus 马千里 (北京建筑 2025), 谢健宁 (华中农大 2025), 刘瑞雨 (天津大学 2014): C/D.
- 154 静电卡盘 寿命: 0. 156 TSV 减薄 键合 产能: 0. 159 机台 搬迁 晶圆: 0.
- 155 刻蚀机 维护: 5 hits, incl. 胥恩浩 (have it) and **董家伟, SJTU 2008 (软件工程), "ESC's Influence to Production in Poly ETCH and Methods to Improve ESC's Lifetime"**: Lam TCP9400 bipolar ESC at an anonymised fab; leakage-current and gas-flow monitoring, waferless auto-clean (WAC) tuning to extend ESC life. ESC family, life-extension methods, no figures in the abstract: **B-candidate** (C until the body shows lifetime numbers). 52 pp.
- 157 静电吸盘 寿命: 2 (董家伟 again; 高世鹏 西安理工 2025, modelling: D).
- 158 光刻机 校准: 11, tool development (HIT/HUST/SMEE-type): D.
- 160 备件 库存 半导体: 22, incl. the two SJTU 2011 theses already downloaded. Also 李计晓 (BUPT 2025), supply-chain risk for TRACK (coater/developer) units at "S Company": C. 郑文 (吉林大学 2024), equipment management at "SH Company" (procurement, installation, spare-parts safety stock): C/D.
- 161 准分子激光器 寿命: 2, D.
