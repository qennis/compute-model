"""A parameter's evidence grade, read from its derivation.

The derivation generator writes it for every parameter to evidence/tables/parameter_grades.csv, which the model's range audit
(RANGE_AUDIT.csv, the width rule) and its sensitivity steps (narrow_next.csv) read; the parameters table and the documents
built from the database (gap list, model card, assumption register) carry the same value.

- A transformation or a bounding is as good as the weakest evidence row it computes from (with no graded evidence: the weakest
  grade its note states, else none).
- A definitional constant is A.
- A value that is not computed from evidence (a judgement, a scenario definition) is C at best: its best evidence grade capped at
  C, "none" when no graded evidence informed it. A grade its note states can only lower it (FIX-007: notes state the grade of the
  sources they cite, e.g. "B17, grade A", which is not the grade of the judgement): it never lifts a row above its evidence
  (D-HC-65, D283). A row with no graded evidence whose note states D is D (the author's mark of a weak judgement); a stated A-C
  leaves it none.
- A grade cap (D-HC-26): a derivation's args may carry "grade_cap": {"grade": "A"-"D", "reason": "..."}, applied
  after the rules above. It can only lower the grade (the weaker of the two is kept), and its reason is mandatory and written beside
  the grade in parameter_grades.csv (grade_cap_reason). It is the device for a computed row whose evidence is better graded than its
  reading of the quantity (records of proxies), in place of an evidence row that restates the derivation's own range.
- A structured elicitation (CONVENTIONS.md section 2 (c), D-RS-RULE-03, -03b): method "elicitation" by an elicitation function
  (ELICITED) takes the grade its pooling step computed (args "elicitation_grade": C when every step of (c) holds, else D;
  pipeline.derivations.elicitation), then any cap; any other function gets no grade from that argument. No derivation used the
  method before D-RS-RULE-03, so no grade changes.

`eligible_incumbent()` reads the range-rule eligibility frozen at the adoption commit (D-RS-RULE-01c, anchor 43c09fd6): the
snapshot validation/restructure/rule/ELIGIBILITY_SNAPSHOT.csv, whose bytes are pinned by SNAPSHOT_SHA256. Eligibility is never
recomputed live: a grade lowered after the anchor does not make a row eligible, and an edited snapshot is refused. The rows the
snapshot puts on path "c-context-only (proposed)" are settled for (c) by a second pinned file, the per-row ruling of D-RS-CROWS-01
(validation/restructure/crows/CROWS_150.csv, CONTEXT_RULING_SHA256); it is read only for those rows, and the snapshot is unchanged.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

STATED = re.compile(r"\b[Gg]rade ([A-D])\b")
COMPUTED = ("transformation", "bounding")


GRADES = ("A", "B", "C", "D")
MIN_REASON = 40  # characters: a reason, not a word


def grade_cap(args: str | dict | None) -> tuple[str, str] | None:
    """(grade, reason) of a derivation's grade cap, or None; refuses a cap without a grade A-D or without a reason."""
    a = json.loads(args) if isinstance(args, str) and args.strip() else (args if isinstance(args, dict) else {})
    cap = a.get("grade_cap")
    if cap is None:
        return None
    if not isinstance(cap, dict) or cap.get("grade") not in GRADES:
        raise ValueError(f"grade_cap needs a grade A-D: {cap!r}")
    reason = str(cap.get("reason", "")).strip()
    if len(reason) < MIN_REASON:
        raise ValueError(f"grade_cap needs a reason (at least {MIN_REASON} characters): {reason!r}")
    return cap["grade"], reason


ELICITED = ("elicited_pool", "elicited_slice")  # the functions whose computed grade method "elicitation" takes


def grade_of(method: str, evidence_ids: str, evidence_grades: dict[str, str], note: str, args: str | dict | None = None, function: str = "") -> str:
    """The grade by the rules above, then the derivation's grade cap (args) if it has one: the weaker of the two. The grade an
    elicitation computed (args elicitation_grade) is read only for a derivation by an elicitation function (ELICITED), which
    checks it against the pool."""
    a = json.loads(args) if isinstance(args, str) and args.strip() else (args if isinstance(args, dict) else {})
    g = _rules(method, evidence_ids, evidence_grades, note, a.get("elicitation_grade") if function.split(":")[-1] in ELICITED else None)
    cap = grade_cap(args)
    return max(g, cap[0]) if cap else g  # "none" > "D" > ... > "A": a cap never raises a grade


def _rules(method: str, evidence_ids: str, evidence_grades: dict[str, str], note: str, elicited: object = None) -> str:
    ids = [i for i in evidence_ids.split(";") if i]
    grades = [evidence_grades.get(i, "") for i in ids if evidence_grades.get(i, "")]
    stated = STATED.findall(note)
    if method in COMPUTED:
        if grades:
            return max(grades)  # "D" > "C" > "B" > "A": the weakest evidence the computation uses
        return max(stated) if stated else "none"
    if method == "definitional constant":
        return "A"
    if method == "elicitation" and isinstance(elicited, str) and elicited in ("C", "D"):
        return elicited  # section 2 (c): C when every step holds, else D (never better than C)
    if grades:  # informed by evidence, but a judgement: C at best; a stated grade only lowers
        return max(min(grades), "C", *stated)  # (D-HC-65: a note never lifts D evidence to C)
    return "D" if "D" in stated else "none"  # no graded evidence: none; a note may mark it D, never C or better (D-HC-65)


# --- range-rule eligibility, frozen at the adoption commit (CONVENTIONS.md section 2 (b), (c); D-RS-RULE-01c, D-RS-RULE-03) ------

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "validation" / "restructure" / "rule" / "ELIGIBILITY_SNAPSHOT.csv"
ANCHOR = "43c09fd680554972b791d96e8aca49ba2e09cfef"  # the adoption commit: the pre-registration anchor
ANCHOR_PARENT = "97ea2a871e5b0ce0d9281ce4bf3f79848b42eb7f"  # the snapshot's adoption_sha column (a commit cannot name itself)
ANCHOR_TIME = "2026-12-06T03:03:17Z"  # the anchor's commit time (2026-12-05T22:03:17-05:00), UTC
SNAPSHOT_SHA256 = "3430d267677bd4c3805a980234df8b053924027b718d1c9a45f553b4fde2b58d"  # the snapshot's bytes at the anchor
CONTEXT_PROPOSED = "c-context-only (proposed)"
CONTEXT_RULING = ROOT / "validation" / "restructure" / "crows" / "CROWS_150.csv"  # D-RS-CROWS-01's per-row ruling
CONTEXT_RULING_SHA256 = "b40f901045ad0bf41b7e89ef5088e9b82abf04d7806edd756c217afd7dd2a393"
RULING_DECISIONS = ("eligible", "not eligible")


@dataclass(frozen=True)
class Eligibility:
    """A row's eligibility as frozen at the anchor. eligible_b: section 2 (b) and (c). context_proposed: the row's only A/B ids
    looked like context at the anchor (path "c-context-only (proposed)"); D-RS-CROWS-01 checked each such row, and eligible_c is
    True only for those its ruling finds eligible (eligible_b stays False: (b) excludes any row with an A/B id). ruling: that
    decision and its D-number, empty for every other row."""

    param_id: str
    eligible_b: bool
    eligible_c: bool
    context_proposed: bool
    path: str
    grade: str
    adoption_sha: str
    reason: str
    ruling: str = ""


def _snapshot(path: str, sha256: str) -> dict[str, dict[str, str]]:
    """The snapshot's rows by param_id; its bytes are hashed on every read, so an edit is never served from a cache."""
    raw = Path(path).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != sha256:
        raise ValueError(
            f"{path}: the eligibility snapshot is not the one frozen at the anchor {ANCHOR[:8]} (sha256 {got[:16]}, "
            f"pinned {sha256[:16]}); eligibility is never recomputed or edited after the anchor"
        )
    return _parse(raw, got, path)


@lru_cache(maxsize=4)
def _parse(raw: bytes, sha: str, path: str) -> dict[str, dict[str, str]]:
    rows = list(csv.DictReader(raw.decode().splitlines()))
    if {r["adoption_sha"] for r in rows} != {ANCHOR_PARENT}:
        raise ValueError(f"{path}: adoption_sha is not the anchor's parent {ANCHOR_PARENT[:8]}")
    return {r["param_id"]: r for r in rows}


def _ruling(path: str, sha256: str, snap: dict[str, dict[str, str]]) -> dict[str, str]:
    """The per-row ruling on the snapshot's context-only rows (D-RS-CROWS-01): param_id -> decision. Its bytes are hashed on every
    read; it must name exactly the snapshot's context-only rows, each once, with decision eligible or not eligible."""
    raw = Path(path).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != sha256:
        raise ValueError(
            f"{path}: the context-only ruling is not the one pinned (sha256 {got[:16]}, pinned {sha256[:16]}); "
            "a changed ruling needs its own D-number and a new pin"
        )
    rows = list(csv.DictReader(raw.decode().splitlines()))
    out: dict[str, str] = {}
    for r in rows:
        if r["row"] in out:
            raise ValueError(f"{path}: {r['row']} ruled twice")
        if r["decision"] not in RULING_DECISIONS:
            raise ValueError(f"{path}: {r['row']}: decision {r['decision']!r} is not one of {RULING_DECISIONS}")
        out[r["row"]] = r["decision"]
    ctx = {k for k, v in snap.items() if v["path"] == CONTEXT_PROPOSED}
    if set(out) != ctx:
        raise ValueError(
            f"{path}: the ruling must name exactly the snapshot's {len(ctx)} context-only rows "
            f"(missing {sorted(ctx - set(out))[:5]}, not context-only {sorted(set(out) - ctx)[:5]})"
        )
    return out


def eligible_incumbent(
    param_id: str, snapshot: Path | str | None = None, sha256: str | None = None, ruling: Path | str | None = None, ruling_sha256: str | None = None
) -> Eligibility:
    """The row's range-rule eligibility, read from the snapshot frozen at the anchor (never recomputed from today's grades or
    register), and for a context-only row from the pinned ruling of D-RS-CROWS-01. A row not in the snapshot (added after the
    anchor) is not eligible. `snapshot` / `sha256` / `ruling` / `ruling_sha256`: for tests only (a test snapshot is read without
    a ruling unless one is given)."""
    snap = _snapshot(str(snapshot or SNAPSHOT), sha256 or SNAPSHOT_SHA256)
    r = snap.get(param_id)
    if r is None:
        return Eligibility(
            param_id, False, False, False, "none", "", ANCHOR_PARENT, "not in the eligibility snapshot frozen at the anchor (a row added later is not eligible)"
        )
    b = r["eligible_b"] == "True" and r["path"] == "b"
    ctx = r["path"] == CONTEXT_PROPOSED
    c, ruled = b, ""
    if ctx and (snapshot is None or ruling is not None):
        decision = _ruling(str(ruling or CONTEXT_RULING), ruling_sha256 or CONTEXT_RULING_SHA256, snap)[param_id]
        c, ruled = decision == "eligible", f"{decision} (D-RS-CROWS-01)"
    return Eligibility(param_id, b, c, ctx, r["path"], r["grade_self_authored_as_d"], r["adoption_sha"], r["reason"], ruled)
