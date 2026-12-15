"""D-RS-VER-02 4 / -03a 2-3: re-cite derivations away from in-force rows that read 'failed verification', or list them for debate.

A derivation citing such a row whose method does not read it (the row's id is not named in args) moves it from evidence_ids to
args "context_ids" (values unchanged; generate --check reproduces them). One whose args read it (a computed input, a pooled
source) cannot be re-cited without a value change: it is listed in VER_PENDING_MAIN.csv for debate and must be in
pipeline/derivations/verify_gate.PENDING_DEBATE (the script reports any that is not).

Usage: python -m pipeline.restructure.ver_recite [--write]
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DERIV = ROOT / "evidence" / "tables" / "derivations.csv"
OUT = ROOT / "validation" / "restructure" / "verifypass"
TAG = " [D-RS-VER-03a 2 (D-RS-VER-02 4): {ids} failed verification (mechanical verifier); moved from the basis to args context_ids; values unchanged.]"


def failed_in_force() -> dict[str, str]:
    """In-force rows that failed verification, with the reason."""
    from pipeline.evidence.inforce import status_in_force, steps
    from pipeline.evidence.verify import RESULTS, load_evidence, load_results

    E = load_evidence()
    st = status_in_force(E, load_results(RESULTS))
    sup = steps(E)
    R = load_results(RESULTS)
    last = R.drop_duplicates("evidence_id", keep="last").set_index("evidence_id").reason.to_dict()
    return {e: last.get(e, "") for e, s in st.items() if s == "failed verification" and not sup.get(e)}


# D-RS-VER-04a: the rulings via debate on the parameters D-RS-VER-03a held (released from the pending list)
RULED = [
    dict(kind="ruled", param_id=p, evidence_id=e, owner="main", reason=r)
    for p, e, r in (
        ("west_core.sales.2026", "PX1-P-009", "D-RS-VER-04a 1: artefact (a declared band 'plus or minus 3%'); verified"),
        ("west_core.sales.2027", "PX1-P-009", "D-RS-VER-04a 1: artefact (a declared band 'plus or minus 3%'); verified"),
        (
            "west_core.sales.2027",
            "PX1-P-027",
            "D-RS-VER-04a 2: genuine for the central only; split into PX1-P-027-v1 (38k-49k) and PX1-P-027-d (43151, geometric mean); b3 reads PX1-P-027-d",
        ),
        ("tm.screen.svc_share", "B3-J-028", "D-RS-VER-04a 4: artefact (note-mark order); re-quoted in -layout order as B3-J-028-v1"),
    )
]
# D-RS-VER-04 1: a consistency item for after the freeze (nothing changes here)
POST_FREEZE = [
    dict(
        kind="post-freeze consistency",
        param_id="tm.asmi.svc_china_rel",
        evidence_id="",
        owner="main",
        reason=(
            "Fable FB-VER2-01 side note: tm.asmi.china_rev's literal reading (China S&S at China's equipment share) "
            "equals China equipment / (1 - svc_share x rel) at tm.asmi.svc_china_rel = 1.0, its high; at its central "
            "0.62 the consistent total is 1198.9, so china_rev and svc_china_rel assume different China S&S shares. "
            "svc_china_rel not changed (D-RS-VER-04 1)."
        ),
    )
]


def is_fade(pid: str) -> bool:
    """Whether a parameter is one of the fade derivations."""
    return pid.startswith(("svc.", "fade.discrete.", "litho.light_src."))


def _pending(r, hdr, i, failed, E, ids, bad, owner) -> dict:
    from pipeline.derivations.verify_gate import PENDING_DEBATE

    return dict(
        param_id=r[0],
        evidence_id=i,
        owner=owner,
        function=r[hdr.index("function")].split(":")[-1],
        reason=failed[i],
        in_pending_list=r[0] in PENDING_DEBATE,
        value=E.loc[i, "value"],
        low=E.loc[i, "low"],
        high=E.loc[i, "high"],
        unit=E.loc[i, "unit_text"],
        quote=E.loc[i, "quote"][:400],
        other_basis=";".join(x for x in ids if x not in bad),
    )


def main() -> None:
    """Report (or write) the re-cited derivations."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    failed = failed_in_force()
    rows = list(csv.reader(open(DERIV, newline="")))
    hdr = rows[0]
    ci, ai, ri = hdr.index("evidence_ids"), hdr.index("args"), hdr.index("reason")
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    from pipeline.evidence.inforce import resolve, steps

    step = steps(E.reset_index())
    recited, pending = [], []
    for r in rows[1:]:
        ids = [i.strip() for i in r[ci].split(";") if i.strip()]
        bad = [i for i in ids if i in failed]
        via = [j for i in ids if i not in failed for j in resolve(i, step) if j in failed and j != i]
        if is_fade(r[0]) or via:
            # fade derivations are owned by the fade default work; so is a row cited through its superseding row: never re-cited here
            for i in bad + via:
                pending.append(_pending(r, hdr, i, failed, E, ids, bad + via, owner="fadedefault" if is_fade(r[0]) or i.startswith("FADE") else "main"))
            continue
        if not bad:
            continue
        args = json.loads(r[ai]) if r[ai] else {}
        body = json.dumps({k: v for k, v in args.items() if k not in ("context_ids", "grade_cap")}, ensure_ascii=False)
        read = [i for i in bad if f'"{i}"' in body]
        if read:
            for i in read:
                pending.append(_pending(r, hdr, i, failed, E, ids, bad, owner="main"))
            continue
        args["context_ids"] = list(dict.fromkeys(list(args.get("context_ids", [])) + bad))
        r[ci] = ";".join(i for i in ids if i not in bad)
        r[ai] = json.dumps(args, ensure_ascii=False)
        r[ri] = r[ri] + TAG.format(ids=", ".join(bad))
        recited.append(dict(param_id=r[0], moved_to_context=";".join(bad), basis_left=r[ci]))
    if a.write:  # appended: each run's re-cites after the earlier ones
        f = OUT / "VER_RECITED.csv"
        prev = pd.read_csv(f, dtype=str, keep_default_na=False) if f.exists() else pd.DataFrame()
        pd.concat([prev, pd.DataFrame(recited)], ignore_index=True).to_csv(f, index=False)
    P = pd.DataFrame(pending)
    if len(P):
        P.insert(0, "kind", "held")
    P = pd.concat([P, pd.DataFrame(RULED + POST_FREEZE)], ignore_index=True)
    P.to_csv(OUT / "VER_PENDING_MAIN.csv", index=False)
    P = P[P.kind == "held"]
    print(
        f"{len(failed)} in-force rows failed verification; {len(recited)} derivations re-cited; "
        f"{P.param_id.nunique() if len(P) else 0} held for main ({len(P)} rows)"
    )
    if len(P) and not P.in_pending_list.all():
        print("not yet in PENDING_DEBATE:", sorted(set(P[~P.in_pending_list].param_id)))
    if a.write:
        with open(DERIV, "w", newline="") as fh:
            csv.writer(fh, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)


if __name__ == "__main__":
    main()
