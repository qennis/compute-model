"""The shared rows (D-RS-MDSWEEP-01) whose evidence ended only in a research .md handoff, re-derived from captures.

For each parameter in SPEC, the primary sources the handoff summarised (its claim rows, by evidence id) were captured with evkit
(validation/restructure/mdsweep/captures_2026-12-09/manifest.csv: one row per capture, sha256). This module
  claims    writes evidence/provenance/restructure/MDSWEEP/claims_mdsweep.csv:
              - MDS-001..: one row per primary claim re-read from its capture (the claim's fields as recorded, the capture id in the
                capture_id column, so the ingest checks the quote against the capture's bytes);
              - MDS-J01..: one judgement row per parameter (grade D, self-authored), superseding the .md-cited proposal row (Q?-P..) so the
                phase-7 proposals check reads the adoption through it (pipeline.evidence.inforce); depends_on = its MDS rows.
            and the capture manifest. Then: python -m pipeline.evidence.ingest <claims> --collection MDSWEEP --no-fetch ...
  apply     rewrites each parameter's derivation (evidence/tables/derivations.csv: method judgement, the values, a grade cap where the
            evidence only bounds the row, a reason with no .md path that logs the before-range), its parameter_rows note (no .md
            path), registers the MDS-J rows as self-authored, and writes validation/restructure/mdsweep/MDSWEEP_ROWS.csv.
Values move only by the range rule; where captured evidence states a different value an advocate / skeptic pair is recorded in
the decision entries (D-RS-MDSWEEP-01a..) and the value here follows its ruling.

Usage: python -m pipeline.restructure.mdsweep claims|apply PARAM [PARAM ...] | --all
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

import pandas as pd
from pipeline.paths import data_dir

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "evidence" / "tables"
OUT = ROOT / "validation" / "restructure" / "mdsweep"
CAPDIR = OUT / "captures_2026-12-09"
CLAIMS = ROOT / "evidence" / "provenance" / "restructure" / "MDSWEEP" / "claims_mdsweep.csv"
DEC = "D-RS-MDSWEEP-01"
JTITLE = "ChinaTalk compute model: judgement re-derived from captured evidence (D-RS-MDSWEEP-01)"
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
    "capture_id",
]

# Primary claim rows re-read from captures: evidence id -> MDS id (stable: append only).
SRC = {
    "Q4-2-046": "MDS-001",
    "Q4-2-041": "MDS-002",
    "Q4-3-028": "MDS-003",
    "Q4-3-037": "MDS-004",
    "Q4-2-040": "MDS-005",
    "Q4-3-030": "MDS-006",
    "Q4-2-026": "MDS-007",
    "Q4-2-004": "MDS-008",
    "Q4-2-043": "MDS-009",
    "Q4-3-036": "MDS-010",
    "Q4-3-025": "MDS-011",
    "Q4-3-001": "MDS-012",
    "Q4-3-002": "MDS-013",
    "Q4-2-020": "MDS-014",
    "Q4-2-007": "MDS-015",
    "Q4-1-026": "MDS-016",
    "Q4-2-023": "MDS-017",
    "Q6-3-030": "MDS-018",
    "Q6-1-038": "MDS-019",
    "Q6-2-024": "MDS-020",
    "Q6-2-033": "MDS-021",
    "Q6-1-011": "MDS-022",
    "Q6-1-019": "MDS-023",
    "Q5-R1-003": "MDS-024",
    "Q5-R1-009": "MDS-025",
    "Q5-R1-010": "MDS-026",
    "Q5-R1-012": "MDS-027",
    "Q5-R1-013": "MDS-028",
    "Q5-R1-038": "MDS-029",
    "Q7-A-086": "MDS-030",
    "Q7-A-088": "MDS-031",
    "Q7-A-032": "MDS-032",
    "Q7-A-104": "MDS-033",
    "Q7-B-066": "MDS-034",
    "Q7-A-021": "MDS-035",
    "Q7-C-102": "MDS-036",
    "Q7-C-033": "MDS-037",
    "Q7-C-011": "MDS-038",
    "Q7-C-077": "MDS-039",
    "Q7-C-016": "MDS-040",
    "Q7-C-086": "MDS-041",
    "Q7-C-072": "MDS-042",
    "Q7-C-107": "MDS-043",
    "Q7-C-001": "MDS-044",
    "Q7-C-009": "MDS-045",
    "Q7-C-034": "MDS-046",
    "Q7-C-082": "MDS-047",
    "Q7-C-113": "MDS-048",
    "Q7-C-047": "MDS-049",
    "Q7-C-085": "MDS-050",
    "Q7-C-022": "MDS-051",
    "Q7-C-119": "MDS-052",
    "Q4-4-003": "MDS-053",
    "Q4-4-008": "MDS-054",
}
# New primary claims with no earlier evidence row (the handoff named them without a claim id): id -> fields.
NEW: dict[str, dict] = {}

# parameter -> its re-derivation. ev: the primary rows (evidence ids of SRC / NEW); v: low|central|high after (None = unchanged);
# cap: grade cap ("D" = judgement with bounding evidence only; "" = no cap); kind: judgement | construction; why: the row's own reason.
SPEC: dict[str, dict] = {}


def spec(param: str, ev: list[str], why: str, cap: str = "D", kind: str = "judgement", v: tuple | None = None, prop: str = "", keep_old: bool = False) -> None:
    """Register one row's re-derivation spec."""
    SPEC[param] = dict(ev=ev, why=why, cap=cap, kind=kind, v=v, prop=prop, keep_old=keep_old)


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(T / name, dtype=str, keep_default_na=False)


def store_index() -> dict[str, str]:
    """URL -> the latest capture id in the store index."""
    out: dict[str, str] = {}
    for line in open(ROOT / "evidence" / "evkit" / "store" / "index.jsonl", encoding="utf-8"):
        j = json.loads(line)
        out[j["url"]] = j["cid"]  # the latest capture of a URL
    return out


def capture_meta(cid: str) -> dict:
    """A stored capture's manifest fields (id, url, time, sha256, size)."""
    from pipeline.evkit.capture import Store

    s = Store(ROOT / "evidence" / "evkit" / "store")
    c = s.load(cid)
    p = s.payload(c)
    return dict(
        name=cid,
        url=c.url,
        file=cid,
        sha256=hashlib.sha256(p).hexdigest(),
        http=c.http_status,
        bytes=len(p),
        retrieved=c.fetched_at,
        method=f"evkit capture, tier {c.tier}",
    )


def jid(param: str) -> str:
    """The judgement id of a row, by its position in SPEC."""
    return f"MDS-J{list(SPEC).index(param) + 1:02d}"  # spec order (append only)


def old_values(param: str) -> tuple[str, str, str]:
    """A parameter's current low, central and high from its params file."""
    pr = _read("parameter_rows.csv").set_index("param_id").loc[param]
    rows = list(csv.reader(open(ROOT / pr.file, encoding="utf-8")))
    v = dict(zip(rows[0], rows[int(pr.row)]))
    return v["value_low"], v["value_central"], v["value_high"]


def proposal_of(param: str) -> str:
    """The evidence ids the sweep family file proposed for a parameter."""
    fam = pd.read_csv(data_dir() / "MD_SWEEP_FAMILY.csv", dtype=str)
    return fam.set_index("param_id").loc[param, "evidence_ids"]


def claims(params: list[str]) -> None:
    """Write the claims for the given rows' captured evidence."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    E = _read("evidence.csv").set_index("evidence_id")
    have = set(E.index)
    idx = store_index()
    rows = []
    if CLAIMS.exists():
        prev = pd.read_csv(CLAIMS, dtype=str, keep_default_na=False)
        rows = [r for r in prev.to_dict("records")]
    done = {r["claim_id"] for r in rows}
    need = sorted({e for p in params for e in SPEC[p]["ev"]})
    for e in need:
        mid = SRC.get(e) or e
        if mid in done or mid in have:
            continue
        if e in NEW:
            r = dict(NEW[e])
            r["claim_id"] = e
        else:
            s = E.loc[e]
            lf = json.loads(s.legacy_fields) if s.legacy_fields.startswith("{") else {}
            from pipeline.restructure.mdsweep_spec import HK01

            url = HK01 if "hk01.com" in s.url else s.url
            cid = idx.get(url, "")
            if not cid:
                raise SystemExit(f"{e}: {s.url} has no capture in the store")
            r = dict(
                claim_id=mid,
                quantity=s["quantity"],
                item=s["item"],
                value=s.value,
                low=s.low,
                high=s.high,
                unit=s.unit_text or lf.get("unit", ""),
                uncertainty_type=s.uncertainty_type,
                as_of=s.as_of,
                source_title=s.source_title,
                url=url,
                date=lf.get("date", s.as_of),
                page_or_figure=s.locator,
                quote=s.quote,
                quote_en=s.quote_en,
                source_type=s.source_type,
                provenance=s.provenance if s.provenance in ("official", "independent", "third-party commercial", "unclear or leaked", "vendor") else "",
                grade=s.grade,
                derivation=s.derivation,
                depends_on="",
                verifier_status="unverified",
                verifier_notes="",
                supersedes="",
                notes=f"{DEC}: the claim of {e} (as recorded), re-read from evkit capture {cid}. {s.notes}".strip(),
                capture_id=cid,
            )
        from pipeline.restructure.mdsweep_spec import QUOTE

        if e in QUOTE:
            q = QUOTE[e]
            for k in ("quote", "value", "low", "high"):
                if k in q:
                    r[k] = q[k]
            if q.get("quote"):
                r["quote_en"] = ""
            if q.get("note"):
                r["notes"] = f"{r['notes']} Quote re-cut to the capture: {q['note']}"
        rows.append(r)
        done.add(r["claim_id"])
    for p in params:
        j = jid(p)
        if j in done or j in have:
            continue
        sp = SPEC[p]
        old = old_values(p)
        new = sp["v"] or old
        pr = _read("parameter_rows.csv").set_index("param_id").loc[p]
        deps = [SRC.get(e, e) for e in sp["ev"]]
        prop = sp["prop"] or proposal_of(p)
        rows.append(
            dict(
                claim_id=j,
                quantity=p,
                item=f"re-derived values for the model parameter {p} ({DEC})",
                value=new[1],
                low=new[0],
                high=new[2],
                unit=pr.unit,
                uncertainty_type="judgement range (low | central | high)" if new[0] or new[2] else "judgement value",
                as_of="2026-12-09",
                source_title=JTITLE,
                url="",
                date="2026-12-09",
                page_or_figure="",
                quote="",
                quote_en="",
                source_type="model judgement",
                provenance="",
                grade="D",
                derivation=" ".join(sp["why"].split()),
                depends_on=";".join(deps),
                verifier_status="unverified",
                verifier_notes="",
                supersedes=prop if not sp["keep_old"] else "",
                notes=(
                    f"{DEC}: our judgement, re-derived from captured evidence only ({', '.join(deps) or 'none: a construction'}); "
                    + (
                        f"replaces the handoff transcription {prop} as the row's evidence"
                        if not sp["keep_old"]
                        else f"the derivation no longer cites {prop} (a research-memo row other parameters read; not superseded)"
                    )
                    + f". Before {'|'.join(old)}."
                ),
                capture_id="",
            )
        )
        done.add(j)
    CLAIMS.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=TEMPLATE).to_csv(CLAIMS, index=False)
    # the capture manifest: every capture a re-derived row cites
    CAPDIR.mkdir(parents=True, exist_ok=True)
    mf = CAPDIR / "manifest.csv"
    old_m = pd.read_csv(mf, dtype=str, keep_default_na=False) if mf.exists() else pd.DataFrame()
    seen = set(old_m.name) if len(old_m) else set()
    add = []
    for r in rows:
        c = r.get("capture_id", "")
        if c and c not in seen:
            m = capture_meta(c)
            m["description"] = f"{r['claim_id']}: {r['source_title'][:160]}"
            add.append(m)
            seen.add(c)
    if add:
        pd.concat([old_m, pd.DataFrame(add)]).to_csv(
            mf, index=False, columns=["name", "url", "file", "sha256", "http", "bytes", "retrieved", "method", "description"]
        )
    print(f"{len(rows)} claim rows; {len(add)} new manifest rows")


def apply(params: list[str], commit: str = "") -> None:
    """Write the re-derived derivations for the given rows."""
    D = _read("derivations.csv")
    E = _read("evidence.csv").set_index("evidence_id")
    PR = _read("parameter_rows.csv")
    SA = pd.read_csv(T / "self_authored.csv", dtype=str, keep_default_na=False)
    log = []
    for p in params:
        sp = SPEC[p]
        j = jid(p)
        if j not in E.index:
            raise SystemExit(f"{j} is not ingested")
        old = old_values(p)
        new = sp["v"] or old
        deps = [SRC.get(e, e) for e in sp["ev"]]
        caps = [json.loads(E.loc[d, "legacy_fields"]).get("capture_id", "") for d in deps]
        i = D.index[D.param_id == p][0]
        before = D.loc[i]
        args = {"value_low": new[0], "value_central": new[1], "value_high": new[2]}
        if sp["cap"]:
            args["grade_cap"] = {
                "grade": sp["cap"],
                "reason": (
                    "a judgement: no primary source states the quantity on the row's basis; the captured evidence only bounds it"
                    if sp["kind"] == "judgement"
                    else "a construction of the model, not a quantity any source measures"
                ),
            }
        evtxt = "; ".join(f"{d} (capture {c})" for d, c in zip(deps, caps)) or "none (a construction)"
        lead = (
            f"the handoff transcription {sp['prop'] or proposal_of(p)} is superseded by {j} (our judgement, grade D)"
            if not sp["keep_old"]
            else f"the research-memo row {sp['prop'] or proposal_of(p)} is no longer cited (other rows read it; not superseded); {j} is our judgement (grade D)"
        )
        reason = (
            f"[{DEC}] Re-derived from captured evidence only; {lead}. {' '.join(sp['why'].split())} Evidence: {evtxt}. Before: {'|'.join(old)} "
            f"({before.method}, {before.function.split(':')[-1]}, evidence {before.evidence_ids}); after: {'|'.join(new)}"
            f"{' (central unchanged)' if new[1] == old[1] else ' (CENTRAL MOVED)'}."
        )
        m8 = re.search(r"Range rule \(phase 8, question 1, [^)]*\): .*?(?:PERT mode: [-0-9.e| ]*\d|values \[[^\]]*\]|values [-0-9.e| ]*\d)", before.reason)
        if m8:  # the phase-8 reconciliation the handoff_range check reads (D-RS-MDSWEEP-01c)
            reason += f" Phase-8 reconciliation, kept: {m8.group(0)}."
        if re.search(r"(?<!CONVENTIONS)\.md\b", reason):
            raise SystemExit(f"{p}: the reason names a .md path: {re.findall(r'\S*\.md\b\S*', reason)}")
        D.loc[i, ["method", "function", "evidence_ids", "args", "reason"]] = [
            "judgement",
            "pipeline.derivations.methods:judgement",
            ";".join([j, *deps]),
            json.dumps(args),
            reason,
        ]
        k = PR.index[PR.param_id == p][0]
        note = PR.loc[k, "note"]
        note2 = re.sub(r";\s*[\w./-]+\.md[^;)\]]*", "", note)  # "(Q4-P09; research/Q4/model_handoff.md section 2)"
        note2 = re.sub(r"[\w./-]+\.md\b", "the research handoff", note2)
        PR.loc[k, "note"] = note2.strip() + f" [{DEC}: re-derived from captured evidence, {j}]"
        if j not in set(SA.evidence_id):
            SA.loc[len(SA)] = [j, f"Our judgement re-deriving {p} from captured evidence ({DEC}); grade D", DEC]
        log.append(
            dict(
                param_id=p,
                old="|".join(old),
                new="|".join(new),
                moved_central="y" if new[1] != old[1] else "n",
                kind=sp["kind"],
                grade_cap=sp["cap"],
                judgement_row=j,
                evidence=";".join(deps),
                captures=";".join(caps),
            )
        )
    D.to_csv(T / "derivations.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    PR.to_csv(T / "parameter_rows.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    SA.to_csv(T / "self_authored.csv", index=False, lineterminator="\n")
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / "MDSWEEP_ROWS.csv"
    prev = pd.read_csv(f, dtype=str, keep_default_na=False) if f.exists() else pd.DataFrame()
    allr = pd.concat([prev[~prev.param_id.isin(params)] if len(prev) else prev, pd.DataFrame(log)])
    allr.to_csv(f, index=False)
    print(pd.DataFrame(log)[["param_id", "old", "new", "moved_central"]].to_string())


from pipeline.restructure.mdsweep_spec import load as _load, load_more as _load_more  # noqa: E402  (specs beside this module)

_load(spec, NEW)
_load_more(spec, NEW)


def main() -> None:
    """Dispatch the subcommand."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["claims", "apply"])
    ap.add_argument("params", nargs="*")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    ps = sorted(SPEC) if a.all else a.params
    bad = [p for p in ps if p not in SPEC]
    if bad:
        raise SystemExit(f"no spec: {bad}")
    claims(ps) if a.cmd == "claims" else apply(ps)


if __name__ == "__main__":
    main()
