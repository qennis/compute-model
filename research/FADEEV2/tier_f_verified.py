"""Lane FADEREACH, D-RS-FADE-06k item 1 (main's rule, strict, per ROW): a scanner_q1 row is in tier F only if a captured quote says
the FAB runs that row's calibration or upkeep; every other row is O (default O). The map is data: research/FADEEV2/tier_map.csv
(row, channel, tier, verdict, role, evidence id, quote, capture, capture sha256, the case). This script checks every mapped quote
verbatim in its committed capture (sha256 recomputed; text = the file with tags stripped and entities unescaped, whitespace collapsed
on both sides), checks that configs/toy.yaml china.reach's tier_F / tier_O are exactly the map's, and writes
validation/restructure/fadereach/TIER_F_VERIFIED.csv (one line per row). Run from the repository root; it reads captures from the
working tree or, in a sparse checkout, from git (HEAD)."""
import csv
import hashlib
import html
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT / "research/FADEEV2/tier_map.csv"
OUT = ROOT / "validation/restructure/fadereach/TIER_F_VERIFIED.csv"


def capture_bytes(path):
    p = ROOT / path
    if p.exists():
        return p.read_bytes()
    return subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, check=True).stdout


def ws(s):
    return re.sub(r"\s+", " ", s).strip()


def page_text(b):
    return ws(html.unescape(re.sub(r"<[^>]+>", " ", b.decode("utf-8", "ignore"))))


_EV = {}


def evidence_row(eid):
    if not _EV:
        _EV.update({r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", encoding="utf-8"))})
    return _EV.get(eid)


def check_row(r):
    """'' if the mapped quote is verbatim in its capture, the capture's sha256 matches, and the evidence row cites that same capture
    file and sha256 and holds that quote (D-RS-FADE-06l item 4); else the problem."""
    if not r["quote"]:
        return "" if r["tier"] == "O" else "tier F without a quote"
    b = capture_bytes(r["capture"])
    if hashlib.sha256(b).hexdigest() != r["capture_sha256"]:
        return f"{r['capture']}: sha256 differs"
    if ws(r["quote"]) not in page_text(b):
        return f"{r['evidence_id']}: quote not verbatim in {r['capture']}"
    e = evidence_row(r["evidence_id"])
    if e is None:
        return f"{r['evidence_id']}: not in evidence.csv"
    m = re.search(r"Capture \(note 216\): (\S+), sha256 ([0-9a-f]{64})", e["notes"])
    if not m or m.groups() != (r["capture"], r["capture_sha256"]):
        return f"{r['evidence_id']}: the evidence row cites {m.groups() if m else 'no capture'}, not {r['capture']}"
    if ws(r["quote"]) not in ws(e["quote"]):
        return f"{r['evidence_id']}: the map's quote is not the evidence row's"
    return ""


def load_map():
    return list(csv.DictReader(open(MAP, encoding="utf-8")))


def tiers(rows):
    t = {}
    for r in rows:
        t.setdefault(r["row"], set()).add(r["tier"])
    return t


def main():
    rows = load_map()
    t = tiers(rows)
    bad = [f"{k}: tiers {v}" for k, v in t.items() if len(v) != 1]
    probs = [(r["row"], r["evidence_id"], check_row(r)) for r in rows]
    bad += [f"{a} {b}: {p}" for a, b, p in probs if p]
    reach = yaml.safe_load(open(ROOT / "configs/toy.yaml"))["china"]["reach"]
    F = sorted(k for k, v in t.items() if v == {"F"})
    tier_o = sorted(k for k, v in t.items() if v == {"O"})
    if sorted(reach["tier_F"]) != F or sorted(reach["tier_O"]) != tier_o:
        bad.append(f"configs/toy.yaml china.reach differs from the map: tier_F {sorted(reach['tier_F'])} vs {F}")
    if bad:
        raise SystemExit("\n".join(bad))
    out = []
    for k in dict.fromkeys(r["row"] for r in rows):
        rs = [r for r in rows if r["row"] == k]
        basis = [r for r in rs if r["role"] == "basis"]
        out.append(dict(row=k, channel=rs[0]["channel"], tier=rs[0]["tier"], verdict=rs[0]["verdict"],
                        basis_ids=";".join(r["evidence_id"] for r in basis),
                        other_ids=";".join(f"{r['evidence_id']} ({r['role']})" for r in rs if r["role"] not in ("basis", "none")),
                        quotes_checked=sum(1 for r in rs if r["quote"]),
                        case=" | ".join(r["case"] for r in rs)))
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r["row"], r["tier"], r["verdict"], r["basis_ids"] or "-")


if __name__ == "__main__":
    main()
