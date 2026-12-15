# A3 notes (HBM wafer starts / stacking capacity; front vs back end; customs)
Started 2026-10-15. Chrome tab id 174387363 (own tab).

## Search log (query, engine, result)
- Local files read: BRIEF, ASSIGN, B21.md, B6.md, HS_MAPPING.md, china_hbm.csv hbm.headroom row. THREAD had only the start flag.
- [customs, local] comtrade_tl.csv: China imports (CHN,M,A) annual 2019-2025 by partner for 8486 lines -> A3_china_imports_by_partner_annual.csv, A3_china_imports_line_totals.csv, A3_china_imports_shares.csv (scripts A3_customs.py). Mirror exports to CN of HS 848640 (KOR, JPN, SGP, DEU, NLD, USA, MYS) -> A3_mirror_848640_to_CN_monthly.csv / _annual_musd.csv (A3_mirror.py). Candidates A3-001..013.
- [tariff text] htshub.com China tariff pages 84864 and 84861 (Chrome, opened): 84864010 = MASK/RETICLE equipment (not bonders; $1.0B/yr in 2025); 84864021 = molding; 84864022 = wire bonders; 84864029 = other assembly; 84861020/30/40 are 'for the manufacture of boules or wafers' (substrate makers). So B21's mapping of backgrinder/dicing/CMP to these lines is uncertain (caveat in A3-001).
- 84862090 'other' (China imports $5.2B 2025, JP 64%, AUT 20%) is the other plausible place for device-wafer grinders/wet tools; not made a candidate.
- Korea-reported 848640 exports file has only partner CHN (no world total).
- [WebSearch] 'CXMT HBM monthly wafer capacity 2026 Morgan Stanley' -> leads: globalsemiresearch.substack.com/p/talk-about-cxmt (unopened), pausehardware.com/hbm3-cxmt-20-capacite-2026/ (unopened; B21 saw), semi-connect.net (unopened), notebookcheck HBM3E (unopened).
- [WebSearch] 'Wuhan Xinxin XMC HBM 3,000 wafers' -> leads: trendforce.com/news/?p=9242, technode 2024-05-16 (Reuters relay), scmp 3268643 (unopened).
- [WebSearch] Chinese 长鑫 HBM 产能 -> technews 2026-09-09 (opened A3-014), technews 2026-07-09 (opened A3-015..017), 36kr eu 3985323312191369, thepaper 32212892, cnyes 248147, trendforce RP260204DA3 (paywalled report, unopened), technews 2026-02-11 cxmt-hbm3-race (unopened).
- [Chrome] epoch.ai/publications/huaweis-roadmap-to-2031 opened (A3-018..020). Note Chrome JS tool output truncates at ~1000 chars; read in slices.
- [Chrome pdf.js] Hana Securities 2026-07-03 PDF (alphasquare) opened (A3-021..024). Contains: end-2026 350k wpm, end-2027 420k, 25% yield, Tongfu collab since 2024, PrecixioNext.
- [Chrome] core.asiae.co.kr Merrill-on-Hanmi 2026-07-15 (A3-025); view.asiae.co.kr denied page-read permission, core.asiae.co.kr works.
- [Chrome] trendforce 2025-05-13 Hanmi halt rumour (A3-026, grade D).
- Another agent has Tongfu Nantong 'HBM chiplet advanced packaging' EIA open in Chrome (tfme.com); not duplicating capacity there unless THREAD says so.

## Search log (continued, after A3-026)
- Morgan Stanley CXMT HBM note (globalsemiresearch substack): link redirected to an unrelated page; figures unverifiable. Dead end, not logged as a candidate.
- Korea JoongAng Daily 2026-09-01 (relay of The Information): opened; logged as A3-042 (small-scale HBM3E production started, ramp 2027; SemiAnalysis 35% x 70% split).
- Counterpoint (IPO proceeds to fund HBM3): opened; logged as A3-038. It conflicts with Chosun/TechNews and with Q3 (no HBM in the prospectus). Left unreconciled.
- Reuters 2026-09-10 via The Standard HK (Ascend 950DT price +20-50%): A3-035, headroom-direction evidence only.
- Sina / 21st Century (Hefei Peiton RMB 10bn advanced packaging; Tongfu Hefei DRAM base): A3-036.
- Province-level customs for HBM-relevant lines: not publicly available without login or CAPTCHA. Dead end. CTS Tables 36-37 hold only provincial litho import quantities and values, no bonder or TSV lines.
- No CXMT back-end tool count or authoritative CXMT stacking-capacity figure found anywhere.

## Unopened leads (not sources)
- technews 2026-02-11 cxmt-hbm3-race; 36kr eu 3985323312191369; thepaper 32212892; cnyes 248147 and 97350
- TrendForce RP260204DA3, RP260120JO3 (paywalled)
- Digitimes a20251023PD208, a20251107PD215, a20260409PD229 (paywalled)
- 3dtested Shanghai plant article (error page)
- Tom's Hardware "no HBM project in IPO prospectus" (bears on A3-038)
- Asia Business Daily 2026-09-01 on Korea strategic-items export control
- brunch.co.kr/@kid008/1597 (blog repeating 50-60k; grade D)
- Morgan Stanley CXMT note (unverifiable)
- Xataka / ecosistemastartup "HBM bottleneck" pieces
- news.qq.com memory-packaging expansion piece

## END SUMMARY (A3)
42 candidates, A3-001..042. Three of them (039-041) are derived.

Customs (001-013): Comtrade imports into China by 8-digit line (84861020/30/40, 84862041/21/22, 84864022/29/21) are grade A for origin. The line-to-tool mapping is only C. The tariff text conflicts with B21: 84864010 is masks, not an HBM tool. Korea-reported HS 848640 exports to China are given as annual and monthly series (July 2025 spike). Mirror exports from JP/SG/DE/US/NL/MY are given. None of these separate bonders from other equipment.

CXMT HBM wafer starts (DRAM wafers/month into HBM), kept as separate paths with no averaging:
- about 2-5k at end-2025 (015, 021; Hana says "a few thousand")
- 30k at end-2026 and 55k at end-2027 (016, 017; Epoch 018 adds 100k in 2028)
- 50k in 2026 (031) and 60k = 20% of a 300k target (027)
- total CXMT capacity 265k / 350k / 420k (022), so HBM share is about 2% / 9% / 13% (039)
All are grade C, apart from 021 at B.

Front end vs back end (headroom evidence):
- Yield split: front end 30-35% vs back end 70% (029, 030, 042), overall about 25% (023). This points to the front end binding on yield.
- Capacity: identified stacking capacity (Tongfu 3k + XMC 3k = about 6k wafers/month) is only about 0.2 of the claimed 30k (041, lower bound, grade D). Implied TC bonders are about 50 at 30k, range 25-100 (040). Hanmi capacity of 35/month is for comparison (A1-011).
- Qualitative: Hanmi export-halt reports (024, 026, 025); the TSV/deposition-not-bottleneck view (034); Ascend 950DT price rise of 20-50% (035).
Net read: the evidence on hbm.headroom is mixed. Yield says the front end is the constraint; identified stacking capacity says the back end is far from slack. I did not find anything that settles it. It does not by itself support 0.15, 0.6 or 1.6.

Conflicts to flag: A3-038 (Counterpoint, IPO funds HBM3) vs Chosun/TechNews and Q3; A3-020 unit ambiguity on Huawei wafers (64k/475k); B21's HS mapping.
