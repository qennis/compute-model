"""PILZ-MERGE item 8 (h200): build claims_pmh200.csv from the lane's two drafts (press, filings; quotes checked verbatim against the
captured payloads by the drafting agents' scripts, re-checked by check_quotes below) plus the lane's own rows (C: the Dec 16 CFR/HK
trade data; D: the reconciliation derivations, D-PILZ-MERGE-H200-01). Usage: python mk_claims.py <press_draft.csv> <filings_draft.csv>."""

import csv
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[3]
COLS = "claim_id,quantity,item,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,source_type,provenance,grade,derivation,depends_on,verifier_status,verifier_notes,supersedes,notes,capture_id".split(",")
# duplicates of rows already in the table or in the other draft (one fact, one row)
DROP = {
    "PMH200-P26": "= F2-001 (Reuters 5 Nov via AJOT, already ingested)",
    "PMH200-P27": "= F2-002",
    "PMH200-P28": "= F2-003",
    "PMH200-P30": "= PMH200-F01 (same 10-Q sentence)",
    "PMH200-P31": "= PMH200-F03",
    "PMH200-P33": "= PMH200-F02",
    "PMH200-P42": "= PMH200-F15 (same derivation)",
}
NUM = re.compile(r"^-?[0-9.]+(e-?[0-9]+)?$")


def _norm(t):
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = t.replace(" ", " ").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    t = re.sub("[\u200b\u200c\u200d\u2060\ufeff]", "", t)  # Reuters' zero-width watermark characters
    return re.sub(r"\s+", " ", t)


def check_quotes(rows, store=ROOT / "evidence/evkit/store"):
    bad = []
    for r in rows:
        if not r["quote"] or not r["capture_id"]:
            continue
        cid = r["capture_id"]
        d = store / cid[2:4] / cid
        meta = json.loads((d / "capture.json").read_text())
        pp = store / meta["payload_path"]
        if pp.suffix == ".pdf":
            continue  # PDF text checked by the drafting script (pdftotext); recorded in verifier_notes
        if _norm(r["quote"]) not in _norm(pp.read_text(errors="ignore")):
            bad.append(r["claim_id"])
    return bad


def main(press, filings):
    out = []
    for f, swap in ((press, True), (filings, False)):
        for r in csv.DictReader(open(f)):
            if r["claim_id"] in DROP:
                continue
            r = {c: r.get(c, "") for c in COLS}
            if swap:  # the press draft wrote a short key in quantity and the description in item; the template is the other way
                r["quantity"], r["item"] = r["item"], r["quantity"]
            for c in ("value", "low", "high"):
                if r[c] and not NUM.match(r[c].replace(",", "")):
                    r["notes"] = (f"[{c} as drafted: {r[c]}] " + r["notes"]).strip()
                    r[c] = ""
            if r["claim_id"] in ("PMH200-F15", "PMH200-F16"):
                r["grade"] = "D"  # the price per GPU is an assumption, not a filing's number
            if r["claim_id"] in ("PMH200-P39", "PMH200-P40"):
                r["notes"] = "Relay of the one statement in PMH200-P38 (not independent). " + r["notes"]
            out.append(r)
    out += OWN
    bad = check_quotes(out)
    assert not bad, f"quotes not in their capture: {bad}"
    with open(HERE / "claims_pmh200.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS)
        w.writeheader()
        w.writerows(out)
    print(len(out), "rows")


def _own(cid, **k):
    r = {c: "" for c in COLS}
    r.update(claim_id=cid, provenance="independent", verifier_status="unverified", **k)
    return r


OWN = [
    _own(
        "PMH200-C01",
        quantity="Hong Kong's recorded imports of HS 8471.50 + 8471.80 (servers, processing units) from all origins, Jan-Oct 2026 (Jan-Oct 2025: USD 20.45bn)",
        item="h200.hk_stock_m (cross-check: is the HK stock visible in HK's recorded server imports?)",
        value="12.95", unit="1e9*USD", uncertainty_type="point", as_of="2026-10",
        source_title="ChinaTalk compute model: Dec 16 CFR/HK-gap data (HK C&SD Trade-IDDS pulls, hk_8471.csv; own analysis of 16 Dec 2026)",
        date="2026-12-16", page_or_figure="rows flow M_from_WLD, hs6 847150 + 847180, periods 202601-202610",
        source_type="derivation (own analysis)", grade="C",
        derivation="Sum of value_usd over flow M_from_WLD, hs6 847150 (5.97) and 847180 (6.98), periods 202601..202610 = 12.95; the same for 202501..202510 = 20.45 (5.78 + 14.67). Re-exports to China of the two codes Jan-Oct 2026: 5.36 + 12.54 = 17.90.",
        notes="Cross-check only, moves nothing. 600,000 H200 at about USD 27k a chip (USD 16bn, more as servers) would exceed HK's whole recorded 2026 import of these codes, which fell against 2025: the stock is not in HK's recorded imports (held in transhipment or bonded storage, which C&SD excludes, or booked as GPU modules under other codes, not pulled). It neither confirms nor refutes the 600k. Own data file (the ingest takes evkit captures of web URLs only): manual evkit copy listed in captures_2026-12-18_pilz_merge/h200/cfr/MANIFEST.csv, of match:cfr_hk_gap_2026-12-16/work/hk/hk_8471.csv, sha256 1357e72044d103dc07af739f340ea1bd4c09b3be064201d0d3adb9bc4c293b08; the C&SD raw pulls are in captures_2026-12-16_cfr/MANIFEST.csv.",
    ),
    _own(
        "PMH200-D01",
        quantity="Licensed H200s billed (sold) by NVIDIA to China-based customers, cumulative to Oct 2026",
        item="H200 reconciliation (H200_RECON.csv): billed", value="0.12", low="0.075", high="0.165", unit="M chips", uncertainty_type="range derived", as_of="2026-10-25",
        source_title="Lane PILZ-MERGE h200 derivation (D-PILZ-MERGE-H200-01)", date="2026-12-18", source_type="derivation", grade="B",
        derivation="Feb-Apr 2026 0 (RDR-009; PMH200-P19 none delivered to mid-May). May-Jul (Q2 FY27): under 1% of USD 89bn Data Center revenue (PMH200-F14, F2-005) = under USD 0.89bn, under 34k at USD 26k (PMH200-F16). Aug-Oct (Q3 FY27): USD 2.4bn of licensed Hopper (PMH200-F01, F13) = 92k (75k-120k at USD 32k-20k; PMH200-F15). Nov on: 0 (PMH200-F03). Sum: about 0.12M (0.075M with Q2 at 0, 0.165M with Q2 at its bound and Q3 at USD 20k). Lutnick's sworn 'about 127,000 chips were sold under the H200 license' (PMH200-P38, B) is a second, independent count inside the range: the central is that pair (A filing + price assumption; B official), rounded.",
        depends_on="PMH200-F01;PMH200-F13;PMH200-F14;PMH200-F15;PMH200-F16;PMH200-F03;PMH200-P38;RDR-009",
        notes="The '85k shipped-not-arrived' the lead quotes is the Q3 billing alone at about USD 28k a chip; the whole year's billing is larger, and some of it was delivered (D02).",
    ),
    _own(
        "PMH200-D02",
        quantity="Licensed H200s delivered into use in China (mainland, and Hong Kong data centres) by end-2026",
        item="H200 reconciliation (H200_RECON.csv): delivered", value="0.03", low="0.02", high="0.05", unit="M chips", uncertainty_type="range derived", as_of="2026-12",
        source_title="Lane PILZ-MERGE h200 derivation (D-PILZ-MERGE-H200-01)", date="2026-12-18", source_type="derivation", grade="C",
        derivation="ByteDance and Tencent about 10,000 each by mid-August (PMH200-P22, Q6-2-003; FT, one source); 'several major Chinese internet companies' about 10,000 each by early November (F2-002; Reuters, one source): low 0.02M (the two named), central 0.03M (three firms), high 0.05M (five). BIS: 'very few' reached China or Hong Kong by mid-July (PMH200-P21). CTS counts 52k (26k-98k) installed by end-2026 (its Appendix A; context).",
        depends_on="PMH200-P22;Q6-2-003;F2-002;PMH200-P21;PMH200-P19",
        notes="Grey-route flows of H200 servers (F2-004: mainland price triple a year earlier) are smuggling, not this row.",
    ),
    _own(
        "PMH200-D03",
        quantity="Licensed H200s billed but not delivered into use by end-2026 (held in Hong Kong by their buyers)",
        item="H200 reconciliation (H200_RECON.csv): billed, not delivered", value="0.09", low="0.025", high="0.145", unit="M chips", uncertainty_type="range derived", as_of="2026-12",
        source_title="Lane PILZ-MERGE h200 derivation (D-PILZ-MERGE-H200-01)", date="2026-12-18", source_type="derivation", grade="C",
        derivation="PMH200-D01 - PMH200-D02: 0.12 - 0.03 = 0.09; low 0.075 - 0.05 = 0.025, high 0.165 - 0.02 = 0.145.",
        depends_on="PMH200-D01;PMH200-D02",
        notes="These are the chips Beijing's gate holds that their Chinese buyers own (FT: 'their H200 stock', PMH200-P23).",
    ),
    _own(
        "PMH200-D04",
        quantity="H200s in Hong Kong not billed to a Chinese buyer (Nvidia's or its channel's, licensed but unsold)",
        item="H200 reconciliation (H200_RECON.csv): in HK, unbilled", value="0.41", low="0.255", high="0.575", unit="M chips", uncertainty_type="range derived", as_of="2026-11",
        source_title="Lane PILZ-MERGE h200 derivation (D-PILZ-MERGE-H200-01)", date="2026-12-18", source_type="derivation", grade="D",
        derivation="h200.hk_stock_m (0.4 | 0.5 | 0.7 M: FT about 500,000 in Aug, PMH200-P23; Reuters about 600,000 in Nov, F2-001; both C) - PMH200-D03 (0.09, 0.025-0.145): central 0.5 - 0.09 = 0.41; low 0.4 - 0.145 = 0.255; high 0.6 (Reuters) - 0.025 = 0.575.",
        depends_on="PMH200-D03;PMH200-P23;F2-001;EVK32-Q6-2-014",
        notes="Unresolved: NVIDIA's only H200 charge is USD 0.4bn for nine months (PMH200-F02), small for 0.4M unsold chips (about USD 11bn) unless they are saleable elsewhere (an H200 has buyers outside China, so no write-down is needed); NVIDIA states no HK inventory (PMH200-F10 is a standing risk factor). The HK stock is not in HK's recorded server imports (PMH200-C01). NVIDIA no longer ships H200s into China (PMH200-F03).",
    ),
    _own(
        "PMH200-D05",
        quantity="Share of the Hong Kong H200 stock that enters use in China (mainland or HK data centres) during 2027 under Beijing's gates",
        item="h200.hk_admit_2027", value="0.15", low="0.02", high="1", unit="share", uncertainty_type="judgement range", as_of="2026-12-18",
        source_title="Lane PILZ-MERGE h200 derivation (D-PILZ-MERGE-H200-03)", date="2026-12-18", source_type="derivation (judgement)", grade="D",
        derivation="Central: the billed part held in HK (PMH200-D03, 0.09M) enters at 0.6 (its buyers own it and paid the tariff; Beijing let about 10,000 a firm through in 2026, PMH200-P22, F2-002, and points firms to HK data centres, Q6-2-005) and the unbilled part (PMH200-D04, 0.41M) at 0.05 (it needs NVIDIA to resume shipping, which it says it will not, PMH200-F03, AND an NDRC sign-off; the Doral readout's 'cooperate in the chip sector', PMH200-P36, against 'no change' to US policy, PMH200-P37): (0.09 x 0.6 + 0.41 x 0.05) / 0.5 = 0.149, written 0.15 (about 75,000 H200). Low 0.02: one more 10,000-chip tranche (0.01M / 0.5M) under the customs bar (PMH200-P11) and 'special circumstances' approvals (PMH200-P12, P24). High 1: CTS's no-new-controls case, all of the HK stock in use in 2027 (techstatecraft.org/compute, appendix G pathway D; capture C-4cf0a10674ba1301), kept as the high so the range holds CTS's reading.",
        depends_on="PMH200-D03;PMH200-D04;PMH200-F03;PMH200-P11;PMH200-P12;PMH200-P22;PMH200-P24;PMH200-P36;PMH200-P37;F2-002;Q6-2-005;F2-003",
        notes="New row, judgement (grade D). Beijing's expected total approvals under 200,000 (F2-003, C) = 0.4 of the stock, inside the range. CTS (sidenote 134) itself says China could keep refusing and the chips would then be sold elsewhere.",
    ),
]

if __name__ == "__main__":
    main(*sys.argv[1:3])
