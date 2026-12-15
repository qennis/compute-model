# Team C gaps after round 1 (verifier, 2026-10-16)

## Verified (see verdicts_r1.jsonl, readiness_r1.csv)
- 103 verdicts (95 candidates + 8 verifier-found): 51 accepted, 44 corrected, 8 rejected. 95 claims (Q7-C-001..095): 54 A, 9 B, 32 C.
- **A-grade readiness by step** (company filings re-opened):
  - Production: TSV etch (AMEC, NAURA), PVD and ECP (NAURA), TSV plating (ACM), CMP (Hwatsing, the baseline tool on unnamed domestic HBM lines), temp bond/debond (KingSemi/NAURA), dicing (GL Tech), thinning (Hwatsing GP300 / all-in-one, more than 20 units), W2W hybrid (Piotech).
  - Sampling: D2W hybrid (Piotech); NAURA's D2W is "industrialised" in NAURA's own wording only. Also sampling: TC bonder (Quick), the advanced-memory grinder (Hwatsing GH300) and HBM metrology (Skyverse flatness and TSV-void tools).
  - Development: HBM test (Jingzhida, Jingce).
- **Localisation figures**, each kept with its base (C_posts.md section 2):
  - National WFE 2025: 21% (Bernstein), 23.2% (Yole), 35% (Jiemian).
  - Fab level: CXMT 40-50%, YMTC about 45%.
  - HBM chain: under 5%, unsourced.
  - CSET global revenue shares.

## Missing (the numbers the model needs)
1. **Any named qualification at CXMT, XMC, Tongfu, SwaySure or JCET.** Every vendor anonymises its customers. The only named-site link is Tongfu buying RMB 30.1m of NAURA equipment and spares (tool type unknown).
2. **Unit counts by back-end function.** Domestic TC bonders shipped: 0 documented. Hwatsing thinning units by year: only "more than 20" cumulative. Temp bond/debond, PVD/ECP and TSV-etch units for packaging: none.
3. **Performance gap numbers.** TC bonder UPH and accuracy against Hanmi/ASMPT. Grinder TTV and WPH against DISCO/Accretech. TSV etch rate and uniformity. Domestic figures are vendor claims only; the one D2W UPH figure is Qinghe's (C).
4. **A localisation figure for the HBM back end with a defined base.** The under-5% figure has no source, and the U-Precision original was not found.
5. **Ramp lags.** B21's 15-24 months (first tool) vs 3-6 months (repeat tool) is not in Piotech's FY25 annual report. Verified analogues so far:
   - Hwatsing GP300: launched 2023, first acceptance Sept 2024.
   - KingSemi: physical cleaner reached volume about 2 years after its 2018 release; temp bond went from 2021 co-development to volume in H1 2026, about 5 years.
   - CXMT: one platform generation moved from under 20% to over 40% domestic.
   - CSET burn-in testers: +7 pp of global revenue share in 3 years.

## Three round-2 assignments
**C1: TSV side and the CXMT link.** Sources and searches:
- **CXMT's Shanghai HBM packaging plant:** search Baidu/Bing for "长鑫 上海 先进封装 环境影响报告表", "长鑫科技 临港 封测 环评 公示" and "上海长鑫 HBM 封装 项目 备案". Fills: CXMT's own back-end tool list, and whether TSV and plating tools are domestic.
- **Investor Q&A platforms (read-only, no login):** irm.cninfo.com.cn (互动易) for 002371 NAURA; sns.sseinfo.com (上证e互动) for 688012 AMEC, 688082 ACM and 688072 Piotech, with keywords "TSV", "HBM", "长鑫", "通富".
- **ACM Research 10-K FY2025 on sec.gov:** customer concentration, Shanghai manufacturing, export-control risk text. This feeds Team B.
- **The June 2024 "almost all imported" broker note:** search "HBM 设备 几乎全部依赖进口", "HBM 设备 国产化率 2024 研报 TSV".
- **Fills:** domestic share of TSV etch, liner and plating at CXMT (low/high bound), plus etch-rate specs.
- **Method:** static.cninfo and pdf.dfcfw PDFs with pdf.js work; eastmoney detail pages need about 5 s to render.

**C2: bonders and thinning.** Sources and searches:
- **Hwatsing's 2026 private-placement inquiry replies (审核问询函的回复) on sse.com.cn / dfcfw:** these usually split revenue and units by product (CMP vs thinning) and name top customers. Fills: thinning units by year, giving a unit share against B21's 520-620 imports.
- **Korean press:** ETNews, TheElec and Hankyung via Naver, with "중국 TC본더 CXMT", "普莱信 长鑫" and "Precision TCB 중국 HBM". Also Hanmi's 2026 quarterly DART reports for China/Asia sales. Fills: whether CXMT stacks with Hanmi tools or domestic TCBs.
- **PrecixioNext pre-IPO tutoring filing (辅导备案, CSRC Guangdong):** search "普莱信 辅导备案".
- **U-Precision (华卓精科) STAR prospectus and inquiry replies:** the source of "under 5%" and of the D2W/TC bonder status.
- **Fills:** domestic TCB units shipped, UPH/accuracy against Hanmi, and the vendor at Tongfu Nantong.

**C3: localisation base and ramp curves.** Sources and searches:
- **Hwatsing 2022 STAR IPO prospectus and inquiry replies on cninfo:** search "华海清科 首次公开发行 招股说明书 2022". These give CMP purchase share at named fabs by year, 2019-2021: the best ramp curve.
- **Piotech 2021-22 STAR prospectus:** search "拓荆科技 招股说明书 验证周期" for the first-tool versus repeat-tool lag.
- **Bernstein 2026-05-28 China WFE report relays** carrying the back-end and packaging split.
- **Industry statistics:** "中国电子专用设备工业协会 封装设备 国产化率 2025" and "SEMI China 先进封装设备 国产化率".
- **Reuters original on YMTC's 45%** (April 2026), for a defined base.
- **Advantest IR p.18** (memory tester share).
- **Fills:** a defined-base back-end localisation figure and 2-3 dated ramp curves.

## Evidence that would support each projected domestic share if foreign supply and servicing were cut (HBM back end at CXMT/consortium lines, 1-3 years)
**Low.** HBM-relevant groups stay mostly foreign-installed and degrade.

*Supported if:*
- No domestic TC bonder shows HBM qualification by mid-2027 (today Quick is at sampling and PrecixioNext's claims are CoWoS/CPO only).
- Metrology keeps the "several years" lag (Skyverse IR: at least several years from R&D to stable volume; single-supplier lines).
- CSET's loss of bonding-tool share persists.
- Ramp follows the slow analogues: burn-in testers +7 pp in 3 years; temp bond about 5 years from co-development to volume.

**Central.** Outcomes differ by step.

*Supported if:* CMP, temp bond/debond, PVD/ECP and dicing (already in production; Hwatsing CMP is the baseline on HBM lines and up to 90%+ of purchases at some fabs) reach majority supply within a platform generation. That would follow:
- CXMT's own move from under 20% to over 40% in one platform;
- YMTC's move from "mostly Western" to about 45% roughly 3.5 years after its Entity Listing;
- the 50%-domestic rule for new capacity.

Thinning is moderate (GP300 in volume, GH300 sampling, share "second only to DISCO/TSK"). Bonders and metrology are slow.

**High.** Domestic share rises fast across the back end, including bonders.

*Supported if:*
- A domestic TC or D2W bonder is documented on an HBM line. Tests: the vendor of the Tongfu Nantong TCBs turns out to be domestic; NAURA's D2W or Qinghe's C2W is named at CXMT or XMC.
- GH300 converts to repeat orders.
- Skyverse's claim to cover "all needs" is matched by named HBM-line acceptance.
- The national pace (+5 pp a year, Bernstein) is exceeded at the step level, as CMP did (1.5% to about 11% of global revenue in one year, 2022-23).

## Desk research status
**Saturated:** vendor annual and half-year reports for customer naming. All of them anonymise customers, so further filings will not name CXMT. Remaining value lies in prospectus inquiry replies, EIA filings and Korean trade press.

**Sites that worked:**
- static.cninfo PDFs with pdf.js (tab on the PDF URL);
- pdf.dfcfw.com mirrors;
- eastmoney notice pages (wait for render);
- 36kr EU, Sohu, Toutiao, CSET, Yole, NBD, TMTPost, HK01, Sina, TrendForce, Tom's;
- Nate (read the article element; page-level reads hit the tool's query-string filter).

**Partly blocked:**
- SCMP (paywall after the lead);
- Chosun Biz (truncated);
- Baidu redirect links, iccsz and tianyancha (from researcher notes).

No CAPTCHA was solved and nothing was downloaded.
