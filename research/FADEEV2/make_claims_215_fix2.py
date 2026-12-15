"""Lane parts215 (D-RS-P215-01d, PF-04 / PF-05): research/FADEEV2/claims_215_fix2.csv.
- Superseding rows (id + "-f1") for FADE-215 Comtrade / Eurostat rows whose value a capture-manifest file holds: main's tariff-line
  files comtrade_cn_tariffline_full_<year>_848690.json (sum of the 8-digit lines by partnerCode reproduces the row's value to the
  dollar) and manifest.csv's 5902345b01860da0.bin (Eurostat, time=2026-09). Same quote, value, grade, evkit capture; flag dropped.
- FADE-215-83-f1: the file's own USPTO URL (manifest ef299a625e4e0f4b.pdf), still flagged (image-only PDF).
- FADE-215-116: the German-origin 848690 series 2021-25 from the same tariff-line files (the file's "peaked at USD 160m in 2023").
Every check is by code (sha256 recomputed, values summed); nothing is typed twice. Run from the repository root."""
import csv, glob, hashlib, json, os
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
MDIR = Path(os.environ.get("P215_MANIFESTS", str(Path.home() / "match_comms/to_mini/captures_2026-12-06")))
MAN = {}
for f in sorted(glob.glob(str(MDIR / "manifest*.csv"))):
    for m in csv.DictReader(open(f, encoding="utf-8")):
        if m.get("file"):
            MAN[m["file"]] = (Path(f).name, m)


def sha_ok(fname):
    man, m = MAN[fname]
    data = (MDIR / fname).read_bytes()
    assert hashlib.sha256(data).hexdigest() == m["sha256"], fname
    return man, m, data


def tariff(year):
    fname = f"comtrade_cn_tariffline_full_{year}_848690.json"
    man, m, data = sha_ok(fname)
    s, n = {}, 0
    for r in json.loads(data)["data"]:
        s[r["partnerCode"]] = s.get(r["partnerCode"], 0.0) + r["primaryValue"]
        n += 1
    s["world"] = sum(v for k, v in s.items() if k != "world")
    return fname, man, m, s, n


src = {r["claim_id"]: r for r in csv.DictReader(open(ROOT / "research/FADEEV2/claims_215.csv", encoding="utf-8"))}
cols = list(next(iter(src.values())))
FLAGP = "FLAG UNVERIFIED (P215-01b): "
END = "Cannot move a value or support a suggested action. "


def unflag(n):
    if n.startswith(FLAGP):
        n = n[n.index(END) + len(END):]
    return n


out = []
# (claim, year, partner key) ; partner key in the tariff-line data (US = 840 there, 842 in the preview URL)
TL = [("FADE-215-09", 2021, 528), ("FADE-215-11", 2022, 528), ("FADE-215-13", 2023, 528), ("FADE-215-15", 2024, 528),
      ("FADE-215-19", 2021, "world"), ("FADE-215-20", 2021, 392), ("FADE-215-21", 2021, 840),
      ("FADE-215-22", 2025, "world"), ("FADE-215-23", 2025, 392), ("FADE-215-24", 2025, 840)]
for cid, y, pk in TL:
    r = dict(src[cid])
    fname, man, m, s, n = tariff(y)
    raw = float(r["quote"].split(": ")[1])
    assert abs(s[pk] - raw) < 0.5, (cid, s[pk], raw)
    r["notes"] = unflag(r["notes"]) + (f" Manifest content match: sourcing/captures_2026-12-06/{fname} ({man}) sha256 {m['sha256']} "
              f"(retrieved {m['retrieved']}): the sum of its {n} 8-digit tariff lines for partner {pk if pk != 'world' else 'all'} "
              f"= {s[pk]:.0f}, the row's value to the dollar (checked by code). Supersedes {cid} (D-RS-P215-01d: flag dropped, "
              "nothing else changed).")
    out.append({**r, "claim_id": cid + "-f1", "supersedes": cid})
fname = "5902345b01860da0.bin"
man, m, data = sha_ok(fname)
for cid in ("FADE-215-49", "FADE-215-70"):
    r = dict(src[cid])
    v = r["quote"].split(": ")[1]
    assert v.encode() in data, (cid, v)
    r["notes"] = unflag(r["notes"]) + (f" Manifest content match: sourcing/captures_2026-12-06/{fname} ({man}) sha256 {m['sha256']} "
              f"(retrieved {m['retrieved']}): the file holds {v} (checked by code). Supersedes {cid} (D-RS-P215-01d: flag dropped, "
              "nothing else changed).")
    out.append({**r, "claim_id": cid + "-f1", "supersedes": cid})
# FADE-215-83 -> the file's own USPTO URL; still flagged (image-only PDF)
fname = "ef299a625e4e0f4b.pdf"
man, m, data = sha_ok(fname)
r = dict(src["FADE-215-83"])
r.update(claim_id="FADE-215-83-f1", supersedes="FADE-215-83", url=m["url"], capture_id="",
         notes=("FLAG UNVERIFIED (P215-01d): the manifest file is image-only (no extractable text), so the quote cannot be matched "
                "mechanically. Cannot move a value or support a suggested action. " + unflag(r["notes"]) +
                f" Re-keyed to the file's own URL; manifest file sourcing/captures_2026-12-06/{fname} ({man}) sha256 {m['sha256']}. "
                "This lane's capture in evkit (C-0510956adf17c058, patents.google.com) holds the quote. Supersedes FADE-215-83 "
                "(D-RS-P215-01d)."))
out.append(r)
# FADE-215-116: German-origin series 2021-25
de = {}
files = []
for y in range(2021, 2026):
    fname, man, m, s, n = tariff(y)
    de[y] = s[276]
    files.append(f"{fname} sha256 {m['sha256']}")
peak = max(de, key=de.get)
new = {c: "" for c in cols}
new.update(claim_id="FADE-215-116", quantity="China imports of HS 848690 from Germany, 2021-2025 (ASML Berlin makes wafer tables, clamps "
           "and reticle chucks): the series and its peak", item="CN imports HS 848690 from Germany", value=round(de[peak] / 1e6, 1),
           low=round(min(de.values()) / 1e6, 1), high=round(de[peak] / 1e6, 1), unit="USD m (CIF)",
           uncertainty_type=f"series (value / high: {peak} peak; low: {min(de, key=de.get)})", as_of="2025", date="2026-12-06",
           source_title="UN Comtrade tariff-line data (getTariffline), China (156) imports of 848690 by partner, 2021-2025: main's "
           "captured files comtrade_cn_tariffline_full_<year>_848690.json (manifest_main.csv)", source_type="official statistics",
           provenance="official", grade="A", verifier_status="unverified",
           derivation="sum of the 8-digit tariff lines for partnerCode 276 per year: " + "; ".join(f"{y} {v/1e6:.1f}" for y, v in de.items()),
           notes=("Lane parts215, D-RS-P215-01d (PF-04; note 215; Quinn's asml_spare_parts_china.md 1.1: 'German-origin 848690 peaked "
                  "at USD 160m in 2023'). The peak holds within 2021-25 (2019-20 have no captured source). 848690 is all chip-equipment "
                  "parts, not litho only. Manifest files (sha256 recomputed by code): " + "; ".join(files) + ". Context only for "
                  "litho.gen_spares and the NL lever (B17-058: ASML Berlin): not on the row's basis; cannot narrow a range or move a "
                  "central under CONVENTIONS section 2(a)."))
out.append(new)
with open(ROOT / "research/FADEEV2/claims_215_fix2.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(out)
print(len(out), "rows;", {k: round(v / 1e6, 1) for k, v in de.items()})
