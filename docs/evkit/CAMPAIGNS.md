# evkit's first three campaigns (section 5 of the evkit prompt)

For Quinn. Written 2026-10-22, after the three campaigns closed. Per the prompt, no fourth campaign starts until you have read this.
Every number below comes from the campaigns' own files in `evidence/evkit/campaigns/<campaign>/`: `audit.json`, `packets.jsonl`,
`gates.jsonl`, `verify/verdicts.jsonl`, `proposals.csv` and `ledger.jsonl`. `evidence/evkit/yields.json` holds the yields.

## Outcome in one paragraph
The three blocks with the most value of information at stake were HBM back end, process tools and scanner service.
Each campaign was pre-registered, searched under its plan, and its packets were judged by a blind verifier holding the signing key.
- **Packets:** 17 filed, 14 passed the mechanical gate, 3 were accepted.
- **Ranges and judgement share:** no parameter range moved. Every block's judgement share weighted by value of information is unchanged, so all three yields are 0.
- **The 3 accepted claims** are now evidence rows: collection EVKC2, ids c2-002, c2-006 and c2-008. Each lies inside its parameter's current range.
- **Why the verifiers rejected:** almost entirely definition fit. The parameters these blocks rank highest are mostly model constructs, such as ratios to another model quantity, response lags from a hypothetical cut, and drift without OEM service. No public record states them as defined.
- **What the records did show** went into 38 notes. These feed the definition cards and the elicitation, not the ranges.

The section's real finding: **for these blocks, more web search will not narrow the ranges.** The next step is the elicitation
(questionnaire version 5, which now targets the same blocks), or redefining parameters onto observable quantities.

## How the campaigns were chosen and run
- **Value of information first.** It was rebuilt under FIX-047 (deviation D201) before the targets were picked: parameters no decision depends on score zero, and west_adjust's factor is held fixed.
- **Selection.** `evkit targets --gap docs/gap_list.csv --exclude-block reallocation --cards-dir docs/evkit/cards` gave HBM back end (0.252), process tools (0.232) and scanner service (0.221). West, first before FIX-047, fell to fourth (0.157). Each campaign took that block's 8 listed parameters.
- **Researchers.** One per campaign, all three in parallel in the main checkout. Each followed `docs/evkit/RESEARCHER.md`, used no unblock tier, and searched the project corpus, project data, the official connectors and the open web (each web query logged by hand). The corpus is new: `pipeline/evkit/corpus.py`, 1,361 texts from the raw layer.
- **Verifiers.** One per campaign, a separate agent working only on `evkit blind` output. Each signed its verdicts with `EVKIT_VERIFIER_KEY`; the researchers never had the key, and `propose` was run with it.
- **Point margins.** Each researcher fixed them in the plan, with reasons, before the first query (table per campaign below).
- **Judgement share.** The block's value of information on parameters whose derivation method is a judgement, over the block's total. The weights are the value of information before the campaign. The prompt gives no formula, so this is mine, used the same way for all three.
- **No re-run of the lead slice and the value of information after the campaigns.** No parameter value changed (parameter-table version 9123261098f9 before and after), so both would be identical to what was run before the campaigns, on p6-8b51de7f305a.

## Machinery changed before use (each its own commit, with a test)
- **The capture index is appended under a file lock** (99f4998). Parallel campaigns write to one store, and without the lock two processes could chain from the same predecessor. The test fails without the lock.
- **The campaign corpus builder** (a8f10cb).
- **`evkit blind` skips text-valued parameters.** MATCH's switch and country rows crashed it.

## Campaign 1: HBM back end (c1-hbm)
- **Ledger audit:** 45 queries (3 unplanned), 23 captures, 8 packets, 6 passed the gate, 13 notes, pre-registered: yes.
  - Directions filed: widens 6, unclear 2.
  - Directions seen: widens 2, confirms 3, narrows 1, shifts 1, unclear 5, none 10.
  - One "narrows" was seen and not filed; the note on hbm.bond.share_us, which points to a share near 0, is the likely one.
- **Point margins:**

  | Parameter | Margin |
  |---|---|
  | hbm.bond.share_us | 0.3 |
  | hbm_tsv.M0_rel | 0.3 |
  | hbm_bond.tau_D_rel | 0.3 |
  | dom_start_yr | about ±1 year |
  | omega_q | 0.5 |
  | hbm_thin.A_ramp_q | 0.25 |

- **Packets:**

| Packet | Parameter (current range) | Claim | Gate | Verdict |
|---|---|---|---|---|
| 001 | hbm_tsv.M0_rel (0.3 / 1 / 2) | SemiAnalysis: CXMT HBM wafers 30 to 55 kwspm, 0.208 a quarter | pass | rejected, B: capacity growth is not a Western TSV-tool import rate; turning a per-tool rate into M0_rel needs litho.M0/litho.N_W0, a model value |
| 002 | hbm_tsv.M0_rel | CGS International via a newsletter: China HBM TSV capacity 60k to 127k, 0.279 a quarter | pass | rejected, C: same reasons |
| 004 | hbm_thin.A_ramp_q (2 / 4 / 12) | Hwatsing's reply to the SSE: a new plant at full output at T+6 years, 24 quarters | pass | rejected, B: a revenue-model planning assumption for one plant, from an unstated start T |
| 006 | hbm_metro.sensor_module.omega_q (1 / 2 / 6) | US refurbisher: 3-5 business days bench repair | pass | rejected, C: an analogue, no shipping or licence time, not the module loop |
| 009 | omega_q | QYResearch: ESC refurbishment 2-8 weeks | pass | rejected, C: ESCs are etch and deposition parts, not metrology modules |
| 008 | hbm_tsv.alpha_tool (0 / 0.9 / 1) | HK01, unnamed sources: domestic tools 40-50% of CXMT's lines | pass | rejected, C: a fleet stock share, not a replacement rate |
| 005, 007 | | failed the gate for mechanical reasons, re-filed as 009 and 008 | fail | none |

- **Proposals:** none. **Ranges before and after:** unchanged. **Judgement share:** 0.5724 to 0.5724; yield 0 for 0.39 agent-hours.
- **For you:**
  - Both M0_rel packets read HBM capacity growth as tool-import growth. The researcher notes that hbm.growth_q is built from the same SemiAnalysis capacity path, so growth may be counted twice in the model.
  - A domestic bond-head supplier: the campaign found no record of any. That is a recorded absence for dom_start_yr.
  - The researcher logged three dispositions under URLs it had made up. It appended corrections, but the ledger is append-only, so the wrong lines stay. No packet cites them.

## Campaign 2: process tools, etch and track (c2-process)
- **Ledger audit:** 38 queries (2 unplanned), 34 captures, 8 packets, 7 passed the gate, 13 notes, pre-registered: yes.
  - Directions filed: confirms 3, shifts 2, widens 2, unclear 1.
  - Directions seen: confirms 5, widens 2, shifts 1, unclear 5, none 7.
- **Point margins:**

  | Parameter | Margin |
  |---|---|
  | etch.headroom | 0.3 |
  | etch.esc.mean_yr | 0.3 |
  | track.A_rel_start | 0.25 |

- **Packets:**

| Packet | Parameter (current range) | Claim | Gate | Verdict |
|---|---|---|---|---|
| 006 | track.A_rel_start (0.03 / 0.09 / 0.2) | Bernstein via CLS/TMTPost: domestic track share about 6% (2025) | pass | **accepted, C**, mapping x/(1-x) = 0.064 |
| 002 | track.A_rel_start | Tianxia Gongchang report: 10-12% (2025) | pass | **accepted, D** (unsourced, contradicts itself elsewhere), x/(1-x) = 0.11-0.14 |
| 007 | track.A_rel_start | ChinaIRN: domestic output 18.26 / (125.9 - 18.26) = 0.17 | pass | needs-human: the market covers displays, LED and back-end tools, not wafer-fab tracks only |
| 008 | etch.esc.mean_yr (0.8333 / 1.5 / 2.7) | QYResearch case study: OEM ESCs on a Taiwan fab's etchers average 18 months | pass | **accepted, C**, 1.5 years (the document behind P1A-049, so not independent of it) |
| 004 | etch.esc.mean_yr | Greene Tweed: replaced after about 4,500 RF hours = 0.51 years | pass | needs-human: a floor on calendar life, not a mean; one seal-failure case |
| 005 | etch.esc.mean_yr | Greene Tweed: up to 45,000 RF hours = 5.14 years | pass | rejected, C: a vendor's best case for its own upgraded seal |
| 003 | etch.A_ramp_q (4 / 10 / 16) | Forecast still rising in 2030, so the ramp is at least 16 quarters | pass | rejected, D: the 16 is the forecast table's span, not a stated duration |
| 001 | | failed G5 (the relay named in English, the source writes 伯恩斯坦), re-filed as 006 | fail | none |

- **Proposals:** etch.esc.mean_yr unchanged (grade C: widen only, central kept). The two track shares are refused by `propose`, because x/(1-x) is not a unit factor. The existing derivation already uses s/(1-s) as a judgement; on it both values lie inside the range.
- **Ranges before and after:** unchanged. The accepted claims are ingested. The track shares are named in track.A_rel_start's derivation. c2-008 is not added to etch.esc.mean_yr's: it is the same document as P1A-049, which that derivation already reads, and phase 7's link check requires that derivation's reason to stay as written.
- **Judgement share:** 0.6347 to 0.6347; yield 0 for 0.36 agent-hours.
- **For you:**
  - The two needs-human packets.
  - Whether evkit's mapping rule should admit the identity s/(1-s), "deliveries relative to imports from a domestic share". It is a definitional transformation, but it assumes every tool not made in China is imported.
  - c2-002's quote is a table row joined with "|". evkit's gate passed it, but the project's quote check reads it as a mismatch (similarity 0.81). No number is affected.
- **Not researchable as defined:**
  - **etch.headroom:** SMIC's and CXMT's equipment lists are withheld.
  - **etch.esc.pi:** a model construct.
  - **svc.etch.chamber.drift_q:** drift is reset by the fab's own PM.
  - **etch.M0_rel:** needs a dated etch fleet count. Customs show 1,476 / 1,551 / 1,627 dry-etch units imported in 2023-25, in a note.
  - **etch.esc.delta_q:** notes only. They include a market-share rise for Huazhuo from 1.23% to 10.47%, and Nomura's below-5% localisation against QY Research's about 25%.

## Campaign 3: scanner service (c3-scanner)
- **Ledger audit:** 46 queries (6 unplanned), 32 captures, 1 packet, 1 passed the gate, 12 notes, pre-registered: yes. Directions seen: confirms 8, unclear 10, none 9.
- **Point margins:**

  | Parameter | Margin |
  |---|---|
  | litho.light_src.delta_q | 0.25 |
  | curve.n2.focus.d50 | 0.15 |
  | litho.light_src.k | 0.25 |

- **Packet:**
  - P001 on litho.light_src.delta_q (current 2 / 6 / 16): RSLaser, founding (2016-07) to first excimer-laser shipment (2018-03), 6.67 quarters.
  - Gate: pass. Verdict: rejected, C, on definition fit. Founding is not a supply cut, and a first unit is not qualified volume supply.
- **Proposals:** none. **Ranges before and after:** unchanged. **Judgement share:** 0.3575 to 0.3575; yield 0 for 0.33 agent-hours.
- **The record:**
  - No public source measures drift for a scanner without OEM service, as Q1 found.
  - OEMs retire laser chambers at a fixed pulse count, which hides any Weibull shape.
  - In the notes: a Wuxi firm already repairs Cymer modules for close to 100 customers; Chinese fabs monitor lens haze themselves.

## Problems found, for the next round
1. **The verifier saw ranges through the definition cards.** `docs/evkit/cards/hbm_thin.A_ramp_q.md` states current values for its own and neighbouring parameters. The verdicts rest on definition fit, but the cards should be redacted for the verifier, or the blind step should copy redacted cards.
2. **Model values leak into blind packets.** A blind packet's quantity text can quote model values, such as the scanner pace 16/390 used in a mapping. These are not the target's range, but they are model values the verifier should not need.
3. **The browser tier failed in campaigns 2 and 3** because warcprox was not running. It runs now (`make warcprox`).
4. **Tool gaps reported by the researchers (not fixed):**
   - Chinese numerals (一年半) and comma-joined customs rows are not read as numbers.
   - URLs with Chinese characters crash `evkit capture` unless they are percent-encoded.
   - The cninfo connector matches announcement titles only.
   - A 403 page was logged as "captured".
   - `gate` without `--raw-root` fails corpus sources and does not re-gate a packet, so failing packets were re-filed.
   - Wayback id_ copies are labelled tier http.
   - `evkit stop` cannot be corrected except by a second record.
5. **One robots override:** campaign 3 overrode an unreadable robots.txt on researching.cn, with the reason recorded. The fetch then failed on TLS and the Wayback copy was used.
6. **Pages left for the unblock tier:** 7, in `unblock_wanted.txt` of c2 and c3. None were captured.
   - Four are sites whose robots.txt cannot be read. The unblock tier still obeys robots.txt, so it would not help.
   - One is Yole's press release (a 403), already read through a relay.
   - Two are SPIE papers behind a bot check, which would give notes, not packets.
   - **A bug, now fixed:** the unblock tier said the Bright Data key was missing, but the installed `evkit` command was failing to
     load `.env` (b8f290a). With that fixed, the two bidcenter pages EVKIT 3.1 had left were captured (aaeaa12).
   - **Credits:** 5 of the 3,000 cap used this month.

## What I would do next (your call)
- **Treat these blocks' top parameters as elicitation targets.** Questionnaire version 5 already does, for T30, T26, T11, T37-T41. Do not run further web campaigns on them.
- **Redefine or re-derive the parameters whose definition is a ratio to another model quantity** (hbm_tsv.M0_rel, etch.M0_rel). Their observable parts (tool imports, fleet counts) can then be researched separately, and the ratio computed.
- **Check the hbm.growth_q / M0_rel double count.**
- **Before a fourth campaign:** redact the cards for the verifier, and decide on the s/(1-s) mapping.
