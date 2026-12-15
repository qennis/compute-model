# Team B gaps after round 1 (verifier, 2026-10-15)

## Verified (see shared/B_posts.md for claim_ids)
- Bill texts: saturated for what the texts say. All four re-opened; chains verified; 15 corrections logged. Key verified readings (C): the covered/key-facility layer reaches every applicable item and all servicing at CXMT and China-HQ HBM stacking lines with no sufficiency test (Q7-B-017..020, Q7-B-022, Q7-B-092/093); floors name only TSV etch/deposition (A text); allied tools are reached after the ally trigger, and textually either the ally or the US controls them.
- Baseline US/JP/NL controls: saturated (A). Entity List status of CXMT/XMC/SwaySure/SJ Semi/Tongfu/JCET/Huatian checked against eCFR 2026-10-13 (A/B); no SME/HBM rule since Dec 2024 (B).
- Vendor China shares: done where filings split China (K&S, Camtek, Nova, ASMPT, DISCO, TEL); not split for Hanmi, Besi, SUSS, Accretech.
- Vendor self-statements on US content: saturated. Only K&S says some packaging tools are EAR-subject; no other vendor says anything usable.

## Missing (ranked by model value)
1. **Servicing of back-end tools in China (thin).** Only DISCO's office list (A) and Hanmi's no-China-subsidiary channel (A). Unknown: who services Hanmi, Hanwha, SEMES, ASMPT, Besi, EVG/SUSS, TEL bonder/temp-bond tools at Tongfu, JCET, XMC, CXMT; headcount; whether any are US persons; whether vendors have suspended service to Chinese HBM lines.
2. **Korea's 1 Sep 2026 list text** (MOTIR Public Notice No. 2026-496 and the final revision): does it include a TSV etch / reveal etch item or any bonder? Decides current_KR for hbm_tsv and confirms "no" for hbm_bond; also decides whether Korea is an "equivalent controls" country under 742.4(a)(4)(ii)(C).
3. **Second readings for grade B:** no law-firm or CRS reading of the facility layer, the applicable-item threshold or HBM stacking lines as advanced-node facilities.
4. **"Controlled" US content in the House texts:** Supp. 2 to part 734 and BIS de minimis guidance on whether part 744 licence requirements count when deciding "controlled" content.
5. **Classification of TC/mass-reflow bonders** (3B991.b.3.a vs b.3.b vs EAR99) and of thinning/temp-bond tools: no public CCATS.
6. **US-origin ICs inside Korean/Japanese tools** (for current-law 734.4(a)(9)): FPGAs, motion controllers, vision. Note: "US-origin" means made in the US; Xilinx/Altera/Intel parts fabbed in Taiwan/Ireland/Israel are foreign-produced, so (a)(9) may rarely bite even where US-designed chips are present. Under the bills the IC hook makes this moot.

## Round-2 assignments
### B1: legal second readings and the Korean/EU lists (fills gaps 2-4)
- Korean notice: law.go.kr 행정규칙 "전략물자 수출입고시" (2026-09-01 개정) - the iframe failed in round 1; try `https://www.law.go.kr/LSW/admRulInfoP.do?admRulSeq=` via the 행정규칙 search API (`https://www.law.go.kr/DRF/lawSearch.do?target=admrul&query=전략물자`) or MOTIR press release (motir.go.kr 보도자료, 2026-09-01) and yestrade.go.kr (전략물자관리원) 개정 안내 PDF; Naver search "전략물자 수출입고시 개정 식각 장비 3B501". Extract every 3B501-3B504 item; search 관통전극/TSV/본더/본딩/연삭/박화.
- EU Annex I 2025 Delegated Regulation on EUR-Lex (search "3B001" "through silicon via" in the consolidated Annex I) - decides NL/DE/AT tool status (Besi, SUSS, EVG).
- 15 CFR Supp. 2 to part 734 (eCFR versioner API, worked in round 1) for "controlled U.S.-origin content"; BIS de minimis FAQs.
- Law-firm/CRS readings: Covington, Akin, WilmerHale, Sidley, Hogan Lovells, Mayer Brown, Crowell, Wiley, Morgan Lewis alerts on "MATCH Act" (Apr-Oct 2026); crsreports.congress.gov "MATCH Act"; congress.gov for any H. Rept. on H.R. 8170 or a new S. 4281 version. Target: two independent readings of covered-facility scope and "applicable item" (would lift Q7-B-017..026 from C to B).
### B2: servicing (fills gap 1; the priority)
- Vendor subsidiary lists (A): ASMPT AR2025 principal-subsidiaries note (already open-able: asmpt.com PDF via pdf.js) - China service entities; Hanmi DART 연결대상 종속회사 현황 (I.1 and 연결주석 1, rcpNo 20260312001230, viewer.do method works) and the H1 2026 반기보고서; Hanwha Aerospace FY2025 report 종속회사 list for 한화세미텍 China entities (rcpNo 20260316001112); Samsung Electronics FY2025 사업보고서 종속기업 list for SEMES China; DISCO and Tokyo Seimitsu 有価証券報告書 関係会社の状況 (EDINET; DISCO PDF is image-only - use the EDINET API XBRL/HTML view); EVG and SUSS China entities (SUSS AR2025 list of shareholdings, same-origin fetch works from suss.com/en).
- Chinese tenders and notices (Baidu: `通富微电 设备维保 招标`, `长电科技 键合机 维修 服务 中标`, `长鑫 键合 设备 维保`, `韩美半导体 中国 代理`, `Hanmi 代理商 TC bonder 中国`, `ASMPT 中国 服务 工程师 HBM`). Do not log in to job sites; public pages only.
- Korean press (Naver): `한미반도체 중국 서비스 엔지니어`, `한미반도체 중국 대리점`, `TC본더 중국 AS 철수`, `한화세미텍 중국 법인`. Target: name the servicer for each bonder vendor in China and whether service continued after 2025.
- US-person exposure: Lam/AMAT/KLA FY2025 10-K language on 744.6 service restrictions in China (EDGAR; worked in round 1).
### B3: US content and remaining China shares (fills gaps 5-6)
- Hanmi older DART reports (2018-2022 사업보고서 II.3 주요 원재료) and 투자설명서 for named component suppliers; Korean press `한미반도체 TC본더 부품 국산화`, `TC본더 리니어모터 수입`; Hanmi/Hanwha patents (KIPRIS public search) naming encoder/motor/vision suppliers.
- Component makers' filings naming Hanmi/Hanwha/SEMES as customers (e.g. Korean motion/vision suppliers on DART: search DART full text for "한미반도체" in other companies' reports).
- China share for Accretech and DISCO from 有価証券報告書 segment notes (EDINET), Besi/SUSS China split if disclosed in investor presentations.
- Any BIS CCATS or vendor classification statement for TC bonders (search "3B991.b.3" "thermocompression"), and any vendor statement on suspending China shipments (Hanmi, Hanwha, ASMPT).

## Sites that worked / blocked
- Worked: eCFR versioner API (full part XML and version lists), Federal Register API raw text, govinfo HTML, docs.house.gov PDFs via pdf.js, CREC HTML, DART main.do + viewer.do, EDGAR HTML, asmpt.com/besi.com/tel.com/accretech.com PDFs via pdf.js, disco.co.jp (fetch bytes, parse on tel.com via window.name), suss.com (same-origin fetch from /en), e-Gov API v2 JSON, officielebekendmakingen PDF, BKL PDF, asiae.co.kr (DOM textContent only).
- Blocked/limited: law.go.kr iframe (round 1), wetten.overheid.nl (security check), TrendForce DataTrack (login), DISCO yuho (image-only PDF).

## Where desk research looks saturated
- Bill text and US/JP/NL regulation text: saturated; further value only from second readings and the Korean/EU list texts.
- Vendor self-statements on US content: saturated (none beyond K&S); component-level US content will not come from vendor filings.
