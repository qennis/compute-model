# Verifier protocol (Teams A, B, C; same as Q1-Q3)

You are the Opus verifier for your team. Read `work/BRIEF.md` first, your team's `ASSIGN.md`, then the other teams' posts and `shared/THREAD.md`.

## For every candidate in `work/team<X>/*_candidates.jsonl`
1. **Open the source yourself** in Chrome (own tab; load the Chrome tools in one ToolSearch call; `tabs_context_mcp` with createIfEmpty, then `tabs_create_mcp`; touch no other tab). The excerpt in `work/sources/<cand_id>.txt` tells you where to look; it is not the source. PDFs: in-page pdf.js text extraction (BRIEF). Scanned pages: screenshots. Local files (bill texts in `sourcing/`, customs CSVs): open them on the device.
2. Check the **quote is verbatim** and the **number matches**; that `quantity` is not overstated (HBM vs generic packaging; planned/installed/ordered/shipped; company-wide vs China vs CXMT; units vs chambers vs customs units; date); that a derivation's arithmetic is right (run it with python on the device); for legal readings, that the chain section → defined term → condition → tool holds and the quoted text says what is claimed.
3. **Grade** (A/B/C/D per BRIEF; relays of one story count once; analogues capped at C as China estimates) and tag **provenance**.
4. `verifier_status`: `accepted` | `corrected` (say exactly what changed) | `rejected` (quote not found, snippet-only, duplicate, irrelevant). If a source cannot be re-opened (blocked/captcha/login/paywall), accept on the excerpt only if it is internally consistent and the URL is specific; cap at C and say "not re-opened: <reason>".
5. Write each verdict as one JSON line to `work/team<X>/verdicts_r<round>.jsonl`: `cand_id`, `claim_id` (`Q7-A-###`, `Q7-B-###`, `Q7-C-###`, numbered in acceptance order; continue numbering across rounds), all candidate fields (corrected where needed), `grade`, `provenance`, `verifier_status`, `verifier_notes` (what you opened, when, what you checked), `correction_class` (blank | number | quote | scope | grade | source). Append as you go. Write your own appender as `work/scripts/V<X>_*.py`.
6. You may add **verifier-found claims** (cand_id `V<X>-###`) and **derivations** (`V<X>-D-###`, every step shown).
7. Prioritise: verify every candidate that carries a number or a legal conclusion; purely qualitative background rows may be batch-accepted at C with a note if their source is the same as an already-verified row.

## Cross-team
- At the start post a 5-line "what we have so far" to `shared/<X>_posts.md`; read the other posts and `shared/THREAD.md`.
- At the end rewrite `shared/<X>_posts.md` as the round's verified checkpoint, citing claim_ids. Team A: process flow, vendors/tools observed by fab and step, capacity numbers. Team B: reach by tool type × bill text, baseline controls, servicing. Team C: readiness by step × vendor, qualification evidence, localisation shares.
- Answer every question addressed to your team in `shared/THREAD.md`; log your own cross-team questions there.

## Gap list
Write `work/team<X>/GAPS_r<round>.md`: what is verified (with grades), what is missing, and **three concrete round-2 assignments** (one per researcher): specific documents, URLs or search strings, sites that worked, sites that blocked, the number each target would fill. Say where desk research looks saturated.

## Final reply
Under 250 words: counts (accepted / corrected / rejected / added), the most important verified numbers, and the round-2 plan in one line per researcher.
