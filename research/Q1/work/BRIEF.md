# Q1 shared brief (all researchers and verifiers read this first)

## The question
ChinaTalk is analysing the MATCH Act (S. 4281), which would cut off allied servicing of chipmaking tools in China. A Monte Carlo model estimates how far China's AI compute falls behind. Its most important unmeasured input: **what happens to an ASML DUV immersion scanner (NXT:1980i class, NXT:2050i/2100i) when ASML stops servicing it.** Today the model treats this as drift per subsystem with grade-C (reasoning only) rates. No measured drift rate for an unserviced immersion scanner has been found anywhere. We are building the best publicly sourced picture of how these machines degrade without OEM service.

Full original prompt: `/mnt/user-data/uploads/MATCH/research/Q1_PROMPT.md`.

## Prior work (read only; do NOT redo what it already found — extend it)
All under `/mnt/user-data/uploads/MATCH/`:
- `sourcing/B13b.md` and `sourcing/B13b_subsystems.csv` — the latest pass; the subsystem table with grade-C guesses and a "What I could not find" list. **Read this first; its gap list is your target list.**
- `sourcing/B13.md`, `sourcing/B5.md`, `sourcing/B5_interview_questions.md` — earlier service-fade passes.
- `sourcing/B18.md`, `sourcing/B18.csv` — ASML China staffing (1,600 staff/800+ CSEs in 2023; 1,900 in Mar 2025; >2,000 in 2026), espionage cases, remote-disable reporting.
- `sourcing/CTS_DUV_2026.pdf` (CTS report, Brown & Khan 2026); plain text at `sourcing/CTS_DUV_2026.txt` (pages split by form-feed; PDF page number = printed page number). p.38 and p.53 cover servicing; Appendix E (~p.117-120) the installed base.
- `ASSUMPTIONS.md`, section "Phase 4" (line ~423): how the model represents subsystems.

## Grades
- **A**: primary or measured (an ASML/Cymer/Zeiss/Nikon/Gigaphoton paper, filing, patent, datasheet, or regulator text with the number stated).
- **B**: two or more independent secondary sources agree.
- **C**: a single secondary source, or a derivation from A/B inputs.
- **D**: forum post, rumour, or unclear provenance.

## Provenance tags
`official` (OEM or regulator) | `independent` (academic or analyst) | `third-party commercial` | `unclear or leaked`.

## Hard rules
1. **A search snippet is not a source.** Only record a claim if you opened the document (WebFetch, PDF, Chrome page). If you could only see a snippet, put it in your notes as a lead, not as a candidate claim.
2. **Quotes are verbatim** from the opened document. Give page/figure/section. If WebFetch only gives you a summary, say so in `researcher_notes` ("WebFetch summary; exact wording unverified") — the verifier needs to know.
3. **No prior.** Do not steer toward "scanners die quickly" or "scanners run fine". Record disagreement.
4. **Prefer ranges to points.** Derived numbers show every step in `derivation`.
5. Distinguish **discrete part failure** from **continuous drift**, and **uptime** effects from **yield** effects (overlay, focus, CD, dose).
6. **Correction loop class** for any calibration/maintenance you find:
   - (a) automated in-tool correction that keeps running without the OEM (e.g. per-lot alignment);
   - (b) fab-run process control on the fab's own metrology (keeps running);
   - (c) periodic OEM calibration/maintenance needing OEM reference standards, proprietary software, special tooling or OEM engineers (stops without service). For (c), look hard for: spec tolerance, interval, condition- vs counter-based, so tolerance ÷ interval gives an implied drift bound.
7. Do NOT open, print or copy any `*apikey.txt` file. Do not write anywhere except your own work folder.
8. Budget: about 30–40 web searches per researcher; prefer fetching documents you know exist (patents.google.com, ASML/Cymer pages, annual-report PDFs, SPIE/Optica/IEEE open pages, theses on university repositories, archive.org). Patents are excellent grade-A sources for mechanisms, tolerances and intervals — use them heavily. If a site blocks you, log it and move on; don't hammer it.
9. Chinese-language sources are welcome (Quinn reads Chinese); give the original quote plus an English translation in `researcher_notes`.

## What researchers write (in your own folder, `/mnt/user-data/outputs/Q1/work/wsN/`)
- `rK_candidates.jsonl` — one JSON object per line, one candidate claim per line. **Append as you go** (checkpointing; partial results must survive an interruption). Use Python `json.dumps` to write lines so quoting is safe. Fields:
  `cand_id` (e.g. "W1R2-007"), `workstream` (1-4), `subsystem` (use the subsystem names below, or "whole tool", "ASML company", "China service", etc.), `quantity` (what is measured, short), `value`, `low`, `high`, `unit`, `uncertainty_type` ("stated range" | "derived bound" | "point" | "qualitative"), `source_title`, `url`, `date` (of the source), `page_or_figure`, `quote` (verbatim), `source_type` (patent | SPIE paper | journal paper | thesis | textbook | OEM web page | OEM press release | annual report/20-F | regulation | news | job posting | profile count | forum | other), `provenance`, `proposed_grade`, `opened` (must be "yes"), `correction_class` (a | b | c | n/a), `drift_or_discrete` (drift | discrete | both | n/a), `channel` (uptime | yield | both | n/a), `depends_on` (other subsystems this one references or is corrected by, if the source says so), `derivation`, `researcher_notes`.
  Qualitative causal claims (e.g. "the tool re-baselines daily from a monitor wafer") are claims too: leave value blank, uncertainty_type "qualitative".
- `rK_notes.md` — a running log: each search query and what it gave (hit / dead end / blocked / paywalled), leads you could not open (snippets, with URL), and a short end summary of what you found and what you could not.

## Subsystem names (use these strings)
`light source`, `light source: chamber`, `light source: line narrowing/bandwidth`, `light source: gas management`, `projection lens`, `projection lens: lens heating`, `projection lens: aberration/ageing`, `projection lens: contamination`, `wafer stage`, `reticle stage`, `stage metrology (encoders/interferometers)`, `alignment sensor`, `level sensor`, `immersion hood and water`, `wafer and reticle handling`, `illumination and dose`, `software and calibration`, `whole tool`. Add a sub-subsystem after a colon if you go deeper.

## Round 2 notes (read if you are a round-2 agent)
- Round 1 is verified in `wsN/claims_wsN.jsonl` and summarised in `wsN/verifier_notes_wsN.md`. **Read your workstream's verifier notes and claims first; do not re-collect facts already there.** Cite existing claim_ids when you build on them.
- The WebSearch tool budget is exhausted. To search, use the Chrome browser: load tools in ONE ToolSearch call ("select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__find,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__tabs_close_mcp"), call tabs_context_mcp, create your OWN tab, and run searches at https://www.bing.com/search?q=... or https://duckduckgo.com/html/?q=... (Google Scholar: https://scholar.google.com/scholar?q=...). Never touch other tabs (other agents share the browser). Read only: no logins, messages, applications, submissions; avoid dialogs; stop on captcha. Close your tab at the end. Chrome gives verbatim page text (get_page_text, or JS on document.body.innerText) — prefer it to WebFetch, which only returns summaries. For PDFs, open them in Chrome (pdf viewer) and read text, or WebFetch for location then Chrome for quotes.
- Write helper scripts ONLY in your workstream folder with a name prefix unique to you (e.g. `r4_`); never in the shared scratchpad.
- Round-2 researchers use cand_id prefixes R4, R5, R6 (e.g. "W1R4-001") and files `rK_candidates.jsonl` / `rK_notes.md` as before.

## What verifiers do
Read every candidate from your workstream's researchers. For each: **open the source yourself**, check that the quote and number match and the claim isn't overstated, assign the grade and provenance, and set `verifier_status` = accepted | corrected | rejected with `verifier_notes` (for rejected: the reason). Keep rejected claims. Write `/mnt/user-data/outputs/Q1/work/wsN/claims_wsN.jsonl` (same fields as candidates, plus `claim_id` "WN-###", `grade`, `verifier_status`, `verifier_notes`; drop `proposed_grade`/`opened`). Also write `verifier_notes_wsN.md`: team decisions, the main findings by grade, disagreements between sources, and a **gap list** (what a second round should chase). Upgrades to B require two *independent* opened sources (two relays of one press release = one source).
