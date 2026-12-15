# A2 notes (tool counts by fab/step, vendor, origin)

## Search log
- WebSearch "武汉新芯 高带宽存储芯粒先进制造项目 环境影响报告 设备": leads: shifair.com/informationDetails/256785.html (opened, secondary relay of XMC HBM tender: 16 sets, >3000 wpm), cls.cn/detail/1821736, cls.cn/detail/2194778, scmp 3368535, ifeng c/8dhk56JyCFH
- WebSearch "长鑫 HBM 封装 上海 临港..." leads: gelonghui p/5340401, p/5324746, p/5486399; technews.tw 2026/07/09, 2026/09/09 (CXMT HBM3 yield 30%)
- WebSearch "通富微电 合肥 存储 封测 HBM ..." leads: gelonghui live/2045984; caifuhao 20251007131706979889060; dfcfw H2_AN202607171827057994_1.pdf
- Baidu (Chrome) 武汉新芯 高带宽存储芯粒先进封装技术研发和产线建设 招标: BLOCKED (Baidu slider CAPTCHA wappass.baidu.com; not solved). Do not use Baidu further.
- Chrome Bing: results page not readable via get_page_text/JS (blocked/empty). DuckDuckGo HTML (html.duckduckgo.com/html/?q=) WORKS in Chrome with get_page_text; use it as the search engine in Chrome.
- HIT: Tongfu Nantong "高带宽存储芯粒先进封装技术研发和产线建设项目" 一般变动环境影响分析 (tfme.com/news/1380.html; PDF opens in the site's Chrome PDF viewer via the 预览 button; text via window.PDFViewerApplication.pdfDocument) -> A2-001..A2-009. Table 表2.3-5 has whole-line tool counts (100 units; TCB 5, temp-bond 1, debond 1, thinning 1, CMP 1) but NO vendor/origin.
- LEADS (Tongfu/JCET): (1) tfme.com/news/1344.html (2024-09-09) 'HBM chiplet advanced packaging upgrade and capacity expansion' (升级和产能提升) 报告表 全本公示 -> full text only on a Baidu pan link (not accessible; no login); china-eia.com registry z1qm26 (preparer 南京源恒环境研究所). (2) same project name at JCET: 长电微电子(江阴)有限公司 (xypt.china-eia.com id=2749247083436320695, 报告表, Wuxi). (3) stpac.gov.cn 受理公示 0a31c19b-3d9a-448b-85a8-8f3c61fb8b1b (2024-03-01); bidcenter news-274692863-17 (拟审批 2024-03-08); bidcenter news-271695196-17 (办理结果). (4) 通富通科(南通)微电子 存储芯片封测产能提升项目 报告表 (崇数据批〔2026〕31号, 2026-01-30; qianlima bid-574256580; bidcenter news-402212146-17: 磨片机、晶圆激光切割机、扩片机、键合机...; +84.96万片/yr; Xueqiu 4503969533/372918615: Tongfu private placement RMB 4.4bn incl 888m for it). (5) 南通通富 超大尺寸2.5D 先进封装 (yuanhenghj.com PDFs 20250808: 竣工验收). (6) 通富微电子 晶圆级先进封测产能提升项目 (chongchuan.gov.cn 2025-12). (7) 苏锡通 35.2亿 先进封测 开工 2024-10-10 (nantong.gov.cn).
- SJ Semi prospectus (static.sse.com.cn/stock/disclosure/announcement/c/202510/002104_20251030_YGGO.pdf, 450 pp, 申报稿; final 招股说明书 2026-04-14 data.eastmoney.com/notices/detail/688820/AN202604141821193545.html; listed 688820 2026-04): extraction in progress in my tab.
- WebSearch bidsfactory.com (mirrors chinabidding): notices carry no buyer name or award vendor -> dead end for foreign-vendor awards.
- XMC tender notice (bidcenter.com.cn/news-272356094-17.html, 2024-02-22) '高带宽存储芯粒先进封装技术研发和产线建设': secondary relays (shifair, toutiao, xueqiu) quote '拟新增设备16台套 ... 月产出能力>3000片(12英寸)'. Opened shifair only (secondary).
- DuckDuckGo HTML in Chrome: worked ~12 times then served a duck-image CAPTCHA (not solved) -> stop using DDG from this point. Use WebSearch + direct URLs. (tab closed: 174387379 froze on dart.fss.or.kr dsaf001 viewer; no data lost.)
- bidcenter news-272356094-17 (XMC HBM project filing, 16 sets, >=3000 wpm, invest 35004) -> A2-010 (B).
- Tongfu 2026 private-placement 可行性分析报告 (cninfo 1224927793.PDF) -> A2-011: memory packaging +849.6k wafers/yr; equipment RMB 801.88m; not HBM-specific.
- SJ Semi prospectus (申报稿 sse 002104_20251030_YGGO.pdf): equipment purchases by type (A2-012), import dependence/Entity List (A2-013). No tool counts or vendor names (suppliers A-E masked). Pages >450 of my extraction are duplicates (run twice); only idx<450 used.
- Hanmi: alphabiz 2025-06-23 relay of an exclusive (also nate news 20250623n15397 '[단독] 한미반도체 中 공략···HBM 핵심장비 공급', not yet opened) -> A2-014 (C). KIND/DART 단일판매 disclosures found: 20250516000319 (body in iframe; not read), 20260608 (SK hynix, HBM4 TC bonder 442억원), 20260929, 20261006 (counterparties not read). Chinese counterparty not seen in any DART title.
- JCET Jiangyin '高带宽存储芯粒先进封装技术升级和产能提升' 报告表 (zbwmy.com 2024-09-12; zhaobiao.cn proposed_v_407904582 content hidden (member-only); jiangyin.gov.cn unreachable): dead end for tool counts. Also 长电微电子(江阴) '基于硅桥的2.5D先进封装技术研发和产线建设' china-eia id 2478459256668436594 (registry only).
- Eastmoney caifuhao 20260715233817970739970 (anonymous blog, claims CXMT 'only retains wafer test, all packaging outsourced'; 深科技/沛顿 60-70% by die count, 通富 45% by value and ~100% of HBM, 太极 15-20%, 长电 <5%, 华天 <3%): grade D, NOT opened against the prospectus yet; verifying in the CXMT prospectus (my tab, in progress).
- XMC: IPO terminated (qq 20260519A07M1U00: 新芯股份IPO被终止, revenue 4.3bn, planned raise 4.8bn). Prospectus PDF location not yet found.

## Later findings (after context compaction)
- A2-016: eeNews Europe 2024-07-01 relays Bloomberg: CXMT/Innotron RMB 17.1bn (US$2.35bn) advanced-packaging plant in Shanghai for HBM, land contract June 2024, production due mid-2026. Single secondary relay -> C. No tool counts.
- A2-017: CXMT draft prospectus (sse 002170_20251230_B8QS.pdf, 365 pp) opened in Chrome and text-searched: 0 pages mention HBM, TSV, 硅通孔, 通富 or 深科技; PDF p.25 says packaging is outsourced (委外/外协) and testing is mainly in-house; 合肥沛顿 appears only as a related party (2023 fixed-asset purchase RMB 11.27m). This confirms the outsourcing part of the D-grade eastmoney blog but not its partner shares.
- A2-009: process flow of the Tongfu line (figure 2.3-1; steps 20-21) recorded as candidate.
- A2-018/019: SJ Semi (688820) prospectus: TSV interposer thin/reveal/temp bond-debond at mass-production scale on interposers; hybrid bonding only at 技术验证. HBM mentioned only as industry context.
- Tension recorded: A2-016 (CXMT building its own Shanghai packaging plant) vs A2-017 (packaging outsourced as of 2025-06). Not resolved; both can hold if the plant was not yet running.

## End summary
FOUND
- Only whole-line back-end tool list for a China HBM-type line: Tongfu Nantong 一般变动环评 table 2.3-5 (A2-002..008): 100 units, 5 TCB, 1 temp bonder, 1 laser debonder, 1 thinner, 1 CMP, 1 etcher, 1 sputter, 29 inspection/metrology, 2 stealth dicers, 3 mold ovens, 1 tester. A grade; no vendor or origin column. No TSV etcher or plater row.
- Scale context: Tongfu 36k wafers/yr project (A2-001), XMC planned ~16 tools for >=3k wpm (A2-010, B, secondary relay), Tongfu +849.6k wafers/yr memory packaging (A2-011).
- Dependence: SJ Semi equipment purchase mix by type and Entity-List/import dependence (A2-012/013); Hanmi China TC-bonder deliveries "multiple" 2024 (A2-014, C).
- CXMT: packaging outsourced per its own prospectus (A2-017); Shanghai own-plant plan (A2-016, C).
NOT FOUND
- Any document naming tool vendors or origin at CXMT, XMC, SwaySure, Tongfu or JCET (no award notices, no vendor columns). B-side must infer vendor from Hanmi/ASMPT/Besi/Hwatsing/Piotech disclosures.
- XMC prospectus (IPO terminated 2026-05); JCET Jiangyin HBM EIA (member-only); Tongfu 2024-09 upgrade EIA (Baidu pan); SwaySure EIAs.
- Any CXMT back-end partner confirmed by a primary document.
CONFLICTS
- A2-007 implied throughput per TCB is a derived C-grade figure, not a measured one.
- CXMT own packaging plant (A2-016) vs outsourcing statement (A2-017).
- XMC: planned tools (A2-010) are not installed tools.
