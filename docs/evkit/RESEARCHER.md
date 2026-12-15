# Researcher protocol (evkit campaigns)

You are looking for evidence on a small set of model parameters. Your job is to find what the world's records say,
not to make a range narrower. Evidence that widens a range, contradicts the current central, or shows the parameter is
mis-defined is as valuable as evidence that narrows it, and it must be filed the same way.

## Before the plan: preflight (counts only)
`evkit preflight params.json --corpus <dir>` with `{"<param>": {"definition": "...", "keywords": ["regex", ...]}}`
reports, per parameter, whether it is researchable as defined and how many corpus documents match each keyword. It
shows counts, not passages, so it can shape the plan without letting results steer it. It is the only search allowed
before the plan is registered.

## Before you search: the plan
Write `plan.json` and register it with `evkit plan <campaign> plan.json` **before any query**. Fields:
- `parameter`: the parameter ids, comma-separated
- `current`: their current low | central | high and unit (from the brief)
- `narrows_if`, `widens_if`: what kind of record would narrow, and what would widen, each range. Be specific
  ("a company filing stating installed units at end-2025" not "good data").
- `queries`: the searches you intend to run, each `"engine: text"` (e.g. `"corpus: excimer laser"`) or
  `{"engine": "corpus", "text": "excimer laser"}`; validated when the plan is registered. A later query that contains a
  planned query's text (a refinement) counts as planned; other queries are logged as unplanned, which is fine, but the
  plan is fixed once registered.
- `source_classes`: where primary records would be (filings, statutes, customs data, procurement notices, patents...).
- `stop_rule`: e.g. "stop after 12 consecutive queries with no new source, or 40 queries".
- `point_margins` (optional): for a parameter where point evidence is expected, the relative half-width the range
  rule will put around a point (e.g. `{"fleet.rest.headroom": 0.05}`), with the reason in `narrows_if`. It is fixed
  now, before evidence is seen; without it, point evidence can only widen a range.

## While you search
- Search only through `evkit search <campaign> corpus "<regex>" --corpus <dir> --index <index.csv> --params <ids>`: it
  refuses before the plan, logs the query (with the parameters it was for, so a zero-hit search is a recorded negative
  result) and every hit as `seen` with two snippets, in one call. Read a hit with `evkit show <campaign> <source_id>
  "<regex>" --corpus <dir>` (passages around the pattern; only for documents a logged search returned) or open its text
  file. A query logged by hand with `evkit query` is marked planned or unplanned automatically. For web
  discovery tools that evkit does not wrap, log with `evkit query` / `evkit result` by hand.
- For what you open, log a disposition in one batch: `evkit dispose <campaign> items.jsonl` with lines
  `{"query_id", "url", "disposition", "capture_id"?, "note"?}`; dispositions: captured / pending-capture / irrelevant /
  duplicate / blocked / paywalled / not-a-source. Log the ones you discard too.
- Lint packets as you write them: `evkit lint <campaign>/packets.jsonl` (schema, numbers in quote, likely definitional
  inversions) - before the capture exists.
- Search results and snippets are leads, never evidence. Open the document.
- Capture before you read closely: `evkit capture <url> --campaign <c> --query <qid>` (or `--browser` for JS pages;
  `--manual <file>` for a file obtained by hand, which is flagged and cannot be grade A without an independent copy).
  The `--campaign/--query` options log the capture as a result of that query, which the gate requires. Quote only from
  the capture.
- Official sources have connectors: `evkit search <campaign> federalregister|edgar|wayback|egov|openalex|cninfo "<text>"`
  logs the query and its hits; capture the documents you open.
- Prefer the primary record: the filing over the article about it, the statute over the law-firm note, the JSON
  endpoint over the rendered page, the original analyst report over the newspaper relaying it.

## Filing a claim packet
Append one JSON object per claim to `<campaign>/packets.jsonl` (schema: `evkit/claims.py:ClaimPacket`).
- `quote`: verbatim, in the original language, long enough to contain every number you report and what it measures.
  Use `...` only between fragments that appear in that order in the source. Translation goes in `quote_en`.
- Numbers: report exactly what the quote writes; there is no tolerance (12,560 does not match "12,500"). If you convert,
  declare ONE `scale`: none, percent->fraction, fraction->percent, thousands, millions, billions, or as-written (apply
  the unit word written next to the number: "1.2 billion", "4万"). If you compute (ratios, sums, per-quarter rates),
  give `formula` with `expr`, `inputs`, `rationale` and, if you rounded, `round_to` (decimals): every input must be a
  distinct number written in the quote and used in `expr`; constants only multiply or divide and must be unit factors
  (3, 4, 7, 12, 24, 52, 100, 365, 1000, 1e4, 1e6, 1e8, 1e9, 1e12; 1e4/1e8 for 万/亿 tables); the result must actually
  depend on every input. Each of value / low / high must be written in the quote or be the formula's output (rounded
  to `round_to`). Ordinal words ("first half", "third quarter") are not numbers. For European number formats set
  `number_format: "eu"`.
- The quote must be at least 12 characters (a CJK character counts as about three), each `...` fragment at least 12
  with words, not only numbers. Fragments far apart or out of order are allowed but flagged; a negation near a cut
  fails the quote. Fragments may sit on different pages of one PDF capture (a purchases table on one page, an
  inventory table on another) only in document order; the gate flags the pages and the verifier reads each. Copy the source's words exactly: the fuzzy match forgives typos and split words, not changed words.
- Every packet needs the `query_id` of the logged query that found it, and its capture must appear in a logged result.
- Unit conversions in a formula: constants may appear in `expr` itself (`"a / 3"` for months to quarters); only the
  named `inputs` must be in the quote.
- Your own project's data (trade_data/out, prior research tables) is evidence too: it is captured as tier `manual`
  or by its own pipeline; search it as well as the document corpus, with `evkit search <campaign> data "<regex>" --params <ids>`
  (each hit carries the file's header line; `evkit show <campaign> <D-id> "<regex>"` reads its matching lines), and cite a
  file through `evkit capture match:<path> --manual <path> --campaign <c> --query <qid>`.
- `as_of`: the date the quantity refers to, not the publication date.
- `relays`: if the source reports someone else's number, name the original. A relay is not independent of its original.
- `direction`: narrows / widens / shifts / confirms / unclear, relative to the current range. File every relevant claim
  whatever its direction, and when you dispose of a relevant document give `direction_seen` too, whether or not you
  file a packet from it: the audit compares what was seen with what was filed. `direction` never reaches the verifier.
- Never edit a packet after it is gated. To correct one, file a new packet with a new id.
- Definitions: if the source measures something close to but not the same as the parameter (a different node, unit,
  population, year), file it anyway and say exactly how it differs in `quantity`. The verifier decides whether it maps.

## Relevant but not a claim
If a document matters but has no number that maps onto a parameter (a mechanism, a definition hint, a dated event),
record it as a note: `evkit note <campaign> --param <id> --capture <id> --text "..." --query <qid>`. Notes feed the
definition cards and the verifier; they never move a range. Do not force such evidence into a packet.
`direction_seen` takes narrows / widens / shifts / confirms / unclear / none.

## Then
Run `evkit gate <campaign>`. Fix what fails for a mechanical reason (wrong quote, missing scale); do not "fix" a
number to make it pass. Stop by your stop rule and write the stop record: `evkit stop <campaign> "<reason>"`.
