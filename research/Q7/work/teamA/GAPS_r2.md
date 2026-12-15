# Team A gaps after round 2 (verifier, 2026-10-16)

There are 123 verdicts across rounds: Q7-A-001..085 in `verdicts_r1.jsonl` and Q7-A-086..115 in `verdicts_r2.jsonl`. Round 2 added 30 kept claims (A 14, C 15, D 1); 2 relays were rejected.

## Saturation by Team A strand

| Strand | Best evidence now | Desk research saturated? | What could still move it |
|---|---|---|---|
| **Process flow** (steps, tool types, bonding mode) | Tongfu Nantong EIA flow. It is a TSV-reveal + stacking line, and on its own text the bonding is flux/reflow or TC-CUF, not TC-NCF (Q7-A-001..009, 104, 105, A/C). XMC's line is W2W multi-wafer stacking (Q7-A-026). SK hynix analogue flow (B). | **Yes** for China-specific detail. | Only the Tongfu completion-acceptance report (none posted yet on tfme.com as of the two postings), or interviews. |
| **Tool counts by fab and step** | One whole-line table (Tongfu Nantong: 100/101 units, 5 TCB-named tools, A). XMC: ~16 planned tools (B). Everything else is either redacted (CXMT Beijing, XMC acceptance, SiEn: Q3) or absent (CXMT has no packaging line in any filing). | **Yes.** Two postings of the one table; the 通富通科 memory-project approval redacts its numbers; the JCET Jiangyin and 芯浦天英 EIAs exist only as registry metadata. | The full 芯浦天英 报告表 (Pudong, preparer 上海达恩贝拉) if the Pudong eco-environment bureau publishes it; the JCET Jiangyin 报告表. Each is a single targeted lookup, not open-ended search. |
| **Vendor and origin** | Planned brand-country mix for Tongfu's 2026 projects (A, not HBM-specific). Analyst/press claims for Hanmi at CXMT vs Hanmi's denial (both C). No vendor named for any tool at any HBM line. | **Mostly yes.** Chinese filings do not name vendors per tool; DART now errors from this network; the SemiAnalysis vendor section is paywalled. | Hanmi DART single-sale disclosures (counterparty field; needs DART access from another network); chinabidding award notices (form-based search, not tried). |
| **Per-tool throughput** | OEM ceilings (A), a 2018 K&S talk (C), a UCLA paper (C), and Tongfu's design-implied 400-600 attaches/h (C). No HBM TC-NCF UPH anywhere. | **Yes.** Hanmi's own filing omits capacity and price; ASMPT/Hanmi/DISCO/SUSS pages carry no WPH/UPH. | ECTC/IMAPS full papers (imapsource 67642 and IEEE 6897396 were behind HTML walls); vendor interviews. Model should treat UPH as a free parameter, with a 400-3,500 bracket. |
| **Capacity / wafer starts** | One analyst path (SemiAnalysis original, C): 5/30/55/100 kwspm into HBM. Reuters 300k now / 600k planned total (C). Tongfu Nantong ~3k DRAM wafers/month design (A). Pudong 30k/month packaging (2024 relay, C). | **Yes** for public sources. Every number traces to SemiAnalysis, one Reuters story or a 2024 land-notice relay. | Only primary disclosures (CXMT does not report HBM; Tongfu does not either). |
| **Headroom (which side binds)** | Yield: front-end die acceptance is the largest loss in both stories (30-35% vs 70%; C). Documented stacking capacity (Tongfu ~3k) is far below the 30k path, but CXMT's likely own Pudong site is undocumented. | **Yes.** No source measures back-end vs front-end slack. | Nothing further from desk research; this has to stay a modelled range (`hbm.headroom`), stated as unsourced. |
| **Customs** | China 8-digit imports by origin to 2025 (A). Korean-origin 84864029 US$136m/251 units in 2025. Korean 848640 exports are mostly handling equipment. | **Nearly.** 2026 monthly China data by origin need the GACC browser export, which A3 could not operate. | A human-run GACC export of 84864029/84864039 by origin for 2025-01 to 2026-08 (no CAPTCHA seen, but the form was not scriptable). |
| **Consumables** | NCF Resonac (JP, A), MUF Namics (JP, C), temp-bond adhesive Brewer (US, C). Tongfu's line uses rosin flux, UV-acrylate underfill and epoxy mold (A; no supplier). | **Not pursued in round 2.** | Supplier names for Chinese HBM consumables are unlikely to be public; low priority for the model. |

## Open conflicts to carry into synthesis (do not average)
- Hanmi TCBs at CXMT: SemiAnalysis via Ajunews says yes, 2024 deliveries; Hanmi via The Bell says no, CXMT is not a customer (Q7-A-090).
- Shanghai HBM packaging: Reuters says it 'exists'; the 2024 land notice set a 2026-07-02 production deadline; the CXMT prospectus is silent and does not list the entity (Q7-A-098/100/103/106).
- Yield: 21% (ChosunBiz stage arithmetic) vs 25% (its headline; SemiAnalysis 24.5%) (Q7-A-092/095).
- Total CXMT capacity: SemiAnalysis 350 kwspm end-2026 vs Reuters ~300k now (Q7-A-097/099).
- Bonding mode at Tongfu: placement + mass reflow vs TC-CUF. Either way not TC-NCF (Q7-A-104/115).

## Recommendation
Desk research for Team A is saturated on every strand that affects the model, apart from three single-document lookups: the Pudong 芯浦天英 报告表, the JCET Jiangyin 报告表 and Hanmi DART counterparties (the latter needs another network). No round 3 is recommended beyond those. The remaining uncertainties (HBM UPH, CXMT's own stacking capacity, vendor per tool) are interview questions.
