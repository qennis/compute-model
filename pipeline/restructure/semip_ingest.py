"""Paid SemiAnalysis captures (private; D-RS-SEMIP-01) and STG-SEMIP-001..030 -> QS-SEMIP rows.

PRIVATE PAID CONTENT. The captures live in $MATCH_PRIVATE_DIR/semianalysis_paid_2026-12-07/ (outside every repo). This module never
writes capture bytes or capture text anywhere in the repo: it
  --import   imports every manifest file into the worktree's gitignored evkit store (external_capture, tier import, original sha256
             and time) with capture.json extra private true, and appends them to evidence/evkit/PRIVATE_CAPTURES.csv (no raw-layer copy:
             the rows never name a capture through the "evkit capture" note or a capture_id column, so ingest exports nothing);
  (always)   builds evidence/provenance/restructure/STG/claims_qs_semip.csv from the staged values and this module's SHORT quotes and
             its own notes (nothing copied from the staged notes), checks each short quote against its capture's text in memory
             (whitespace, quote marks and link-markup spaces normalised), and writes validation/restructure/semip/SEMIP_ROWS.csv
             (found Y/N, never text).
Then: python -m pipeline.evidence.ingest evidence/provenance/restructure/STG/claims_qs_semip.csv --collection QS --no-fetch ...

Usage: python -m pipeline.restructure.semip_ingest [--import --store DIR]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import unicodedata
from pathlib import Path

import pandas as pd

from pipeline.restructure.stg_ingest import TEMPLATE
from pipeline.paths import private_dir

ROOT = Path(__file__).resolve().parents[2]
PRIV = private_dir() / "semianalysis_paid_2026-12-07"
STAGED = PRIV / "claims_semianalysis_paid_2026-12-07.csv"
MANIFEST = PRIV / "manifest_semianalysis_paid.csv"
OUT = ROOT / "validation" / "restructure" / "semip"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs_semip.csv"
PRIVATE_LIST = ROOT / "evidence" / "evkit" / "PRIVATE_CAPTURES.csv"
DEC = "D-RS-SEMIP-01"
GROUP = "Independence group: SemiAnalysis + Epoch-Huawei (one source; D-RS-STG-01b 3)."
SOURCE_TYPE = "analyst newsletter"  # an existing label (the staged 'analyst newsletter (paid)' kept in notes)

# per staged row: the capture file the short quote is read from ("" = no text quote: the value is a printed chart label or a chart
# reading, located in the png named in `chart`), the SHORT quote, the grade, and this module's own notes / overrides
R: dict[str, dict] = {
    "001": dict(
        f="[withheld-capture].html",
        q="Nvidia can ship almost 350k of H20 for the remainder of the year",
        g="C",
        n="Legal (licensed) China-compliant supply, not smuggled; read as an upper bound for the rest of 2025.",
    ),
    "002": dict(
        f="[withheld-capture].html",
        q="Shipped levels have stagnated at a level that is only a fraction of the US",
        g="D",
        chart="[withheld-capture].png",
        n="Chart reading (no axis values): China / US shipped 8-bit FLOPs about 0.06 in 2026 (0.04-0.08; the independent re-read "
        "gave about 0.059), China flat 2025 to 2026. Conditional scenario of Sep 2025 (no new Nvidia / AMD chips).",
    ),
    "003": dict(
        f="[withheld-capture].html",
        q="there is an annual decrease in total FLOPS and memory bandwidth deployed in China",
        g="D",
        chart="[withheld-capture].png",
        value="0.75",
        low="0.70",
        high="0.80",
        unit="fraction (2026/2025)",
        unc="stated range (chart reading, two readings)",
        quantity="China shipped memory bandwidth 2026 / 2025 under the Sep 2025 no-new-Nvidia + HBM-bottleneck scenario (chart reading)",
        n="Chart reading, no axis values: the staged reading about 0.8x and the spot-check's pixel re-read about 0.70x "
        "(D-RS-SEMIP-01 2); the range covers both. Conditional scenario, not a central forecast.",
    ),
    "004": dict(
        f="",
        q="",
        g="D",
        chart="[withheld-capture].png",
        n="Printed chart data label (not a pixel reading), row 'By FLOPs': China 4.0% of 2026 accelerator FLOPs, domestic "
        "production included (restricted ex-China 5.5%, unrestricted 90.5%). No text quote carries the number; the chart's "
        "accompanying sentence is QS-SEMI-036 (< 10%). FLOPs basis FP4 or best dtype (staged).",
    ),
    "005": dict(
        f="",
        q="",
        g="D",
        chart="[withheld-capture].png",
        n="Printed chart data label, row 'By Units': 19.9% (2026). No text quote carries the number (the accompanying sentence is about FLOPs, QS-SEMI-036).",
    ),
    "006": dict(
        f="",
        q="",
        g="D",
        chart="[withheld-capture].png",
        n="Printed chart data label, row 'By Power' (TDP GW): 11.6% (2026). No text quote carries the number (the accompanying "
        "sentence is about FLOPs, QS-SEMI-036).",
    ),
    "007": dict(
        f="[withheld-capture].html",
        q="China reports 75x more server value from Taiwan than Taiwan says it ships",
        g="C",
        chart="[withheld-capture].png",
        n="Grade B staged -> C (D-RS-SEMIP-01 2). Chart labels 2x / 5x / 52x / 139x / 75x (2022 / 2023 / 2024 / 2025 / 2026 "
        "YTD), HS 8471.50; chart footnote names Taiwan Customs FSCE010R, China GAC and US Census. Re-computed by the lane from "
        "UN Comtrade (SEMIP_COMTRADE.csv), not taken from this row.",
    ),
    "008": dict(
        f="[withheld-capture].html",
        q="at least ~11 billion dollars of value in 2026",
        g="C",
        n="LABEL: the referent of the source's 'this dollar amount' is not defined in the text (it follows Taiwan-export ASP "
        "charts), and 'via SE Asia' in the quantity is this row's reading, not the source's (spot-check).",
    ),
    "009": dict(
        f="[withheld-capture].html",
        q="Many chips are reexported from the US as well. We believe it's the largest source in fact.",
        g="D",
        n="A belief statement; no volume.",
    ),
    "010": dict(
        f="[withheld-capture].html",
        q="significantly more shipments of GPUs coming out of the upstream countries in the supply chain than there are datacenters",
        g="C",
        n="Grade B staged -> C. Method statement (supply vs downstream installs, ex-China). LABEL: tying the 1.5GW figure "
        "(QS-SEMI-037) to this residual is an inference of the staged row, not stated in this passage (spot-check).",
    ),
    "011": dict(
        f="[withheld-capture].html",
        q="it will likely take 1-2 years for the ban to become effective",
        g="C",
        n="April 2026 analysis republished; the 1.5 midpoint is the row's.",
    ),
    "012": dict(f="[withheld-capture].html", q="Bans all DUV tools, regardless of capability", g="C", n="MATCH Act scope as described."),
    "013": dict(
        f="[withheld-capture].html",
        q="Recent revisions soften the language on servicing, remove mandatory rejection of repair and maintenance licenses",
        g="C",
        n="Bears on the servicing assumptions; no number.",
    ),
    "014": dict(
        f="[withheld-capture].html",
        q="passing MATCH would be the specific piece of legislation that provokes the strongest response from the Chinese government",
        g="D",
        n="Expectation; no number.",
    ),
    "015": dict(
        f="[withheld-capture].html",
        q="to 3-4GW a year in 2026–2027",
        g="C",
        n="Five named operators (Alibaba, Tencent, Huawei, ByteDance, Baidu); a demand-side (power) figure, not chips.",
    ),
    "016": dict(
        f="[withheld-capture].html",
        q="Since November 2025, new state-funded datacenters have been required to use domestic AI chips",
        g="C",
        n="Demand pull for domestic chips; no volume.",
    ),
    "017": dict(
        f="[withheld-capture].html",
        q="The Department of Commerce now also finally believes that there is more than 1.5GW of NVIDIA chips in China",
        g="C",
        n="SemiAnalysis's assertion of Commerce's view; no Commerce document cited. Relates to QS-SEMI-037.",
    ),
    "018": dict(
        f="[withheld-capture].html",
        q="$2.5B worth of servers were sold to a company in Southeast Asia that then $510M were smuggled into China",
        g="C",
        n="Grade B staged -> C (the relay's grade; the indictment, US v. Liaw SDNY 1:26-cr-00100, is the checkable source and is not captured here).",
    ),
    "019": dict(
        f="[withheld-capture].html",
        q="TSMC has provided 2.9 million dies which is enough for 800 thousand Ascend 910B’s and 1.05 million Ascend 910C’s",
        g="D",
        chart="[withheld-capture].png",
        value="2900000",
        low="2900000",
        high="",
        unc="lower bound",
        depends="QS-SEMI-024",
        n="Die-bank chain (D-RS-STG-01b 3): the same source as QS-SEMI-024 (same post), joined by depends_on; one source with "
        "QS-SEMI-042 / -023 / -004. Chart 'TSMC Die Usage by Huawei' (footnote: 910B uses 1 die, 910C uses 2 dies): 0.8M "
        "x 1 + 1.05M x 2 = 2.9M. Lower bound: the Sep 2025 post says more than 2.9M (QS-SEMI-004). Chart reading by year "
        "about 0.6M 910B + 0.2M 910C dies, then 0.2M + 1.9M. The same bars are labelled 2024/2025 here and 2023/2024 in the "
        "Sep 2025 post ([withheld-capture].pdf p.6): a relabel, not a new series. LABEL: 'no die or packaging loss' is this "
        "row's arithmetic inference, not the source's. The staged row's 0ecb295f83cca6f2.png is not in the capture dir or "
        "manifest and is not cited (open item).",
    ),
    "020": dict(
        f="[withheld-capture].html",
        q="TSMC is being fined $1 billion for this blatant sanctions violation",
        g="C",
        value="1000000000",
        low="",
        high="",
        unit="USD",
        unc="point",
        item="semi.tsmc_fine.reported",
        quantity="TSMC fine as reported by SemiAnalysis (Apr 2025), stated next to the ~$500M Sophgo wafer purchase",
        n="Corrected per the spot-check (D-RS-SEMIP-01 2): the source states the ~$500M Sophgo wafer purchase (QS-SEMI-023) and "
        "this fine ADJACENTLY and calls the fine 2x what TSMC 'profited' (used loosely for wafer sales value); it does NOT "
        "say the $500M is derived from the fine. The two may share a basis; the source does not state it (check (b), "
        "SEMIP_PROPAGATE.csv).",
    ),
    "021": dict(
        f="[withheld-capture].html",
        q="China’s HBM constraint will only worsen over the next 18 months",
        g="C",
        n="LABEL: 18 months from 2026-06-23 is a horizon (to about Dec 2027) over which the constraint worsens, with two stated "
        "exceptions (a domestic HBM breakthrough, an export-rule change); not an end date. No stack counts.",
    ),
    "022": dict(
        f="[withheld-capture].html",
        q="re-export through foreign offices or partner companies located in third countries remains one pathway",
        g="C",
        n="Method: 'conversations with industry participants'; no volume.",
    ),
    "023": dict(
        f="[withheld-capture].html",
        q="peak memory bandwidth is 1.6384 TB/s: 8 HiBL stacks × 256 bits × 6.4 Gbps per pin",
        g="C",
        unit="stacks per package",
        n="Grade B staged -> C. 8 x 256 bit x 6.4 Gbps = 1.6384 TB/s. LABEL: 'HiBL' is not defined in this capture (reading it as "
        "HBM is the row's); the 910C comparison in the staged notes is not in this capture and is not imported.",
    ),
    "024": dict(
        f="[withheld-capture].html",
        q="Huawei bins both compute and memory into multiple SKUs",
        g="C",
        n="The yield implication (output recovered in lower bins) is the row's inference.",
    ),
    "025": dict(
        f="[withheld-capture].html",
        q="it takes four Huawei accelerator cards to match one NVIDIA card",
        g="D",
        n="From an unverified investor-meeting transcript as relayed; card generations not stated. Hearsay.",
    ),
    "026": dict(
        f="[withheld-capture].html",
        q="SMIC N+3 has a transistor density of 113.4 MTr/mm²",
        g="C",
        n="Grade B staged -> C. Own teardown (Kirin 9030); process data only, no capacity, yield or volume.",
    ),
    "027": dict(
        f="[withheld-capture].html",
        q="SMIC is licensing its N+2 and N+3 processes to HLMC/Hua Hong at the government’s direction rather than by choice",
        g="C",
        n="No capacity numbers; SMIC wafers a month may understate domestic 7nm-class capacity.",
    ),
    "028": dict(
        f="[withheld-capture].html", q="China has ~25,000 wafers per month of SMIC 7nm capacity", g="C", n="Nov 2023; no basis stated. Relates to QS-SEMI-028."
    ),
    "029": dict(f="[withheld-capture].html", q="Chinese companies have already stockpiled ~2 million stacks of HBM", g="C", n="Nov 2023; no basis stated."),
    "030": dict(
        f="[withheld-capture].html",
        q="over a million China specific accelerators that skirt the line on current regulations have been legally shipped",
        g="C",
        n="Legal foreign supply to China, to Jan 2025; lower bound.",
    ),
}
PDF_OF = {}  # html -> the print PDF of the same post (filled from the manifest)


def norm(s: str) -> str:
    """Text normalised for quote matching (NFKC, plain quotes and dashes, single spaces)."""
    s = unicodedata.normalize("NFKC", s).translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " "})).casefold()
    s = re.sub(r"\s+", " ", s)
    return re.sub(r" ([,.:;)])", r"\1", s).strip()


def sha(p: Path) -> str:
    """SHA-256 of a file's bytes."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


def manifest() -> pd.DataFrame:
    """The private capture manifest, refused when any file's sha256 differs."""
    m = pd.read_csv(MANIFEST, dtype=str, keep_default_na=False)
    bad = [r.file for r in m.itertuples() if sha(PRIV / r.file) != r.sha256]
    if bad:
        raise SystemExit(f"sha256 differs from the manifest: {bad}")
    return m.set_index("file")


def import_captures(store_dir: Path, m: pd.DataFrame) -> dict[str, str]:
    """Import the manifest files into the store as external captures; file -> capture id."""
    from pipeline.evkit.capture import Store, capture_id_for, external_capture, normalise_url

    store = Store(store_dir)
    have = store.index()
    out = {}
    for f, r in m.iterrows():
        cid = capture_id_for(normalise_url(r.url), r.sha256)
        if cid not in have:
            method = "signed-in Chrome outerHTML" if f.endswith(".html") else ("PDF printed from the saved HTML" if f.endswith(".pdf") else "image file")
            external_capture(
                store,
                PRIV / f,
                r.url,
                r.sha256,
                r.retrieved_utc,
                method,
                note="Quinn's paid SemiAnalysis capture (2026-12-07), PRIVATE, D-RS-SEMIP-01",
                extra=dict(private=True, private_marked_by=DEC, quinn_file=f, manifest="manifest_semianalysis_paid.csv"),
            )
        out[f] = cid
    listed = set(pd.read_csv(PRIVATE_LIST, dtype=str).capture_id)
    with open(PRIVATE_LIST, "a", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        for f, cid in out.items():
            if cid not in listed:
                w.writerow([cid, f"SemiAnalysis paid full text ({f}; Quinn 2026-12-07); store only: never committed, no raw-layer copy", DEC])
    return out


def cap_ids(m: pd.DataFrame) -> dict[str, str]:
    """File -> capture id, without importing."""
    from pipeline.evkit.capture import capture_id_for, normalise_url

    return {f: capture_id_for(normalise_url(r.url), r.sha256) for f, r in m.iterrows()}


def main() -> None:
    """Build the QS-SEMIP claims, optionally importing the captures first."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--import", dest="do_import", action="store_true")
    ap.add_argument("--store", default=str(ROOT / "evidence" / "evkit" / "store"))
    a = ap.parse_args()
    m = manifest()
    cid = import_captures(Path(a.store), m) if a.do_import else cap_ids(m)
    for f, r in m.iterrows():
        if f.endswith(".html"):
            pdf = [g for g, s in m.iterrows() if s.url == r.url and g.endswith(".pdf")]
            PDF_OF[f] = pdf[0] if pdf else ""
    from pipeline.evidence.quote_check import _extract  # in memory only: no cache file is written

    texts: dict[str, str] = {}
    S = pd.read_csv(STAGED, dtype=str, keep_default_na=False)
    rows, log = [], []
    for s in S.itertuples():
        k = s.claim_id[-3:]
        o = R[k]
        found = ""
        if o["q"]:
            if o["f"] not in texts:
                texts[o["f"]] = norm(_extract(PRIV / o["f"]))
                if PDF_OF.get(o["f"]):
                    texts[o["f"]] += " " + norm(_extract(PRIV / PDF_OF[o["f"]]))
            found = "Y" if norm(o["q"]) in texts[o["f"]] else "N"
            if len(o["q"].split()) > 20:
                raise SystemExit(f"{s.claim_id}: quote longer than 20 words")
        files = [x for x in (o["f"], PDF_OF.get(o["f"], ""), o.get("chart", "")) if x]
        if k == "019":
            files.append("[withheld-capture].pdf")
        capnote = "; ".join(f"private capture {cid[x]} ({x}, sha256 {m.loc[x, 'sha256']})" for x in files)
        url = s.url
        notes = (
            f"{o['n']} Staged as {s.claim_id} (Quinn, claims_semianalysis_paid_2026-12-07.csv; source_type 'analyst newsletter "
            f"(paid)'). PRIVATE paid content: short quote only; {capnote}; listed in evidence/evkit/PRIVATE_CAPTURES.csv, no "
            f"raw-layer copy. Quote checked by code in the capture text: {found or 'n/a (chart label / reading)'}. {GROUP} {DEC}."
        )
        grade = o["g"]
        loc = s.page_or_figure
        if k in ("004", "005", "006"):
            loc = f'chart "Global Market Share: Restricted vs. Unrestricted Countries" ({o["chart"]}), row ' + loc.split("row ")[-1]
        if k == "019":
            loc = (
                'chart "TSMC Die Usage by Huawei" ([withheld-capture].png) and its footnote; text section "Chinese Domestic Foundry '
                'Can Still Ramp"; relabel in [withheld-capture].pdf p.6'
            )
        if k == "020":
            loc = 'section "How Many Ascend 910C and CloudMatrix 384 Can China Make?"'
        row = dict(
            claim_id=f"QS-SEMIP-{k}",
            quantity=o.get("quantity", s.quantity),
            item=o.get("item", s.item),
            value=o.get("value", s.value),
            low=o.get("low", s.low),
            high=o.get("high", s.high),
            unit=o.get("unit", s.unit),
            uncertainty_type=o.get("unc", s.uncertainty_type),
            as_of=s.as_of,
            source_title=s.source_title,
            url=url,
            date=s.date,
            page_or_figure=loc,
            quote=o["q"],
            quote_en="",
            source_type=SOURCE_TYPE,
            provenance="third-party commercial",
            grade=grade,
            derivation=("0.8M x 1 + 1.05M x 2 = 2.9M (row's arithmetic; no die or packaging loss is the row's inference)" if k == "019" else ""),
            depends_on=o.get("depends", ""),
            verifier_status="unverified",
            verifier_notes="independent spot-check 2026-12-07 (SPOTCHECK.csv, private): found, verbatim"
            + ("; meaning corrected per D-RS-SEMIP-01 2" if k in ("003", "019", "020") else "; meaning OK"),
            supersedes="",
            notes=notes,
        )
        rows.append(row)
        log.append(
            dict(
                staged_id=s.claim_id,
                evidence_id=row["claim_id"],
                grade_staged=s.grade,
                grade=grade,
                value=row["value"],
                low=row["low"],
                high=row["high"],
                unit=row["unit"],
                quote_words=len(o["q"].split()),
                quote_found=found or "n/a",
                capture_files=";".join(files),
                depends_on=row["depends_on"],
            )
        )
    CLAIMS_OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=TEMPLATE).to_csv(CLAIMS_OUT, index=False)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(log).to_csv(OUT / "SEMIP_ROWS.csv", index=False)
    print(
        f"{len(rows)} rows; quotes found {sum(x['quote_found'] == 'Y' for x in log)}, not found "
        f"{sum(x['quote_found'] == 'N' for x in log)}, chart-only {sum(x['quote_found'] == 'n/a' for x in log)}"
    )


if __name__ == "__main__":
    main()
