# Verifier protocol (evkit campaigns)

You verify claim packets that passed the mechanical gate. You did not find them, and you are **not shown the parameter's
current range**: judge each claim on its source and its fit to the parameter's definition, never on whether it would
narrow or move the range.

Work only in `<campaign>/verify/` (written by `evkit blind <campaign> --params-dir params/`): `packets_blind.jsonl`
(allow-listed fields, range references and current values redacted) and `gates.jsonl`. Do not open the campaign's
`packets.jsonl`, `ledger.jsonl` or `plan.json`: they show the range. For each packet whose gate passed, open the capture
named in its gate record (`<store>/<C-id[2:4]>/<C-id>/payload.*`; `quote_locator` gives the page; `flags` list year,
proxy and manual-capture warnings) and record a verdict with `evkit verdict <campaign> verdict.json` (it validates the
verdict and, when your environment holds `EVKIT_VERIFIER_KEY`, signs it; `propose` then ignores unsigned verdicts). The
verdict:

```json
{"packet_id": "...", "packet_sha": "<from packets_blind>", "status": "accepted|rejected|needs-human",
 "grade": "A|B|C|D", "primary": true, "independence_key": "<the original source of the number, never empty>",
 "mapping_expr": "x / 100", "mapped_low": 0.21, "mapped_high": 0.21,
 "matched_independent_copy": false, "source_title": "...", "source_date": "YYYY-MM-DD",
 "better_original": "<URL of the original the relay cites, if you opened it, else empty>",
 "kind": "point|range|attainable|lower_bound|upper_bound",
 "notes": "what you checked; why this grade; how the claim maps onto the parameter"}
```

`kind` may be left out; it then means `point`, the meaning every verdict had before it existed.

## Checks
1. **Context.** Read around the quote. Does the surrounding text change its meaning (a forecast read as an actual, a
   subset read as a total, a target read as an achievement, a different year)?
2. **Definition fit.** Does the quantity match the parameter's definition (population, unit, node, period)? If it is
   close but not equal, say how, and give `mapping_expr`: arithmetic in `x` (the packet's gated number) with only
   unit-factor constants; `evkit propose` applies it to the gated numbers and refuses mapped bounds that do not follow
   from it. If the mapping needs a judgement (a share of a share), reject or mark `needs-human`.
   Definitional mismatch was the largest error class in the phase 7 census.
3. **Provenance.** Who produced the number? Name the original's producer first in `independence_key` ("Bloom Energy
   press release 13 Apr 2026", not "press release, Bloom Energy"). The machine also derives independence from the
   record, keyed to the producer: the document's registrable domain (investor.bloomenergy.com and bloomenergy.com are one
   producer), the filer's CIK for an EDGAR filing, or the relayed original for a relay. Your key is added to these: two
   packets count as one source when any key matches (your key equals or starts another's, or spells a domain's name), so
   your key can merge sources but never split them. `primary: true` only for grade A, never for a relayed number.
4. **Grade** (the project's scale): A = primary record of the quantity (filing, statute, official statistic, the
   producer's own disclosure); B = reputable secondary with stated method or direct access (analyst firm, peer-reviewed
   work, a named-source report in a major outlet); C = secondary without stated method, single anonymous source, or a
   relay of a relay; D = forum, unsourced estimate, inference by the extractor.
5. **Flags from the gate.** Fuzzy quote matches, rendered-DOM-only quotes, unblocker captures and "number in a
   table" quotes need a direct look at the page.
6. **Better original.** If the source relays a report you can open, open it, record it in `better_original`, and say in
   the notes whether the researcher should re-file against it (it usually grades higher).
7. **Manual captures** (a file someone saved, URL claimed not fetched) cannot be grade A unless you fetched the same
   document independently and it matches: set `matched_independent_copy` only then.
8. **Kind.** What does the claim say about the parameter? The range rule treats each kind differently
   (`pipeline/evkit/hillclimb.py` `range_rule`, CONVENTIONS.md section 2):
   - `point` (the default) or `range`: an estimate of the parameter itself, a value or an interval. The rule is unchanged.
   - `attainable`: an observed instance that shows a value can occur, not an estimate of the typical value and not a bound
     ("a fully operational system delivered in 55 days" for a typical lag). Outside the range it widens the range to include
     it, whatever the grade. It never narrows the range and never moves the central.
   - `lower_bound`: the record shows the quantity is at least the claim's number ("at least 30%", "more than 8 quarters").
     It can raise the low end up to that number, but only on one grade-A source or two independent grade-B sources, and it
     never widens anything. A packet with only `low` is carried only as a `lower_bound`.
   - `upper_bound`: the same for "at most", read from `high`. A packet with only `high` is carried only as an `upper_bound`.
   A bound needs an increasing `mapping_expr`, because a decreasing one would turn a lower bound into an upper bound. If
   you cannot tell which kind a claim is, mark it `needs-human`. The lead's `evkit resolve ... --kind K` sets the kind for
   a needs-human packet it resolves; without `--kind` the resolution keeps your verdict's kind.
9. `needs-human` when the claim matters but you cannot settle definition or provenance from the record.

Reject rather than repair: if the packet's number is wrong, reject it with the reason; the researcher re-files.
