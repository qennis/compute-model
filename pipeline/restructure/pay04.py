"""Lost payloads, fourth step (D-RS-PAY-04): the registered verifier's lines for the PAY-03 rows
(validation/restructure/payloads/PAY04_VERIFY.csv, written by `python -m pipeline.evidence.verify --set ids ... --append --out`).

Steps (run from the worktree root):
  visual   one results line per eye-checked row (QS-SEMI-010-l2, QS-SEMI-011-l2, QS-PAP2-078-l1): result PASS, status 'verified',
           the visual-check verifier string (not the registered mechanical verifier, so inforce.consistent_line ignores it: it
           records the method and lifts nothing), copy_sha256 the capture's payload sha.
  reflag   every hand-attached PAY-03 row the verifier FAILs or cannot check, other than the 3 visual rows, superseded by a row
           identical but for verification_status 'unverified: no capture' and a note with the verifier's reason
           -> evidence/provenance/restructure/PAY/claims_pay04.csv
  table    -> validation/restructure/payloads/PAY04_ROWS.csv (one line per verified row: result, reason, action)
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from pipeline.evidence.inforce import VISUAL_VERIFIER

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "payloads"
VERIFY = OUT / "PAY04_VERIFY.csv"
CLAIMS03 = ROOT / "evidence" / "provenance" / "restructure" / "PAY" / "claims_pay03.csv"
CLAIMS04 = ROOT / "evidence" / "provenance" / "restructure" / "PAY" / "claims_pay04.csv"
STORE = ROOT / "evidence" / "evkit" / "store"
VISUAL = ("QS-SEMI-010-l2", "QS-SEMI-011-l2", "QS-PAP2-078-l1")
NO_CAPTURE = "unverified: no capture"


def _verify() -> pd.DataFrame:
    return pd.read_csv(VERIFY, dtype=str, keep_default_na=False)


def _evidence() -> pd.DataFrame:
    from pipeline.evidence.verify import load_evidence

    return load_evidence()


def hand_attached(E: pd.DataFrame) -> list[str]:
    """The PAY-03 claims whose capture was attached by hand."""
    C = pd.read_csv(CLAIMS03, dtype=str, keep_default_na=False)
    return [c for c, h in zip(C.claim_id, C.capture_id_hand_attached) if h]


def cmd_visual() -> None:
    """Append the verifier's lines for the rows checked by eye against their capture."""
    from pipeline.evidence.verify import RESULT_COLUMNS, append_results, row_digest
    from pipeline.evkit.capture import Store

    E = _evidence().set_index("evidence_id", drop=False)
    st = Store(STORE)
    rows = []
    for i in VISUAL:
        r = E.loc[i]
        cid = json.loads(r.legacy_fields)["capture_id_hand_attached"]
        cap = st.load(cid)
        rows.append(
            dict(
                evidence_id=i,
                row_sha256=row_digest(r),
                result="PASS",
                status="verified",
                reason="visual check: the figure / page shows the quoted value (recapture3_check.csv verdict PASS, visually verified)",
                basis=f"capture {cid} (hand-attached; private)",
                copy_path=str((STORE / cap.payload_path).relative_to(ROOT)),
                copy_sha256=cap.payload_sha256,
                check_a="n/a (visual)",
                check_b="n/a (visual)",
                quote_status="visual",
                quote_locator="",
                locator_check="n/a",
                check_c="visual",
                scale="",
                verifier=VISUAL_VERIFIER,
                decision="D-RS-PAY-04",
                checked_at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            )
        )
    assert all(set(r) == set(RESULT_COLUMNS) for r in rows)
    append_results(rows)
    print(len(rows), "visual lines appended")


def next_id(i: str) -> str:
    """The next -lN id after a superseding row's id."""
    m = re.match(r"^(.*)-l(\d+)$", i)
    return f"{m.group(1)}-l{int(m.group(2)) + 1}"


def cmd_reflag() -> None:
    """Write superseding rows that flag the hand-attached rows the verifier did not pass."""
    V = _verify()
    C = pd.read_csv(CLAIMS03, dtype=str, keep_default_na=False).set_index("claim_id", drop=False)
    fail = dict(zip(V.evidence_id, V.result + ": " + V.reason))
    out = []
    for i in hand_attached(None):
        if i in VISUAL or fail.get(i, "").startswith("PASS"):
            continue
        c = C.loc[i].copy()
        c["claim_id"], c["supersedes"], c["verifier_status"] = next_id(i), i, NO_CAPTURE
        c["capture_id"] = ""
        c["notes"] = (
            c["notes"] + f" Re-flagged '{NO_CAPTURE}' (D-RS-PAY-04 4): the registered verifier does not place the quote in the"
            f" hand-attached capture ({fail[i]}); no PASS and no visual line, so the flag it had before PAY-03 is kept;"
            " the capture reference stays for a later re-check."
        ).replace("evkit capture C-", "capture C-")
        out.append(c)
    D = pd.DataFrame(out)
    CLAIMS04.parent.mkdir(parents=True, exist_ok=True)
    D.to_csv(CLAIMS04, index=False, quoting=1)
    print(len(D), "rows ->", CLAIMS04.relative_to(ROOT))


def cmd_table() -> None:
    """Write the status table of the PAY-03 rows (own status, in-force status, verifier result)."""
    from pipeline.evidence.inforce import status_in_force
    from pipeline.evidence.verify import load_results

    V = _verify()
    E = _evidence()
    st = status_in_force(E, load_results())
    own = dict(zip(E.evidence_id, E.verification_status))
    ha = set(hand_attached(None))
    re4 = pd.read_csv(CLAIMS04, dtype=str, keep_default_na=False) if CLAIMS04.exists() else pd.DataFrame(columns=["claim_id", "supersedes"])
    by = dict(zip(re4.supersedes, re4.claim_id))
    rows = []
    for r in V.itertuples():
        i = r.evidence_id
        if i in VISUAL:
            act = "kept 'unverified' with its capture: visual line recorded (lifts nothing mechanically)"
        elif r.result == "PASS":
            act = "verified (registered verifier PASS)"
        elif i in by:
            act = f"re-flagged: superseded by {by[i]} ({NO_CAPTURE})"
        else:
            act = "kept as before PAY-03 (the row it superseded was already 'unverified'; no lift)"
        rows.append(
            dict(
                evidence_id=i,
                hand_attached="y" if i in ha else "",
                result=r.result,
                reason=r.reason,
                basis=r.basis,
                action=act,
                in_force_id=by.get(i, i),
                own_status=own.get(by.get(i, i), ""),
                status_in_force=st.get(by.get(i, i), ""),
            )
        )
    pd.DataFrame(rows).to_csv(OUT / "PAY04_ROWS.csv", index=False)
    print(pd.DataFrame(rows).groupby(["hand_attached", "result"]).size())


def main() -> None:
    """Dispatch the step."""
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["visual", "reflag", "table"])
    a = ap.parse_args()
    {"visual": cmd_visual, "reflag": cmd_reflag, "table": cmd_table}[a.step]()


if __name__ == "__main__":
    main()
