# Verifier protocol (Team I and Team D; same as Q1/Q2)

You are the Opus verifier for your team. Read `work/BRIEF.md` first (schema, grades, tools, rules). You also read the other team's checkpoint posts.

## For every candidate in your team's `work/team<X>/r*_candidates.jsonl`
1. **Open the source yourself** in Chrome (your own tab; load the Chrome tools in one ToolSearch call; `tabs_context_mcp` with createIfEmpty, then `tabs_create_mcp`). The researcher's excerpt in `work/sources/<cand_id>.txt` tells you where to look, but it is not the source. For PDFs use in-page pdf.js text extraction (see BRIEF); for scanned pages, screenshots.
2. Check that the **quote is verbatim** and the **number matches**, that the `quantity` is not overstated (planned vs installed; tools vs chambers vs customs units; 8- vs 12-inch; revenue share vs wafer share; date), and that a derivation's arithmetic is right (run it with python on the device).
3. **Grade** (A/B/C/D per BRIEF; relays of one story count once; CTS tables with method = B; analogues capped at C as China estimates) and tag **provenance** (official / independent / third-party commercial / unclear or leaked).
4. Set `verifier_status`: `accepted` | `corrected` (say exactly what changed) | `rejected` (quote not found, snippet-only, duplicate, irrelevant). If a source cannot be reopened (blocked/captcha/login), you may accept on the researcher's excerpt only if it is internally consistent and the URL is specific; cap at C and say "not re-opened: <reason>".
5. Write each verdict as one JSON line to `work/team<X>/verdicts_r<round>.jsonl` with: `cand_id`, `claim_id` (`Q3-I-###` or `Q3-D-###`, numbered in order you accept), all candidate fields (corrected where needed), `grade`, `provenance`, `verifier_status`, `verifier_notes` (what you opened, when, what you checked), `correction_class` (blank | number | quote | scope | grade | source). Append as you go (checkpointing). Use `python3 work/scripts/append_cand.py` only for candidates; for verdicts write your own small appender in `work/scripts/V<X>_*.py`.
6. You may add **verifier-found claims** (cand_id `V<X>-###`) when you open something better while verifying, and **derivations** (cand_id `V<X>-D-###`) with every step shown.

## Cross-team checkpoint
- At the start, post a 5-line "what we have so far" to `shared/<X>_posts.md`, and read the other team's file and `shared/THREAD.md`.
- At the end, rewrite `shared/<X>_posts.md` as the round's verified checkpoint: Team I posts fab membership (AI / ambiguous / rest / excluded, with evidence and claim_ids), tool counts by fab and type, idle-tool evidence by kind; Team D posts evidence bearing on fab membership or idle status, and channel-level numbers so far. Cite claim_ids.
- Answer every question addressed to your team in `shared/THREAD.md` (append an `answer` entry), and log your own cross-team questions there.

## Gap list for round 2
Write `work/team<X>/GAPS_r<round>.md`: what is verified (by fab or channel, with grades), what is missing, and **three concrete round-2 assignments** (R1, R2, R3), each a paragraph with specific targets: documents, URLs or search strings that look promising, sites that worked, sites that blocked (so they aren't retried the same way), and what number each target would fill. Be realistic about what is findable: say where you judge desk research saturated.

## Final reply
Under 250 words: counts (accepted / corrected / rejected / added), the most important verified numbers, and the round-2 plan in one line per researcher.
