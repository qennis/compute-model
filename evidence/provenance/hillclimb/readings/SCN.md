# SCN: scanner fleet matching without vendor service (2026-11-02)

Block SCN looked at `svc.scanner_q1.matching_up.drift_q`, rank 8 by value of information (run p6-a7a15854eca4, voi 0.072, policy
share 0.14). It also looked at its yield-channel twin `svc.scanner_q1.matching.drift_q` (voi 0). The `.dev` rows were not touched: they are
structural width factors.

Files:
- Claims: `docs/hillclimb/rederive/SCN/claims.csv` (RSCN-001..013). Ingest dry-run: 13 valid, 0 errors, 10 unit warnings (qualitative units kept as text).
- Proposals: `docs/hillclimb/rederive/SCN/proposals.csv` (2 rows, both keep, no value moves).

## What the model uses
- The row is the uptime half of Q1's 'software: fleet matching' row (research/Q1/drift_estimates.csv). It goes back to B13b's 0/0.015/0.06,
  split half to uptime and half to yield.
- B13b's note gives the premise: "A fab can avoid matching error by tying each layer pair to one tool and chuck, so the loss can be taken
  as lost scheduling freedom (uptime) instead of yield."
- In code (`model/china.py` `_groups` `drift()`):
  - per quarter, r = drift_q x (1 - recal x cover), with the alias `scanner.calibration` (recal 0.3/0.6/0.9);
  - the scanner's output is multiplied by exp(-cumsum(r dt_q)), linear in the exponent and unbounded.
- At the central this is 11% of output lost by 16 quarters gross (8.7% net of the central Chinese correction). At the high end it is
  38% (31% net) by 16 quarters and 57% (44% net) by 28 quarters.

## Evidence (all new, RSCN)
| id | grade | what it says | bearing |
|---|---|---|---|
| 001/002 | A | TSMC: two never-matched immersion scanners 16.1/15.7 nm apart; after the fab-run matching function 5.0/4.4 nm (SPIE 7971, in corpus) | Unmatched tools cannot share a critical layer pair, so the loss is dedication, as the row assumes. A fab can re-match tools to each other itself (relative matching) |
| 003 | B | TSMC: "well-matched tools are crucial to improve the flexibility of tool usage" | Matching buys flexibility, the uptime channel |
| 004 | A | TSMC: matching by moving the reference scanner's fingerprint to the target through a dedicated wafer set the fab held | Relative matching needs fab wafer sets, not OEM machine-matched calibration wafers. Absolute matching does need them (RPAP2-007) |
| 005 | B | ASML Korea (SPIE 12496, 2023): critical layers at recent DRAM nodes run dedicated to one scanner to avoid the MMO penalty | Critical layers are already dedicated, so the loss falls on the layers now run matched. Argues against a high central |
| 006 | B | Same paper: around a lens calibration, winding dedication down and back up "can take several months resulting in loss of cost and throughput" | Shows the cost of a lost match is paid in throughput over months (serviced fabs) |
| 007 | B | imec (SPIE 8326, 2012): wafers often dedicated to one scanner, and to one stage | Independent of 005 |
| 008 | B | IBM/ST (SPIE 7640, 2010): "tool dedication has adverse impact on cycle time reduction, line productivity and cost"; 22 nm overlay budget 6 nm | Dedication has a cost; no number |
| 009 | B | Qimonda (SPIE 7272, 2009): switching a layer to another scanner when one is down is important; grid matching cut the matching penalty by 20% | Links matching to effective availability |
| 010 | B | Akcali, Nemoto, Uzsoy (IEEE TSM 2001): flexible machine assignment reduces the impact of down times on cycle time | The cost of dedication rises with downtime |
| 011/012 | B | Nikon JP4984038B2: tool-to-tool distortion re-measured at lens adjustment and about monthly; lens state changes daily | Matching moves within a month, so an unrestored match is lost within quarters. Supports a non-zero central |
| 013 | B | Same patent: for scheduling reasons, a wafer's layers often go to different tools | Mix-and-match is a scheduling device |

SPIE and IEEE full texts are paywalled. The abstracts were read from OpenAlex captures (the JSON inverted index, C-8b0dfd64b52eb6d5,
C-e88e1717ae976caa, C-29d65a1adb9112b0, C-43a6ead7a3212c95, C-73910f1bc3100827). Each was rebuilt in word order and stored as a manual
derived text, which is what the claims quote: C-5d4e77af2d277f3d, C-d20693b07616654b, C-ec577a1977f06d08, C-5e754808d2b72e45,
C-1aec92b9664d71a7. The SMM paper (SPIE 7272, KLA/Nikon/Chung Hua; C-a3fce9f668b9f69e) and the TSMC abstract (C-ea58da2352e65aed) were
captured but not claimed (they duplicate other rows).

## Proposals
- **svc.scanner_q1.matching_up.drift_q: keep 0|0.0075|0.03; the reason is re-based on the record.** The record now supports the mechanism:
  - dedication replaces mixing when tools fall out of match;
  - critical layers are already dedicated;
  - matching moves within about a month.

  It gives no number for either the capacity cost of dedication or a rate of matching loss without OEM service. Nothing can narrow, and
  nothing stated lies outside the range. Confidence low.
- **svc.scanner_q1.matching.drift_q: keep**, with evidence added: fab-run relative matching works without OEM calibration wafers, and
  critical layers are already dedicated.

## Mechanism findings (for the lead; no code changed)
1. **The loss should saturate, but the row grows without bound under the default.**
   - A fab that loses matching can always dedicate every layer pair. The uptime loss is then capped at the full-dedication penalty, and
     the record treats that penalty as a cycle-time and productivity cost, not a loss of half the tool.
   - Under the default (`fade_floor: none`) the row accumulates linearly forever. At the high end it removes 57% of a scanner's output by
     28 quarters, gross, from matching alone.
   - A floor variant already exists: `model.fade_floor` row, with svc.scanner_q1.floor (block MT). That variant is the place for this; a
     new per-row cap is not needed. The record gives no value for the cap.
2. **The uptime and yield halves are substitutes, but the default draws them positively coupled.** A fab either dedicates (uptime loss) or
   keeps mixing (yield loss) on a given layer pair.
   - Under the default `drift_draws: copula`, drift_corr 0.5 (corrected by the verifier), both rows move together with the scanner
     severity quantile, the opposite of the substitute relation.
   - A negative coupling, or one row with a split share, would fit the physics better. The effect is probably small (the yield half has voi 0).
3. **The dedication penalty depends on utilisation and downtime.**
   - Single-path tools cost more cycle time as utilisation rises (Kabak et al. IEEE TSM 2013, abstract seen, not captured) and as down
     times lengthen (RSCN-010).
   - After a cut, litho may idle for want of parts, which lowers the penalty; more down tools raise it.
   - The row is a flat rate. A utilisation-dependent form would need the drift inside the step loop, the same limit PAP2 noted for lens ageing.
4. **Relative vs absolute matching (amended after the verifier).** Inside one fab, tools were re-matched to a reference tool with a
   fab-made monitor wafer set (RSCN-002/004). However, ASML Taiwan D&E and ASML Customer Support co-authored that paper, and the loop is
   ASML's stability-control application. So the record shows only that relative matching needs no OEM machine-matched calibration wafers. It
   does not show that a fab can do it without OEM software or engineers. That is weak support for this row's Chinese correction.

## Query matrix (svc.scanner_q1.matching_up.drift_q; full grid of section B, top-15 row)
Gate A: grep of evidence.csv, sources.csv, readings, research/Q1, sourcing/B13b*, and the evkit store index.
- Held already: W1-144, W1-167, RPAP2-007/008, B13b_subsystems-016.*, and W3-061 (FT/Tom's Hardware: Chinese fabs upgrading NXT subsystems
  through independent engineers).
- A prior capture of SPIE 12496 existed (C-8b0dfd64b52eb6d5, campaign c3-scanner, used there for setup.yield_loss), unclaimed. It is now
  claimed (RSCN-005/006).
- Re-run old absence: THS's 何军 (PKU 2013, SMIC 65 nm Twinscan matching) is still 原文传递 only. CNKI needs a sign-in, so it was not run.

Who would know: ASML (Baseliner, service), KLA (Fleet Manager), Nikon (matching patents), the fabs (TSMC, Samsung, SK hynix, SMIC),
operations-research groups on dedication (Purdue, NYCU, Limerick), and Chinese fab engineers (theses).

| Source class | Languages run | Result |
|---|---|---|
| Firm filings, IR, calls (corpus) | en ("matched machine overlay", "machine to machine", "baseliner matching", "matching overlay drift"), zh (匹配 套刻, 机台 匹配, 机台间, 机台匹配), ja (マッチング 重ね合わせ) | ASML MMO specs (held); GF Baseliner paper (qualitative: monitor runs cost tool time); TSMC paper: hit (001-004); zh/ja: no hit |
| Government and legislature | en (ASML servicing China rules) | Nothing on matching; servicing-licence press already held (Q1 W2-*) |
| Teardown | n/a | Skipped: no teardown bears on matching drift |
| Industry analysts | en (searched within the press queries) | No hit |
| Sell-side | none run | Skipped (gap): no broker covers scanner matching |
| Think tanks | en (CTS note 29 held: DCO vs MMO) | Held already |
| Trade and tech press | en (ASML servicing 2026), zh (ASML 停止 维护 光刻机 套刻 2026; 光刻 绑机 机台匹配 产能), zh-TW (黃光區 機台綁定 產能), ja (ASML 中国 保守サービス 露光装置 2026) | No measurement; NYCU theses on 綁機 found, but the DSpace pages are script-rendered and the PDFs return HTML to a plain fetch (gap) |
| Wires and major press | en (FT via Tom's Hardware) | W3-061 held |
| Firm's own events | none | Skipped |
| Academic and theses | en: OpenAlex queries (dedication, matching drift, CAPPA, qualification flexibility, CSTIC/SMIC matching); zh: OpenAlex 光刻机 匹配 套刻; ja: J-STAGE (Canon/TUAT 2006 overlay variance, no tool-to-tool data) | Hits 005-010; no Chinese fab paper on matching found; no number for the dedication penalty |
| Patents | ja (Google Patents JP4984038B2, Nikon) | Hits 011-013 |
| Procurement, trade data, prediction markets | n/a | Not applicable |

Stop rule:
- (a) Every applicable cell was run except sell-side (no coverage exists) and CNKI (needs a sign-in).
- (b) The last ten queries (OpenAlex x5, CSTIC/SMIC, zh/ja press, 2026 recency) added nothing new.
- (c) The old absence (何军) was re-run.
- Recency: queries for 2025-2026 servicing news returned only items already held.

## What the record does not state (and what would settle it)
- The capacity or cycle-time cost of full critical-layer dedication on an immersion fleet, as a percentage. The NYCU/NTHU theses on 綁機
  (黃友錄 et al.; 李錦銘; 梁瑜), Kabak et al. (IEEE TSM 2013, open-access copy at hdl.handle.net/20.500.12662/3648) and Akcali et al. full text may
  have simulation numbers. A browser read of these is the next step. They would set the cap in finding 1 and bound the row.
- Any matched-machine overlay series longer than a quarter, or on a scanner without OEM service.
- Whether Chinese AI fabs (SMIC SN1/SN2) already run their critical multipatterning layers dedicated. If they do, the row's base falls.

## Not done
- The Kabak 2013 open-access PDF and the NYCU theses were not read (script-rendered pages; no browser used).
- No Korean queries (outside the brief's languages). The ASML Korea paper suggests Korean DRAM fabs' practice would be in Korean trade
  press (디일렉 "전용화" / "MMO").

## Verifier (Fable 5.1, 2026-11-02)
Files: `docs/hillclimb/rederive/SCN/verdicts.csv`, `claim_verdicts.csv`, `claims_verified.csv` (dry-run: 13 valid, 0 errors).

**Claims: 6 accept, 7 amend, 0 reject.** Every quote was found in its payload: RSCN-001..004 in the corpus PDF text (passages 1, 10, 11),
RSCN-011..013 once each in the Google Patents HTML (assignee Nikon Corp, priority 2006-07-27). The five OpenAlex abstracts were rebuilt
from the inverted indexes; each manual derived text reproduces the rebuilt text word for word (only a header is added). Authors and raw
affiliations check (ASML Korea x4; IMEC x4; IBM SRDC x5 plus Minghetti at STMicroelectronics; Qimonda Dresden x5; Purdue and Hitachi),
and so do the volumes (8326, 7640, 7272; IEEE TSM 14(1) 48-56). SPIE 12496 is not in the OpenAlex capture; the DOI's redirect path on
spiedigitallibrary.org confirms it. Amendments: as_of 2010 -> 2011 on the TSMC rows (the experiment is undated); RSCN-004 A -> B (a
method description, not a measurement); RSCN-008 title loses "et al." (OpenAlex lists six authors); the patent rows take the page's title
(管理方法) and a page_or_figure that does not name a 背景技術 heading the page lacks. RSCN-005 (ASML Korea) and RSCN-007 (imec) are
independent producers; both are qualitative, so nothing rests on the pair.

**Proposals: 2 amend (both keeps accepted; values, method, args, evidence ids unchanged).** The one substantive correction: the block
wrote that TSMC re-matched two scanners "with its own loop software and wafer set". The paper's title page lists ASML Taiwan D&E and ASML
Customer Support HsinChu as co-authors and the loop is ASML's stability-control application; the fab-made part is the monitor wafer set
(first layer exposed on an in-fab golden scanner). So the record shows relative matching needs no OEM machine-matched calibration wafers,
not that it needs no OEM software or engineers. Both reasons now say so, and RSCN-002's notes are corrected. The implied sizes reproduce
(11.3/8.7, 38.1/30.6, 56.8/43.7 percent; cover = min(0.1 + 0.04 k, 0.7), k = 0 at the first cut quarter, recal 0.6). Keep is the right
action: no row measures a per-quarter rate, nothing stated lies outside 0|0.0075|0.03, and the only quantitative rows (nm of overlay on
serviced tools) are a neighbouring quantity, rightly kept out of covers.

**Mechanism findings, checked against the code:**
1. Unbounded growth: correct for the default. `model/china.py:817` cumsums r dt_q and `kept()` takes exp(-increment); `fade_floor: none`
   (`configs/toy.yaml:554`). But a cap already exists as a variant: `model.fade_floor row` (hill-climb MT, FE1-1) floors the whole
   unserviced tool at `svc.scanner_q1.floor`, which waits for its row (toy.yaml:1851-1857). The finding should point there rather than
   propose a second, per-row cap; a per-row cap at the full-dedication penalty would still be a judgement (D), as the block says.
2. "Drawn independently" is wrong as stated, and the real situation is worse for the finding's physics. The default is
   `drift_draws: copula` (toy.yaml:400, `drift_corr` 0.5, `core.drift_copula`): every `svc.*.drift_q` row's quantile, including both
   matching halves, is coupled positively to the scanner severity quantile. So a high uptime draw makes a high yield draw more likely,
   the opposite of the substitute relation the finding describes. `drift_draws independent` is the variant `drift_independent`
   (toy.yaml:854). The substantive point stands; the effect is still probably small (the yield half has voi 0).
3. Utilisation and downtime dependence: fair as a qualitative gap; the flat rate is the model's rule for every drift row, not this one's.
4. Relative vs absolute matching: overstated, per the correction above. The support for a recal central of 0.6 from RSCN-002/004 is
   that the reference wafers can be fab-made; whether the loop software keeps running without ASML is `scanner_gate` (holds by default),
   and the record here says nothing about ASML engineers being absent. Note also that `svc.*.recal` sits in the `china_soften` copula
   group (toy.yaml), so recal is not drawn on its own.

Systemic: the manual derived-text route (OpenAlex inverted index -> rebuilt abstract stored as a `manual` capture with the JSON capture
named in its note) is sound and reproducible; the one check it needs is the volume/affiliation metadata, which OpenAlex sometimes lacks
(12496 here). Co-authorship of "fab" papers by the OEM is worth a standing check before a paper is read as evidence of fab-only capability.
