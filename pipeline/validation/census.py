"""The census of load-bearing evidence: every evidence row that feeds a parameter derivation is checked against its archived source
by an independent checker that did not extract it, under docs/validation/audit_protocol.md (the audit's verdicts: correct / minor error /
major error / unverifiable). Errors are corrected as superseding rows (pipeline.evidence.ingest); the error rate on these rows is
reported apart from the stratified audit of the rest (pipeline.validation.audit_sample).

Load-bearing: (1) every evidence id a derivation reads (evidence/tables/derivations.csv); (2) every proposal of the research
handoffs that proposes values (its own evidence row, evidence/proposals) and every claim a proposal cites, adopted or not, since the
adopted values rest on them; (3) the claims cited by the handoffs' keep rows. A superseded row is replaced by the row that
supersedes it.

- `select`: writes validation/census/rows.csv (the rows, why each is load-bearing, its batch);
- `batches --n N`: writes validation/census/batch_NN.csv, one per checker, grouped by source so that a checker reads each source
  once: each row with its claim, quote, locator, grade, source, the archived text the quote check read (build/source_text/) and, where
  the quote check found the quote, the passage around it (for the proposals: the handoff file and section);
- `score`: reads the checkers' validation/census/verdicts_NN.csv and writes validation/census/results.csv (error rates with Wilson
  95% intervals, overall and by kind of row);
- `corrections`: drafts validation/census/corrections_phase7.csv, one claims-template row (docs/templates/claims_template.csv) per
  verdict "minor error" or "major error": the original row restated (its current fields; a legacy row's as migrated from
  legacy_fields) with the checker's corrected_* fields applied, claim id `<old id>-c1` (or the next free suffix) superseding the old
  row, the checker's finding in verifier_notes. The hand review of every drafted row (validation/census/corrections_review.yaml) is
  applied on top: the corrections a checker gave only in prose, edits to the claim's wording, rows dropped and rows added so that
  alike cases are graded alike under the protocol (its `rule`). Unverifiable rows are not corrected. Also writes
  validation/census/corrections_index.csv (each correction's verdict, kinds and why). Ingest the file with pipeline.evidence.ingest
  (collection CEN7). An ingested correction keeps its id when the file is drafted again; `--topup` also writes the corrections not yet
  ingested (a top-up of the census) to validation/census/corrections_phase7_new.csv;
- `carry [--dry-run]`: carries the ingested corrections into the derivations that read the rows they supersede (see `carry`), adds
  to validation/census/parameter_effects.csv and lists each correction that bears on a handoff parameter as a question for the owner
  (docs/phase7/questions.yaml). Like pipeline.derivations.links it applies once: what is carried is not carried again;
- `questions`: writes the census questions alone, between their markers in docs/phase7/questions.yaml (the file's other entries
  kept).

Usage: python -m pipeline.validation.census select | batches --n 20 | score | corrections [--topup] | carry [--dry-run] | questions
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import re
from pathlib import Path

import pandas as pd
import yaml

from .audit_sample import wilson

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "census"
TABLES = ROOT / "evidence" / "tables"
CONTEXT = 700  # characters of archived text shown on each side of a found quote
REVIEW = OUT / "corrections_review.yaml"
TEMPLATE = [
    "claim_id",
    "quantity",
    "item",
    "value",
    "low",
    "high",
    "unit",
    "uncertainty_type",
    "as_of",
    "source_title",
    "url",
    "date",
    "page_or_figure",
    "quote",
    "quote_en",
    "source_type",
    "provenance",
    "grade",
    "derivation",
    "depends_on",
    "verifier_status",
    "verifier_notes",
    "supersedes",
    "notes",
]
# what a correction changed, by the fields it changed (value_text: a value written as text, kept in notes as the template's value
# is a number)
KINDS = {
    "value": ("value", "low", "high", "unit", "value_text", "quantity", "item", "uncertainty_type", "derivation", "depends_on"),
    "grade": ("grade",),
    "quote": ("quote", "quote_en"),
    "locator": ("page_or_figure",),
    "source description": ("source_title", "url", "date", "as_of", "source_type", "provenance"),
}
NUMERIC_TEXT = re.compile(r"^\s*-?[0-9.]+(\s*\|\s*-?[0-9.]*)*\s*$")
METHODS = "pipeline.derivations.methods:"
CLAIM_COLUMNS = ["low", "value", "high"]  # a claims-template row's range, as the derivation methods read it
VALUES = ["value_low", "value_central", "value_high"]
QUESTIONS = ROOT / "docs" / "phase7" / "questions.yaml"


def superseded_by(E: pd.DataFrame) -> dict[str, str]:
    """Old id -> the row that supersedes it (the latest)."""
    out: dict[str, str] = {}
    for r in E[E.origin == "ingested"].itertuples():
        s = json.loads(r.legacy_fields).get("supersedes", "")
        if s:
            out[s] = r.evidence_id
    return out


def select() -> pd.DataFrame:
    """The load-bearing evidence rows the census checks, with why each is load-bearing."""
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    have = set(E.evidence_id)
    sup = superseded_by(E)
    why: dict[str, set[str]] = {}

    def add(i: str, w: str) -> None:
        why.setdefault(sup.get(i) or i, set()).add(w)

    for r in pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False).itertuples():
        for i in (x for x in r.evidence_ids.split(";") if x):
            add(i, "read by a derivation")
    for f in sorted(glob.glob(str(ROOT / "evidence" / "proposals" / "Q*.yaml"))):
        for p in (yaml.safe_load(open(f)) or {}).get("proposals") or []:
            if p.get("kind") in ("existing", "new") and p.get("proposed"):
                add(p["id"], "a handoff proposal")
                for i in p.get("claims") or []:
                    add(i, "cited by a handoff proposal")
            elif p.get("kind") == "keep":
                for i in p.get("claims") or []:
                    add(i, "cited by a handoff keep row")
    rows = pd.DataFrame([dict(evidence_id=i, why="; ".join(sorted(w))) for i, w in sorted(why.items()) if i in have])
    OUT.mkdir(parents=True, exist_ok=True)
    # a re-selection after the rows were batched keeps each checked row's batch; new rows have none until `batches --new`
    old = OUT / "rows.csv"
    if old.exists() and "batch" in (prev := pd.read_csv(old, dtype=str, keep_default_na=False)).columns:
        rows = rows.merge(prev[["evidence_id", "batch"]], on="evidence_id", how="left").fillna({"batch": ""})
        # a row that corrects a checked row (the census's own corrections, collection CEN7; the audit's, AUD7) was made from that
        # row's verdict: it takes the checked row's batch and is not checked again
        corrects = {v: k for k, v in sup.items()}
        done = dict(zip(prev.evidence_id, prev.batch))
        for i, r in rows.iterrows():
            o = corrects.get(r.evidence_id)
            if r.batch == "" and o and done.get(o):
                rows.loc[i, "batch"] = done[o]
                rows.loc[i, "why"] = f"{r.why}; corrects {o}, checked in batch {done[o]}"
    rows.to_csv(OUT / "rows.csv", index=False)
    new_rows = int((rows.get("batch", pd.Series([""] * len(rows))) == "").sum())
    print(f"{len(rows)} load-bearing evidence rows ({new_rows} not yet in a batch) -> {(OUT / 'rows.csv').relative_to(ROOT)}")
    return rows


def _text_path(source_id: str) -> str:
    """The quote check's cached text of the source's archived copy (pipeline.evidence.quote_check: keyed by content), if extracted."""
    from pipeline.evidence.quote_check import cache_path

    man = ROOT / "raw" / "manifests" / "sources.csv"
    if "man" not in _MAN:
        _MAN["man"] = pd.read_csv(man, dtype=str, keep_default_na=False).set_index("source_id") if man.exists() else pd.DataFrame()
    A = _MAN["man"]
    ap = A.loc[source_id, "archive_path"] if source_id in A.index else ""
    p = ROOT / ap if ap else None
    if not (p and p.exists()) or not cache_path(p).exists():
        return ""
    return str(cache_path(p).relative_to(ROOT))


_MAN: dict = {}


def batches(n: int, new: bool = False) -> None:
    """Batches of the rows (`--new`: only the rows not yet in a batch, numbered after the existing batches)."""
    allrows = pd.read_csv(OUT / "rows.csv", dtype=str, keep_default_na=False)
    rows = allrows[allrows.batch == ""].drop(columns="batch") if new and "batch" in allrows.columns else allrows.drop(columns="batch", errors="ignore")
    first = int(pd.to_numeric(allrows.batch, errors="coerce").max()) if new and "batch" in allrows.columns else 0
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    S = pd.read_csv(TABLES / "sources.csv", dtype=str, keep_default_na=False).set_index("source_id")
    Q = pd.read_csv(ROOT / "build" / "quote_checks.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    rows = rows.join(E, on="evidence_id")
    rows["source_key"] = [s or t for s, t in zip(rows.source_id, rows.source_title)]
    # whole sources go to one batch, the largest first, each to the batch with the fewest rows so far
    sizes = rows.groupby("source_key").size().sort_values(ascending=False)
    load = [0] * n
    batch_of = {}
    for key, k in sizes.items():
        b = min(range(n), key=lambda i: load[i])
        batch_of[key] = b
        load[b] += int(k)
    rows["batch"] = [first + batch_of[k] + 1 for k in rows.source_key]
    excerpts: dict[str, str] = {}  # the saved research excerpts, as pipeline.evidence.quote_check finds them
    for p in (ROOT / "raw" / "legacy" / "research_excerpts").glob("**/*.txt"):
        excerpts.setdefault(p.stem, str(p.relative_to(ROOT)))
    out = []
    for r in rows.itertuples():
        archived, passage = _text_path(r.source_id) if r.source_id else "", ""
        q = Q.loc[r.evidence_id] if r.evidence_id in Q.index else None
        excerpt = excerpts.get(json.loads(r.legacy_fields).get("cand_id", "") or "", "")
        text = ";".join(x for x in (archived, excerpt) if x)
        # the quote check's offsets are in the text it matched: the saved excerpt, or the archived source's text
        basis = excerpt if (q is not None and q.text_basis == "research agent's saved excerpt") else (archived.split(";")[-1] if archived else "")
        if q is not None and q.char_start not in ("", "nan") and basis:
            try:
                t = Path(ROOT / basis).read_text(errors="replace")
                a, b = int(float(q.char_start)), int(float(q.char_end))
                passage = t[max(0, a - CONTEXT) : b + CONTEXT]
            except (OSError, ValueError):
                passage = ""
        src = S.loc[r.source_id] if r.source_id in S.index else None
        out.append(
            dict(
                batch=r.batch,
                evidence_id=r.evidence_id,
                why=r.why,
                collection=r.collection,
                item=r.item,
                quantity=r.quantity,
                value_text=r.value_text,
                low=r.low,
                value=r.value,
                high=r.high,
                unit_text=r.unit_text,
                as_of=r.as_of,
                quote=r.quote,
                quote_en=r.quote_en,
                locator=r.locator,
                grade=r.grade,
                derivation=r.derivation,
                depends_on=r.depends_on,
                source_id=r.source_id,
                source_title=r.source_title,
                url=r.url,
                archived_dir=(
                    f"raw/sources/{r.source_id}"
                    if r.source_id and (ROOT / "raw" / "sources" / r.source_id).is_dir()
                    else (src.local_path if src is not None else "")
                ),
                archived_text=text,
                quote_check=(q.status if q is not None else ""),
                text_basis=(q.text_basis if q is not None else ""),
                passage_around_quote=passage,
            )
        )
    B = pd.DataFrame(out)
    for b, g in B.groupby("batch"):
        g.drop(columns="batch").to_csv(OUT / f"batch_{int(b):02d}.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    done = (
        allrows[allrows.batch != ""][["evidence_id", "why", "batch"]]
        if new and "batch" in allrows.columns
        else allrows.iloc[0:0][["evidence_id", "why"]].assign(batch="")
    )
    pd.concat([done, rows[["evidence_id", "why", "batch"]]]).to_csv(OUT / "rows.csv", index=False)
    print(f"{len(B)} rows in {B.batch.nunique()} batches: " + ", ".join(f"{b}: {k}" for b, k in B.groupby("batch").size().items()))


def score() -> pd.DataFrame:
    """Error rates of the checked rows from the verdicts."""
    rows = pd.read_csv(OUT / "rows.csv", dtype=str, keep_default_na=False)
    # each row as its checker was given it (why it was load-bearing then, its batch): a row checked and corrected since is no longer
    # in rows.csv (its correcting row is), but its check counts
    given = pd.concat(
        [
            pd.read_csv(f, dtype=str, keep_default_na=False, usecols=["evidence_id", "why"]).assign(batch=int(Path(f).stem.split("_")[1]))
            for f in sorted(glob.glob(str(OUT / "batch_*.csv")))
        ],
        ignore_index=True,
    ).drop_duplicates("evidence_id")
    V = verdicts().merge(given, on="evidence_id", how="left").fillna({"why": "", "batch": 0})
    missing = sorted(set(rows[~rows.why.str.contains("corrects ")].evidence_id) - set(V.evidence_id))
    kinds = {
        "all load-bearing rows": V,
        "the rows step B made load-bearing (the top-up, batches 21-25)": V[V.batch.astype(int) > 20],
        "first pass: the handoffs' proposals and the claims they cite": V[(V.batch.astype(int) <= 20) & V.why.str.contains("a handoff proposal")],
        "first pass: read by a derivation (and not a proposal's)": V[
            (V.batch.astype(int) <= 20) & V.why.str.contains("read by a derivation") & ~V.why.str.contains("a handoff proposal")
        ],
        "first pass: cited by the handoffs' keep rows only": V[
            (V.batch.astype(int) <= 20) & ~V.why.str.contains("read by a derivation") & ~V.why.str.contains("a handoff proposal")
        ],
    }
    out = []
    for name, g in kinds.items():
        ver = g[g.verdict != "unverifiable"]
        k_any, k_major = int(ver.verdict.isin(["minor error", "major error"]).sum()), int((ver.verdict == "major error").sum())
        lo, hi = wilson(k_any, len(ver))
        mlo, mhi = wilson(k_major, len(ver))
        out.append(
            dict(
                rows=name,
                checked=len(g),
                verifiable=len(ver),
                unverifiable=int((g.verdict == "unverifiable").sum()),
                errors=k_any,
                major=k_major,
                error_rate=k_any / len(ver) if len(ver) else float("nan"),
                error_low=lo,
                error_high=hi,
                major_rate=k_major / len(ver) if len(ver) else float("nan"),
                major_low=mlo,
                major_high=mhi,
            )
        )
    R = pd.DataFrame(out)
    R.to_csv(OUT / "results.csv", index=False)
    print(R.to_string(index=False, float_format="{:.3f}".format))
    if missing:
        print(f"{len(missing)} load-bearing rows have no verdict yet: {missing[:10]}")
    return R


def verdicts() -> pd.DataFrame:
    """All census verdict files in one table."""
    return pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in sorted(glob.glob(str(OUT / "verdicts_*.csv")))], ignore_index=True)


def _g(x: str) -> str:
    """A number as the claims template writes it (:g); the evidence table's numbers read as text ('12.0')."""
    return "" if x in ("", None) else f"{float(x):g}"


def _number(x: str) -> str | None:
    """A corrected_* cell as a number (:g), or None when the checker wrote prose."""
    try:
        return f"{float(x):g}" if x.strip() else None
    except ValueError:
        return None


def value_text(e: pd.Series) -> str:
    """The row's value as written when it is text (a number or a plain range is in value / low / high instead)."""
    return e.value_text if e.value_text and not NUMERIC_TEXT.match(e.value_text) else ""


def restate(e: pd.Series) -> dict[str, str]:
    """An evidence row in the claims template: its current fields (a legacy row's as migrated from its legacy_fields)."""
    leg = json.loads(e.legacy_fields)
    return dict(
        claim_id="",
        quantity=e.quantity,
        item=e["item"],
        value=_g(e.value),
        low=_g(e.low),
        high=_g(e.high),
        unit=e.unit_text,
        uncertainty_type=e.uncertainty_type,
        as_of=e.as_of,
        source_title=e.source_title,
        url=e.url,
        date=str(leg.get("date", "")) if e.origin in ("research claim", "ingested") else "",
        page_or_figure=e.locator,
        quote=e.quote,
        quote_en=e.quote_en,
        source_type=e.source_type,
        provenance=e.provenance,
        grade=e.grade,
        derivation=e.derivation,
        depends_on=e.depends_on,
        verifier_status="corrected",
        verifier_notes="",
        supersedes=str(e.name),
        notes="",
    )


def _short(x: str) -> str:
    return "''" if x == "" else (x if len(x) <= 40 else x[:37] + "...")


def describe(old: dict[str, str], new: dict[str, str]) -> tuple[list[str], list[str]]:
    """What a correction changed, as text and as kinds."""
    changes, kinds = [], []
    for f in ("value", "low", "high", "unit", "uncertainty_type", "grade", "as_of", "date", "page_or_figure"):
        if old[f] != new[f]:
            changes.append(f"{f} {_short(old[f])} -> {_short(new[f])}")
    for f in ("value_text", "quantity", "item", "derivation", "depends_on", "quote", "quote_en", "source_title", "url", "source_type", "provenance"):
        if old.get(f, "") != new.get(f, ""):
            changes.append(f"{f.replace('_', ' ')} corrected")
    for k, fs in KINDS.items():
        if any(old.get(f, "") != new.get(f, "") for f in fs):
            kinds.append(k)
    return changes, kinds


def corrections(new_only: bool = False) -> pd.DataFrame:
    """The corrections the verdicts call for, as new evidence rows."""
    V = verdicts()
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    doc = yaml.safe_load(REVIEW.read_text()) or {}
    review: dict[str, dict] = doc.get("rows") or {}
    unknown = sorted(set(review) - set(V.evidence_id))
    if unknown:
        raise SystemExit(f"{REVIEW.name} names rows with no verdict: {unknown}")
    have = set(E.index)
    done = {json.loads(lf)["supersedes"]: i for i, lf in zip(E.index[E.collection == "CEN7"], E.legacy_fields[E.collection == "CEN7"])}
    out, index, problems = [], [], []
    for v in V.itertuples():
        r = review.get(v.evidence_id) or {}
        error = v.verdict in ("minor error", "major error")
        if r.get("drop"):
            index.append(dict(evidence_id=v.evidence_id, claim_id="", verdict=v.verdict, decision="not corrected", kinds="", why=r["drop"]))
            continue
        if not (error or r.get("add")):
            continue
        e = E.loc[v.evidence_id]
        old = dict(restate(e), value_text=value_text(e))
        new = dict(old)
        prose = []
        for f in ("value", "low", "high"):
            x = getattr(v, "corrected_" + f)
            if x and _number(x) is not None:
                new[f] = _number(x) or ""
            elif x:
                prose.append(f)  # given in prose: the review settles it
        for f, col in (("unit", "corrected_unit"), ("quote", "corrected_quote"), ("page_or_figure", "corrected_locator"), ("grade", "corrected_grade")):
            if getattr(v, col):
                new[f] = getattr(v, col).strip()
        if "value" in prose and "value" in (r.get("accept") or []):
            new["value_text"] = v.corrected_value.strip()  # the checker's corrected value, written as text, accepted as it is
            prose.remove("value")
        edits = r.get("set") or {}
        for f, x in edits.items():
            if f not in new:
                problems.append(f"{v.evidence_id}: the review sets an unknown field {f!r}")
            new[f] = "" if x is None else str(x)
        for f, pairs in (r.get("replace") or {}).items():  # an edit inside a long field: the old text must be there
            for a, b in pairs:
                if a not in new.get(f, ""):
                    problems.append(f"{v.evidence_id}: {f!r} does not contain {a!r}")
                new[f] = new.get(f, "").replace(a, b)
        unsettled = [f for f in prose if f not in edits and not (f == "value" and "value_text" in edits)]
        if unsettled:
            problems.append(
                f"{v.evidence_id}: corrected {unsettled} given in prose ({[getattr(v, 'corrected_' + f) for f in unsettled]}); the review must settle them"
            )
        k = 1
        while f"{v.evidence_id}-c{k}" in have:
            k += 1
        new["claim_id"] = done.get(v.evidence_id) or f"{v.evidence_id}-c{k}"  # an ingested correction keeps its id
        changes, kinds = describe(old, new)
        if not changes:
            problems.append(f"{v.evidence_id}: the correction changes nothing (finding only in prose: {v.finding[:160]})")
        if error:
            notes_v = f"Census C.1 ({v.verdict}, {v.checker}): {v.finding} Checked: {v.what_was_checked}"
        else:
            notes_v = f"Census C.1, consistency review (the checker's verdict was {v.verdict}; {v.checker}): {r['add']} Checker's finding: {v.finding}"
        if r.get("note"):
            notes_v += f" Review: {r['note']}"
        new["verifier_notes"] = notes_v
        parts = [f"Corrects {v.evidence_id}: " + "; ".join(changes) + "."]
        if new["value_text"] and new["value_text"] != old["value_text"]:
            parts.append(
                f"Value as written in {v.evidence_id}: '{old['value_text']}'. Corrected value: '{new['value_text']}'."
                if old["value_text"]
                else f"Corrected value: '{new['value_text']}'."
            )
        elif new["value_text"]:
            parts.append(f"Value as written (text, so not in value): '{new['value_text']}'.")
        if r.get("notes"):
            parts.append(r["notes"])
        if e.notes:
            parts.append(f"Notes of {v.evidence_id}: {e.notes}")
        new["notes"] = " ".join(parts)
        out.append({c: new[c] for c in TEMPLATE})
        index.append(
            dict(
                evidence_id=v.evidence_id,
                claim_id=new["claim_id"],
                verdict=v.verdict,
                decision="corrected" if error else "corrected (consistency)",
                kinds="; ".join(kinds),
                why="" if error else r["add"],
            )
        )
    C = pd.DataFrame(out, columns=TEMPLATE)
    X = pd.DataFrame(index)
    if problems:  # an unreviewed draft goes to build/, never where the ingest reads it
        (ROOT / "build" / "census").mkdir(parents=True, exist_ok=True)
        C.to_csv(ROOT / "build" / "census" / "corrections_draft.csv", index=False)
        raise SystemExit(f"{len(problems)} rows need review (draft in build/census/corrections_draft.csv):\n" + "\n".join(problems))
    C.to_csv(OUT / "corrections_phase7.csv", index=False)
    X.to_csv(OUT / "corrections_index.csv", index=False)
    if new_only:  # a top-up: only the corrections not yet ingested, for the ingest
        N = C[~C.claim_id.isin(have)]
        N.to_csv(OUT / "corrections_phase7_new.csv", index=False)
        print(f"{len(N)} corrections not yet ingested -> {(OUT / 'corrections_phase7_new.csv').relative_to(ROOT)}")
    done = X[X.decision != "not corrected"]
    print(
        f"{len(C)} corrections -> {(OUT / 'corrections_phase7.csv').relative_to(ROOT)}; "
        f"{int((X.decision == 'not corrected').sum())} error verdicts not corrected"
    )
    print(done.groupby(["decision", "verdict"]).size().to_string())
    print(pd.Series([k for ks in done.kinds for k in ks.split("; ") if k]).value_counts().to_string())
    return C


def supersession(E: pd.DataFrame) -> dict[str, str]:
    """Old evidence id -> the census row (collection CEN7) that corrects it."""
    return {json.loads(r.legacy_fields)["supersedes"]: r.evidence_id for r in E[E.collection == "CEN7"].itertuples()}


def handoff_params() -> set[str]:
    """The research handoffs' parameters: every param of evidence/tables/proposals.csv (any status) and every row a research block's
    change lists in configs/phase7_changes.yaml. The census leaves their derivations to the blocks (the owner's decision 10 adopts the
    handoffs as written) and lists each correction that bears on one as a question for the owner."""
    out = set(pd.read_csv(TABLES / "proposals.csv", dtype=str, keep_default_na=False).param)
    doc = yaml.safe_load((ROOT / "configs" / "phase7_changes.yaml").read_text()) or {}
    for k, rows in (doc.get("changes") or {}).items():
        if re.match(r"^Q\d", str(k)):
            out |= set(rows or [])
    return out


def _nums(vals: tuple | list) -> tuple[float | None, ...]:
    return tuple(None if x in ("", None) else float(x) for x in vals)


def _same(a: tuple[float | None, ...], b: tuple[float | None, ...]) -> bool:
    return len(a) == len(b) and all((x is None and y is None) or (x is not None and y is not None and abs(x - y) < 1e-12) for x, y in zip(a, b))


def _txt(vals: tuple | list) -> str:
    return "|".join("" if x in ("", None) else str(x) for x in vals)


def _g_or(x: float | None, default: str) -> str:
    return default if x is None else f"{x:g}"


def _changes(E: pd.DataFrame, new: str) -> str:
    """The correcting row's own summary of what it changed (its notes say 'Corrects <id>: ...', after the ingest's 'supersedes <id>.')."""
    m = re.search(r"Corrects [^:]+: (.*?)\.(?: |$)", E.loc[new, "notes"])
    return m.group(1) if m else "see its notes"


def carry(dry_run: bool = False) -> pd.DataFrame:
    """Carry the census corrections (collection CEN7) into the derivations that read the rows they supersede.
    A handoff parameter's derivation is left as it is (handoff_params). Every other derivation is pointed at the correcting row:
    - its values stay the same (a grade, a quote, a locator, wording): the parameter's grade follows the new row; a sourcing row read
      by adopt_range or table_columns becomes a claims-template row read by adopt_claim, its strings kept by `display` (table_value
      reads the template's column: value for central);
    - the values change in the row the parameter's values are computed from: the range rule (CONVENTIONS.md, section 2). A correction
      that widens the evidence carries into the parameter, and so does one that narrows the evidence or moves its central on grade
      A/B evidence; otherwise the parameter keeps its values and its derivation becomes a judgement informed by the corrected row,
      saying why, with the before-range in the parameter's note. A widened range (bounding) keeps its ends while it contains the
      corrected evidence and is widened to contain it otherwise. A judgement's values never follow its evidence.
    Each change of values, and each judgement it leads to, needs its `why` in corrections_review.yaml (`parameters`); every other
    parameter is checked to keep its values. A computed derivation reads each number from the row that supersedes its input, or,
    where that row does not write it (the other column of a split row), from the row the review names (`parameters: <pid>: inputs`).
    Writes evidence/tables/derivations.csv and parameter_rows.csv (notes), validation/census/parameter_effects.csv (a link recorded
    before is updated where it stands), and the census questions of docs/phase7/questions.yaml."""
    from pipeline.derivations.generate import evaluate, load
    from pipeline.derivations.grades import grade_of
    from pipeline.derivations.methods import _states, call

    rows, der, ctx = load()
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    sup = supersession(E)
    E = E.set_index("evidence_id")
    hand = handoff_params()
    why: dict[str, dict] = (yaml.safe_load(REVIEW.read_text()) or {}).get("parameters") or {}
    names = dict(zip(rows.param_id, rows.name))
    meta = rows.set_index("param_id")
    before = evaluate(rows, der, ctx).set_index("param_id")
    D = der.set_index("param_id")
    if not any(i in sup for pid, ids in D.evidence_ids.items() if not (names[pid] in hand or pid in hand) for i in ids.split(";")):
        raise SystemExit("nothing to carry: no derivation but the handoff parameters' reads a row the census corrected (already carried)")
    egrades = {k: v["grade"] for k, v in ctx.evidence.items()}
    effects: list[dict] = []
    notes: dict[str, str] = {}
    planned: dict[str, tuple[str, str, str]] = {}
    for pid, d in der.set_index("param_id").iterrows():
        ids = [i for i in d.evidence_ids.split(";") if i]
        hit = [i for i in ids if i in sup]
        if not hit:
            continue
        old_vals = tuple(str(x) for x in before.loc[pid, VALUES])
        fn = d.function.split(":")[-1]
        base = dict(param=pid, function_before=fn, old_values=_txt(old_vals))
        if names[pid] in hand or pid in hand:
            for i in hit:
                effects.append(
                    dict(
                        base,
                        evidence_id=i,
                        superseded_by=sup[i],
                        function_after=fn,
                        action="unchanged: a handoff parameter (a question for Quinn)",
                        why="The derivation is left to the research block (Quinn's decision 10 adopts the handoffs as "
                        "written); the correction is listed in docs/phase7/questions.yaml.",
                    )
                )
            continue
        first, args = ids[0], (json.loads(d.args) if d.args else {})
        new_first = ctx.fields(sup[first]) if first in sup else {}
        ev_new = _nums([new_first.get(c, "") for c in CLAIM_COLUMNS]) if new_first else ()
        action, text, kept = "repointed: values unchanged", "", False
        extra: list[str] = []
        if fn == "judgement":
            action = "repointed: a judgement, whose values do not follow its evidence"
        elif fn in ("adopt_range", "table_columns") and first in sup:
            reads = _nums(old_vals)
            if _same(ev_new, reads):
                disp = list(old_vals) if [x if x == "" else f"{float(x):g}" for x in old_vals] != list(old_vals) else None
                D.loc[pid, ["function", "args"]] = [METHODS + "adopt_claim", json.dumps({"display": disp} if disp else {})]
                action = "repointed: values unchanged (adopt_claim on the claims-template row)"
            else:
                lo, c, hi = ev_new
                olo, oc, ohi = reads
                widens = (lo is None or (olo is not None and lo <= olo)) and (hi is None or (ohi is not None and hi >= ohi)) and _same((c,), (oc,))
                g = egrades[sup[first]]
                if widens or g in ("A", "B"):
                    D.loc[pid, ["function", "args"]] = [METHODS + "adopt_claim", json.dumps({})]
                    planned[pid] = (_g_or(lo, ""), _g_or(c, ""), _g_or(hi, ""))
                    action = (
                        "carried: the correction widens the evidence"
                        if widens
                        else f"carried: the correction narrows or moves the evidence on grade {g} evidence"
                    )
                else:
                    D.loc[pid, ["method", "function", "args"]] = [
                        "judgement",
                        METHODS + "judgement",
                        json.dumps({"value_low": old_vals[0], "value_central": old_vals[1], "value_high": old_vals[2]}),
                    ]
                    action = (
                        f"kept by the range rule: the correction narrows or moves the evidence on grade {g} evidence; "
                        "the derivation becomes a judgement informed by the corrected row"
                    )
                    kept = True
                if pid not in why:
                    raise SystemExit(f"{pid}: {action}; corrections_review.yaml `parameters` must say why")
        elif fn == "widened_range" and first in sup:
            lo, c, hi = ev_new
            a = dict(args, columns=CLAIM_COLUMNS)
            olo, ohi = _nums([a["value_low"], a["value_high"]])
            if (lo is not None and olo is not None and lo < olo) or (hi is not None and ohi is not None and hi > ohi):
                a["value_low"] = _g_or(min(lo, olo) if lo is not None and olo is not None else None, a["value_low"])
                a["value_high"] = _g_or(max(hi, ohi) if hi is not None and ohi is not None else None, a["value_high"])
                planned[pid] = (a["value_low"], a["value_central"], a["value_high"])
                action = "carried: the corrected evidence reaches outside the widened range, which is widened to contain it"
                if pid not in why:
                    raise SystemExit(f"{pid}: {action}; corrections_review.yaml `parameters` must say why")
            else:
                action = "repointed: the widened range still contains the corrected evidence; values unchanged"
            D.loc[pid, "args"] = json.dumps(a)
        elif fn == "complement_reversed" and first in sup:
            D.loc[pid, "args"] = json.dumps(dict(args, columns=CLAIM_COLUMNS))
            action = "repointed: the complement of the corrected row; values unchanged"
        elif fn == "table_value" and first in sup:  # one column of a sourcing row: the template's low / value / high
            col = dict(zip(("low", "central", "high"), CLAIM_COLUMNS)).get(args.get("column", ""))
            if col is None:
                raise SystemExit(f"{pid}: table_value reads the column {args.get('column')!r}, which a claims-template row has not")
            a = dict(args, column=col)
            if _same(_nums([new_first.get(col, "")]), _nums([ctx.fields(first).get(args["column"], "")])):
                action = "repointed: values unchanged (table_value on the claims-template row)"
            else:  # a fixed value that moves: the range rule, as for a central
                g = egrades[sup[first]]
                if g in ("A", "B"):
                    planned[pid] = call(METHODS + "table_value", ctx, [sup[first]], json.dumps(a))
                    action = f"carried: the correction moves the value on grade {g} evidence"
                else:
                    D.loc[pid, ["method", "function"]] = ["judgement", METHODS + "judgement"]
                    a = {"value_low": old_vals[0], "value_central": old_vals[1], "value_high": old_vals[2]}
                    action = (
                        f"kept by the range rule: the correction moves the value on grade {g} evidence; "
                        "the derivation becomes a judgement informed by the corrected row"
                    )
                    kept = True
                if pid not in why:
                    raise SystemExit(f"{pid}: {action}; corrections_review.yaml `parameters` must say why")
            D.loc[pid, "args"] = json.dumps(a)
        elif fn in ("adopt_values", "covers_evidence"):  # the numbers each row states, checked against it
            key = "from" if fn == "adopt_values" else "covers"
            stated = dict(args.get(key) or {})
            for i in [i for i in hit if i in stated]:
                lost = [x for x in stated[i] if not _states(ctx, sup[i], x)]
                if lost:
                    raise SystemExit(f"{pid}: {sup[i]} no longer states {lost}, which the derivation checks; decide in corrections_review.yaml `parameters`")
                stated[sup[i]] = stated.pop(i)
            D.loc[pid, "args"] = json.dumps(dict(args, **{key: stated}))
            action = "repointed: the correcting row states the numbers the derivation checks; values unchanged"
        elif fn == "computed":  # formulas over the numbers rows write: the inputs follow
            # an input whose correcting row does not write its number (a split row's other column) is read from the row the review
            # names (`parameters: <pid>: inputs: {name: evidence id}`), which the derivation then cites as well
            over = (why.get(pid) or {}).get("inputs") or {}
            inputs = {name: [over.get(name) or sup.get(eid, eid), x] for name, (eid, x) in (args.get("inputs") or {}).items()}
            extra = [i for i in over.values() if i not in ids]
            D.loc[pid, "args"] = json.dumps(dict(args, inputs=inputs))
            action = (
                "repointed: the correcting row writes the numbers the formula reads; values unchanged"
                if not over
                else "repointed: the formula reads each number from a row that writes it (the review names those the correcting row does not); values unchanged"
            )
        elif fn not in ("adopt_range", "table_columns", "widened_range", "complement_reversed", "table_value"):
            raise SystemExit(f"{pid}: no rule for the function {fn}")
        D.loc[pid, "evidence_ids"] = ";".join(dict.fromkeys([sup.get(i, i) for i in ids] + extra))
        if fn not in ("copy_parameter", "calendar_shift"):  # each changed derivation computes, or the reason is said here
            try:
                call(str(D.loc[pid, "function"]), ctx, [i for i in str(D.loc[pid, "evidence_ids"]).split(";") if i], str(D.loc[pid, "args"]))
            except (KeyError, ValueError) as err:
                raise SystemExit(
                    f"{pid}: the repointed derivation does not compute ({err}); decide in corrections_review.yaml (for a computed input: `parameters: <pid>: inputs`)"
                ) from err
        summary = "; ".join(f"{sup[i]}, which supersedes {i} ({_changes(E, sup[i])})" for i in hit)
        text = (why.get(pid) or {}).get("why", "")
        if kept:
            D.loc[pid, "reason"] = f"{text} Census C.1 (phase 7): reads {summary}. Before C.1: {d.reason}"
        else:
            D.loc[pid, "reason"] = d.reason + f" Census C.1 (phase 7): reads {summary}" + (f". {text}" if text else "; values unchanged.")
        if (why.get(pid) or {}).get("note"):
            notes[pid] = why[pid]["note"]
        for i in hit:
            effects.append(dict(base, evidence_id=i, superseded_by=sup[i], function_after=str(D.loc[pid, "function"]).split(":")[-1], action=action, why=text))
    after = evaluate(rows, D.reset_index(), ctx).set_index("param_id")
    for pid in after.index:
        a_vals = tuple(str(x) for x in after.loc[pid, VALUES])
        if pid in planned:
            if not _same(_nums(a_vals), _nums(planned[pid])):
                raise SystemExit(f"{pid}: carried to {a_vals}, planned {planned[pid]}")
        elif a_vals != tuple(str(x) for x in before.loc[pid, VALUES]):
            raise SystemExit(f"{pid}: values changed without a decision: {tuple(before.loc[pid, VALUES])} -> {a_vals}")
    earlier = (
        pd.read_csv(OUT / "parameter_effects.csv", dtype=str, keep_default_na=False)
        if (OUT / "parameter_effects.csv").exists()
        else pd.DataFrame(columns=["param", "evidence_id"])
    )  # a later top-up adds to the effects already recorded
    unused = sorted(set(why) - {e["param"] for e in effects} - set(earlier.param))
    if unused:
        raise SystemExit(f"corrections_review.yaml `parameters` names parameters no correction reaches: {unused}")
    for pid, n in notes.items():
        if n not in str(meta.loc[pid, "note"]):  # a second run (after a merge) does not write the note twice
            meta.loc[pid, "note"] = (str(meta.loc[pid, "note"]) + " " + n).strip()
    dbefore = der.set_index("param_id")
    for e in effects:
        pid = e["param"]
        e["new_values"] = _txt(tuple(str(x) for x in after.loc[pid, VALUES]))
        e["grade_before"] = grade_of(
            dbefore.loc[pid, "method"], dbefore.loc[pid, "evidence_ids"], egrades, rows.set_index("param_id").loc[pid, "note"], dbefore.loc[pid].get("args", "")
        )
        e["grade_after"] = grade_of(D.loc[pid, "method"], D.loc[pid, "evidence_ids"], egrades, meta.loc[pid, "note"], D.loc[pid].get("args", ""))
    X = pd.DataFrame(
        effects,
        columns=[
            "param",
            "evidence_id",
            "superseded_by",
            "function_before",
            "function_after",
            "old_values",
            "new_values",
            "grade_before",
            "grade_after",
            "action",
            "why",
        ],
    )
    print(X.groupby("action").size().to_string())
    changed = X[X.old_values != X.new_values].drop_duplicates("param")
    print(f"{X.param.nunique()} parameters reached; values changed: " + "; ".join(f"{r.param} {r.old_values} -> {r.new_values}" for r in changed.itertuples()))
    if dry_run:
        return X
    D.reset_index().to_csv(TABLES / "derivations.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    meta.reset_index().to_csv(TABLES / "parameter_rows.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    # a link recorded before is updated where it stands (a handoff parameter's, met again on every run); new links are appended
    now = {f"{r['param']}|{r['evidence_id']}": r for r in X.to_dict("records")}
    keys = list(earlier.param + "|" + earlier.evidence_id)
    kept_rows = [now.get(k, row) for k, row in zip(keys, earlier.to_dict("records"))]
    pd.DataFrame(kept_rows + [r for k, r in now.items() if k not in set(keys)], columns=X.columns).to_csv(OUT / "parameter_effects.csv", index=False)
    questions(E, sup, hand, names)
    return X


def questions(E: pd.DataFrame, sup: dict[str, str], hand: set[str], names: dict[str, str]) -> list[dict]:
    """Each census correction that bears on a handoff parameter (a proposal cites the corrected claim, or the parameter's derivation
    reads it) as a question for the owner: docs/phase7/questions.yaml, a list `questions` of {title, text}. Other entries are kept."""
    P = pd.read_csv(TABLES / "proposals.csv", dtype=str, keep_default_na=False)
    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False)
    V = verdicts().set_index("evidence_id")
    X = pd.read_csv(OUT / "corrections_index.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    found: list[tuple[int, str, dict[str, str]]] = []
    order = {"value": 0, "grade": 1}
    cited = [set(s.split(";")) for s in P.evidence_ids]
    for old, new in sup.items():
        props = P[[old in c for c in cited]]
        ders = sorted(pid for pid, ids in zip(D.param_id, D.evidence_ids) if old in ids.split(";") and (names[pid] in hand or pid in hand))
        if props.empty and not ders:
            continue
        kinds = X.loc[old, "kinds"]
        v = V.loc[old]
        bears = []
        for p in props.itertuples():
            vals = (
                f"proposed {p.proposed_low}|{p.proposed_central}|{p.proposed_high}"
                if (p.proposed_low or p.proposed_central or p.proposed_high)
                else "no values proposed"
            )
            if p.status == "adopted":
                vals += f", adopted {p.adopted_low}|{p.adopted_central}|{p.adopted_high}"
            bears.append(f"{p.param} ({p.proposal_id}, {p.kind}, {p.status}; {vals})")
        bears += [f"{pid} (its derivation reads {old})" for pid in ders if not any(pid == p or names[pid] == p for p in props.param)]
        g_old, g_new = E.loc[old, "grade"], E.loc[new, "grade"]
        if "value" in kinds:
            what = f"The correction changes what the claim states ({_changes(E, new)})."
        elif "grade" in kinds:
            what = f"The correction changes the claim's grade ({g_old} -> {g_new}), not its values."
        else:
            what = (
                "The correction is to the claim's quote, locator or source description only; its values are unchanged, so it "
                "gives no reason by itself to change the parameter."
            )
        verdict = v.verdict if old in V.index else ""
        source = "the C.1 consistency review" if X.loc[old, "decision"].endswith("(consistency)") else f"the census ({verdict})"
        found.append(
            (
                order.get(next((k for k in order if k in kinds), ""), 2),
                old,
                dict(
                    title=f"C.1: {old} corrected by {source} ({kinds}); bears on {', '.join(sorted(set(props.param) | set(ders)))}",
                    text=(
                        f"{what} Finding: {v.finding} Correction: {new}. It bears on: {'; '.join(bears)}. The handoff's values are kept "
                        "(Quinn's decision 10 adopts the handoffs as written) and C.1 leaves the derivation to the block. Should the "
                        "parameter change in the light of the correction?"
                    ),
                ),
            )
        )
    asked = (yaml.safe_load(REVIEW.read_text()) or {}).get("parameters") or {}  # the range rule's own calls, asked first
    out = [dict(title=f"C.1: {pid} {p['question']['title']}", text=p["question"]["text"]) for pid, p in asked.items() if p.get("question")]
    out += [q for _, _, q in sorted(found, key=lambda t: (t[0], t[1]))]
    # the census block of the list, between markers, so that the file's other questions stay as they are written
    begin, end = "  # BEGIN C.1 (python -m pipeline.validation.census questions: each census correction that bears on a handoff parameter)", "  # END C.1"
    block = "\n".join([begin] + ["  " + line for line in yaml.safe_dump(out, sort_keys=False, allow_unicode=True, width=120).splitlines()] + [end]) + "\n"
    if QUESTIONS.exists():
        text = QUESTIONS.read_text()
        if begin in text:
            text = text[: text.index(begin)] + block + text[text.index(end) + len(end) + 1 :]
        else:
            text = text.rstrip("\n") + "\n" + block
    else:
        text = "# Questions for Quinn from phase 7: a list `questions` of {title, text}.\nquestions:\n" + block
    doc = yaml.safe_load(text)
    if not isinstance(doc, dict) or sum(str(q.get("title", "")).startswith("C.1:") for q in doc.get("questions") or []) != len(out):
        raise SystemExit(f"{QUESTIONS.name}: the C.1 block does not read back as {len(out)} questions")
    QUESTIONS.parent.mkdir(parents=True, exist_ok=True)
    QUESTIONS.write_text(text)
    print(f"{len(out)} C.1 questions -> {QUESTIONS}")
    return out


def write_questions() -> list[dict]:
    """The census questions alone (e.g. after merging another docs/phase7/questions.yaml): from the census rows and the derivations."""
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    rows = pd.read_csv(TABLES / "parameter_rows.csv", dtype=str, keep_default_na=False)
    return questions(E.set_index("evidence_id"), supersession(E), handoff_params(), dict(zip(rows.param_id, rows.name)))


def main() -> None:
    """Command line: the census steps (select, batches, score, corrections, carry, questions)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["select", "batches", "score", "corrections", "carry", "questions"])
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--new", action="store_true", help="batches: only the rows not yet in a batch (a top-up after step B)")
    ap.add_argument("--dry-run", action="store_true", help="carry: print what would change, write nothing")
    ap.add_argument("--topup", action="store_true", help="corrections: also write the corrections not yet ingested (a top-up) apart")
    a = ap.parse_args()
    {
        "select": select,
        "batches": lambda: batches(a.n, a.new),
        "score": score,
        "corrections": lambda: corrections(a.topup),
        "carry": lambda: carry(a.dry_run),
        "questions": write_questions,
    }[a.cmd]()


if __name__ == "__main__":
    main()
