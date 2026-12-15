"""Lost payloads, fifth step (D-RS-PAY-05 2-3; FB-PAY-02, -06): superseding rows whose notes carried a stale capture sha / id /
page; values, quotes, locators, grades and statuses unchanged.
  claims  -> evidence/provenance/restructure/PAY/claims_pay05.csv (then pipeline.evidence.ingest, then the registered verifier)
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from pipeline.evkit.capture import Store
from pipeline.restructure.pay04 import next_id

ROOT = Path(__file__).resolve().parents[2]
PAY = ROOT / "evidence" / "provenance" / "restructure" / "PAY"
CLAIMS05 = PAY / "claims_pay05.csv"
STORE = ROOT / "evidence" / "evkit" / "store"
# row -> (stored capture, the earlier capture whose sha the notes carried)
SHA_ROWS = {
    "QS-SP-010-l4": ("C-9c83048bb793d420", "C-b406c2b688d9d77d"),
    "QS-SP-011-l4": ("C-9c83048bb793d420", "C-b406c2b688d9d77d"),
    "QS-FR-004a-l3": ("C-4717910ff7882230", "C-a37dbb70b661feff"),
    "QS-FR-004b-l3": ("C-4717910ff7882230", "C-a37dbb70b661feff"),
}
SHA64 = re.compile(r"\b[0-9a-f]{64}\b")
TAIL = " D-RS-PAY-05 {k}: notes corrected ({what}); value, quote, locator, grade and status unchanged."


def fix_sha(n: str, cid: str, old: str, sha: str) -> str:
    """A note restated with the stored capture's full sha256 and the earlier capture marked superseded (FB-PAY-02)."""
    n = SHA64.sub(lambda m: m.group(0) if m.group(0) == sha else m.group(0)[:12] + "...", n)
    return (
        f"Stored capture {cid} (sha256 {sha}); the earlier 6 Dec capture {old} named next is superseded. "
        + n
        + TAIL.format(k="2", what="the earlier capture's sha256 no longer stated in full; FB-PAY-02")
    )


def fix_rc020(n: str) -> str:
    """RC-020's note with the earlier capture id marked superseded (FB-PAY-06)."""
    a = "capture C-9d55bd1af82ec1a2 D-RS-PAY-03"
    assert a in n
    return n.replace(a, "The earlier capture C-9d55bd1af82ec1a2 lost its payload and is superseded by the capture below. D-RS-PAY-03") + TAIL.format(
        k="3", what="the earlier capture id marked superseded; FB-PAY-06"
    )


def fix_cts(n: str) -> str:
    """The CTS rows' notes with the print-page locator and the quote's columns corrected."""
    for a, b in (
        (
            "local PDF CTS_DUV_2026.pdf p.92.",
            "Locator: Table 26, print PDF p.81 (the earlier local copy CTS_DUV_2026.pdf, superseded, had it on that file's p.92).",
        ),
        ("Quote columns: Cumulative, 2026Q1, 2025.", "Quote columns: 2026Q1, 2025."),
        ("attached by hand after the scripted check (p.92)", "attached by hand after the scripted check (that file's p.92)"),
    ):
        assert a in n, a
        n = n.replace(a, b)
    return n + TAIL.format(k="3", what="page and quote columns as in the locator; FB-PAY-06")


def main() -> None:
    """Write the superseding rows with the corrected notes."""
    C = pd.concat([pd.read_csv(PAY / f"claims_pay0{k}.csv", dtype=str, keep_default_na=False) for k in (3, 4)]).set_index("claim_id", drop=False)
    st = Store(STORE)
    out = []
    for i in [*SHA_ROWS, "RC-020-l2", "QS-CTS-022-l3", "QS-CTS-023-l3"]:
        c = C.loc[i].copy()
        if i in SHA_ROWS:
            cid, old = SHA_ROWS[i]
            c["notes"] = fix_sha(c["notes"], cid, old, st.load(cid).payload_sha256)
        elif i == "RC-020-l2":
            c["notes"] = fix_rc020(c["notes"])
        else:
            c["notes"] = fix_cts(c["notes"])
        c["claim_id"], c["supersedes"] = next_id(i), i
        out.append(c)
    D = pd.DataFrame(out)
    D.to_csv(CLAIMS05, index=False, quoting=1)
    print(D[["claim_id", "supersedes", "verifier_status", "capture_id", "capture_id_hand_attached"]].to_string())


if __name__ == "__main__":
    main()
