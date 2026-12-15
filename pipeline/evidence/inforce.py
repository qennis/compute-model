"""The in-force reading of an evidence id (D-RS-STG-02b 1-2): one rule shared by the derivation generator's grading and no-capture
gate, proposals.py, evkit/relocate.py and the census rule.

- A row supersedes the ids in its legacy_fields "supersedes" (one id, or several separated by ";").
- The in-force set of an id is the id itself when no row supersedes it; else the union, in table order, of the in-force sets of
  every row that supersedes it. A chain of corrections is followed; a split (one row superseded by several, e.g. RHBM2-020 ->
  -l1 and -l1b) is a declared set.
- Grading reads a cited superseded id as the weakest grade of its in-force set ("" grades are ignored; none graded -> "").
  A derivation that cites one part of a split cites that part's own id, which is in force, and takes its grade.
- The no-capture flag reaches a cited id when the id, any of its in-force rows, or anything reached from them through depends_on
  (each id read in force, followed transitively) has verification_status NO_CAPTURE.
- The status a row is read at (status_in_force, D-RS-VER-01): its own, except that an 'unverified' row reads the mechanical
  verifier's last result for its current digest (evidence/tables/verification_results.csv). Grading and the no-capture gate do
  not read it: grades read the grade, the gate reads the row's own NO_CAPTURE, which the results never override.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping

import pandas as pd

ORDER = "ABCD"


def _sup(lf: object) -> list[str]:
    if isinstance(lf, dict):
        s = lf.get("supersedes", "")
    else:
        try:
            s = json.loads(lf).get("supersedes", "") if lf else ""
        except (ValueError, AttributeError):
            s = ""
    return [x.strip() for x in str(s or "").split(";") if x.strip()]


def steps_from(pairs: Iterable[tuple[str, object]]) -> dict[str, list[str]]:
    """old id -> the ids of the rows that supersede it directly, in table order, from (evidence_id, legacy_fields) pairs."""
    out: dict[str, list[str]] = {}
    for eid, lf in pairs:
        for old in _sup(lf):
            out.setdefault(old, []).append(eid)
    return out


def steps(E: pd.DataFrame, keep: Callable[[pd.Series], bool] | None = None) -> dict[str, list[str]]:
    """steps_from over the evidence table; `keep` restricts the superseding rows (the census rule's collections)."""
    rows = E if keep is None else E[E.apply(keep, axis=1)]
    return steps_from(zip(rows.evidence_id, rows.legacy_fields))


def resolve(eid: str, step: Mapping[str, list[str]]) -> list[str]:
    """The in-force set of eid (itself when nothing supersedes it); a cycle is cut where it closes."""
    out: list[str] = []
    seen: set[str] = set()

    def walk(i: str) -> None:
        if i in seen:
            return
        seen.add(i)
        nxt = step.get(i)
        if not nxt:
            out.append(i)
            return
        for n in nxt:
            walk(n)

    walk(eid)
    return list(dict.fromkeys(out)) or [eid]


def in_force(E: pd.DataFrame, keep: Callable[[pd.Series], bool] | None = None) -> dict[str, list[str]]:
    """Every superseded id -> its in-force set."""
    st = steps(E, keep)
    return {old: resolve(old, st) for old in st}


def read_in_force(eid: str, read: Iterable[str], step: Mapping[str, list[str]]) -> bool:
    """A derivation reading `read` reads eid when it cites eid or any row of eid's in-force set (proposals.py's adopted check)."""
    read = set(read)
    return eid in read or any(x in read for x in resolve(eid, step))


def weakest(grades: Iterable[str]) -> str:
    """The weakest known grade among `grades`, or an empty string when none is known."""
    g = [x for x in grades if x in ORDER and x]
    return max(g, key=ORDER.index) if g else ""


def grades_in_force(grades: Mapping[str, str], step: Mapping[str, list[str]]) -> dict[str, str]:
    """The grade each id is read at: its own when in force; for a superseded id the weakest of its in-force set."""
    out = dict(grades)
    for old in step:
        out[old] = weakest(grades.get(i, "") for i in resolve(old, step))
    return out


def reach(eid: str, depends: Mapping[str, str], step: Mapping[str, list[str]], memo: dict[str, frozenset[str]] | None = None) -> frozenset[str]:
    """Every row eid reaches in force (D-RS-STG-02d 2): eid's in-force rows (eid itself only when nothing supersedes it), and
    through each such row's real depends_on, transitively, each id again read in force. The back-link the ingest writes into
    depends_on (the id a row supersedes) is not a dependency and is skipped, so a superseding row can lift a flag."""
    memo = {} if memo is None else memo
    if eid in memo:
        return memo[eid]
    back: dict[str, set[str]] = {}
    for old, news in step.items():
        for n in news:
            back.setdefault(n, set()).add(old)
    seen: set[str] = set()
    todo = [eid]
    while todo:
        i = todo.pop()
        for j in resolve(i, step):
            if j in seen:
                continue
            seen.add(j)
            todo.extend(d for d in (x.strip() for x in str(depends.get(j, "") or "").split(";")) if d and d not in back.get(j, ()))
    memo[eid] = frozenset(seen)
    return memo[eid]


def flagged(
    eid: str,
    status: Mapping[str, str | None],
    depends: Mapping[str, str],
    step: Mapping[str, list[str]],
    flag: str,
    memo: dict[str, frozenset[str]] | None = None,
) -> list[str]:
    """The ids eid reaches in force (reach) that carry `flag`."""
    return sorted(j for j in reach(eid, depends, step, memo) if status.get(j) == flag)


UNVERIFIED = "unverified"


FAILED_VERIFICATION = "failed verification"
GENUINE_DECISIONS = ("D-RS-VER-02", "D-RS-VER-02a", "D-RS-VER-03", "D-RS-VER-03a", "D-RS-VER-04", "D-RS-VER-04a", "D-RS-VER-05")


def consistent_line(result: str, status: str, verifier: str, copy_sha: str, decision: str) -> bool:
    """D-RS-VER-02a 1 (FB-VER-02): a results line is read only when it is consistent: 'verified' with result PASS, the registered
    verifier and a non-empty copy_sha256; 'failed verification' with result FAIL, the registered verifier and a decision of
    D-RS-VER-02 or later; 'unverified' (it lifts nothing)."""
    from pipeline.evidence.verify import VERIFIER

    if verifier != VERIFIER:
        return False
    if status == "verified":
        return result == "PASS" and bool(str(copy_sha).strip())
    if status == FAILED_VERIFICATION:
        return result == "FAIL" and decision in GENUINE_DECISIONS
    return status == UNVERIFIED


# D-RS-PAY-05 1 (FB-PAY-01): a visual check is recorded by a results line with this verifier string (not the
# registered mechanical verifier, so consistent_line ignores it). It lifts only the rows a registered ruling lists here, to
# schema.VISUALLY_VERIFIED; any other row with such a line and no registered-verifier PASS reads 'unverified: no capture'.
VISUAL_VERIFIER = "visual check of the rendered image / page (recapture3_check.csv, independent Fable check, 7 Dec; D-RS-PAY-04)"
VISUAL_RULED = {"QS-SEMI-010-l2": "D-RS-PAY-05", "QS-SEMI-011-l2": "D-RS-PAY-05", "QS-PAP2-078-l1": "D-RS-PAY-05"}


def apply_visual(E: pd.DataFrame, results: pd.DataFrame, out: dict[str, str], ruled: Mapping[str, str] | None = None) -> None:
    """D-RS-PAY-05 1: in place on status_in_force's reading. A row whose own status is 'unverified' or the no-capture flag, with a
    visual line (VISUAL_VERIFIER, result PASS) on its current digest and not read 'verified': VISUALLY_VERIFIED when `ruled`
    (default VISUAL_RULED) lists it, else the no-capture flag."""
    from pipeline.evidence.schema import NO_CAPTURE, VISUALLY_VERIFIED
    from pipeline.evidence.verify import row_digest

    ruled = VISUAL_RULED if ruled is None else ruled
    res = results["result"] if "result" in results else pd.Series([""] * len(results), index=results.index)
    ver = results["verifier"] if "verifier" in results else pd.Series([""] * len(results), index=results.index)
    vis: dict[str, set[str]] = {}
    for eid, sha, r, v in zip(results.evidence_id, results.row_sha256, res, ver):
        if v == VISUAL_VERIFIER and r == "PASS":
            vis.setdefault(eid, set()).add(sha)
    if not vis:
        return
    for _, r in E[E.evidence_id.isin(set(vis)) & E.verification_status.isin([UNVERIFIED, NO_CAPTURE])].iterrows():
        i = r.evidence_id
        if out.get(i) == "verified" or row_digest(r) not in vis[i]:
            continue
        out[i] = VISUALLY_VERIFIED if i in ruled else NO_CAPTURE


def status_in_force(E: pd.DataFrame, results: pd.DataFrame | None) -> dict[str, str]:
    """Each row's verification status as read in force (D-RS-VER-01 2, -02 1, -02a 1): its own verification_status, except that a
    row whose own status is exactly 'unverified' reads the status of its LAST consistent line (consistent_line) in the
    verification results table (evidence/tables/verification_results.csv; pipeline.evidence.verify) whose row_sha256 equals the
    row's current digest. No other status is ever overridden (the no-capture flag, verified, rejected, corrected ...).
    Once a 'failed verification' line stands, a later line clears it only when clears_failure says so (D-RS-VER-05 2)."""
    from pipeline.evidence.verify import row_digest

    own = dict(zip(E.evidence_id, E.verification_status))
    if results is None or not len(results):
        return own
    cols = {k: results[k] if k in results else pd.Series([""] * len(results), index=results.index) for k in ("result", "verifier", "copy_sha256", "decision")}
    reasons = results["reason"] if "reason" in results else pd.Series([""] * len(results), index=results.index)
    lines: dict[str, list[tuple[str, str, str, str]]] = {}
    for eid, sha, st, res, ver, cs, dec, why in zip(
        results.evidence_id, results.row_sha256, results.status, cols["result"], cols["verifier"], cols["copy_sha256"], cols["decision"], reasons
    ):
        if consistent_line(res, st, ver, cs, dec):
            lines.setdefault(eid, []).append((sha, st, dec, str(why)))
    superseded = set(steps(E))
    out = dict(own)
    for _, r in E[E.evidence_id.isin(set(lines)) & (E.verification_status == UNVERIFIED)].iterrows():
        d = row_digest(r)
        cur = None
        for sha, st, dec, why in lines[r.evidence_id]:  # the lines with the current digest, in order
            if sha != d:
                continue
            if cur == FAILED_VERIFICATION and not clears_failure(st, dec, why, r.evidence_id in superseded):
                continue
            cur = st
        if cur is not None:
            out[r.evidence_id] = cur
    apply_visual(E, results, out)  # D-RS-PAY-05 1
    return out


CLEARING_CLASSES = ("re-attach", "re-capture")
ARTEFACT_SUPERSEDED = "artefact (superseded"


def clears_failure(status: str, decision: str, reason: str, superseded: bool) -> bool:
    """D-RS-VER-05 2 (FB-VER3-07): whether a consistent line may clear an earlier 'failed verification' line of the same digest:
    a 'verified' (PASS) line; an 'unverified' line of a classification decision (D-RS-VER-02 or later) whose class is
    re-attach / re-capture (the failure is the attached capture's, not the row's); an 'unverified' artefact line on a row that is
    superseded. A plain mechanical line, an 'unresolved' line or an artefact line on an in-force row never clears a failure.
    The forged-line test re-runs the verifier / classification behind every clearing line."""
    if status == "verified":
        return True
    if status != UNVERIFIED:
        return False
    if decision in GENUINE_DECISIONS and reason.startswith(CLEARING_CLASSES):
        return True
    return superseded and reason.startswith(ARTEFACT_SUPERSEDED)
