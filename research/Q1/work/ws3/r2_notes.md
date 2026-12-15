# W3R2 notes (Workstream 3, researcher R2: Chinese job boards and third-party service firms)
Seen date 2026-10-14. Chrome tab 174386627 (my own). Read-only; no logins.

## Access log
- Zhaopin (zhaopin.com/sou/jl530/kwASML): search results hidden behind login ("登录之后再搜索") - BLOCKED, nothing usable.
- Liepin (liepin.com/zhaopin/?key=...): search-result cards readable without login (title, city, salary, experience, education, company or headhunter-anonymised company, size). Detail pages not opened (click did nothing / would need login). No posting dates visible (only 'recruiter online N hours ago'). Cards are a snapshot of 2026-10-14. USED.
- Tianyancha (tianyancha.com): geo-blocked from US IP - BLOCKED. Aiqicha (aiqicha.baidu.com): geo-blocked - BLOCKED.
- qcc.com search page: loads without login for the search-result card (legal rep, capital, founding date, address, shareholders) - USED; detail pages need login.
- Xinyidong's own site bjneweastech.com: WebFetch ROBOTS_DISALLOWED; Chrome showed an error page. Not opened.
- niuqizp.com campus job reposts (re-hosted university recruitment notices) opened via WebFetch - summary only ("WebFetch summary; exact wording unverified" unless a line is flagged verbatim).
- ASML careers pages: WebFetch worked for J-00319654 (summary).

## Queries
- WebSearch '光刻机 维修 工程师 ASML经验优先 招聘' -> only ASML careers pages + zerogtalent mirrors (hit, ASML only).
- WebSearch '阿斯麦 客户支持工程师 招聘 薪资 ...' -> niuqizp campus reposts of ASML Shanghai CSE (hit).
- WebSearch '二手光刻机 翻新 NXT 1980 维护 公司' -> moov.co marketplace listings (resellers, not Chinese service firms), SEMI directory Xinyidong (hit).
- Liepin keyword searches: 'ASML 光刻机', '光刻机维修', '光刻机售后' (0 results), '光刻机翻新', '准分子激光器', 'NXT1980' - all hit with cards (see r2_postings.csv).

- Liepin '阿斯麦' -> blank page (did not render). '中芯国际 光刻设备工程师' 4 cards; '华虹 光刻设备工程师' 1 card; '长鑫 光刻设备' ~16 cards (incl. PDC expert); '长江存储 光刻设备' 4 cards. All logged in r2_postings.csv.
- qcc search '新毅东科技股份有限公司' -> registration card (see candidates).
- Tianyancha / Aiqicha geo-blocked (US IP).

## ASML China postings on Liepin, snapshot 2026-10-14 (company-keyword search for 阿斯麦(上海)光刻设备科技有限公司, 3 result pages)
Page 1 = 40 cards, page 2 = 40, page 3 = 8: 88 open postings in total (Liepin only; ASML's own careers site and other boards not counted, so this is a floor for Liepin-listed roles, and duplicates across cities are separate postings). My hand count from the cards:
- Field-service-type roles (CSE 14, FSE 7, UIR 9, tech support 2) = 32 of 88 (36%). Plus Part Repair lead (Beijing) and Senior Operations Support Manager (Tongzhou).
- Applications / FAE / OPC computational-litho / metrology FAE roles about 25; the rest are R&D (HMI e-beam electronics, firmware), corporate, finance, legal, IT.
- Cities with CSE/FSE/UIR postings: Shanghai, Wuxi, Hefei, Wuhan, Dalian, Qingdao, Guangzhou, Tianjin, Beijing, Shenzhen, Chengdu, Xiamen. (Which fab each serves is not stated on the cards; city-to-fab mapping would be my inference.)
- Pay: CSE 10-19k/month (×13-15), FSE 12-16k (×15), UIR 8-18k (×15). Experience mostly 1-5 years; education bachelor's, a few 大专. UIR = Upgrade/Install/Relocation; 9 UIR cards (incl. Hefei, Wuhan, Wuxi, Dalian, Tianjin, Guangzhou, Beijing, Shanghai) is the clearest signal of tool-move/upgrade work.
- 'Field Service Engineer cymer' (Shanghai, 13-16k·15薪, experience not required): ASML posts Cymer light-source FSE roles in China. Title only; duties not opened.
- No posting date is visible on cards. The cards give no trend; I could not see earlier snapshots (no Wayback attempt yet). Yicai 2026-04-27 (via B13b): ~300 China hires planned in 2026.


## Detail pages opened (Chrome, Liepin job pages; clean URL works without login, tracking-parameter URL from a card is not needed)
Technique: on a Liepin search page use `find` for the title, `read_page ref_id` to get the href, then navigate to https://www.liepin.com/job/<id>.shtml (or /a/<id>.shtml for headhunter posts). Cards' own click did nothing. Opened: Xinyidong x7 (放电腔, 激光器设备工程师, 设备工程师, 半导体设备工程师, 改造 tech support, 再制造采购), Dongwei, Eulitha China x3, SMIC x4, CXMT x6, Jita, Pengxinxu, ASML x4, Nikon-stepper post, 光刻设备售后 post.
Not opened: Hua Hong, YMTC, Jinhua, 天盛方储 (J10042; Liepin category 专业技术服务, Shanghai Pudong; also hiring Track and CPE engineers, so probably an outsourced fab-staffing/technical-services firm), 天津泰达山河, 北京中科星创源, 科益虹源 postings.

## End summary
Found:
1. Xinyidong 新毅东 (Beijing Tongzhou; founded 2014-03-04; reg. capital 150m RMB; Wuxi, Hefei, Shanghai, Xiamen subsidiaries) is the clearest domestic firm: (a) refurbishes/remanufactures/retrofits lithography machines (拆机检测, 硬件修复, 模块替换, 精度恢复; optics, vacuum, air bearing, motion control) and buys second-hand litho parts; (b) builds excimer lasers (chamber reverse engineering) and recruits FAE/R&D staff with Cymer or Gigaphoton light-source experience for excimer-laser troubleshooting and repair. Scanner brand never named; no named fab customers. Headcount 200 (campus page) vs 1000-2000 (Liepin card).
2. Dongwei 东微 (Henan Dongwei Electronic Materials; Shanghai Jinshan, Beijing Yizhuang; 建广资产-backed): litho refurbishment, upgrade, install, commissioning, 12-inch experience; claims customers SMIC, TSMC, GlobalFoundries (own text).
3. Tanyue 探跃 (Shanghai Pudong): Nikon-focused litho remanufacture/repair/retrofit (archived Nov 2025 posting).
4. Fab-side: SMIC, CXMT, Jita, YMTC, Hua Hong, XMC, Jinhua all post 光刻设备工程师 roles doing install, PM, fault diagnosis, calibration, parts improvement in-house. CXMT is explicit about parts localisation (PDC expert: "5年以上原厂光刻设备维保或零部件开发管理经验", "联合国产厂商开发零部件"), scanner retrofit/modification, a failure-case library, spare-part supplier development, and prefers ASML experience on one posting. SMIC's openly posted scanner role asks for I-line/KrF background, i.e. older dry tools.
5. ASML itself: 88 China postings on Liepin on 2026-10-14 (32 service-type by title; fewer for scanners), UIR (upgrade/install/relocation) roles in 9 cities, a Cymer FSE in Shanghai, two-tier (site 1st line / 2nd line escalation) structure, pay 8-19k/month.
Did not find: any independent firm explicitly advertising NXT:1980i or immersion-scanner servicing; any posting that asks for "ASML经验" by a service-only firm (the closest are Xinyidong's Cymer/Gigaphoton FAE ask and CXMT's ASML-preferred expert); a posting trend; the FT original; named fab customers of Xinyidong/Tanyue.
Blocked: Zhaopin (login), Boss Zhipin (login wall), 51job (results not rendered / login), Kanzhun (empty page; another agent's tab had it open), Tianyancha and Aiqicha (non-China IP), qcc detail pages (login; second search redirected to the international portal, so only one qcc card captured). WebSearch budget ran out before the planned fab-JD searches; fab JDs were reached through Liepin directly instead.
Leads for a second round: (1) Xinyidong's 24 招投标 records and patents on qcc/CNIPA (login or China IP); (2) Xinyidong 光源设备工程师(J10357) JD, Hua Hong/YMTC/Jinhua JDs on Liepin (hrefs found, not opened); (3) Dongwei's Beijing arm 东微电子(北京) 特种光源 roles (lamp makers, i-line/mercury lamps); (4) 天盛方储技术(上海) company profile; (5) FT original (paywalled) for named firms; (6) Wayback snapshots of Liepin/ASML career pages for a trend (other researchers have the ASML careers archive open).

