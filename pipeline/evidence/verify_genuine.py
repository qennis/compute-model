"""D-RS-VER-02: the ruling on the verifier's failures: genuine failures only.

For every row whose last verification result (evidence/tables/verification_results.csv) is FAIL, the row is checked again
(pipeline.evidence.verify) and its failure classified:
  - quote: evkit's 'not found' / 'meaning differs' / 'elision drops a negation' is a GENUINE failure only when the quote is not
    in the copy after whitespace / OCR normalisation (ocr_found), not in another capture of the same URL (re-attach), and not
    in one fresh re-capture (--recapture). A fuzzy match is an OCR-level artefact ('unverified'); 'too thin' stays 'unverified';
  - value: GENUINE only when no reading under the declared precision rule (precision_rule) makes it a quote number;
  - locator / page miss: an artefact; the corrected locator (the page or segment the quote is on) is recorded;
  - copy hashes only: re-attach to another capture of the same URL that holds the quote; else 'unverified'.
Status: any genuine failure -> 'failed verification'; else everything passes (artefacts resolved) -> 'verified'; else
'unverified'. Rows to re-attach or re-captured with the quote found get a capture-ref superseding row (claims CSV for
pipeline.evidence.ingest --keep-superseded-labels).

Usage: python -m pipeline.evidence.verify_genuine [--ids A;B] [--recapture] [--max-unblock N] [--append] [--claims-out CSV]
       [--out validation/restructure/verifypass/VER_GENUINE.csv]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import pandas as pd

from .verify import (
    DEFAULT_RAW_ROOTS,
    DEFAULT_STORE,
    FAIL,
    PASS,
    ROOT,
    Copies,
    Verifier,
    append_results,
    load_evidence,
    load_results,
)

FAILED = "failed verification"
GENUINE_QUOTE = ("not found", "meaning differs", "elision drops a negation")
SKIP = {"FADE-216-R02"}  # re-attached as -c1 with the FADE rows (D-RS-VER-02 2)
TRANSFORMS = ("none", "as-written", "percent->fraction", "fraction->percent")
GENUINE_COLUMNS = [
    "evidence_id",
    "in_force",
    "prior_result",
    "prior_reason",
    "klass",
    "status",
    "genuine",
    "quote_status",
    "ocr_found",
    "locator_checked",
    "corrected_locator",
    "precision_rule",
    "reattach_capture",
    "recapture",
    "new_capture_id",
    "superseding_id",
    "reason",
]
SOFT = re.compile("[­​‌‍﻿]")
ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…|\[\.\.\.\]|\[…\])\s*")


# ---- the declared precision rule (D-RS-VER-02 1(b)) ---------------------------------------------------------------------
def _decimals(text: str) -> int | None:
    t = str(text).strip().replace(",", "")
    if not re.fullmatch(r"[-+]?\d*\.?\d+", t):
        try:
            v = float(t)
        except ValueError:
            return None
        r = repr(v)
        return 0 if r.endswith(".0") else (len(r.split(".")[1]) if "." in r and "e" not in r else None)
    return len(t.split(".")[1]) if "." in t else 0


def reported(r) -> list[tuple[float, int]]:
    """(number, decimals as written) for the row's value / low / high: the text in legacy_fields (as the row was written), else
    the table's value."""
    try:
        lf = json.loads(r["legacy_fields"]) if str(r["legacy_fields"]).strip().startswith("{") else {}
    except ValueError:
        lf = {}
    out = []
    for k in ("value", "low", "high"):
        t = str(lf.get(k, "") or "").strip() or str(r[k] or "").strip()
        if not t:
            continue
        try:
            v = float(t.replace(",", ""))
        except ValueError:
            try:
                v = float(r[k])
                t = str(r[k])
            except (TypeError, ValueError):
                continue
        d = _decimals(t)
        if d is None or v != v:
            continue
        out.append((v, d))
    return out


def precision_rule(quote: str, nums: list[tuple[float, int]], unit: str = "") -> str:
    """'' when no reading fits; else the reading (D-RS-VER-02 1(b) as restricted by -02a 6): every reported number r = round(x, d)
    for some quote number x read at the row's declared unit scale (verify.quote_readings: the token's own scale word or suffix
    over the scale the unit names; % as a fraction; a fraction as a percent for a percent unit), d = the decimals r is written
    with. A reported 0 must be a 0."""
    from .verify import quote_readings

    if not nums:
        return ""
    from .verify import value_reading

    if value_reading(quote, [v for v, _ in nums], unit):  # exact at the declared scale (incl. D-RS-VER-03a 1)
        return "declared unit scale, exact: " + value_reading(quote, [v for v, _ in nums], unit).removeprefix("declared unit scale: ")
    cands = quote_readings(quote, unit)
    hows = []
    for v, d in nums:
        if v == 0:
            h = next((how for x, how in cands if x == 0), None)
        else:
            h = next((how for x, how in cands if abs(round(x, d) - v) <= 1e-9 * max(1.0, abs(v))), None)
        if h is None:
            return ""
        hows.append(h)
    return "declared unit scale, rounded to the stated decimals (" + "/".join(str(d) for _, d in nums) + "): " + "; ".join(dict.fromkeys(hows))


# ---- whitespace / OCR normalisation (D-RS-VER-02 1(a)) -----------------------------------------------------------------
def _ocr(s: str) -> str:
    from pipeline.evidence.quote_check import QUOTES

    s = unicodedata.normalize("NFKC", SOFT.sub("", s)).translate(QUOTES).casefold()
    s = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", s)
    return re.sub(r"\s+", "", s)


def ocr_found(text: str, quote: str) -> str:
    """'' or how the quote is found in the text: quote_check.find exact / normalised, else every fragment after NFKC with all
    whitespace and soft hyphens removed."""
    from pipeline.evidence.quote_check import find

    st = find(quote, text)[0]
    if st in ("exact", "normalised"):
        return f"quote_check {st}"
    frags = [f for f in ELLIPSIS.split(quote.strip().strip('"').strip("'")) if len(f.strip()) >= 8] or [quote.strip()]
    nt = _ocr(text)
    return "NFKC, whitespace removed" if all(_ocr(f) and _ocr(f) in nt for f in frags) else ""


# ---- one row ------------------------------------------------------------------------------------------------------------
def doc_text(v: Verifier, c: dict) -> tuple[object, str]:
    """The extracted document of a capture and its text, segments joined."""
    d = v.doc(c)
    return d, "\n\n".join(s.text for s in d.segments)


def quote_in_capture(v: Verifier, st, cid: str, quote: str) -> str:
    """The locator where `quote` is found in capture cid of store st (intact, not an error page): evkit's locator exact /
    normalised, else the CJK whitespace-free and layout readings (D-RS-VER-02a 3, -03 0); '' when not found."""
    from pipeline.evkit.extract import extract
    from pipeline.evkit.locate import find_quote

    cap = st.load(cid)
    if st.verify_problem(cap) or (cap.http_status is not None and cap.http_status >= 400):
        return ""
    data = st.payload(cap)
    doc = extract(data, cap.content_type, cap.final_url)
    qm = find_quote(doc, quote)
    if qm.status in ("exact", "normalised"):
        return qm.locator or "found"
    alt = v._fallback(dict(data=data, sha=cap.payload_sha256, path=cap.payload_path), doc, quote)
    return (alt[0].locator or "found") if alt is not None else ""


def classify(v: Verifier, r, recapture=None) -> dict:
    """The genuine-failure classification of one row (D-RS-VER-02)."""
    res = v.check(r)
    out = {k: "" for k in GENUINE_COLUMNS}
    out.update(evidence_id=r["evidence_id"], quote_status=res["quote_status"])
    if res["result"] == PASS:
        out.update(
            klass="pass",
            status="verified",
            locator_checked=res["locator_check"].startswith("pass"),
            precision_rule="exact (" + (res["scale"] or "no number") + ")",
        )
        return out, res
    if res["result"] != FAIL:
        out.update(klass="not checkable", status="unverified", reason=res["reason"])
        return out, res
    c = v.copies.resolve(r)
    quote = r["quote"] or ""
    genuine, unresolved, notes = [], [], []
    found_new = False
    try:
        lf = json.loads(r["legacy_fields"] or "{}")
    except ValueError:
        lf = {}
    own = lf.get("capture_id", "") or lf.get("capture_id_hand_attached", "")
    a_fail = res["check_a"].startswith("FAIL")
    quote_bad = res["check_b"].startswith("FAIL") and res["quote_status"] not in ("exact", "normalised")
    # (a) copy hashes, or (b) quote absent: another capture of the same URL that holds the quote -> re-attach
    if (a_fail or (quote_bad and res["quote_status"] in GENUINE_QUOTE)) and quote.strip() and r["evidence_id"] not in SKIP:
        from .verify import SHA64

        stated = set(SHA64.findall((r["notes"] or "") + " " + (r["verifier_notes"] or "")))
        cands = [sc for h in sorted(stated) for sc in v.copies.captures_by_sha(h)]  # the capture whose sha the row states
        cands += [sc for sc in v.copies.captures_of(r["url"]) if sc not in cands]  # then other captures of its URL
        for st, cid in cands:
            if cid == own:
                continue
            loc = quote_in_capture(v, st, cid, quote)
            if loc:
                out.update(reattach_capture=cid, corrected_locator=loc if loc != "found" else "")
                break
    sha_only = a_fail and all(p.strip().startswith("the row states sha256") for p in res["check_a"].removeprefix("FAIL: ").split(";"))
    if a_fail and not out["reattach_capture"]:
        if sha_only:  # FB-VER-11: another fetch of the source, not a damaged copy -> re-attach (listed), not a failure
            notes.append("(a) the row states another fetch's sha256; no capture with it holds the quote (re-attach to be made)")
        else:
            unresolved.append("(a) " + res["check_a"].removeprefix("FAIL: "))
    # (b) the quote
    if res["check_b"].startswith("FAIL") and not out["reattach_capture"]:
        qs = res["quote_status"]
        if qs in GENUINE_QUOTE:
            how = ""
            if c["data"] is not None:
                try:
                    _, text = doc_text(v, c)
                    how = ocr_found(text, quote)
                except Exception:  # an unreadable payload
                    how = ""
            out["ocr_found"] = how
            if not how:
                if recapture is not None and r["evidence_id"] not in SKIP:
                    rc = recapture(r)
                    out.update(recapture=rc.get("note", ""), new_capture_id=rc.get("capture_id", ""))
                    if rc.get("found"):
                        found_new = True
                        out["corrected_locator"] = rc.get("locator", "")
                    else:
                        genuine.append(
                            f"(b) quote {qs}, not in the copy after whitespace / OCR normalisation"
                            + (", nor in a fresh re-capture" if rc.get("capture_id") else f"; re-capture not made ({rc.get('note', '')})")
                        )
                else:
                    genuine.append(f"(b) quote {qs}, not in the copy after whitespace / OCR normalisation (no re-capture run)")
        elif qs == "fuzzy":
            unresolved.append("(b) quote fuzzy (OCR-level artefact)")
        elif res["check_b"].startswith("FAIL: quote found") or res["locator_check"].startswith("FAIL"):
            pass
        else:
            unresolved.append("(b) " + (res["check_b"].removeprefix("FAIL: ") or qs))
    if res["locator_check"].startswith("FAIL"):
        m = re.search(r"quote found at ([^,]+),", res["locator_check"])
        out["corrected_locator"] = out["corrected_locator"] or (f"p. {m.group(1)}" if m else res["quote_locator"])
        notes.append("locator corrected (artefact)")
    # (c) the value
    from .verify import MARKED

    if res["check_c"].startswith("FAIL") and (not quote.strip() or MARKED.match(quote)):
        unresolved.append("(c) no verbatim quote to read the value from")  # not 'absent from the quote': there is none
    elif res["check_c"].startswith("FAIL"):
        rule = precision_rule(quote, reported(r), r.get("unit_text", "") if hasattr(r, "get") else "")
        if rule:
            out["precision_rule"] = rule
        else:
            genuine.append("(c) value " + "/".join(f"{x:g}" for x, _ in reported(r)) + " not a quote number within its declared precision")
    elif res["check_c"] == "pass":
        out["precision_rule"] = "exact (" + (res["scale"] or "none") + ")"
    if genuine:
        status, klass = FAILED, "genuine failure"
    elif out["reattach_capture"] or (sha_only and not unresolved):
        status, klass = "unverified", "re-attach"  # verified on its superseding row, once ingested
    elif out["new_capture_id"] and found_new:
        status, klass = "unverified", "re-capture"
    elif unresolved:
        status, klass = "unverified", "unresolved"
    else:
        status, klass = "verified", "artefact resolved"
    out.update(status=status, klass=klass, genuine="; ".join(genuine), reason="; ".join(genuine + unresolved + notes))
    out["locator_checked"] = res["locator_check"].startswith("pass")
    return out, res


# ---- re-capture (D-RS-VER-02 2) ------------------------------------------------------------------------------------------
class Recapturer:
    """Re-captures a failed row's source and checks the new capture for the quote and value."""

    def __init__(self, v: Verifier, max_unblock: int):
        self.v = v
        self.max_unblock = max_unblock
        self.store_root = ROOT / "evidence" / "evkit" / "store"
        self.log: list[dict] = []

    def unblock_used(self) -> int:
        p = self.store_root / "unblock_usage.jsonl"
        return len(p.read_text().splitlines()) if p.exists() else 0

    def __call__(self, r) -> dict:
        from pipeline.evidence.normalize import extract_urls
        from pipeline.evkit.capture import Store

        prior = ROOT / "validation" / "restructure" / "verifypass" / "VER_RECAPTURES.csv"
        if not hasattr(self, "_prior"):
            self._prior = (
                pd.read_csv(prior, dtype=str, keep_default_na=False).drop_duplicates("evidence_id", keep="last").set_index("evidence_id")
                if prior.exists()
                else pd.DataFrame()
            )
        if len(self._prior) and r["evidence_id"] in self._prior.index:  # re-captured once already today: never again
            p = self._prior.loc[r["evidence_id"]]
            self.log.append(p.to_dict() | dict(evidence_id=r["evidence_id"]))
            if not p.capture_id:
                return dict(note="not made: " + (p.error[:200] or "capture failed"))
            st = Store(self.store_root)
            loc = quote_in_capture(self.v, st, p.capture_id, r["quote"]) if st.has(p.capture_id) else ""
            return dict(
                note=f"made {p.capture_id} (tier {p.tier}, HTTP {p.status})", capture_id=p.capture_id, found=bool(loc), locator="" if loc == "found" else loc
            )
        url = next(iter(extract_urls(r["url"])), "")
        if not url.startswith(("http://", "https://")):
            return dict(note="not made: no http(s) URL")
        args = [sys.executable, "-m", "pipeline.evkit.cli", "capture", url]
        if self.unblock_used() >= self.max_unblock:
            args.append("--no-unblock")
        try:
            p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            self.log.append(dict(evidence_id=r["evidence_id"], url=url, result="timeout"))
            return dict(note="not made: timeout")
        lines = [x for x in p.stdout.splitlines() if x.startswith("{")]
        info = json.loads(lines[-1]) if lines else {}
        cid = info.get("capture_id", "")
        self.log.append(
            dict(
                evidence_id=r["evidence_id"],
                url=url,
                capture_id=cid,
                status=info.get("status", ""),
                tier=info.get("tier", ""),
                error=(p.stderr.strip().splitlines() or [""])[-1][:300] if not cid else "",
            )
        )
        if not cid:
            return dict(note="not made: " + ((p.stderr.strip().splitlines() or ["capture failed"])[-1][:200]))
        st = Store(self.store_root)
        if info.get("status") and int(info["status"]) >= 400:
            return dict(note=f"made, HTTP {info['status']}", capture_id=cid)
        loc = quote_in_capture(self.v, st, cid, r["quote"])
        return dict(
            note=f"made {cid} (tier {info.get('tier')}, HTTP {info.get('status')})", capture_id=cid, found=bool(loc), locator="" if loc == "found" else loc
        )


# ---- superseding rows ----------------------------------------------------------------------------------------------------
def superseding_claims(rows: list[dict], store_root: Path) -> list[dict]:
    """Superseding claims for re-attached or re-captured rows, each pointing at its new capture."""
    from pipeline.restructure.stg_round2 import Builder

    B = Builder(store_root)
    out = []
    for g in rows:
        eid = g["evidence_id"]
        cid = g["reattach_capture"] or g["new_capture_id"]
        if not B.ensure_capture(cid):
            g["reason"] += f"; capture {cid} could not be placed in this worktree's store"
            continue
        c = B.as_claim(eid)
        root = eid
        while True:
            sup = (json.loads(B.Ei.loc[root, "legacy_fields"] or "{}").get("supersedes", "") or "").split(";")[0].strip()
            if not sup or sup not in B.Ei.index:
                break
            root = sup
        n = 1
        while f"{eid}-v{n}" in B.ids:
            n += 1
        new = f"{eid}-v{n}"
        how = (
            "re-attached to capture " + cid + ", another capture of the same URL that holds the quote"
            if g["reattach_capture"]
            else "re-captured today as " + cid + " (the row's copy did not hold the quote)"
        )
        sha = B.store.load(cid).payload_sha256
        how += f" (sha256 {sha})"
        c.update(
            claim_id=new,
            supersedes=eid,
            labels_from=root,
            capture_id=cid,
            capture_id_hand_attached="",
            verifier_status="unverified",
            page_or_figure=g["corrected_locator"] or c["page_or_figure"],
            notes=(c["notes"] + f" Capture-ref supersession (D-RS-VER-02 2): {how}; quote, value and labels unchanged.").strip(),
        )
        g["superseding_id"] = new
        out.append(c)
    return out


ARTEFACT_SUPERSEDED = "artefact (superseded; D-RS-VER-03"


def is_fade(eid: str) -> bool:
    """True for a FADE row or one of the FADE basis rows."""
    return eid.startswith("FADE") or eid in ("QS-RW-010", "QS-RW-013", "QS-RW-016")


def main(argv: list[str] | None = None) -> int:
    """Re-check failed rows (D-RS-VER-02a): a damaged copy, another capture, or a genuine failure."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ids", default="")
    ap.add_argument("--all-checked", action="store_true", help="every row whose last line is PASS or FAIL (the FB-VER-08 re-screen)")
    ap.add_argument("--decision", default="D-RS-VER-02a")
    ap.add_argument("--store", default=str(DEFAULT_STORE))
    ap.add_argument("--recapture", action="store_true")
    ap.add_argument("--max-unblock", type=int, default=0, help="this lane's cap on unblock-tier requests (counted in the store's log)")
    ap.add_argument("--append", action="store_true")
    ap.add_argument("--claims-out", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    from .verify import in_force_mask

    E = load_evidence()
    R = load_results()
    last = R.drop_duplicates("evidence_id", keep="last")
    ids = (
        a.ids.split(";") if a.ids else list(last[last.result.isin([PASS, FAIL])].evidence_id) if a.all_checked else list(last[last.result == FAIL].evidence_id)
    )
    # D-RS-VER-04 3c: a superseded row ruled an artefact keeps its artefact line; it is not re-classed
    ruled = set(last[last.reason.str.startswith(ARTEFACT_SUPERSEDED)].evidence_id)
    ids = [i for i in ids if i not in ruled]
    T = E[E.evidence_id.isin(set(ids))]
    inf = set(E[in_force_mask(E)].evidence_id)
    prior = last.set_index("evidence_id").reason.to_dict()
    prior_result = last.set_index("evidence_id").result.to_dict()
    v = Verifier(Copies(Path(a.store), DEFAULT_RAW_ROOTS), decision=a.decision)
    rec = Recapturer(v, a.max_unblock) if a.recapture else None
    rows, results = [], []
    for _, r in T.iterrows():
        g, res = classify(v, r, rec if r.evidence_id in inf else None)
        g.update(in_force=r.evidence_id in inf, prior_reason=prior.get(r.evidence_id, ""), prior_result=prior_result.get(r.evidence_id, ""))
        rows.append(g)
        res = dict(res)
        res.update(
            status=g["status"],
            reason=(g["klass"] + ": " + g["reason"]).strip(": "),
            result=PASS if g["status"] == "verified" else (res["result"] if res["result"] != PASS else FAIL),
            decision=a.decision,
            locator_check=(res["locator_check"] + (f"; corrected: {g['corrected_locator']}" if g["corrected_locator"] else "")),
            scale=g["precision_rule"] or res["scale"],
        )
        results.append(res)
    sup = [g for g in rows if g["klass"] in ("re-attach", "re-capture") and g["in_force"]]
    if a.out:  # every re-attach / re-capture row listed; FADE rows are handled apart (D-RS-VER-02a 5)
        L = pd.DataFrame(sup, columns=GENUINE_COLUMNS)
        L.assign(owner=["fadedefault" if is_fade(x) else "verifypass" for x in L.evidence_id]).to_csv(Path(a.out).with_name("VER_REATTACH.csv"), index=False)
    sup = [g for g in sup if not is_fade(g["evidence_id"]) and (g["reattach_capture"] or g["new_capture_id"])]
    if a.claims_out and sup:
        from pipeline.restructure.stg_ingest import TEMPLATE

        claims = superseding_claims(sup, ROOT / "evidence" / "evkit" / "store")
        Path(a.claims_out).parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(claims, columns=TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from"]).to_csv(
            a.claims_out, index=False, quoting=csv.QUOTE_NONNUMERIC
        )
    G = pd.DataFrame(rows, columns=GENUINE_COLUMNS)
    if a.out:
        G.to_csv(a.out, index=False)
        if rec is not None:
            pd.DataFrame(rec.log).to_csv(Path(a.out).with_name("VER_RECAPTURES.csv"), index=False)
    if a.append:
        append_results(results)
    print(len(G), "rows:", G.klass.value_counts().to_dict(), "| status:", G.status.value_counts().to_dict())
    if rec is not None:
        print("re-captures:", len(rec.log), "unblock log lines now:", rec.unblock_used())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
