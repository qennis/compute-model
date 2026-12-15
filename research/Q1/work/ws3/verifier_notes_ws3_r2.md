# WS3 verifier notes, round 2 (staffing, postings, third-party firms)

Verifier r2, 2026-10-14. Output: `claims_ws3_r2.jsonl`, 28 rows: W3-094 to W3-121 = W3R4-001 to 028, in order. Decisions and notes are in `v23b_build_ws3.py`.

## Method
- Everything was done read-only in the verifier's own Chrome tab, which was closed at the end.
- **LinkedIn.** Counts were re-run with the People-page school and location facets in the existing signed-in session. No profile was opened and no names were recorded. These 12 counts reproduced exactly:
  - TU/e 10, Delft 8, NUS 9.
  - 12-school union 41; China base 566; 9 Chinese schools 119.
  - NL + 9 Chinese schools 127; NL base 22,534.
  - Cymer: 823 total, 28 in China, 7 in China with "field service", 123 worldwide with "field service".
- **Chinese press.** All four Chinese-press originals were opened and every quote matched verbatim: Sohu/集微 Nov 2025, Toutiao/第一财经 May 2024, Sohu 职场Bonus Jun 2024, IT之家 Nov 2023.
- **Wayback snapshots.** All 9 were opened: six staff sentences and three job lists. The 2019 job list was read with the DOM finder.
- **Postings.** All 26 asml.com service postings were re-fetched and the light-source regex was re-run.
- **Firm sites.** Opened: Xinyidong (about, products ×2, service), Tanyue, Dongwei (Henan Daily via Sohu), and the TSFC Zhaopin posting. Liepin search cards were also opened, but no detail pages.

## Counts
| status | A | B | C | D | total |
|---|---|---|---|---|---|
| accepted | 5 | 0 | 5 | 1 | 11 |
| corrected | 5 | 1 | 10 | 1 | 17 |
| rejected | 0 | 0 | 0 | 0 | 0 |
| **total** | 10 | 1 | 15 | 2 | 28 |

No quote or count failed, and nothing was rejected. The corrections fall into four groups.
- **Overstated derivations.**
  - Bounds were built from rounded floors (W3-099, 101, 103).
  - The attrition inference was dropped (W3-104).
  - "Upper bound on non-local staff" was reworded (W3-095).
  - The Cymer field-service headcount derivation was downgraded to D (W3-119).
- **Wayback rows that supersede round-1 dating.** W3-105, 107, 108 and 110 supersede the dating of W3-009, 011, 012 and 014.
- **Grade changes.**
  - W3-098: C→B. The 2024 figure of 1,800 is now supported by two separate ASML statements.
  - W3-115, W3-118: D→C, because the firm's own catalogue is the primary record of what it advertises.
  - W3-120: C→A, because these are ASML-authored postings.
  - W3-121: D→C.
- **Scope fixes.**
  - Dongwei makes parts used by ASML; that is not servicing (W3-116).
  - TSFC is a fab-operating entity, not a third-party servicer (W3-117).
  - The Cymer posting match comes from its title only (W3-120).

## What round 2 changes

### 1. Headcount series, mainland China, all functions (rounded floors, ASML statements)
| date | value | source | grade |
|---|---|---|---|
| 2017 | <500 | China Daily (W3-066) | C |
| 2019 | ~1,000 | HR director, 第一财经 May 2024 (W3-100) | C |
| Oct 2020 | >1,000; 12 cities | campus page, Wayback (W3-105) | A |
| Oct 2021 | >1,000; 12 cities | campus page, Wayback (W3-106) | A |
| Jun 2022 | 1,400+ | The Paper (W3-064) | C |
| Aug 2022 | >1,500 | JW Insights (W3-065) | C |
| Dec 2022 | >1,500; 15 offices | Wayback (W3-107) | A |
| Sep 2023 | >1,600; 16 cities | Wayback (W3-108) + China Daily/Global Times | A |
| May 2024 | 1,700+ | 第一财经 (W3-100) | C |
| late 2024 | 1,800 | Wayback 2024-12-02 (W3-109, A) + Shen Bo Nov 2025 (W3-098) | B |
| Mar 2025 | 1,900 | HUST notice + live campus page (W3-013) | A |
| Nov–Dec 2025 | >2,000; 17 cities | Wayback (W3-110), Shen Bo | A |
| Oct 2026 | 2,000+ | careers counter | A |

- **Live campus pages were edited after their campaigns.**
  - /asml2022/ said >1,000 in Oct 2021. The live page now says >1,300.
  - /asml2025/ said >1,800 in Dec 2024. The live page now says 1,900.
  - Use the dated snapshots for timing. The round-1 point "c.2021-22: >1,300" belongs to some time after Oct 2021.
- **Growth.** About +150 to +200 per year from 2022 to 2025. Then about +100 to +200 from late 2024 to Nov 2025. Since late 2025 it is flat on the floors (2,000+ unchanged for about 11 months).
- **Hiring.** Gross recruiting was >200 in 2023 (Shen Bo, W3-104, C). About 200 were added in 2025, "a large share" CSEs (W3-103). About 300 are planned for 2026 (Yicai, round 1). Attrition is still not identified.

### 2. Functional split (new)
- **CSEs:**
  - 800+ in Sep 2023 (B).
  - More than half of ~1,700 in May 2024, i.e. >850 (W3-101, C).
  - 1,000+ in Nov 2025 (C).
  - So CSEs are about 50–55% of staff throughout.
- **Development:** ~400 in May 2024 and >400 in Nov 2025, in computational lithography (Shenzhen, Wuhan) and e-beam/metrology (Beijing). Flat. Two separate ASML statements, so **B combined** (W3-099, W3-101).
- **Remainder:** about 2,000 − 1,000 − 400 ≈ 600 (±200, all rounded). This covers sales, supply chain (12–15 logistics centres, 1 local parts-supply centre), the repair centre, training, corporate, and any TSE/UIR staff not counted as CSE.
- **No statement anywhere splits CSE / UIR / TSE / applications.**
- **ASML service people in China (D):**
  - Revised to **1,000–1,400, central ~1,200**.
  - Floor: 1,000+ CSEs.
  - Ceiling: non-development staff of about 1,600, minus some sales and corporate staff.
  - This tightens round 1's 1,000–1,500 at the top.
- **Training lag (C, W3-102).** Front-line engineers need 6–12 months of training plus an exam before working on tools. 大专 graduates handle basic repair, including electronic parts. Social hiring exceeds campus hiring.

### 3. Locally hired share: reconciliation with round 1 (0.90–0.98, D)
New measurements, among 566 LinkedIn-visible China profiles:

| school group | count | share |
|---|---|---|
| Dutch schools (TU/e, Delft, Twente) | 18 (TU/e or Fontys or Delft) | 3.2% |
| 30 foreign schools tested; 18 non-zero | 41 (12 non-Taiwan/HK schools) / 43 (+3 Taiwan) | 7.2–7.6% |
| 9 major Chinese universities | 119 | 21% |

Reverse flow:
- 127 of 22,534 NL-located ASML profiles list one of the 9 Chinese schools.
- With a service keyword, only 3–6 do. Seconded Chinese field staff in the Netherlands are therefore single digits on LinkedIn.

Derivation and judgement:
1. Foreign-educated profiles are at least 7–8% of LinkedIn-visible China staff. This is a floor for the 30 schools tested; other foreign schools are unmeasured.
2. Foreign-educated is not the same as expatriate. NUS, HKU, Imperial, Georgia Tech and NTHU alumni in China are plausibly mostly Chinese nationals. Expats who keep a non-China LinkedIn location, or list no school, are invisible.
3. LinkedIn covers about 28% of staff and over-represents office, managerial and escalation-tier roles. The field force (CSE floor 1,000+) is largely absent, so the foreign share among field staff is lower than on LinkedIn.
4. Field signals point uniformly to local hiring:
   - Campus recruiting at Chinese universities every year from 2018 to 2026 (dated snapshots, A).
   - Chinese-language postings.
   - Local pay bands.
   - No nationality terms.
   - 大专 recruiting for front-line repair.
   - Cross-industry local social hiring.

**Estimate unchanged: 0.90–0.98, central 0.95, grade D.**
- The new facet data are consistent with it.
- If the 7–8% foreign-school share were all expats and LinkedIn-representative, the visible-staff local share would be ≥ ~0.92.
- The data do not tighten the bound, because the expat mapping is assumed.
- Round 2 adds that the escalation tier inside China (Regional TSE) is also locally hired. The non-local capability sits in the NL/Taiwan back office.

### 4. Third-party firms: verified capabilities (what each advertises)
| firm | what is verified | ASML scanner service? | grade |
|---|---|---|---|
| Xinyidong / BNE (Beijing) | Litho/track ("黄光") technical service. 1000+ staff, 200+ customers, contract value >RMB 1.1bn (2023), all self-reported. Catalogue: Nikon g/i/KrF/ArF and Canon i/KrF tools; Nikon/Canon/TEL spares. Services: refurbish, retrofit (WL/RL, OF, stage), lens service (clean, adjust, replace illumination and imaging lenses), relocation. Excimer FAE hiring asks for Cymer/Gigaphoton experience (round 1). | Not advertised. ASML, Cymer and excimer absent from the site. | C (catalogue); D (scale) |
| Dongwei (Henan/Shanghai) | Targets, parts (etch chambers, Si/quartz/ceramic), a lithography "直排电机" said to be used in ASML-made ancillary equipment, an "EUV lamp". Revenue >RMB 0.9bn (2024). Executives ex-ASML/Intel/TSMC. Customers SMIC, NAURA, CXMT. | No. Parts supplier; "makes parts used by ASML" is not "services ASML scanners". Round-1 Liepin posting (W3-048) shows litho refurbish/install work, brand unnamed. | D |
| Tanyue (Shanghai) | "专注尼康光刻机": used Nikon steppers, remanufacture, in-house spares, on site within 24 h for major faults. | No (Nikon only). | C |
| TSFC 天盛方储 (Shanghai) | Est. 2024-07-31, RMB 7.15bn capital, 10,000+ staff (Zhaopin registry panel). In-fab TEL/KSM track on-duty and repair; litho tool installation coordination. | No. Looks like a fab-operating entity. CXMT link unverified (snippet). | C (posting); D (link) |
| Jiangsu Fengyue (Wuxi), WS2 | Cymer ELS-5000/6000/7000, XLA and XLR refurbishment, chamber and optics refurbishment, spares, diagnostics. | Light source only, generic. No models or customers named. | C |

- **Still not found:** any independent firm advertising NXT immersion scanner service. The closest capabilities are Nikon/Canon scanner refurbishment (Xinyidong, Tanyue), Cymer source refurbishment (Fengyue), and fab in-house teams (round 1: CXMT, SMIC).

### 5. Cymer / light source in China
- **ASML postings.** Only 1 of 26 ASML China service postings is light-source-specific, and only by its title: "Field Service Engineer – Cymer", Shanghai (W3-120, A). The scanner CSE/FSE/UIR descriptions are generic.
- **LinkedIn.** The Cymer page shows 28 China profiles, 7 of them with "field service". This is a weak signal: many Cymer staff list ASML. The implied 25–70 Cymer field staff in China is D.
- **Cymer office.** One China office, in Shanghai (WS2 W2-186).
- **Open question.** Whether general ASML CSEs do first-line source work is still not shown.

## Remaining gaps
1. **企查查/天眼查 social-insurance headcount (参保人数)** for ASML Shanghai and its branches. Blocked from non-mainland IPs. This is the only route to an independent headcount and a local-hire measure.
2. **CSE / UIR / TSE / applications split.** Not in any statement found. The ASML China WeChat account (阿斯麦光刻) was not reachable.
3. **Hires per year 2024–2025** and attrition: no figures.
4. **Liepin detail pages** (招N人) for Hua Hong, YMTC, Jinhua and XMC in-house litho openings: login wall, throttled.
5. **Xinyidong J10357 job description**, and whether its excimer work covers installed Cymer/Gigaphoton sources in fabs.
6. **Escalation dependence** on the NL/Taiwan back office: interview material only.

## Saturation judgement
**WS3 is saturated on open web sources.**
- The headcount series is now dense (13 dated points, several A) and internally consistent.
- The functional split has reached its public limit: CSE versus development versus the rest.
- LinkedIn facets have been pushed as far as they can go without opening profiles. The remaining local-share uncertainty is about mapping education to hire origin, which no facet resolves.
- Third-party firm checks are consistently negative for ASML immersion service.

Further progress needs:
- mainland registry access (参保人数);
- a logged-in Liepin or WeChat session, which this project's read-only rules exclude;
- or interviews.

A third web pass would have low expected yield.
