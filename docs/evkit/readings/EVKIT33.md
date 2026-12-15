# EVKIT 3.3: quotes the project accepts and evkit's locator refuses (readings)

Section 3, item 3 of the evkit prompt (`/Users/q/Projects/MATCH_ingest/docs/CLAUDE_CODE_PROMPT.md`): run the kit's trial 2, ported;
separate real mismatches (a table column, a digit that differs, a dropped negation) from extraction noise; add line-number-gutter
stripping for bill PDFs to the extractor; correct the real ones through the census-correction rule. Agent R3, worktree branch
`worktree-agent-a6c77437e9d2a632f`, 22 October 2026, on main at 5a6fe2c (phase 8b finished, canonical run p6-8b51de7f305a).

## What was done

1. **Extractor fix, its own commit with tests** (`pipeline/evkit/extract.py`, `tests/evkit/test_extract_gutter.py`, 8 tests).
   - *Line-number gutters.* A gutter is a column of consecutive line numbers (1-2 digits, starting at 1-3, at least 8 on the page), each
     the leftmost word of its line with text to its right, sharing a right or a left edge. It is redacted from the in-memory copy of the
     page before its text is read (the payload on disk is never touched), and the document carries the warning "line-number gutter
     removed on N page(s)".
   - *Document rule.* A page test alone is not enough. The row-number column (序号) of a table in a Chinese filing passes it: 61 of the
     raw layer's 223 archived PDFs have such a page, and only one of them is a bill. So gutters are stripped only in a document that has
     them on at least 80% of its pages with text (two pages or more), or in a GPO print (its "VerDate" footer). With that rule the
     extractor strips exactly one archived PDF, the House bill S-09bbdbd1cd (all 22 pages). One "PDF" (S-eef0eee405) is a pdf.js HTML
     page and is read as HTML, as before.
   - *GPO statute HTML.* GPO prints its margin notes inline (`<<NOTE: Courts.>>`) and its page breaks as `[[Page 138 STAT. 895]]`.
     Both are editorial apparatus that cut into sentences. They are removed from evkit's HTML text.
   - *The kit's "9 XML tag artefacts".* They do not reproduce. The kit's sandbox texts were not the project's. In the project's cached
     texts the only tag-like noise that cost a row is GPO's `<<NOTE: ...>>` (1 row, Q5-R2-059). The Federal Register rows below are a
     different case: their quotes write "Sec." where the archived page prints "§".
2. **Trial 2, ported** (`pipeline/evkit/relocate.py`, `tests/evkit/test_relocate.py`): `python -m pipeline.evkit.relocate`.
   - *Which file and which texts.* For every quoted row, it takes the archived file the project's quote check reads (the row's evkit
     capture, else its source's copy). It reads that file two ways, as the quote check's cached text and as evkit's own extraction, and
     keeps the better locator result. `--cached-only` reads the trial's texts alone.
   - *What it writes.* `build/evkit/quote_relocation.csv` (every row) and `build/evkit/quote_relocation_rejections.csv` (the worklist:
     rows the project accepts as exact, normalised or fuzzy that evkit refuses as meaning differs, elision drops a negation or too
     thin). The worklist leaves out a row once a later row supersedes it.
   - *The locator itself is unchanged.*
3. **Readings.** Each remaining row was read against its archived copy, and slides were rendered where a table's text layer was
   ambiguous. Every row of the regenerated list is annotated in `docs/evkit/worklists/quote_relocation_rejections.csv` (owner, class,
   finding).
4. **Corrections.** Three superseding rows went in through the ingest (`evidence/evkit/corrections/EVK33_claims.csv`, collection EVK33,
   ids EVK33-001 to -003, `--no-fetch`: the sources were already archived). EVK33 was added to the census rule's collections
   (`pipeline/validation/census_rule.py`). None of the three corrected rows is read by any derivation, handoff proposal or parameter
   row (`census_rule.links` is empty for them). So the census-correction rule has nothing to carry, and no parameter, range or grade
   changes. `derivations.generate --write` reproduces all 1,254 derivations, at parameter-table version 9123261098f9 as before.

## Counts (from build/evkit/quote_relocation.csv and the worklists)

| step | rows the project accepts, evkit refuses |
|---|---|
| kit snapshot (2026-10-22, before phase 8b) | 62 (38 meaning differs, 16 too thin, 8 negation) |
| regenerated, the quote check's cached texts only (as the trial) | 73 (46 meaning differs, 19 too thin, 8 negation) |
| plus evkit's own extraction, before the extractor fix | 62 (35, 19, 8) |
| after the extractor fix | 57 (30, 19, 8) |
| after the corrections, superseded rows left out | 52 (26, 18, 8) |

- *Of the 1,856 rows the relocation reads:* the 1,707 rows the project accepts plus its 149 mismatches.
- *What the extractor fix cleared:* 5 rows, all grade A. Four are quotes of the House bill whose gutter numbers cut hyphenated words
  ("ex- 11 cluding" hid the negation "excluding"; "agen- 3 cy"): Q5-R2-027, Q5-R2-030, Q5-R2-040, Q8-R1-067. One is Public Law 118-50's
  `<<NOTE: Investigations.>>` (Q5-R2-059).
- *What the superseded rows removed:* five rows. Three are the corrections below. Q3-I-041 and Q4-3-036 were already superseded by
  their -c1 rows, which stay on the list as noise.
- *Owners of the 52 rows:* R1 has 1 (W2-035, on a truncated Wayback copy of an SEC filing, S-22c2b98a07). R2 has 3, whose numbers are
  not in their own quotes by the strict check (Q2-1-039, Q3-D-032, Q8-R2-048). R3 has the other 48.

**R3's 48 rows, by reading:**

| class | rows | what it means |
|---|---|---|
| too thin, checked by hand | 15 | quotes evkit will not locate at all (fragments under 12 characters, number-only fragments); each found by hand and its numbers read against their table: all in the right column |
| extraction noise | 12 | a glyph, footnote mark, LaTeX or mojibake artefact, CSV cells, eCFR's split paragraph labels, or the source's own "..." read as an elision; numbers equal |
| wording slip | 8 | the quote leaves out or changes a word without an ellipsis (公开, 芯片, stock codes, "is", "van"/"in"); numbers and negations unchanged |
| negation outside the claim | 7 | the elided text holds a negation ("did not disclose the fin height", footer 不得转载), none of which qualifies what the quote claims |
| rendition difference | 4 | Federal Register quotes copied from its text edition ("Sec. 744.6"); the archived page prints "§ 744.6" |
| capture-time difference | 1 | Q8-R3-031: the Dutch page prints the access date, 21-10-2026 when read, 22-10-2026 in the archived copy |
| archive lacks the text | 1 | Q7-B-109: the archived yestrade.go.kr page is the empty HSK search form; the quote matched only the agent's excerpt |

## Real mismatches and corrections

Three real mismatches were found among R3's rows. None was a dropped negation that changes a claim, and no digit differed in a value.

| new row | corrects | grade | what was wrong | before | after |
|---|---|---|---|---|---|
| EVK33-001 | Q2-1-030 | A | **table rows swapped.** The slide's text layer lists the row labels in a different order from the numbers. Rendered (slide 19 of S-a1762906ea): ArF i dose sensitivity Metal-1 0.70, contact hole 0.94 nm/% (EUV 0.26, 0.21); exposure latitude Metal-1 12%, contact hole 10% (EUV 32, 47) | value text "dose sensitivity: contact hole 0.70 nm/%, Metal-1 0.94 nm/%"; quote stitched from fragments | "Metal-1 0.70 nm/%, contact hole 0.94 nm/%"; quote one verbatim text-layer passage. low 0.7, high 0.94 unchanged |
| EVK33-002 | Q2-1-031 | A | **table mapping left "unclear".** Rendered (slide 18): depth of focus ArF i Metal-1 ~100 nm, contact hole ~130 nm (EUV >300 both). The quote's "ArF i EUV" is not in the source ("ArF iEUV") | "DOF ~130 nm and ~100 nm for the two layers (mapping unclear)" | contact hole ~130, Metal-1 ~100; quote verbatim. low 100, high 130 unchanged |
| EVK33-003 | Q4-2-038 | C | **digits garbled in the quote.** It was copied from a spaced-out extraction: "RMB 52. 8 billion, up 1 7 6 %" | quote as above | "Capital expenditure was RMB52.8 billion, up 176% YoY. ... capital expenditure payments of RMB59.3 billion"; value 52.8 unchanged |

- **Both evkit and the project accept the new rows.** The project's quote check reads EVK33-001 and -002 as normalised and EVK33-003 as
  exact, and evkit's locator does the same.
- **No central moved.** No correction moved a central, let alone by more than 25%: no derivation reads these rows. There is nothing to
  note in the status.

**Kit DESIGN.md's "about 2 real" (a table quote keeping one of two columns, CDU 2.5 vs 2.0).** That is Q2-1-027. On rendering it is
right. The quote keeps the XT:1900i column (2.0, 5, 6) of a table whose XT:1700i column is 2.5, 6, 7, and the row is about the
XT:1900Gi. Not a mismatch.

## Not done, and for others

- **Q7-B-109 (grade C): not done.** Its archived copy is the empty yestrade.go.kr search form, so the quote cannot be checked against
  the archive. A browser-tier capture of the HSK search result for 8486402080 would be needed. That means typing into the site's search
  form, which evkit's capture does not do. https://www.yestrade.go.kr/hsk-control-search
- **Wording slips and rendition differences (12 rows): left as they are.** Their quotes are not word-for-word the archived text, but
  every number, label and negation is unchanged. The four Federal Register rows (grade A) quote the FR's own text edition. Superseding
  rows with the archived page's "§" would be cosmetic, so none were filed.
- **`census_rule apply` stops before it writes anything.** This was already so at 5a6fe2c and does not come from these rows: it reports
  "value corrections without a decision in validation/census/rule_phase8.yaml: t.apa_overlay: Q5-P11 (reads; its legal-ceiling basis
  assumed ECRA sec)". `census_rule check` passes ("the census rule holds"). The decision belongs to whoever owns phase 8b's Q8
  supersessions, not to this item.
- **The database was not rebuilt.** `pipeline.evidence.build_db`, which refreshes `evidence/parquet/`, was not run, to keep binary files
  out of a branch that is merged with others. Run it at merge.
- **Extractor scope.** The quote check's own extractor (pypdf, `pipeline.evidence.quote_check`) is unchanged. Its cached bill text still
  carries the gutter, which is why the relocation reads both texts.
