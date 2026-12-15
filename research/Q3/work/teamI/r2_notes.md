# I2 notes (r2) -- rest-of-fleet donor fabs
Researcher I2, started 2026-10-15. Own Chrome tab: 174387157 (other tabs belong to other researchers; not touched).
Log format: [#] engine | query/URL | result (hit / dead end / blocked / paywalled / captcha)
[1] cninfo disclosure API (POST /new/hisAnnouncement/query from a cninfo tab, searchkey only; same-origin fetch from static.cninfo.com.cn PDF then pdf.js) | WORKS for any listed company prospectus; method used for all prospectuses below.
[2] Baidu | 晶合集成 招股说明书 主要生产设备 | snippets only (no table). Baidu later threw 百度安全验证 captcha in my tab 2026-10-15 ~20:25 -> BLOCKED, not solved; switched to Bing/others.
[3] Nexchip STAR prospectus 2023-04-25 (524 pp), full-text searched | HIT but NO tool-count table; 在安装设备 balances -> I2-001.
[4] book118 https://max.book118.com/html/2018/0523/168194201.shtm | Nexchip 12吋晶圆制造基地项目 EIA 报告书 (2015-12, 346 pp, 信息产业电子第十一设计研究院) | free preview only first ~5 pp plus click-to-preview images; dead end for text. Lead.
[5] cn.bing | 华虹半导体(无锡) 12英寸 ... 环境影响报告书 主要生产设备 | HIT. Leads: jshbgz.cn/hpgs/201711/P020171116221150878142.pdf (Jiangsu EIA platform, 华虹无锡项目 报告书 2017-11) -> error page in Chrome (site unreachable) = dead end; book118 6131054042002014 (华虹无锡项目环评表 2019; preview only); doc88 p-43947036115333 (华虹制造(无锡)项目 报告表 = Fab 9, 277 pp, image preview only); ep-home.cn thread-19036 (验收公示 一期增资扩产2.95万片/月, 2023-12-20); yanshougs.com/content/98570 (2025 验收公示).
[6] ash.qsyhbgj.com/1664279588验收报告-华虹（65K）.pdf | HUA HONG WUXI Fab 7 扩产项目 验收监测报告表 (214 pp) | BIG HIT: 表2-2 全厂主要生产设备一览表, 72 line items, 环评设计 vs 实际建设 columns -> I2-006..I2-013. Sibling file 1664279604自主验收意见-华虹 - 副本.pdf (acceptance meeting opinion; not opened).
[7] Hua Hong STAR prospectus (cninfo 1217423536, 337 pp) | no tool table; Fab 9 plan + company capacity/util -> I2-004/005.
[8] ceedi.com.cn (中国电子工程设计院) EIA PDFs | Nexchip N2 报告表 (Dec 2021): equipment table 表1.1-6 REDACTED ('涉及商业秘密，不予公开') -> I2-002/003. PDF text layer has no CJK glyphs (pdf.js returns digits only): must screenshot.
Method note: JS tool output is cut at ~1000 CJK chars; print slices <=900 chars.
[9] CanSemi ChiNext prospectus (cninfo 1225590835, listing 2026-10-07) | no tool table; 在安装设备 balances (RMB 0.51bn 2023, 5.01bn 2024, 1.34bn 2025), utilisation, phase 3 building -> I2-014..016.
[10] SMIC Beijing 技改 验收意见 (smics.com uploads PDF, 披露版) | opened for capacity/timeline only (SMIC_BJ 6/9/12 NXT:1980i baseline from B14_fabs); no per-tool table seen. Companion pages on smics.com are disclosure-format files, no equipment lists.
[11] smics.com/uploads/abc.pdf (中芯京城 2023 自行监测方案, 13 pp, opened via pdf.js) | no equipment or capacity numbers; only process list (CVD, PVD, litho, implant, etch) and note that exhaust stacks come into use gradually "因产能规划" (weak ramp signal). bjhjxxfa.pdf (SMIC Beijing, Feb 2023) not opened. DEAD END for tool counts.
[12] docin / doc88 (YMTC 国家存储器基地 一期 报告书 doc88 p-94759258582997; HLMC Fab5 docin p-1839630978) | preview only or image-only; DEAD END. wehdz (YMTC official EIA page) empty.
[13] ceedi.com.cn CR Micro Chongqing acceptance (2023-12, 197 pp) | HIT partial: tool deltas, epi 12/8/4, copper process deferred -> I2-017/018. Table 11 body blank (screenshot-verified pp.24-28).
[14] SMIC Lingang: Shanghai planning bureau completion certificate for 临港12英寸晶圆代工生产线项目(一期I标) listed 2023-12-26 (hd.ghzyj.sh.gov.cn/ghsp/ghxk/ghys/202312/t20231226_1149238.html) | construction acceptance only; page body did not load; no tools. Bidcenter 2025-05-28 notice: 竣工环境保护验收 for 中芯国际 F16 大宗气体工程 (utility, not tools).
[15] cn.bing late searches (YMTC EIA tools; 积塔 Lingang acceptance; SMIC multi-fab) | returned empty result pages / error pages in this tab at the end of the session; Baidu captcha blocked earlier. Search saturated for this session, not for the topic.

## End summary (I2)
Candidates: 18 (I2-001..018). Files: r2_candidates.jsonl; sources I2-001..017.txt (I2-006 holds the full 72-row Hua Hong table).
Per fab:
- HH_WX: FOUND. Fab 7 whole-fab tool table (acceptance report, 2022): 17 scanners, 21 tracks, 66 dry etch (57 conductor, 9 dielectric), 58 CVD/PECVD, 52 furnaces, 30 PVD, 9 EPI, 44 implant, 28 CMP; as-built = EIA design for front-end rows (I2-006..013). Fab 9 plan and company capacity/utilisation from STAR prospectus (I2-004/005). COULD NOT: Fab 9 tool table; later-phase 2023-25 acceptance (leads below).
- NEXCHIP: FOUND N1 stage-acceptance capacity timeline, 在安装设备 balance (I2-001), N2 EIA with equipment table redacted (I2-002/003). COULD NOT: any tool count; N3/N4 EIAs unread; H-share prospectus (finalpage/2026-06-30/1225398184.PDF) unopened.
- CRMICRO: FOUND Chongqing: deltas vs EIA (+66/-3/6 deferred), epi 12/8/4 (I2-017/018). COULD NOT: per-type/vendor counts (table blank); Shenzhen 润鹏 not covered.
- CANSEMI: FOUND installation backlog and utilisation proxy (I2-014..016). COULD NOT: tool table (prospectus has none).
- SMIC_BJ: capacity/phase timeline from 验收意见 only. SMIC_JC: self-monitoring plan only (weak ramp hint). SMIC_LG: planning completion cert only. SMIC_SZ, SMIC_TJ: nothing found.
- YMTC, JHICC, GTA, ZENGXIN, WINGTECH_LG, HLMC_F5: nothing usable (dead ends or not reached).
Best leads not opened:
1. Hua Hong Wuxi 一期增资扩产 2.95万片/月 验收公示 www.ep-home.cn/thread-19036-1-1.html (2023-12-20) and www.yanshougs.com/content/98570.html (2025); companion 自主验收意见 ash.qsyhbgj.com/1664279604...
2. Hua Hong Fab 9 报告表 / book118 6131054042002014.
3. Nexchip H-share prospectus finalpage/2026-06-30/1225398184.PDF; Nexchip N3/N4 EIA.
4. CanSemi Guangzhou eco-bureau approvals sthjj.gz.gov.cn/attachment/7/7207/7207830/8699371.pdf and .../7405/7405754/9140596.pdf; phase-3 feasibility sohu.com/a/967915295_120244537 (40k wpm planned).
5. CEEDI 2025 环评公示 for the 国产装备 12-inch specialty line www.ceedi.com.cn/gtdzyn/xxzx/gsgg/webinfo/2025/07/1754821514120886.htm.
6. SMIC Beijing bjhjxxfa.pdf; SMIC 排污许可/环境信息披露 on the 全国排污许可证管理信息平台 (not reachable here).
7. YMTC 国家存储器基地 一期 报告书 (doc88 p-94759258582997; RMB 81.58bn); The Wire China YMTC piece (2026-10-04).
Pattern: public EIA/acceptance equipment tables are redacted or blank for Nexchip, CR Micro, and (per I1) CXMT, SiEn, XMC; the Hua Hong Wuxi mirror copy is the exception. Prospectuses give balances, not counts.
