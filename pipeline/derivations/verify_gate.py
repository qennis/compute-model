"""D-RS-VER-02 3, -04 2 / 5: the refusal gate for evidence rows that failed verification, cited as a basis.

A derivation's basis is its evidence_ids (args "context_ids" when evidence_ids is empty, D-RS-VER-04 5), each followed as
no_capture_gate follows it: its in-force rows, then their real depends_on, transitively, each read in force
(pipeline.evidence.inforce.reach; D-RS-VER-04 2). A cited id FAILS when any row it reaches reads 'failed verification'
(pipeline.evidence.inforce.status_in_force) or has its own status PAYLOAD_LOST (D-RS-VER-02b).
- a parameter in PENDING_DEBATE is held out (nothing changes) until the ruling its entry names comes back;
- some, not all, of the cited ids fail: refused (re-cite to the others; keep the failed ones in args "context_ids");
- all fail: refused, unless the parameter is in RULED_JUDGEMENT, where a registered decision rules that it survives as a
  labelled judgement (value kept, grade D, the label; generate.render_grades). The fallback is reachable only through a
  ruling (D-RS-VER-04 5).
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from pipeline.evidence.inforce import reach

DECISIONS = Path(__file__).resolve().parents[2] / "analysis_plan" / "decisions.yaml"

FAILED = "failed verification"
PAYLOAD_LOST = "unverified: payload lost"  # D-RS-VER-02b: a row's own status when its payload is lost
FAILED_BASIS = (FAILED, PAYLOAD_LOST)
LABEL = "judgement; basis failed verification"
# D-RS-VER-02b 2: the label of a parameter whose failed basis is payload-lost
# (validation/restructure/payloads/PAY_BASIS_LOST.csv, fallback_label). Empty since RC-020 was restored (D-RS-PAY-04 1).
LABELS: dict[str, str] = {}
# Parameters a registered decision rules to survive as a labelled judgement: {param: decision id}.
RULED_JUDGEMENT = {"west.hf.sub_end_yr": "D-RS-VER-03"}
# Held out of the gate until the ruling comes back: {param: the decision id that holds it} (D-RS-VER-02b 3, -04 5, -04a 5).
# Empty since RC-020 was restored (D-RS-PAY-04 1): no in-force row is payload-lost.
PENDING_PAYLOADS: dict[str, str] = {}
# The FADE parameters held (svc.*, fade.discrete.*, litho.light_src.* derivations; D-RS-PAP2B-01b 1).
PENDING_FADE = {"svc.drift_combine": "D-RS-VER-04", "svc.scanner_q1.repair_down": "D-RS-VER-04"}
# D-RS-PAP2B-04 1(a): svc.drift_combine is lifted (RLB-002-l2 / -003-l2 verified through the registered reading-order fallback,
# D-RS-PAP2B-02); svc.scanner_q1.repair_down stays held.
PENDING_FADE.pop("svc.drift_combine")
PENDING_MAIN: dict[str, str] = {}  # D-RS-VER-04a: none held
PENDING_DEBATE = {**PENDING_PAYLOADS, **PENDING_FADE, **PENDING_MAIN}


def check_registered(pending: Mapping[str, str] | None = None, ruled: Mapping[str, str] | None = None, path: Path = DECISIONS) -> None:
    """D-RS-VER-05 3: raise when a pending or ruled entry names a decision id not registered in
    analysis_plan/decisions.yaml. generate.evaluate calls it before the first gate."""
    import yaml

    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    ids = {d["id"] for d in yaml.load(path.read_text(), Loader=loader)["entries"]}
    entries = {**(PENDING_DEBATE if pending is None else pending), **(RULED_JUDGEMENT if ruled is None else ruled)}
    bad = {p: d for p, d in entries.items() if d not in ids}
    if bad:
        raise ValueError(f"pending / ruled gate entries name decision ids not registered in {path.name}: {bad} (D-RS-VER-05 3)")


def basis_ids(evidence_ids: list[str], args: Mapping | None) -> list[str]:
    """The ids the gate reads: evidence_ids, or args context_ids when evidence_ids is empty (D-RS-VER-04 5)."""
    return list(evidence_ids) or list((args or {}).get("context_ids", []))


def basis_gate(
    pid: str,
    ids: list[str],
    status: Mapping[str, str | None],
    step: Mapping[str, list[str]],
    pending: Mapping[str, str] = PENDING_DEBATE,
    depends: Mapping[str, str] | None = None,
    memo: dict | None = None,
    ruled: Mapping[str, str] = RULED_JUDGEMENT,
    empty_basis: bool = False,
) -> str:
    """'' or the parameter's label (every cited id fails and a ruling lists it: LABELS[pid], else LABEL); raises ValueError
    when some cited ids fail, or all do without a ruling. empty_basis: the derivation's evidence_ids is empty (ids are its
    context_ids); a ruled parameter with no basis left is the ruling's labelled judgement whatever its context reads."""
    if pid in ruled and empty_basis and pid not in pending:
        return LABELS.get(pid, LABEL)
    dep = depends or {}
    memo = {} if memo is None else memo
    failed = {i: sorted(j for j in reach(i, dep, step, memo) if status.get(j) in FAILED_BASIS) for i in ids}
    bad = [i for i, f in failed.items() if f]
    if not bad or pid in pending:
        return ""
    where = "; ".join(f"{i} -> {failed[i]}" for i in bad)
    if len(bad) < len(ids):
        raise ValueError(
            f"{pid}: cites as a basis ids that reach rows that failed verification or lost their payload ({where}) "
            f"beside ids that do not: re-cite to the others and keep the failed ones in args context_ids "
            f"(D-RS-VER-02 3-4, -02b, -04 2)"
        )
    if pid not in ruled:
        raise ValueError(
            f"{pid}: every basis id reaches a row that failed verification ({where}) and no registered ruling lists "
            f"it as a labelled judgement (D-RS-VER-04 5): refused"
        )
    return LABELS.get(pid, LABEL)
