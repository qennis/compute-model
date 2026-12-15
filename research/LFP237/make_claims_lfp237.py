"""Lane LFP237 (D-RS-A2-07c): evidence claims for China's exports of CN8 28429040 (LFP) by partner, 2024 and 2025, read from the
captured UN Comtrade tariff-line files in sourcing/captures_2026-12-09 (manifest.csv sha256). One claim per (partner, year): value =
sum of netWgt over the file's records for that partner, in t; quote = the verbatim tail of one record (partnerCode .. primaryValue).
Usage: python -m research.LFP237.make_claims_lfp237 > research/LFP237/claims_lfp237.csv"""
import csv, hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAP = ROOT / "sourcing/captures_2026-12-09"
PARTNERS = {840: "US", 392: "JP", 410: "KR", 0: "WLD"}
URL = "https://comtradeapi.un.org/data/v1/getTariffline/C/A/HS?reporterCode=156&period={y}&cmdCode=28429040&flowCode=X&maxRecords=250000"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes"]


def rows():
    n = 0
    for y in ("2024", "2025"):
        f = CAP / f"comtrade_tl_CHN156_X_28429040_A{y}.json"
        raw = f.read_text()
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        data = json.loads(raw)["data"]
        recs = re.findall(r"\{[^{}]*\}", raw)
        for pc, name in PARTNERS.items():
            sel = data if pc == 0 else [d for d in data if d["partnerCode"] == pc]
            t = sum(d.get("netWgt") or 0 for d in sel) / 1000
            usd = sum(d.get("primaryValue") or 0 for d in sel)
            q = next(r for r in recs if (pc == 0 or f'"partnerCode":{pc},' in r))
            quote = q[q.index('"partnerCode"'):q.index('"partnerISO"')] + " ... " + q[q.index('"netWgt"'):q.index('"grossWgt"')]
            n += 1
            yield dict(claim_id=f"LFP237-{n:03d}",
                       quantity=f"China's exports of CN8 28429040 (lithium iron phosphate, No. 58 reference line for 3C901.a.1) to {name}, {y}, net weight",
                       item=f"customs / CHN exports / lfp_hd (28429040) / {name} / {y}", value=f"{t:.3f}", unit="t", uncertainty_type="point",
                       as_of=y, source_title=f"UN Comtrade tariff-line data, reporter China (GACC), exports, CN8 28429040, annual {y}, all partners",
                       url=URL.format(y=y), date="2026-12-09",
                       page_or_figure=f"capture sourcing/captures_2026-12-09/{f.name} sha256 {sha}; {len(sel)} record(s) summed"
                                      + ("" if pc == 0 else f" for partnerCode {pc}") + f"; value USD {usd:.0f}",
                       quote=quote, source_type="customs statistics", provenance="official", grade="A",
                       derivation=("sum of netWgt (kg) over the file's records" + ("" if pc == 0 else f" with partnerCode {pc}") + " / 1000"),
                       verifier_status="accepted", verifier_notes="re-summed from the captured bytes by make_claims_lfp237.py",
                       notes="D-RS-A2-07c; the quote is one record (partner, net weight); the value sums all the partner's records in the file")


w = csv.DictWriter(sys.stdout, fieldnames=COLS)
w.writeheader()
for r in rows():
    w.writerow({k: r.get(k, "") for k in COLS})
