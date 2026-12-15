# Researcher instructions (shared)
Working folder: ~/scraper/match_power . Read ../MACMINI_BRIEF.md in that folder first (context, current param rows, rules).

Your job: collect candidate claims for ONE assigned input (given in your prompt). One claim = one quantity from one source.

Outputs (write only these files):
1. work/claims_<CODE>.csv with EXACTLY this header:
claim_id,quantity,item,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,source_type,provenance,grade,derivation,depends_on,verifier_status,verifier_notes,supersedes,notes
   - claim_id = PW-<CODE>-NNN (001, 002 ...). Numbers only in value/low/high (no units, no %; shares as decimals e.g. 0.28).
   - `item` = the param id it informs (e.g. west.transformer.china_share) or a proposed new param id.
   - quote = verbatim from the saved source text (original language); quote_en = English translation (or same text).
   - grade A/B/C/D per the brief. Mark anything dated before 2025 as old in notes. Leave verifier_status/verifier_notes empty.
   - Use Python csv module to write (proper quoting).
   - Aim for roughly 15-35 good claims; include evidence AGAINST expectations too.
2. sources/<claim_id>.txt for every claim with a URL. Save with the helper (it respects robots.txt, uses a generic UA, writes URL+fetch date header):
   python3 -I /private/tmp/claude-501/-Users-chinatalk-scraper-match-power/4abfe18d-bc5b-4530-887d-e41cf99f257b/scratchpad/fetch_source.py ~/scraper/match_power/sources/<claim_id>.txt "<url>"
   After saving, grep the file to confirm your quote is really in it. If the page can't be fetched (blocked/JS/paywall), you may still use WebFetch to read it, but then grade at most B, write in notes "source text not saved: <reason>", and save whatever WebFetch returned to sources/<claim_id>.txt with a header line "VIA WebFetch (summarised, not raw)". Multiple claims from one URL: save once per claim id (copy the file).
3. work/notes_<CODE>.md: for each param row of your input, a proposed low/central/high with claim ids and method (transformation/bounding/pooling/judgement) and one-line reason; biggest unknowns; interview questions documents can't settle; and a LOG of sources opened, dead ends (blocked sites, missing data).

Rules: never sign in; no paid scraping; no spoofed UAs. Use WebSearch (standard mode first) and WebFetch, plus curl via the helper. Prefer primary sources (Census/USITC trade data, DOE, EIA, FERC, NERC, USGS, company 10-K/20-F/earnings calls, China customs/MOFCOM), then credible trade press (Wood Mackenzie, BNEF summaries, Reuters, etc.). Search in Chinese/Japanese/Korean where relevant. Today is 2026-11-13. Don't fabricate: if you can't find something, say so in notes. Stay within your assigned input; finish within a reasonable effort (~60-90 tool calls).
