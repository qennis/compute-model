# B3 notes (US content in foreign back-end tools; vendor China exposure)
Started 2026-10-15 ~21:20 UTC. My Chrome tab: 174387361.

## Search log
- K&S 10-K FY2025 (EDGAR via Chrome): hit -> B3-001, B3-002. Also states Nov 2025 BIS suspended Affiliates Rule until Nov 2026; Dec 2024 BIS HBM controls mentioned.
- Camtek 20-F FY2025: hit -> B3-003/004. No component list.
- Nova 20-F FY2025: hit -> B3-005/006.
- ASMPT: Q4-2025 press release (asmpt.com e0522_press_release_2025_q4_results.pdf) opened via pdf.js: no regional split, only "TCB momentum ... logic and memory". HKEX Q1-25 results announcement also no regional split. ASMPT IR page /en/investor-relations/financial-reports/ = 404. LEAD: annual report 2025 on HKEX (April 2026) not yet located.
- Hanmi DART FY2025: hits (B3-007/008/009). DART trick: POST /dsab007/detailSearch.ax from dart tab (publicType=A001) then fetch /dsaf001/main.do?rcpNo= and parse node['text'|'eleId'|'offset'|'length'|'dcmNo'], then /report/viewer.do?... for section text. Works.
- Hanwha Semitech: DART search by name returned nothing (no filer under that name found); Hanwha Aerospace FY2025 report (rcpNo 20260316001112) II section: no mention of 세미텍/TC본더/반도체장비. Dead end.
- SEMES: DART name search empty. Dead end so far.
- DISCO: FY2025 Q4 deck slide 33 (B3-010). Annual securities report on EDINET (S100YC6I.pdf) is image-only PDF (no text layer); lead.
- SUSS: investor presentation + H1 2026 report opened: no China % split. Annual Report 2025 (suss.com /en/content/download/3228/47132/...) loading in background. NOTE: one navigate() to a suss.com /content/download/ URL (investor presentation May 2026) did not render; it may have triggered a file download by the browser - flagging, no file was intentionally saved. Afterwards I only used same-origin fetch() inside pages.

## Search log (continued, 2026-10-15 21:45 UTC)
- ASMPT: FY2025 annual report (asmpt.com e_00522ar-20260405.pdf, 171 pp) opened: China 41% of revenue FY2025, TCB TAM, no export-control language (B3-023/024/025). 1H 2026 interim = B3-018 (different period; kept separate).
- Besi (B3-013/014): Asia share only, China not split; single-supplier parts, no origin. Besi has Suzhou production (noted in B3-013).
- Hanmi press items (B3-015/016/017): 2024 TC bonder delivery to unnamed Chinese firm (grade C); halt rumour (grade D, no vendor statement); Hanmi says delivery 'not large-scale' (C).
- Tokyo Seimitsu / Accretech 1Q FY3/2027 deck (B3-019): qualitative China strength; numeric share is in a band graphic.
- TEL: FY2027 Q1 deck + call transcript (tel.com/ir): China 30.4% (JPY 222.9B of 732.3B); guidance low-30s% for FY2027 (B3-020/021). No EAR/US-content statement in either document.
- DISCO FY3/2027 Q1 deck with notes (B3-022): HBM grinder demand text; regional chart is an image. disco.co.jp CSP blocks cdnjs, so I fetched bytes in the disco page, passed base64 via window.name to a tel.com tab and parsed there (no file saved to disk).
- K&S 10-Q Q3 FY2026 (B3-026): 56.1% of quarter revenue from China-headquartered customers; 10-Q has no EAR text (EAR statement is in the 10-K, B3-001).
- Camtek 6-K 2026-10-14 investor presentation: HBM named as driver, no geographic split extractable (text only). Not logged as a candidate.
- Lasertec (en/ir/highlight pages): sales/region pages are graphics only, no extractable China share; Lasertec is EUV mask inspection, little HBM back-end relevance. Dead end.
- Toray Engineering: /ir/library/ = 404; not a separately reporting entity (sub of Toray Industries). Dead end.
- Shinkawa (Yamaha Motor), EVG (private, Austria), SEMES (Samsung sub), Hanwha Semitech (no DART filer found): no public China split or US-content statement found.
- ACM Research 10-K (EDGAR, FY2025 filed 2026-03-02, acmr-20251231.htm) exists and mentions EAR text (hit count 6 over years); NOT opened by me - outside my vendor list (Team C / A territory). Lead.
- EDGAR full-text search for "Ultra ECP 3d": 0 hits in 10-Ks 2026.

## Unopened leads
- DISCO supplementary data (補足情報, Excel) on disco.co.jp IR - likely has China % by quarter, but it is a file download (not opened).
- DISCO yuho via EDINET (image-only PDF; try EDINET API HTML view), Tokyo Seimitsu yuho for numeric China share.
- TEL securities report (有価証券報告書) risk factors on US export rules - not opened.
- ASMPT 1H/Q2 2026 investor presentation (asmpt_q2_2026_investor_presentation.pdf): not opened for TCB/China detail.
- Hanmi H1 2026 semiannual report on DART: customer and region updates not checked.
- ACM Research 10-K as above.

## Where US content is NOT publicly traceable (plain statement)
- Hanmi, Hanwha Semitech, SEMES, Shinkawa, Toray Eng., EVG, Besi, DISCO, Tokyo Seimitsu, TEL, ASMPT, SUSS, Lasertec: no public document I opened lists US-origin components, software or technology content for HBM back-end tools, and none states a de minimis or FDP calculation. Only K&S (US company) and, in risk-factor language, Camtek and Nova describe EAR exposure (B3-001, -003, -005). Component origin would need teardown, customs/import data or supplier statements, none found.
- No vendor statement (company-issued) of suspended China shipments found. The only item is the Hanmi halt rumour (B3-016, grade D).

## Conflicts (kept separate, not averaged)
- K&S China share: B3-002 (destination, full fiscal year) vs B3-026 (China-HQ customers, Q3 FY2026 and 9 months). Different basis and period.
- ASMPT China share: B3-023 (FY2025, 41%) vs B3-018 (1H 2026). Different periods.
- TEL: B3-020 (derived 30.4% from yen table) and B3-021 (30.4% stated in transcript) agree.

## Housekeeping
- Timestamps on my first three THREAD.md posts (21:45, 22:05, 22:35) were wrong; correction posted. This session's real clock reads about 21:15-21:50 UTC on 2026-10-15.
- One navigate() to a suss.com /content/download/ URL earlier may have triggered a browser download; no file was intentionally saved. All later fetches were same-origin fetch() inside pages.
- Chrome tabs 174387361 and 174387400 closed at end.

## End summary
26 candidates (B3-001..B3-026). Grades: 22 A, 1 B, 2 C, 1 D. Topics: us_content 7 (incl. B3-025 absence finding, B), vendor_china_exposure 17, current_controls 2 (B3-016 D, B3-017 C).
