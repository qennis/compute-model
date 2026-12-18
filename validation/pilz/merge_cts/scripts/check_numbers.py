"""Check that every numeric token in comparison.csv is in NUMBERS.csv to its shown precision (allowing k / M suffixes and
percent), or is a label: a year, a quarter label, an HS code, an evidence id, a chip name, a date. Prints the rest.
usage: check_numbers.py OUT/comparison.csv WORK/NUMBERS.csv"""
import csv, re, sys
if len(sys.argv) != 3 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0 if sys.argv[1:2] in (["-h"], ["--help"]) else 2)
cmp_, nums = sys.argv[1], sys.argv[2]
vals = []
for r in csv.DictReader(open(nums)):
    try:
        vals.append(abs(float(r["value"])))
    except ValueError:
        pass
def known(tok, mult):
    t = tok.replace(",", "")
    d = len(t.split(".")[1]) if "." in t else 0
    x = float(t) * mult
    tol = 0.5 * 10 ** (-d) * mult * (1 + 1e-9)
    return any(abs(v * k - x) <= tol for v in vals for k in (1, 1e-6, 1e6, 1e-3, 1e3, 100, 0.01))
STRIP = [r"\b(19|20)\d\d-\d\d\b", r"\bgrid-\d{8}r?-[0-9a-f]{8}\b", r"\b[a-z][a-z0-9_]*(\.[A-Za-z0-9_*-]+)+", r"\b\w+\|end\d{4}\w*", r"\b[A-Z][A-Z0-9]*(-[A-Za-z0-9]+)+\b", r"\b[BH][13]00e?\b", r"RTX 5090s?", r"NXT:\d+\w*", r"\b\d{4}Q\d\b",
         r"\b\d{4}H\d\b", r"\b[qQ]\d+\b", r"8486\.90|8471\.\d\d", r"\b\d+ (Dec|Nov) \d{4}\b", r"t=0", r"1/5", r"\b(19|20)\d\d\b(?![.\d])",
         r"-\d\d\)", r"\b5th-95th\b", r"\b(19|20)\d\d(?=\.(\s|$))",
         r"[<>]-?0\.1\b"]  # <0.1 / >-0.1: print bounds for months (build_comparison.fm); range label, year span, year ending a sentence
bad = []
for r in csv.DictReader(open(cmp_)):
    for col, text in r.items():
        if col in ("row_id", "area"):
            continue
        for pat in STRIP:
            text = re.sub(pat, " ", text)
        for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)(%|k\b|M\b)?", text):
            tok, suf = m.group(1), m.group(2)
            mult = {"%": 0.01, "k": 1e3, "M": 1e6}.get(suf, 1)
            if not known(tok, mult):
                bad.append((r["row_id"], col, m.group(0)))
for b in bad:
    print(*b, sep=" | ")
print(f"{len(bad)} untraced tokens")
