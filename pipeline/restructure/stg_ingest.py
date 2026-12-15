"""Staged claims (D-RS-STG-01, -01a) -> one claims file for pipeline.evidence.ingest.

Reads $MATCH_COMMS_DIR/inbox/claims_staged/claims_*.csv (944 rows; skipped_*.csv is never read) and the capture manifests
(captures_2026-12-06/manifest*.csv), and writes
  evidence/provenance/restructure/STG/claims_qs.csv     the rows to ingest (collection QS, ids QS-<group>-<nnn>[a|b]), template
                                                         columns plus capture_id, stg_id, stg_file and stg_row (the staged row verbatim,
                                                         JSON), so legacy_fields keeps it
  validation/restructure/stgingest/STG_ROWS.csv         one line per staged row: action, house id(s), capture, every mapping applied
  validation/restructure/stgingest/STG_OVERLAP.csv      staged rows that repeat an existing row's quote from the same source
  validation/restructure/stgingest/STG_CAPTURES.csv     the capture files imported as evkit external captures (or refused, and why)
  validation/restructure/stgingest/STG_LOCAL_PDFS.csv   local PDFs with no manifest row (import prepared, not run: D-RS-STG-01a 1)
  validation/restructure/stgingest/STG_VENDOR.csv       every row whose provenance becomes "vendor", by category, with the rule
  validation/restructure/stgingest/STG_SOURCE_TYPES.csv the staged source_type labels -> labels already in the evidence table
  validation/restructure/stgingest/STG_COUNTS.csv       counts by file, computed from STG_ROWS
Captures are imported (pipeline.evkit.capture.external_capture: original sha256 and retrieval time, nothing fetched) into the store
given by --store (a scratch store for the dry run). Nothing here writes the evidence tables: the ingest does.

Later batches (--batch hbm: D-RS-STG-01d; --batch ussite: D-RS-STG-01e) read only their own claims file, import every capture in
their own manifest, and write claims_qs_<batch>.csv and STG_*_<BATCH>.csv; the base batch (D-RS-STG-01c) never reads them.

Usage: python -m pipeline.restructure.stg_ingest --store DIR [--batch base|hbm|ussite] [--import-captures] [--import-local-pdfs]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from pipeline.paths import comms_dir, worktrees_dir

ROOT = Path(__file__).resolve().parents[2]
COMMS = comms_dir() / "to_mini"
STAGED = COMMS / "claims_staged"
CAPDIR = COMMS / "captures_2026-12-06"
OUT = ROOT / "validation" / "restructure" / "stgingest"
CLAIMS_OUT = ROOT / "evidence" / "provenance" / "restructure" / "STG" / "claims_qs.csv"
CTS_DOC = ROOT / "raw" / "legacy" / "documents" / "CTS_DUV_2026.pdf"
CTS_SHA = "fd5b2a27e8882e1b5d0c4083bcf6a564f980c814d5997e216cec8edd2d4bdfa0"
CTS_URL = "https://techstatecraft.org/duv/"
SC_ALIAS = ("selectcommitteeontheccp.house.gov", "chinaselectcommittee.house.gov")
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
]
CAP_NOTE = re.compile(r"capture (\S+?\.\w+) \(sha256 ([0-9a-f]{64})\)")
CAP_NOTE2 = re.compile(r"capture: ([0-9a-f]{16}\.\w+)")  # the SemiAnalysis file's form (no hash: checked via the manifest)


def named_captures(notes: str, capby) -> list[tuple[str, str]]:
    """The (file, sha256) pairs of the captures a row's notes name."""
    out = CAP_NOTE.findall(notes)
    out += [(f, capby.loc[f, "sha256"] if f in capby.index else "") for f in CAP_NOTE2.findall(notes)]
    return out


LOCAL_NOTE = re.compile(r"local PDF (\S+\.pdf)")
# The staged derived tables are not captures: a row computed from one is attached to the captured file it was built from (the 2024
# file, which holds the quarters compared); the other years' files are named in its notes
DERIVED_SRC = {"data/derived/kcs_kor_exp_CN_HK_TW_8542_monthly_long.csv": "data/kcs_tradedata/kor_exp_CN_HK_TW_hs6_854231_32_39_monthly_2024.json"}


def later_named(r, capby) -> list[tuple[str, str]]:
    """Captures a later-batch row names (notes, then locator): manifest paths or bare file names, in order, de-duplicated."""
    out = []
    base = pd.Series(capby.index, index=[Path(f).name for f in capby.index])
    base = base[~base.index.duplicated(keep=False)]  # a bare name ("t21sc03_sii_114_3.html") only where it is unique
    for txt in (r.page_or_figure, r.notes):
        names = [DERIVED_SRC.get(path, path) or bare for path, bare in LATER_CAP.findall(txt)]
        names += [base[n] for n in re.findall(r"[\w.-]+\.(?:html?|json|pdf|csv)", txt) if n in base.index]
        for f in names:
            if f in capby.index and f not in [x for x, _ in out]:
                out.append((f, capby.loc[f, "sha256"]))
    return out


def _flat(obj, path="$"):
    """evkit's flattening of a JSON capture: one (path, value) per scalar, in document order."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _flat(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _flat(v, f"{path}[{i}]")
    else:
        yield path, obj


def json_quote(payload: bytes, quote: str, text: str = "") -> str:
    """The staged rows quote JSON records as raw JSON ('"k":"v"...,"k2":"v2"') or as 'code name' cells joined by ' | '; evkit reads a JSON capture
    flattened ('$.items[104].expUsdAmt: 2,085,275'). Each ' | '-part is matched to the one record (object) holding every value it
    quotes; the quote becomes those fields in evkit's form, in document order, elided with ' ... '. '' when a part matches no single
    record (the row then stays unattached); where several records hold them, the first."""
    try:
        data = json.loads(payload)
    except Exception:
        return ""
    recs: dict[str, list] = {}
    for path, v in _flat(data):
        rec = path.rsplit(".", 1)[0] if "." in path[2:] else "$"
        recs.setdefault(rec, []).append((path, "" if v is None else str(v).strip()))
    frags = []
    for part in [x for x in quote.split(" | ") if x.strip()]:
        kv = re.findall(r'"(\w+)":(?:"([^"]*)"|([^",]*))', part)  # a quoted value may hold commas ("2,085,275")
        kn = re.findall(r"([A-Za-z]\w*)\s+(-?[\d.,]*\d)(?=;|$)", part.strip())  # "primaryValue 4140595973.0; qty 858079120.0"
        vals = [(q or u).strip() for _, q, u in kv] if kv else ([v for _, v in kn] if kn else part.strip().split(None, 1))
        hits = [(rec, fs) for rec, fs in recs.items() if all(any(fv == v for _, fv in fs) for v in vals if v)]
        if not hits:
            return ""
        rec, fs = hits[0]  # the first record in document order holding them (a code list repeated per year is the same cells)
        want = {v for v in vals if v}
        frags.append([p for p, fv in fs if fv in want])
    if not text:
        return " ... ".join(" ... ".join(f"{p}: {dict(recs[p.rsplit('.', 1)[0]])[p]}" for p in f) for f in frags)
    # quoted as one unbroken run of evkit's lines, first quoted field to last (an elision across a record would cut words such as
    # "None", which evkit's locator rightly refuses to drop); parts far apart (> 400 lines) are separate runs
    lines = text.split("\n")
    at = {ln.split(":", 1)[0].strip(): i for i, ln in enumerate(lines) if ln.startswith("$")}
    spans = [(at[f[0]], at[f[-1]]) for f in frags if f and f[0] in at and f[-1] in at]
    if len(spans) != len(frags):
        return ""
    if spans[-1][1] - spans[0][0] <= 400:
        spans = [(spans[0][0], spans[-1][1])]
    return " ... ".join(" ".join(x.strip() for x in lines[a : b + 1]) for a, b in spans)


PAYWALL = re.compile(
    r"(^|\.)(ft\.com|bloomberg\.com|politicopro\.com|wsj\.com|theinformation\.com|nikkei\.com|economist\.com|"
    r"caixin\.com|caixinglobal\.com|semianalysis\.com|spiedigitallibrary\.org|ieee\.org)$|archive\.ph",
    re.I,
)
UNVERIFIED = "UNVERIFIED (D-RS-STG-01a):"

# --- ruling 5 (D-RS-STG-01): staged labels -> labels already in evidence.csv (the staged label stays in legacy_fields). None = no fitting label.
SOURCE_TYPES: dict[str, str | None] = {
    # D-RS-STG-01e (US-site batch)
    "news (subscriber)": "news",
    "news (paywalled; dek only)": "news",
    "rating agency commentary": "rating agency report",
    "law-firm client alert": "law-firm client note",
    "press release (legislator)": "press release (Congress)",
    "consultancy relay of agency guidance": None,
    "agency regulatory agenda": None,
    # D-RS-STG-01d (HBM batch)
    "official customs statistics (API JSON)": "customs statistics",
    "official statistics via UN Comtrade": "official statistics",
    "exchange filing (monthly revenue)": "company filing (exchange announcement)",
    "financial news": "news",
    "company investor presentation": "IR presentation",
    "news report of earnings call": "news (relays company call)",
    "news report of TWSE material information": "news relaying company announcement",
    "regulatory filing (annual report)": "annual report",
    "thesis (with company data)": "thesis",
    "thesis (university, written at ASML)": "thesis",
    "thesis abstract": "thesis",
    "government tender platform (tender attachment)": "tender",
    "government tender platform (award notice)": "tender award record",
    "government procurement notice": "tender",
    "government procurement notice (mirror)": "tender",
    "peer-reviewed journal article": "journal article",
    "peer-reviewed journal article (abstract)": "peer-reviewed journal article, abstract",
    "peer-reviewed conference paper (SPIE) (abstract)": "peer-reviewed conference paper (SPIE), abstract",
    "peer-reviewed conference paper (SPIE), OEM-authored": "conference paper (vendor)",
    "expert blog": "blog / expert essay",
    "blog (pseudonymous industry engineer)": "blog / expert essay",
    "investor presentation": "IR presentation",
    "investor presentation (OEM)": "OEM presentation",
    "OEM conference slides": "OEM presentation",
    "OEM presentation (SEC exhibit)": "OEM presentation",
    "conference presentation (OEM)": "OEM presentation",
    "conference slides": "company presentation",
    "news (relay of earnings call)": "news (relays company call)",
    "vendor web page": "company web page",
    "job posting (aggregator)": "job posting",
    "job posting (OEM)": "job posting",
    "job posting (repost)": "job posting",
    "job posting (company careers site)": "job posting",
    "company web page (recruitment)": "job posting",
    "secondary (tracker)": "tracker report",
    "company IR reply": "company Q&A (exchange platform)",
    "company IR reply (relay)": "news relay of the firm's investor-platform answer",
    "investor question on company IR platform": "company Q&A (exchange platform)",
    "investor Q&A (question text)": "company Q&A (exchange platform)",
    "research dataset (synthetic testbed)": "dataset",
    "aggregator (citing 20-F)": "aggregator article",
    "government answer to parliamentary questions": "parliamentary answer",
    "news (analyst site relay)": "news relaying an analyst",
    "news (relaying analyst)": "news relaying an analyst",
    "news (relay of analyst estimate)": "news relaying a broker estimate",
    "news (institutional)": "news",
    "news (regional)": "news",
    "news (expert opinion)": "news",
    "news (newsletter, quoting event)": "news",
    "news (customs data)": "news (customs statistics relayed)",
    "news (unnamed experts)": "news (unnamed sources)",
    "news (single unnamed source)": "news (unnamed sources)",
    "web article (unsourced)": "news (unsourced gloss)",
    "news (relay of The Information)": "news (relay)",
    "news (retranslated transcript)": "news (machine-translated)",
    "trade press (relay of DigiTimes)": "trade press relay",
    "analyst report (abstract)": "analyst report",
    "analyst report (summary)": "analyst report",
    "analyst report (relay)": "broker report (relay)",
    "law-firm commentary": "law-firm note",
    "podcast/interview transcript": "interview transcript",
    "think tank commentary (relay)": "think-tank commentary",
    "patent (mirror site)": "patent",
    "LinkedIn profile": None,
    "self-written CV": None,
    "university facility web page": None,
    "university lab wiki": None,
    "analyst newsletter (free portion)": "analyst newsletter (public part)",
    "dataset documentation (relay)": "research organisation methodology",
    "analyst product page": "analyst newsletter (public part)",
    "news (wire, syndicated)": "news (wire)",
    "conference talk page": None,
    "company database": None,
    "tariff database (commercial)": None,
}


# --- ruling 4 (D-RS-STG-01, -01a 4): provenance "vendor", row by row. Rule: the author, assignee or publisher is ASML / Cymer /
# Gigaphoton / Nikon or its staff AND the claim is about that firm's own products' performance or service.
def _ids(group: str, spec: str) -> list[str]:
    out = []
    for part in spec.split(","):
        a, _, b = part.strip().partition("-")
        out += [f"STG-{group}-{n:03d}" for n in range(int(a), int(b or a) + 1)]
    return out


VENDOR: dict[str, tuple[str, str]] = {}
for g, spec, who in [
    ("CAL", "11-13,19", "ASML job ad"),
    ("CAL", "18,23", "ASML patent"),
    ("CAL", "20", "ASML slides (MATLAB Expo)"),
    ("CAL", "24", "Cymer field service engineer's own profile"),
    ("CAL", "26,28", "ASML Investor Day slides"),
    ("CAL", "36", "ASML web page"),
    ("DR", "1-6", "Vanoppen et al. (ASML)"),
    ("DR", "28-29", "Yoo et al. (ASML Korea)"),
    ("DR", "34-35", "Yasuda et al. (Nikon)"),
    ("DR", "38", "Mulkens et al. (ASML)"),
    ("DR", "39-41", "ASML patent"),
    ("DR", "42-45", "Rokitski et al. (Cymer)"),
    ("DR", "46-47", "Bornebroek (ASML), SEC exhibit"),
    ("FR", "9-13,15", "ASML Investor Day slides"),
    ("FR", "14", "ASML product page"),
    ("FR", "21", "Jilderda (ASML) talk"),
    ("FR", "25-28", "ASML patent"),
    ("FR", "32-33", "Purvis (ASML) slides"),
    ("PM", "10", "ASML product page"),
    ("PM", "11", "ASML job ad"),
    ("PM", "12-14", "Cymer press release"),
    ("PM", "15-26", "Gigaphoton paper / slides"),
    ("RT", "17-18", "ASML product page"),
    ("RT", "21", "Socha (ASML) slides"),
    ("RT", "37", "ASML press release"),
    ("RW", "8", "Vanoppen et al. (ASML)"),
    ("RW", "12-22,28,33", "ASML patent"),
    ("RW", "23-25", "de Boeij (ASML) slides"),
    ("RW", "26-27", "Mulkens et al. (ASML)"),
    ("RW", "29", "van den Brink et al. (ASML)"),
    ("SP", "5", "ASML product page"),
]:
    for i in _ids(g, spec):
        VENDOR[i] = ("vendor-authored", who)
for g, spec, who in [
    ("DR", "7-14", "Huang et al. (TSMC/ASML)"),
    ("DR", "17-22", "Busch et al. (GLOBALFOUNDRIES/ASML)"),
    ("DR", "33", "Wiltshire et al. (IBM/GLOBALFOUNDRIES/ASML)"),
    ("RW", "7", "Busch et al. (GLOBALFOUNDRIES/ASML)"),
    ("RT", "20", "van Setten et al. (ASML/imec)"),
]:
    for i in _ids(g, spec):
        VENDOR[i] = ("co-authored with ASML staff (for main)", who)
for g, spec, who in [
    ("CAL", "2-3", "Timmermans thesis (at ASML Customer Support, ASML data)"),
    ("FR", "1-8", "Timmermans thesis (at ASML Customer Support, ASML data)"),
    ("PM", "1-8", "Timmermans thesis (at ASML Customer Support, ASML data)"),
    ("FR", "22", "van der Aalst thesis (at ASML)"),
    ("FR", "23", "Traas thesis (ASML Customer Support hours)"),
    ("FR", "24", "van der Haar thesis (ASML service network)"),
]:
    for i in _ids(g, spec):
        VENDOR[i] = ("thesis written at ASML on ASML data (for main)", who)
for g, spec, who in [
    ("CAL", "38-39", "ASML CEO quoted by news"),
    ("NOEM", "39-40", "ASML China quoted by China Daily"),
    ("SVC", "1-2", "ASML CEO Fouquet, event transcript"),
    ("SVC", "17-19", "ASML China president interviewed (STCN)"),
    ("SVC", "20", "ASML China HR GM interviewed (zhidx)"),
]:
    for i in _ids(g, spec):
        VENDOR[i] = ("vendor staff statement relayed (for main)", who)
# Not changed, listed for review: a thesis whose ASML link is unstated, and co-authored rows about the fab's own practice.
VENDOR_NOT: dict[str, str] = {
    **{i: "thesis, ASML link not stated in the row (Lamghari-Idrissi; Tajerian)" for i in _ids("FR", "19-20,29")},
    **{i: "co-authored with ASML, but the claim is the fab's own practice or requirement" for i in _ids("RW", "1-4") + _ids("DR", "15-16")},
    **{
        i: "ASML statement about its business or policy, not its products' performance or service"
        for i in ["STG-POL-022", "STG-POL-023", "STG-POL-024", "STG-SP-029", "STG-SP-010", "STG-SP-011"]
    },
}

# --- D-RS-STG-01a 5: low/high holding two categories, split into two point rows (suffix, value, label)
SPLITS: dict[str, list[tuple[str, str, str]]] = {
    "STG-FR-004": [("a", "26.2", "component A"), ("b", "27.2", "component B")],
    "STG-PM-015": [("a", "30", "conventional chamber"), ("b", "50", "GT65A")],
    "STG-PM-016": [("a", "60", "conventional chamber"), ("b", "80", "GT65A")],
    "STG-RW-025": [("a", "1.8", "X"), ("b", "1.6", "Y")],
    "STG-DR-018": [("a", "13", "chuck 1"), ("b", "15", "chuck 2")],
}


SEMI_C = {
    **{
        f"STG-SEMI-{n:03d}": "SemiAnalysis China volume or a figure derived from one (paid model, no method in the free text)"
        for n in (1, 2, 3, 6, 7, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 25, 46)
    },
    "STG-SEMI-040": "Epoch's relay of SemiAnalysis's 2025 Huawei split: same source group",
    "STG-SEMI-041": "Epoch's relay of SemiAnalysis's 2024 Huawei split: same source group",
    **{f"STG-SEMI-{n:03d}": "CXMT HBM wafer figure; the IPO-filing input itself is not cited" for n in (31, 32, 33, 34, 35)},
    **{f"STG-SEMI-{n:03d}": "die bank 2.9M: the $500M -> 2.9M arithmetic is not shown" for n in (4, 23, 24, 42)},
}
# the die-bank chain, as depends_on (staged ids; mapped to house ids below)
DIEBANK = {
    "STG-SEMI-042": ["STG-SEMI-043"],
    "STG-SEMI-023": ["STG-SEMI-042"],
    "STG-SEMI-024": ["STG-SEMI-042", "STG-SEMI-023"],
    "STG-SEMI-004": ["STG-SEMI-024"],
    "STG-SEMI-005": ["STG-SEMI-004"],
    "STG-SEMI-047": ["STG-SEMI-024"],
}


def norm(s: str) -> str:
    """Text normalised for quote matching (NFKC, casefold, plain quotes and dashes, single spaces)."""
    s = unicodedata.normalize("NFKC", s or "").casefold()
    s = s.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"}))
    return re.sub(r"\s+", " ", s).strip()


def sha_file(p: Path) -> str:
    """SHA-256 of a file's bytes."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


BATCHES = {"base": "", "hbm": "claims_hbm_", "ussite": "claims_ussite_"}  # file prefix of each later batch
BATCH_MANIFEST = {"hbm": "manifest_hbm.csv", "ussite": "manifest_ussite.csv"}
# a capture named by its path or bare file name in a later batch's notes / locator (data/comtrade/..., 61182b2ba6c6bfe0.html)
LATER_CAP = re.compile(r"(data/[\w./-]+?\.(?:json|html?|csv|pdf|xlsx?))|\b([0-9a-f]{16}\.(?:html?|pdf|json|csv|png|xlsx?))\b")

# --- D-RS-STG-01d (HBM) and -01e (US sites): the ruled grades; never raised except where the ruling grades an ungraded row
HBM_PRICE_ROW = "QS-HBM-J01"
# The staged free-text provenance in the later batches -> the house vocabulary, by the existing rows' conventions (a firm's own filing or
# statement is official, as annual reports are; the press, think tanks, law firms and rating agencies are independent; the staged
# label stays in legacy_fields)
LATER_PROVENANCE = {
    "government": "official",
    "government (reported to UN)": "official",
    "official (member)": "official",
    "relay of official": "official",
    "company filing via TWSE": "official",
    "company filing via TPEx": "official",
    "company filing via DART": "official",
    "company": "official",
    "press quoting company filing": "official",
    "press": "independent",
    "press quote of analyst": "independent",
    "press quote of legislator": "independent",
    "press relay": "independent",
    "press relay of rating agency": "independent",
    "third-party analysis": "independent",
    "third-party legal": "independent",
    "third-party (rating agency)": "independent",
}
LATER_GRADE = {
    "STG-HBM-017": ("C", "plausible in size but dated 1H25, after the Dec-2024 controls, so not pre-control stock (D-RS-STG-01d 2)"),
    # staged ungraded derivations (the ingest needs a grade): sums of grade-A customs cells are A; the staged seasonal adjustment from two
    # years ("weak", its note) and the per-stack division resting on it are C (graded here, listed for review)
    "STG-HBM-008": ("A", "sum of grade-A Korea Customs monthly cells; graded by the lane (staged ungraded), for main"),
    "STG-HBM-012": ("A", "sum of grade-A Korea Customs monthly cells; graded by the lane (staged ungraded), for main"),
    "STG-HBM-009": ("C", "seasonal ratio from two years only (Quinn: weak); graded by the lane (staged ungraded), for main"),
    "STG-HBM-010": ("C", "rests on STG-HBM-009 and the claimed 7M; graded by the lane (staged ungraded), for main"),
    "STG-USS-002": ("C", "cts_dependent: CTS's December model (input 10%, 5-30%; ~13% simulated), not an observation (D-RS-STG-01e 2)"),
    "STG-USS-008": ("C", "facility power, not chips: recorded, not for use (D-RS-STG-01e 2)"),
    "STG-USS-032": ("C", "relay of Reuters, original not captured (D-RS-STG-01e 2)"),
    "STG-USS-033": ("C", "relay; FT / Reuters originals not captured (D-RS-STG-01e 2)"),
}
LATER_SKIP = {"STG-HBM-023": "not ingested: not retrieved (Taiwan portal timed out), no value, no capture (D-RS-STG-01d 1)"}
HBM_PRICE_USERS = ("STG-HBM-010", "STG-HBM-017")
TWD_USERS = ("STG-HBM-017", "STG-HBM-019")
SEMI014_CONTRA = ["QS-HBM-008", "QS-HBM-009", "QS-HBM-010", "QS-HBM-011", "QS-HBM-013"]


def load_staged(batch: str = "base") -> pd.DataFrame:
    """The staged claims of one batch, with each row's file name."""
    frames = []
    later = tuple(v for v in BATCHES.values() if v)
    for f in sorted(STAGED.glob("claims_*.csv")):
        if (batch == "base" and f.name.startswith(later)) or (batch != "base" and not f.name.startswith(BATCHES[batch])):
            continue
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
        d["stg_file"] = f.name
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def load_manifests() -> pd.DataFrame:
    """Every capture manifest row, with the manifest's name."""
    frames = []
    for f in sorted(CAPDIR.glob("manifest*.csv")):
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
        for c in ("http", "content_type", "bytes", "method"):
            if c not in d:
                d[c] = ""
        d["manifest"] = f.name
        frames.append(d)
    m = pd.concat(frames, ignore_index=True)
    return m[m.file.str.strip() != ""].reset_index(drop=True)


def file_path(name: str) -> Path:
    """A capture file's path (top level or under data/)."""
    p = CAPDIR / name
    return p if p.exists() else CAPDIR / "data" / name


def stub_reason(path: Path, http: str, method: str) -> str:
    """Why a capture file is not a capture of the page ('' when it is): FAILED / HTTP error / empty / bot wall."""
    if method.upper().startswith("FAILED"):
        return "FAILED in the manifest"
    if http.strip().isdigit() and int(http) >= 400:
        return f"HTTP {http}"
    if not path.exists():
        return "file missing"
    b = path.read_bytes()
    if len(b) < 2000:
        return f"tiny payload ({len(b)} bytes)"
    head = b[:200000].decode("utf-8", "ignore")
    if "Request unsuccessful" in head or "_Incapsula_Resource" in head:
        return "Incapsula bot wall"
    if "Just a moment..." in head and ("cf-chl" in head or len(b) < 10000):
        return "Cloudflare challenge"
    return ""


def capture_table(m: pd.DataFrame) -> pd.DataFrame:
    """One line per capture file: the manifest line whose sha256 matches the file (several manifests may list one file)."""
    rows = []
    for name, grp in m.groupby("file", sort=True):
        p = file_path(name)
        actual = sha_file(p) if p.exists() else ""
        ok = grp[grp.sha256.str.lower() == actual]
        r = (ok if len(ok) else grp).sort_values("retrieved").iloc[0]
        reason = stub_reason(p, r.http, r.method) if len(ok) else "sha256 differs from every manifest line"
        host = re.sub(r"^https?://([^/]+).*", r"\1", r.url.strip().strip('"'))
        private = bool(PAYWALL.search(host) or "archive.ph" in r.method)
        rows.append(
            dict(
                file=name,
                url=r.url.strip(),
                sha256=r.sha256.lower(),
                file_sha256=actual,
                retrieved=r.retrieved,
                method=r.method or "not stated",
                http=r.http,
                content_type=r.content_type,
                manifest=";".join(sorted(set(grp.manifest))),
                refused=reason,
                private=private,
            )
        )
    return pd.DataFrame(rows)


def staged_url_for_capture(cap_url: str) -> str:
    """A manifest URL as the staged rows write it (no quotes, no trailing note)."""
    u = cap_url.strip().strip('"')
    return u.split(" (")[0]


INTEGRATION_STORE = worktrees_dir() / "integration" / "evidence" / "evkit" / "store"


def import_one(store, path: Path, url: str, sha: str, retrieved: str, method: str, ct: str, http: str, extra: dict):
    """A capture already in the store's index (same URL and bytes, captured earlier) is reused as it is, never
    re-imported: re-importing would rewrite its capture.json (tier, time) and add a second index line (D-RS-STG-01c). Its files
    are taken from the shared store when this worktree's store holds only the index."""
    import shutil
    from pipeline.evkit.capture import capture_id_for, external_capture, normalise_url

    cid = capture_id_for(normalise_url(url), sha)
    if cid in store.index():
        d = store.dir_for(cid)
        if not store.has(cid) and (INTEGRATION_STORE / cid[2:4] / cid / "capture.json").exists():
            if d.exists():
                shutil.rmtree(d)
            shutil.copytree(INTEGRATION_STORE / cid[2:4] / cid, d)
        return store.load(cid)
    return external_capture(
        store,
        path,
        url,
        sha,
        retrieved,
        method,
        note="Quinn's capture (captures_2026-12-06), D-RS-STG-01",
        content_type=ct,
        http_status=int(http) if str(http).strip().isdigit() else None,
        extra=extra,
    )


def main() -> None:
    """Build the claims file from the staged batch and import the captures it uses."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True, help="evkit store to import into (a scratch store for the dry run)")
    ap.add_argument("--import-captures", action="store_true", help="import every usable capture file (else only the ones rows cite)")
    ap.add_argument("--batch", default="base", choices=sorted(BATCHES), help="base (D-RS-STG-01c), hbm (-01d) or ussite (-01e)")
    ap.add_argument("--import-local-pdfs", action="store_true", help="also import the local PDFs with no manifest (D-RS-STG-01a 1: main's call)")
    a = ap.parse_args()
    sfx = "" if a.batch == "base" else "_" + a.batch.upper()
    claims_out = CLAIMS_OUT if a.batch == "base" else CLAIMS_OUT.with_name(f"claims_qs_{a.batch}.csv")
    from pipeline.evkit.capture import Store, normalise_url

    store = Store(Path(a.store))
    OUT.mkdir(parents=True, exist_ok=True)
    CLAIMS_OUT.parent.mkdir(parents=True, exist_ok=True)

    S = load_staged(a.batch)
    M = load_manifests()
    caps = capture_table(M)
    if a.batch != "base":  # a small JSON API answer is a capture, not a stub (D-RS-STG-01e: the Federal Register RIN query)

        def _json_ok(f: str) -> bool:
            try:
                return bool(json.loads(file_path(f).read_text()))
            except Exception:
                return False

        tiny_json = caps.refused.str.startswith("tiny payload") & caps.file.str.endswith(".json") & caps.file.map(_json_ok)
        caps.loc[tiny_json, "refused"] = ""
    capby = caps.set_index("file")
    by_sha = {r.sha256: r.file for r in caps.itertuples() if not r.refused}
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    existing_types = set(E.source_type)
    have_ids = set(E.evidence_id)
    done = sorted({"QS-" + c[4:] for c in S.claim_id} & have_ids)
    if done:  # a batch is built once, before its ingest: rebuilt after it, every row would overlap with itself
        raise SystemExit(f"batch {a.batch} is already ingested ({len(done)} rows, e.g. {done[0]}); its outputs are committed")

    # local PDFs one level up: matched to a manifest file by hash, else "no manifest" (prepared import only)
    local = {}
    for p in sorted(COMMS.glob("*.pdf")):
        if re.fullmatch(r"[0-9a-f]{16}\.pdf", p.name):
            continue
        s = sha_file(p)
        local[p.name] = dict(
            path=p, sha256=s, manifest_file=by_sha.get(s, ""), mtime=datetime.fromtimestamp(p.stat().st_mtime, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        )
    local["CTS_DUV_2026.pdf"] = dict(path=CTS_DOC, sha256=sha_file(CTS_DOC), manifest_file=by_sha.get(CTS_SHA, ""), mtime="")
    assert local["CTS_DUV_2026.pdf"]["sha256"] == CTS_SHA, "raw/legacy/documents/CTS_DUV_2026.pdf is not Quinn's copy"

    # ---- capture import (original hash and date; nothing fetched)
    cited = set()
    for n in S.notes:
        cited |= {f for f, _ in CAP_NOTE.findall(n)} | set(CAP_NOTE2.findall(n))
        cited |= {local[f]["manifest_file"] for f in LOCAL_NOTE.findall(n) if f in local and local[f]["manifest_file"]}
    if a.batch != "base":
        for r in S.itertuples():
            cited |= {f for f, _ in later_named(r, capby)}
    recap = set(M[M.manifest == "manifest_recapture.csv"].file)
    want = set(caps.file) if a.import_captures else (cited | recap)
    if a.batch != "base":  # a later batch imports its whole manifest (its derived rows rest on all of it), nothing else
        want = (cited | set(M[M.manifest == BATCH_MANIFEST[a.batch]].file)) & set(caps.file)
    cid_of: dict[str, str] = {}
    log = []
    for r in caps.itertuples():
        status, cid = "", ""
        if r.file not in want:
            status = "not imported (not cited; full import with --import-captures)"
        elif r.refused:
            status = f"refused: {r.refused}"
        else:
            url = CTS_URL if r.sha256 == CTS_SHA else staged_url_for_capture(r.url)
            path = CTS_DOC if r.sha256 == CTS_SHA else file_path(r.file)
            try:
                cap = import_one(
                    store,
                    path,
                    url,
                    r.sha256,
                    r.retrieved,
                    r.method,
                    r.content_type,
                    r.http,
                    dict(
                        manifest=r.manifest,
                        quinn_file=r.file,
                        private=bool(r.private),
                        **({"same_bytes_as": "raw/legacy/documents/CTS_DUV_2026.pdf"} if r.sha256 == CTS_SHA else {}),
                    ),
                )
                cid, status = cap.capture_id, "imported"
                cid_of[r.file] = cid
            except Exception as exc:  # recorded per file; the rows citing it are flagged
                status = f"refused: {exc}"
        log.append(
            dict(
                file=r.file,
                url=r.url,
                sha256=r.sha256,
                retrieved=r.retrieved,
                method=r.method,
                manifest=r.manifest,
                private=r.private,
                cited_by_rows=r.file in cited,
                status=status,
                capture_id=cid,
            )
        )
    pd.DataFrame(log).to_csv(OUT / f"STG_CAPTURES{sfx}.csv", index=False)

    # local PDFs with no manifest row: listed; imported only with --import-local-pdfs
    lp = []
    for name, d in local.items():
        if d["manifest_file"]:
            continue
        rows = [r.claim_id for r in S.itertuples() if name in LOCAL_NOTE.findall(r.notes)]
        urls = sorted({r.url for r in S.itertuples() if name in LOCAL_NOTE.findall(r.notes)})
        cid, status = "", "prepared, not run (main's call)"
        if a.import_local_pdfs and rows and len(urls) == 1:
            cap = import_one(
                store,
                d["path"],
                urls[0],
                d["sha256"],
                d["mtime"],
                "local file supplied by Quinn",
                "application/pdf",
                "",
                dict(private=True, sha256_computed_at_import=True, retrieved_is_file_mtime=True),
            )
            cid, status = cap.capture_id, "imported"
            cid_of["LOCAL:" + name] = cid
        lp.append(
            dict(file=name, sha256=d["sha256"], mtime=d["mtime"], url=";".join(urls), rows=len(rows), row_ids=";".join(rows), status=status, capture_id=cid)
        )
    pd.DataFrame(lp).to_csv(OUT / f"STG_LOCAL_PDFS{sfx}.csv", index=False)

    docs: dict[str, object] = {}

    def locate(cid: str, quote: str) -> str:
        """'' when evkit's locator finds the quote in the capture (exact, normalised or fuzzy), else the status."""
        from pipeline.evkit.extract import extract
        from pipeline.evkit.locate import find_quote

        if cid not in docs:
            cap = store.load(cid)
            prob = store.verify_problem(cap)
            if prob:
                docs[cid] = prob
            else:
                docs[cid] = extract(store.payload(cap), cap.content_type, cap.final_url)
        d = docs[cid]
        if isinstance(d, str):
            return f"capture not intact: {d}"
        qm = find_quote(d, quote)
        return "" if qm.status in ("exact", "normalised", "fuzzy") else qm.status + (f": {qm.note}" if qm.note else "")

    # ---- overlap with existing rows: same source (by URL / alias / the CTS document) and the same quote
    E["nq"] = E.quote.map(norm)
    sc_ids = {"S-4f61078466", "S-d25ceede40"}
    from pipeline.evidence.normalize import source_id_for_url

    def sources_for(url: str, notes: str) -> set[str]:
        out = set()
        if url:
            out.add(source_id_for_url(url))
            for h1, h2 in (SC_ALIAS, SC_ALIAS[::-1]):
                if h1 in url:
                    out.add(source_id_for_url(url.replace(h1, h2)))
            if "techstatecraft.org/duv" in url:
                out |= {source_id_for_url(CTS_URL), source_id_for_url(CTS_URL.rstrip("/"))}
        if "CTS_DUV_2026" in notes:
            out |= {source_id_for_url(CTS_URL), "L-47085e986e"}
        if out & sc_ids:
            out |= sc_ids
        return out

    Ebysrc = {k: g for k, g in E.groupby("source_id")}
    overlaps = []
    ov_of: dict[str, list[dict]] = {}
    for r in S.itertuples():
        q = norm(r.quote)
        if len(q) < 12:
            continue
        cand = pd.concat([Ebysrc[s] for s in sources_for(r.url, r.notes) if s in Ebysrc]) if sources_for(r.url, r.notes) & set(Ebysrc) else E.iloc[0:0]
        hit = cand[cand.nq.map(lambda x: bool(x) and (x == q or (len(q) >= 20 and q in x) or (len(x) >= 20 and x in q)))]  # noqa: B023 (called within the same iteration)
        for e in hit.itertuples():
            sn = _nums(r.value, r.low, r.high) if r.claim_id not in FM_FIX else {FM_FIX[r.claim_id]}
            en = _nums(e.value, e.low, e.high)
            # the staged row repeats the existing claim when it states no number the existing row does not (a table row quoted
            # whole for another cell, or another year's figure, is a different claim)
            same_val = not sn or sn <= en
            diffs = []
            if not same_val:
                diffs.append(f"value {r.value or r.low + '|' + r.high} vs {e.value or e.low + '|' + e.high}")
            if r.page_or_figure and norm(r.page_or_figure) != norm(e.locator):
                diffs.append(f"locator '{r.page_or_figure}' vs '{e.locator}'")
            has_page = lambda s: bool(re.search(r"\d", s or ""))
            sup = "supersede existing (STG locator adds a page)" if same_val and has_page(r.page_or_figure) and not has_page(e.locator) else ""
            d = dict(
                proposed=("not ingested (duplicate)" + (f"; {sup}" if sup else "")) if same_val else "ingested as a new row (different number)",
                stg_id=r.claim_id,
                existing_id=e.evidence_id,
                existing_source=e.source_id,
                existing_value=e.value or f"{e.low}|{e.high}",
                stg_value=r.value or f"{r.low}|{r.high}",
                same_value=same_val,
                quote_relation="equal" if norm(e.quote) == q else "contained",
                differences="; ".join(diffs),
                existing_quote=e.quote[:160],
                stg_quote=r.quote[:160],
            )
            overlaps.append(d)
            ov_of.setdefault(r.claim_id, []).append(d)
    # an overlap is a duplicate only when the existing row states the same number (or both are qualitative); a table row quoted
    # whole for another cell is a different claim from the same quote
    dup_of = {k: [d for d in v if d["same_value"]] for k, v in ov_of.items()}
    dup_of = {k: v for k, v in dup_of.items() if v}

    # ---- transform rows
    house = {r.claim_id: "QS-" + r.claim_id[4:] for r in S.itertuples()}
    out_rows, report = [], []
    for r in S.itertuples():
        row = {k: getattr(r, k) for k in TEMPLATE}
        orig = {k: getattr(r, k) for k in TEMPLATE}
        flags, maps = [], []
        rep = dict(
            stg_id=r.claim_id,
            stg_file=r.stg_file,
            house_id="",
            action="",
            capture_file="",
            capture_id="",
            verified="",
            unit_mapped="",
            provenance_mapped="",
            source_type_mapped="",
            grade_mapped="",
            split="",
            overlap_with="",
            capture_unattached="",
            flags="",
        )
        if r.claim_id in dup_of:
            rep.update(action="overlap (not ingested)", overlap_with=";".join(d["existing_id"] for d in dup_of[r.claim_id]))
            report.append(rep)
            continue
        if r.claim_id in LATER_SKIP:
            rep.update(action=LATER_SKIP[r.claim_id])
            report.append(rep)
            continue
        # capture
        named = named_captures(r.notes, capby) if a.batch == "base" else later_named(r, capby)
        locs = [f for f in LOCAL_NOTE.findall(r.notes) if f in local]
        cap_file = ""
        if named and a.batch != "base":  # several captures named: the first usable one where the quote is located, else the first usable
            usable = [f for f, s in named if f in capby.index and not capby.loc[f, "refused"] and f in cid_of]
            hit = [f for f in usable if not row["quote"].strip() or not locate(cid_of[f], row["quote"])]
            named = [(f, capby.loc[f, "sha256"]) for f in (hit or usable)[:1]] or named
        if named:
            f, s = named[0]
            if f in capby.index and capby.loc[f, "sha256"] == s and not capby.loc[f, "refused"]:
                cap_file = f
            else:
                flags.append(f"named capture {f} not usable ({capby.loc[f, 'refused'] if f in capby.index else 'not in a manifest'})")
        if not cap_file:
            for f in locs:
                if local[f]["manifest_file"]:
                    cap_file = local[f]["manifest_file"]
                    break
        cid = cid_of.get(cap_file, "")
        if not cid and not cap_file:
            nm = [f for f in locs if not local[f]["manifest_file"]]
            if nm and ("LOCAL:" + nm[0]) in cid_of:
                cid = cid_of["LOCAL:" + nm[0]]
        if cap_file and capby.loc[cap_file, "sha256"] == CTS_SHA:
            row["url"] = CTS_URL
            row["page_or_figure"] = (
                row["page_or_figure"] + "; " if row["page_or_figure"] else ""
            ) + "CTS_DUV_2026.pdf (= raw/legacy/documents/CTS_DUV_2026.pdf); web report https://techstatecraft.org/duv/"
            maps.append("CTS rows -> the CTS_DUV_2026.pdf capture, URL kept as locator")
        elif cap_file:
            cu = staged_url_for_capture(capby.loc[cap_file, "url"])
            if normalise_url(cu) != normalise_url(row["url"] or cu):
                if any(h in row["url"] for h in SC_ALIAS):
                    row["page_or_figure"] += f" (cited as {row['url']}; host alias of the capture's)"
                    maps.append("Select Committee host alias")
                else:
                    flags.append(f"row URL {row['url']} differs from the capture's {cu}; the capture's URL is used, the row's kept in notes")
                row["notes"] += f" URL as staged: {row['url']}."
                row["url"] = cu
        # units (ruling 3, D-RS-STG-01)
        u = row["unit"]
        if r.claim_id in ("STG-DR-013", "STG-DR-038"):
            row["unit"] = "per week"
        elif r.claim_id in ("STG-DR-042", "STG-DR-043"):
            row["unit"], row["high"] = "fm", {"STG-DR-042": "5", "STG-DR-043": "25"}[r.claim_id]
            row["derivation"] = "As written in fm (D-RS-STG-01 ruling 3: not converted). Staged as " + orig["high"] + " pm."
        elif re.search(r"个百分点|percentage point", r.quote + r.quote_en + r.notes, re.I) and u == "percent":
            row["unit"] = "pp"
        elif re.search(r"price index", r.quantity, re.I) and not u:
            base = re.search(r"\((\d{4}) = 100\)", r.quantity)
            row["unit"] = "index"
            row["notes"] += f" Unit: index, base {base.group(1)} = 100." if base else " Unit: index."
        elif u == "systems" and "台" in r.quote:
            row["unit"] = "units (systems)"
        if row["unit"] != u or row["high"] != orig["high"]:
            maps.append(f"unit {u or '(none)'} -> {row['unit']}")
            rep["unit_mapped"] = f"{u or '(none)'} -> {row['unit']}"
        # provenance (ruling 4)
        if r.claim_id in VENDOR:
            cat, who = VENDOR[r.claim_id]
            if row["provenance"] != "vendor":
                rep["provenance_mapped"] = f"{row['provenance']} -> vendor ({cat})"
                row["provenance"] = "vendor"
                row["notes"] += f" Provenance vendor (D-RS-STG-01 ruling 4: {who}, on its own products / service; staged as {orig['provenance']})."
        if a.batch != "base" and cid and cap_file.endswith(".json") and row["quote"].strip():
            from pipeline.evkit.extract import extract

            _c = store.load(cid)
            jq = json_quote(store.payload(_c), row["quote"], "\n".join(s.text for s in extract(store.payload(_c), _c.content_type, _c.final_url).segments))
            if jq and jq != row["quote"]:
                row["notes"] += f" Quote given in evkit's flattened JSON form ($.path: value), the same fields as staged ({orig['quote'][:200]})."
                row["quote"] = jq
                maps.append("JSON quote -> evkit's flattened form")
        if r.claim_id == "STG-USS-026":  # a status is not a number: the date goes to notes, the row is qualitative
            row.update(value="", unit="qualitative", uncertainty_type="qualitative")
            row["notes"] += " Status: withdrawn, 2025-12-16 (staged as value 'Withdrawn 2025-12-16', unit 'status')."
            maps.append("status value -> qualitative, date in notes")
        if a.batch != "base" and row["provenance"] in LATER_PROVENANCE:
            rep["provenance_mapped"] = f"{row['provenance']} -> {LATER_PROVENANCE[row['provenance']]}"
            row["provenance"] = LATER_PROVENANCE[row["provenance"]]
        # source_type (ruling 5)
        st = row["source_type"]
        if st not in existing_types:
            tgt = SOURCE_TYPES.get(st, "UNLISTED")
            if tgt and tgt != "UNLISTED":
                row["source_type"] = tgt
                rep["source_type_mapped"] = f"{st} -> {tgt}"
            else:
                rep["source_type_mapped"] = f"{st} -> (no fitting label: for main)"
        # Select Committee pages (ruling 6): printed = PDF index - 1
        if any(h in (r.url + row["url"]) for h in SC_ALIAS):
            m = re.search(r"local PDF \S+ p\.(\d+)", r.notes)
            if m:
                pdf = int(m.group(1))
                tab = re.match(r"(Table \d+)", row["page_or_figure"])
                row["page_or_figure"] = (
                    (f"{tab.group(1)}, " if tab else "")
                    + f"printed p. {pdf - 1} (PDF p. {pdf})"
                    + (row["page_or_figure"][row["page_or_figure"].find(" (cited as") :] if " (cited as" in row["page_or_figure"] else "")
                )
                maps.append("Select Committee locator: printed page (PDF index)")
        if r.claim_id in ("STG-CTS-032", "STG-CTS-033", "STG-CTS-034"):
            row["quote"] = "DUV immersion 26% 45% 70% lithography"
            row["notes"] += (
                " Quote as it appears in the capture: the PDF wraps the label 'DUV immersion lithography' around the"
                " figures (staged as 'DUV immersion lithography 26% 45% 70%'). Table 8 is printed p. 30 (PDF p. 31), not p. 29."
            )
        # GACC conventions (D-RS-STG-01a 6)
        if r.stg_file.startswith("claims_gacc"):
            row["notes"] += (
                " GACC conventions: 台 counts are units (systems) and count every item under the code (e.g. GACC-236: 12 台"
                " for USD 283k); as_of YYYY-10 is the Jan-Oct cumulative; 'row NNN' is the partner / province code;"
                " importer_province is the importer's registered place (注册地), not the fab."
            )
        # minor fixes (D-RS-STG-01a 8)
        if r.claim_id == "STG-SP-016":
            row["page_or_figure"] = "PDF p. 146 (reply printed p. 8-1-145)"
        if r.claim_id == "STG-CAL-043":
            row["source_title"] = "Regulation (EU) 2020/1749 amending Regulation (EU) 2019/821, Annex I, General Technology Note (openlegislation.uk rendering)"
        if r.claim_id == "STG-NOEM-010":
            row["page_or_figure"] = "capacity utilisation table, PDF p. 110"
        if r.claim_id == "STG-NOEM-016":
            row["page_or_figure"] = "inventory discussion, PDF p. 179"
        if r.claim_id == "STG-HH-015":
            flags.append("quote is boilerplate (详见第八章技术规格), not the quantity cell: to be checked by hand against the .xls")
        if r.claim_id == "STG-FR-004":
            row["quote"] = "setup of a unscheduled down 26.2 27.2 hour"
            row["notes"] += " Quote is the Table K.1 cell holding the values (staged quote was the label only)."
        # SemiAnalysis (D-RS-STG-01b 3): grades only ever lowered; one independence group; the die-bank chain
        if r.claim_id in SEMI_C and row["grade"] in ("A", "B"):
            rep["grade_mapped"] = f"{row['grade']} -> C"
            row["notes"] += f" Grade {row['grade']} -> C (D-RS-STG-01b 3: {SEMI_C[r.claim_id]})."
            row["grade"] = "C"
        if r.stg_file.startswith("claims_semianalysis") and r.claim_id not in ("STG-SEMI-043", "STG-SEMI-044"):
            row["notes"] += " Independence group: SemiAnalysis + Epoch-Huawei (one source; D-RS-STG-01b 3)."
        if r.claim_id in DIEBANK:
            row["depends_on"] = ";".join(dict.fromkeys([d for d in row["depends_on"].split(";") if d] + DIEBANK[r.claim_id]))
            row["notes"] += (
                " Die-bank origin chain CSIS 2025-03-07 -> Reuters 2025-04-08 (Heim) -> SemiAnalysis 2025-04-16: one source"
                " until Heim's own derivation is captured (D-RS-STG-01b 3)."
            )
        # later batches (D-RS-STG-01d / -01e): the ruled grades and the unsourced inputs
        if r.claim_id in LATER_GRADE:
            g, why = LATER_GRADE[r.claim_id]
            if row["grade"] != g and (not row["grade"] or "ABCD".index(row["grade"]) < "ABCD".index(g)):
                rep["grade_mapped"] = f"{row['grade'] or '(none)'} -> {g}"
                row["notes"] += f" Grade {row['grade'] or '(none)'} -> {g}: {why}."
                row["grade"] = g
            else:
                row["notes"] += f" Grade {row['grade']}: {why}."
        if r.claim_id in HBM_PRICE_USERS:
            row["depends_on"] = ";".join(dict.fromkeys([d for d in row["depends_on"].split(";") if d] + [HBM_PRICE_ROW]))
            row["notes"] += (
                f" The HBM2E price per stack ($120-320) is an unsourced assumption, recorded as the judgement row"
                f" {HBM_PRICE_ROW} (grade D); not evidence (D-RS-STG-01d 3)."
            )
        if r.claim_id in TWD_USERS:
            row["notes"] += (
                " TWD/USD 32.5 is an author assumption: no official series (CBC or Fed H.10) is captured, so the US$"
                " figure is not a value; gap listed in OPEN_ITEMS (D-RS-STG-01d 3)."
            )
        # capture check (evkit's locator, as the ingest's gate): a quote the locator cannot find leaves the capture unattached
        if cid and row["quote"].strip():
            st = locate(cid, row["quote"])
            if st:
                flags.append(f"quote not located in capture {cid} by evkit's locator ({st}): not attached, hand check")
                row["notes"] = (
                    f"{UNVERIFIED} the quote is not located in Quinn's capture {cap_file} (capture id {cid}) by evkit's"
                    f" locator ({st}); to be checked by hand; cannot move values. "
                ) + row["notes"]
                rep["capture_unattached"] = st
                if row["url"] != orig["url"] and cap_file and capby.loc[cap_file, "sha256"] != CTS_SHA and not any(h in orig["url"] for h in SC_ALIAS):
                    row["url"] = orig["url"]  # the capture is not attached, so the row keeps the URL it was staged with
                cid = ""
        elif cid and not row["quote"].strip() and row["grade"] in ("A", "B"):
            flags.append("A/B row without a quote")
        if a.batch != "base" and not row["quote"].strip() and row["derivation"].strip():
            # a computation, not a reading of a page: no URL and no capture attached; the captured inputs are named in the notes
            # (an A/B row with a URL needs a verbatim quote, and a sum has none)
            src = (
                f" Inputs: Quinn's table {LATER_CAP.findall(r.page_or_figure)[0][0]}, built from the captured Korea Customs files"
                " data/kcs_tradedata/kor_exp_CN_HK_TW_hs6_854231_32_39_monthly_2023..2026.json" + (f" (2024 file: capture {cid})" if cid else "") + "."
                if DERIVED_SRC.get(next(iter(LATER_CAP.findall(r.page_or_figure)), ("",))[0])
                else ""
            )
            row["notes"] += f" Computed by Quinn (source of the data: {row['url']}).{src}"
            row["url"], cid, cap_file = "", "", ""
        rep.update(capture_file=cap_file, capture_id=cid)
        if not cid and row["url"] and not rep.get("capture_unattached"):
            why = (
                (
                    "quote read from a local PDF supplied by Quinn (" + ", ".join(locs) + ") with no capture manifest; "
                    "not an evkit capture yet; cannot move values."
                )
                if locs
                else "no usable capture of this URL; cannot move values."
            )
            row["notes"] = f"{UNVERIFIED} {why} " + row["notes"]
            flags.append("unverified: " + ("local PDF, no manifest" if locs else "no capture"))
        rep["verified"] = "verified (capture)" if cid else ("derivation (no source)" if not row["url"] else "UNVERIFIED")
        # ids, depends_on
        deps = [d.strip() for d in row["depends_on"].split(";") if d.strip()]
        row["depends_on"] = ";".join(house.get(d, "QS-" + d[4:]) if d.startswith("STG-") else d for d in deps)
        unknown = [d for d in row["depends_on"].split(";") if d and not d.startswith("QS-") and d not in have_ids]
        if unknown:
            flags.append("depends_on names unknown ids: " + ";".join(unknown))
        row["notes"] = (row["notes"] + f" Staged as {r.claim_id} (Quinn, {r.stg_file}).").strip()
        base = dict(row, capture_id=cid, stg_id=r.claim_id, stg_file=r.stg_file, stg_row=json.dumps(orig, ensure_ascii=False))
        if r.claim_id in SPLITS:
            ids = []
            for suf, val, lab in SPLITS[r.claim_id]:
                x = dict(
                    base,
                    claim_id=house[r.claim_id] + suf,
                    value=val,
                    low="",
                    high="",
                    uncertainty_type="point",
                    quantity=f"{row['quantity']} [{lab}]",
                    notes=base["notes"] + f" Split from a two-category low/high ({lab} = {val}; D-RS-STG-01a 5).",
                )
                out_rows.append(x)
                ids.append(x["claim_id"])
            rep.update(house_id=";".join(ids), split="two categories -> two point rows")
        else:
            out_rows.append(dict(base, claim_id=house[r.claim_id]))
            rep["house_id"] = house[r.claim_id]
        rep["action"] = "new"
        rep["flags"] = " | ".join(flags)
        if r.claim_id in ov_of:
            rep["overlap_with"] = "same quote, other value (ingested): " + ";".join(d["existing_id"] for d in ov_of[r.claim_id])
        report.append(rep)
    if a.batch == "hbm":  # D-RS-STG-01d 2-3: the judgement row for the helper's price; SemiAnalysis "7M direct" -> D
        stub = dict.fromkeys(TEMPLATE, "")
        out_rows.insert(
            0,
            dict(
                stub,
                claim_id=HBM_PRICE_ROW,
                quantity="HBM2E (8-hi, 16 GB) price per stack: author assumption",
                item="hbm.hbm2e_price_per_stack",
                low="120",
                high="320",
                unit="USD per stack",
                uncertainty_type="range",
                as_of="2024-12",
                source_title="Judgement: the HBM helper's assumed HBM2E price (unsourced)",
                date="2026-12-06",
                source_type="judgement",
                provenance="independent",
                grade="D",
                derivation="16 GB x $7.5-20 per GB = $120-320 per stack; no source: an assumption (D-RS-STG-01d 3)",
                verifier_status="unverified",
                notes=(
                    "Unsourced: used by STG-HBM-010 and STG-HBM-017 (Quinn's helper). Its own judgement row so nothing rests on it unseen (D-RS-STG-01d 3)."
                ),
                capture_id="",
                stg_id="",
                stg_file="(lane STGINGEST, D-RS-STG-01d)",
                stg_row="",
            ),
        )
        report.append(
            dict(
                stg_id="(none)",
                stg_file="(lane STGINGEST, D-RS-STG-01d)",
                house_id=HBM_PRICE_ROW,
                action="new (judgement row, D-RS-STG-01d 3)",
                capture_file="",
                capture_id="",
                verified="derivation (no source)",
                unit_mapped="",
                provenance_mapped="",
                source_type_mapped="",
                grade_mapped="",
                split="",
                overlap_with="",
                capture_unattached="",
                flags="",
            )
        )
        old = json.loads(E.set_index("evidence_id").loc["QS-SEMI-014", "legacy_fields"])
        sup = {k: old.get(k, "") for k in TEMPLATE + ["capture_id", "stg_id", "stg_file", "stg_row"]}
        sup.update(
            claim_id="QS-SEMI-014-l1",
            grade="D",
            supersedes="QS-SEMI-014",
            depends_on=";".join(SEMI014_CONTRA),
            notes=old["notes"]
            + (
                " Superseded (D-RS-STG-01d 2): grade C -> D. In its direct-shipment form the claim is contradicted"
                " by grade-A customs data (Korea Customs, matching UN Comtrade and China's import side): no 4Q24"
                " spike in HS 8542.32 to CN+HK; the seasonally adjusted Dec-2024 excess is about -$110M..+$267M"
                " (QS-HBM-008..011, QS-HBM-013). The customs data bound one route, not total stacks."
            ),
        )
        out_rows.append(sup)
        report.append(
            dict(
                stg_id="STG-SEMI-014",
                stg_file="claims_semianalysis_2026-12-06.csv",
                house_id="QS-SEMI-014-l1",
                action="superseding row (grade C -> D, D-RS-STG-01d 2)",
                capture_file="",
                capture_id=sup["capture_id"],
                verified="verified (capture)",
                unit_mapped="",
                provenance_mapped="",
                source_type_mapped="",
                grade_mapped="C -> D",
                split="",
                overlap_with="",
                capture_unattached="",
                flags="",
            )
        )
    # depends_on that name a staged row not ingested (overlap) -> the existing row it duplicates
    dup_map = {house[k]: v[0]["existing_id"] for k, v in dup_of.items()}
    for x in out_rows:
        x["depends_on"] = ";".join(dup_map.get(d, d) for d in x["depends_on"].split(";") if d)

    # a row the ingest checks depends_on against must come after the rows it names (the die-bank chain runs backwards in the file)
    ids_out = {x["claim_id"] for x in out_rows}
    placed, ordered = set(), []
    pending = list(out_rows)
    while pending:
        rest = []
        for x in pending:
            deps = {d for d in x["depends_on"].split(";") if d in ids_out}
            (ordered.append(x) or placed.add(x["claim_id"])) if deps <= placed else rest.append(x)
        if len(rest) == len(pending):
            raise SystemExit("depends_on cycle among: " + ", ".join(x["claim_id"] for x in rest))
        pending = rest
    out_rows = ordered
    cols = TEMPLATE + ["capture_id", "stg_id", "stg_file", "stg_row"]
    pd.DataFrame(out_rows)[cols].to_csv(claims_out, index=False, quoting=csv.QUOTE_NONNUMERIC)
    R = pd.DataFrame(report)
    R.to_csv(OUT / f"STG_ROWS{sfx}.csv", index=False)
    pd.DataFrame(overlaps).to_csv(OUT / f"STG_OVERLAP{sfx}.csv", index=False)
    v = [
        dict(stg_id=k, category=c, who=w, staged_provenance=S.set_index("claim_id").provenance.get(k, ""), new_provenance="vendor")
        for k, (c, w) in VENDOR.items()
    ] + [
        dict(
            stg_id=k,
            category="not changed: " + w,
            who="",
            staged_provenance=S.set_index("claim_id").provenance.get(k, ""),
            new_provenance=S.set_index("claim_id").provenance.get(k, ""),
        )
        for k, w in VENDOR_NOT.items()
    ]
    pd.DataFrame(v).to_csv(OUT / f"STG_VENDOR{sfx}.csv", index=False)
    st = S.groupby("source_type").size().rename("rows").reset_index()
    st["mapped_to"] = st.source_type.map(lambda s: s if s in existing_types else (SOURCE_TYPES.get(s) or "(no fitting label: for main)"))
    st["status"] = st.source_type.map(lambda s: "existing label" if s in existing_types else ("mapped" if SOURCE_TYPES.get(s) else "UNMAPPED"))
    st.to_csv(OUT / f"STG_SOURCE_TYPES{sfx}.csv", index=False)
    c = R.assign(
        new=R.action.eq("new"),
        overlap=R.action.str.startswith("overlap"),
        split=R.split.ne(""),
        unit_mapped=R.unit_mapped.ne(""),
        provenance_mapped=R.provenance_mapped.ne(""),
        source_type_mapped=R.source_type_mapped.str.contains("->") & ~R.source_type_mapped.str.contains("no fitting"),
        source_type_unmapped=R.source_type_mapped.str.contains("no fitting"),
        verified=R.verified.eq("verified (capture)"),
        unverified=R.verified.eq("UNVERIFIED"),
        derivation=R.verified.eq("derivation (no source)"),
        flagged=R["flags"].ne(""),
    )
    c["grade_mapped"] = R.grade_mapped.ne("")
    c["capture_unattached"] = R.capture_unattached.ne("")
    k = [
        "new",
        "overlap",
        "split",
        "unit_mapped",
        "provenance_mapped",
        "grade_mapped",
        "capture_unattached",
        "source_type_mapped",
        "source_type_unmapped",
        "verified",
        "unverified",
        "derivation",
        "flagged",
    ]
    cnt = c.groupby("stg_file")[k].sum()
    cnt.insert(0, "staged", c.groupby("stg_file").size())
    cnt.loc["TOTAL"] = cnt.sum()
    cnt["ingest_rows"] = [sum(1 for x in out_rows if x["stg_file"] == f) for f in cnt.index[:-1]] + [len(out_rows)]
    skipped = len(pd.read_csv(STAGED / "skipped_2026-12-06.csv", dtype=str))
    cnt.to_csv(OUT / f"STG_COUNTS{sfx}.csv")
    print(cnt.to_string())
    print(f"skipped file: {skipped} rows (not ingested); overlap lines: {len(overlaps)}; claims -> {claims_out.relative_to(ROOT)}")
    print("captures:", pd.DataFrame(log).status.str.split(":").str[0].value_counts().to_dict())


FM_FIX = {"STG-DR-042": 5.0, "STG-DR-043": 25.0}  # compared in the source's unit (fm), as ingested


def _nums(*xs: str) -> set[float]:
    out = set()
    for x in xs:
        try:
            out.add(round(float(x), 9))
        except (TypeError, ValueError):
            pass
    return out


def _num_eq(a: str, b: str) -> bool:
    try:
        return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(b)))
    except (TypeError, ValueError):
        return False


if __name__ == "__main__":
    main()
