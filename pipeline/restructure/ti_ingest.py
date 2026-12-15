"""The Information claims (D-RS-TI-01; staged as STG-TI-001..024) -> one claims file for pipeline.evidence.ingest.

Reads $MATCH_COMMS_DIR/inbox/claims_staged/claims_theinfo_2026-12-06.csv and captures_2026-12-06/manifest_theinfo.csv (the 5 archive.ph
.html captures; paywalled, so private), imports the 5 files into the evkit store given by --store with their ORIGINAL sha256 and
retrieval time (pipeline.evkit.capture.external_capture through stg_ingest's import_one; the manifest's sha256 must equal the
file's), and writes
  evidence/provenance/restructure/STG/claims_qs_ti.csv   the rows to ingest (collection QS, ids QS-TI-nnn), template columns plus
                                                          capture_id, stg_id, stg_file (no free-text stg_row: D-RS-STG-02f 1(b))
  validation/restructure/theinfo/TI_CAPTURES.csv          the 5 files: manifest vs file sha256, import status, capture id, private
  validation/restructure/theinfo/TI_ROWS.csv              one line per row built: staged id, house id, grade (staged -> built, why),
                                                          capture, located by evkit's locator or the flag and why
The KCS press release (customs.go.kr, 2026-07-09) is captured by evkit's HttpFetcher before this runs (KCS_CID); its two rows are
built here when that capture is in the store. theinfo_notes.md is never read. Nothing here writes the evidence tables.

Usage: python -m pipeline.restructure.ti_ingest --store evidence/evkit/store
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import pandas as pd

from pipeline.restructure.stg_ingest import COMMS, PAYWALL, TEMPLATE, import_one, sha_file

ROOT = Path(__file__).resolve().parents[2]
STAGED = COMMS / "claims_staged" / "claims_theinfo_2026-12-06.csv"
CAPDIR = COMMS / "captures_2026-12-06"
MANIFEST = CAPDIR / "manifest_theinfo.csv"
OUT = ROOT / "validation" / "restructure" / "theinfo"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_ti.csv"
NO_CAPTURE = "unverified: no capture"
KCS_CID = "C-a3fbee4e670effd4"
KCS_URL = "https://www.customs.go.kr/kcs/na/ntt/selectNttInfo.do?mi=2891&bbsId=1362&nttSn=10169303&nttSnUrl=9717628e7c614d981e762c9e73c587b1"
KEY = (
    " Independence: The Information is ONE source key across all its rows (QS-TI-001..024, -021a/b, -101; note 222);"
    " a relayed statement keeps the relay's grade."
)
OUTPUT_NOTE = " (Lane note, D-RS-TI-01: conv.output_mh100e_q is 0.19|0.36|0.66 since D-RS-CONVOUT-02e, not 0.19/0.36/0.5.)"

# The staged free-text provenance -> the house vocabulary (D-RS-STG-02 3(c): a relay of an official / company statement is official;
# the press and research institutes are independent)
PROV = {
    "press relay of company statement": "official",
    "press relay of named executive": "official",
    "press relay of government statement": "official",
    "press relay of named research institute": "independent",
    "press (anonymous sources)": "independent",
    "press (single anonymous source)": "independent",
    "press relay of unnamed experts": "independent",
    "press quote of anonymous broker": "independent",
    "press (anonymous smuggler, brokers, Huawei customers)": "independent",
    "press (unattributed in passage)": "independent",
    "press": "independent",
}
SOURCE_TYPE = {"news (subscriber)": "news"}
# the ruled grades (D-RS-TI-01) where they differ from the staged grade (all others: as staged)
GRADE = {"STG-TI-021a": ("B", "note 222 section 1: the 950DT price over 250,000 yuan on memory cost, B relayed (Huawei told clients); staged C")}
LABEL = {
    "STG-TI-009": (
        " Label (note 222 section 3): context for nonfab.rented.us_migr.lag_q / ramp_q (lane ussite): KYC friction by US"
        " providers is real even without the withdrawn cloud KYC rule. A context row, not a value."
    ),
    "STG-TI-008": (
        " Context row, not a value (note 222 section 3): single source, about 2-3k H100e, pre-rule (May 2024): too small and"
        " too early to bear on the 2026 migration states."
    ),
    "STG-TI-010": " Context row, not a value (note 222 section 3).",
    "STG-TI-018": (
        " The HS-code reading in these notes (8542.31, not 8542.32) is our inference, not the article's: recorded as the"
        " judgement row QS-TI-J01 (grade D). The KCS memory-code check (no 4Q24 spike) is blind to this route; it still"
        " stands against the ~7M direct 4Q24 stacks claim because this route is courier-scale and recent (note 222 section 2)."
    ),
    "STG-TI-017": " Read as tight supply (note 222 section 2); no volume.",
}


def staged() -> pd.DataFrame:
    """The staged claims."""
    return pd.read_csv(STAGED, dtype=str, keep_default_na=False)


def main() -> None:
    """Import the captures and write the claims file."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    a = ap.parse_args()
    from pipeline.evkit.capture import Store
    from pipeline.evkit.extract import extract
    from pipeline.evkit.locate import find_quote

    store = Store(Path(a.store))
    OUT.mkdir(parents=True, exist_ok=True)
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    have = set(E.evidence_id)
    S = staged()
    if {"QS-" + c[4:] for c in S.claim_id} & have:
        raise SystemExit("batch already ingested")

    # ---- captures: verify each sha256 first, then import (original hash and time; nothing fetched)
    M = pd.read_csv(MANIFEST, dtype=str, keep_default_na=False)
    log, cid_of = [], {}
    for r in M.itertuples():
        p = CAPDIR / r.file
        actual = sha_file(p) if p.exists() else ""
        status, cid = "", ""
        if actual != r.sha256.lower():
            status = f"refused: sha256 {actual or '(missing)'} differs from the manifest's"
        else:
            cap = import_one(
                store,
                p,
                r.url.strip(),
                r.sha256.lower(),
                r.retrieved,
                r.method,
                r.content_type,
                r.http,
                dict(manifest=MANIFEST.name, quinn_file=r.file, private=True),
            )
            cid, status = cap.capture_id, "imported"
            cid_of[r.file] = cid
        log.append(
            dict(
                file=r.file,
                url=r.url,
                manifest_sha256=r.sha256,
                file_sha256=actual,
                sha_match=actual == r.sha256.lower(),
                retrieved=r.retrieved,
                method=r.method,
                private=bool(PAYWALL.search("theinformation.com")),
                status=status,
                capture_id=cid,
                cited_by_rows=bool(S.notes.str.contains(r.file, regex=False).any()),
            )
        )
    pd.DataFrame(log).to_csv(OUT / "TI_CAPTURES.csv", index=False)

    docs: dict[str, object] = {}

    def locate(cid: str, quote: str) -> str:
        if cid not in docs:
            cap = store.load(cid)
            prob = store.verify_problem(cap)
            docs[cid] = prob or extract(store.payload(cap), cap.content_type, cap.final_url)
        d = docs[cid]
        if isinstance(d, str):
            return f"capture not intact: {d}"
        qm = find_quote(d, quote)
        return "" if qm.status in ("exact", "normalised", "fuzzy") else qm.status + (f": {qm.note}" if qm.note else "")

    out, rep = [], []

    def add(row: dict, cid: str, stg_id: str, staged_grade: str, why_grade: str = "") -> None:
        st = locate(cid, row["quote"]) if cid and row["quote"].strip() else ("no capture" if not cid and row["url"] else "")
        if st:
            row["verifier_status"] = NO_CAPTURE
            row["notes"] = (f"UNVERIFIED (D-RS-TI-01): the quote is not located in capture {cid} by evkit's locator ({st}); cannot move values. ") + row[
                "notes"
            ]
            cid = ""
        out.append(dict(row, capture_id=cid, stg_id=stg_id, stg_file=STAGED.name if stg_id.startswith("STG-") else "(lane THEINFO, D-RS-TI-01)"))
        rep.append(
            dict(
                stg_id=stg_id,
                house_id=row["claim_id"],
                grade=row["grade"],
                staged_grade=staged_grade,
                grade_why=why_grade,
                provenance=row["provenance"],
                capture_id=cid,
                located="yes" if cid else "",
                flag=st,
                verification_status=row["verifier_status"],
                supersedes=row["supersedes"],
                depends_on=row["depends_on"],
            )
        )

    by = {r.claim_id: r for r in S.itertuples()}
    file_of = {r.claim_id: next((f for f in cid_of if f in r.notes), "") for r in S.itertuples()}
    for r in S.itertuples():
        base = {k: getattr(r, k) for k in TEMPLATE}
        base["claim_id"] = "QS-" + r.claim_id[4:]
        base["source_type"] = SOURCE_TYPE.get(base["source_type"], base["source_type"])
        base["provenance"] = PROV[base["provenance"]]
        base["notes"] += KEY + LABEL.get(r.claim_id, "")
        try:
            float(base["value"] or 0)
        except ValueError:  # a date is not a number: it goes to notes (as STG-USS-026's status, D-RS-STG-01e)
            base["notes"] += f" Date: {base['value']} (staged as the value, unit {base['unit']})."
            base["value"] = ""
        if "0.19/0.36/0.5" in base["notes"]:
            base["notes"] += OUTPUT_NOTE
        base["notes"] += f" Staged as {r.claim_id} (Quinn, {STAGED.name}); provenance staged as '{r.provenance}'."
        cid = cid_of.get(file_of[r.claim_id], "")
        if r.claim_id == "STG-TI-021":  # two claims in one quote: split (D-RS-TI-01 3)
            s1, s2 = r.quote.split(" That chip delivers ")
            a_ = dict(
                base,
                claim_id="QS-TI-021a",
                quote=s1,
                quantity="Huawei raised the suggested price of Ascend 950DT to more than 250,000 yuan (~$37,000) because of HBM cost and scarcity",
                grade="B",
            )
            a_["notes"] += " Split from STG-TI-021 (price sentence). Grade C -> B: " + GRADE["STG-TI-021a"][1] + "."
            add(a_, cid, r.claim_id, r.grade, GRADE["STG-TI-021a"][1])
            b_ = dict(
                base,
                claim_id="QS-TI-021b",
                quote="That chip delivers " + s2,
                item="ti.huawei_950dt.raw_speed_vs_h100",
                quantity="Ascend 950DT delivers half of the raw speed of Nvidia's H100 (precision and dense / sparse unstated)",
                value="0.5",
                low="",
                high="",
                unit="ratio (basis unstated)",
                uncertainty_type="approximate",
                grade="C",
            )
            b_["notes"] += (
                " Split from STG-TI-021 (raw-speed sentence). Testimony: corroborates ROUT-003's 0.505 H100e per 950-class chip"
                " (dense 8-bit, 1 PFLOP/s / 1,979 TFLOP/s) but is not on its basis (precision and dense / sparse unstated,"
                " a round 'half', unattributed): not a second A/B source on that quantity, moves nothing (RRFIX test,"
                " TI_RRFIX.csv)."
            )
            add(b_, cid, r.claim_id, r.grade)
            continue
        if r.claim_id == "STG-TI-023":
            kcs = store.has(KCS_CID) if KCS_CID in store.index() else False
            if kcs:
                base["depends_on"] = "QS-TI-K01;QS-TI-K02"
                base["notes"] += (
                    " The KCS statement it relays is captured (KCS press release, 2026-07-09, evkit capture "
                    f"{KCS_CID}): QS-TI-K01 (all trade-security violations to end-May 2026, 7,703 억 원) and QS-TI-K02"
                    " (illegal strategic-goods exports 2,430 억 원, 31.5% of the total: the article's 'a third')."
                    " All trade-security violations, not HBM-specific (note 222 section 2)."
                )
            else:
                base["verifier_status"] = NO_CAPTURE
                base["notes"] += " The KCS statement it relays is not captured: unverified until captured (note 222 section 2)."
        add(base, cid, r.claim_id, r.grade)
        if r.claim_id == "STG-TI-013":  # the leak superseded by the published rule (D-RS-TI-01 5)
            sup = dict(base, claim_id="QS-TI-013-l1", grade="D", supersedes="QS-TI-013", depends_on="IFR-17")
            sup.pop("verifier_status", None)
            sup["verifier_status"] = base["verifier_status"]
            sup["notes"] = base["notes"] + (
                " Superseded (D-RS-TI-01 5): grade C -> D. The leaked count (seven countries, incl. Norway and"
                " South Africa) is contradicted by the published IFR, which names five: Indonesia,"
                " Malaysia, Singapore, Brazil and Thailand (IFR-17, A; also RT11-019, A)."
            )
            add(sup, cid, r.claim_id, r.grade, "contradicted by grade-A rule text (IFR-17)")
        if r.claim_id == "STG-TI-017":  # its own row (D-RS-TI-01)
            q = "The precise extent of the memory smuggling efforts isn’t clear"
            x = dict(
                base,
                claim_id="QS-TI-101",
                item="ti.hbm_smuggling.extent",
                value="",
                low="",
                high="",
                unit="qualitative",
                uncertainty_type="qualitative",
                derivation="",
                quote=q,
                quantity="The extent of HBM smuggling to China is not known to the article (no volume given)",
                provenance="independent",
                grade="C",
            )
            x["notes"] = (
                "Built by lane THEINFO from the sentence STG-TI-017's notes quote (note 222 section 2: ingest it, C). The article"
                " gives no volume." + KEY + " Source row STG-TI-017."
            )
            add(x, cid, "STG-TI-017 (notes)", "")
    if KCS_CID in store.index():  # the KCS press release, B, all trade-security violations (D-RS-TI-01)
        k = dict.fromkeys(TEMPLATE, "")
        k.update(
            source_title="Korea Customs Service press release '관세청, 무역안보 침해 범죄 역대 최대 적발' (posted 2026-07-09; attachment dated 260706)",
            url=KCS_URL,
            date="2026-07-09",
            as_of="2026-05",
            source_type="press release",
            provenance="official",
            grade="B",
            verifier_status="unverified",
            page_or_figure="body; table 《관세청 무역안보 침해범죄 적발현황》",
        )
        k1 = dict(
            k,
            claim_id="QS-TI-K01",
            item="kcs.trade_security_violations.detected.2026-01_05",
            value="7703",
            unit="KRW 100 million (억 원)",
            uncertainty_type="point",
            quantity="Korea Customs Service: trade-security violations detected, Jan to end-May 2026 (all"
            " categories: origin-disguised detour exports and illegal strategic-goods exports)",
            quote="올해 5월 말 기준 7,703억 원 규모의 무역안보 침해 범죄를 적발했다고 밝혔다",
            notes=(
                "770.3 bn won, above the 2025 full year (6,556 억 원). All trade-security violations, not HBM-specific (note 222"
                " section 2): 5,273 억 원 origin-disguised detour exports and 2,430 억 원 illegal strategic-goods exports."
                " Graded B as main ruled for a captured KCS release. The source of STG-TI-023's relay."
            ),
        )
        k2 = dict(
            k,
            claim_id="QS-TI-K02",
            item="kcs.strategic_goods_illegal_exports.detected.2026-01_05",
            value="2430",
            unit="KRW 100 million (억 원)",
            uncertainty_type="point",
            quantity="Korea Customs Service: illegal strategic-goods exports detected, Jan to end-May 2026 (11 cases)",
            quote="전략물자 불법수출 11 61 13 307 53 1,914 34 1,983 11 2,430",
            notes=(
                "Table row (cases and 억 원 for 2022, 2023, 2024, 2025, 2026 to May): the last pair, 11 cases and 2,430 억 원, is"
                " Jan-May 2026; 31.5% of 7,703 (the article's 'a third'). All strategic goods, not HBM-specific."
            ),
        )
        for x in (k1, k2):
            add(x, KCS_CID, "(lane THEINFO: KCS capture)", "")
    j = dict.fromkeys(TEMPLATE, "")
    j.update(
        claim_id="QS-TI-J01",
        quantity="HS code under which the decoy-processor HBM packages would be declared: 8542.31 (processors), not 8542.32 (memories): our inference",
        item="ti.hbm_smuggling.decoy_route.hs_code",
        value="",
        unit="qualitative",
        uncertainty_type="qualitative",
        as_of="2026-11",
        source_title="Judgement: lane THEINFO's HS mapping of The Information's decoy route (not the article's)",
        date="2026-12-06",
        source_type="judgement",
        provenance="independent",
        grade="D",
        derivation=(
            "The article says the packages are declared 'under the processor's classification code'; a processor package is"
            " HS 8542.31 and memories 8542.32, so the route would not show in KR->CN 8542.32 (and may ship from TW / SE Asia,"
            " not KR). Our inference, not the article's (note 222 section 2)."
        ),
        depends_on="QS-TI-018",
        verifier_status="unverified",
        notes=(
            "Derivation note at D (D-RS-TI-01 4). Consequence: the KCS memory-code check (no 4Q24 spike in 8542.32 to CN+HK) is"
            " blind to this route; it still stands against the ~7M direct 4Q24 stacks claim (QS-SEMI-014-l2), because the"
            " route is courier-scale and recent ('in recent years')."
        ),
    )
    add(j, "", "(lane THEINFO: judgement)", "")
    # depends_on before dependants
    ids = {x["claim_id"] for x in out}
    order, placed, pend = [], set(), list(out)
    while pend:
        rest = [x for x in pend if not ({d for d in x["depends_on"].split(";") if d in ids} <= placed)]
        for x in pend:
            if x not in rest:
                order.append(x)
                placed.add(x["claim_id"])
        if len(rest) == len(pend):
            raise SystemExit("depends_on cycle")
        pend = rest
    cols = TEMPLATE + ["capture_id", "stg_id", "stg_file"]
    pd.DataFrame(order)[cols].to_csv(CLAIMS_OUT, index=False, quoting=csv.QUOTE_NONNUMERIC)
    R = pd.DataFrame(rep)
    R.to_csv(OUT / "TI_ROWS.csv", index=False)
    print(R[["house_id", "grade", "staged_grade", "located", "flag"]].to_string(index=False))
    print("captures:", json.dumps(pd.DataFrame(log).status.value_counts().to_dict()), "rows:", len(out))


if __name__ == "__main__":
    main()
