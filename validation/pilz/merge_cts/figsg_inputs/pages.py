"""Page numbers for the lines of CTS's net-assessment text (Pilz & Khan, CTS; public report), used by figsg/src/cts_points.py.

The text file is not in the repo: $MATCH_CTS_TEXT, else <comms_dir>/to_mini/ct_style/cts_netassessment_text.txt (comms_dir:
$MATCH_COMMS_DIR, $MATCH_COMMS_DIR). usage: python pages.py FIRST_LINE LAST_LINE   (prints line:page: text)"""
import os
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4]))  # the repo root, for pipeline.paths
from pipeline.paths import comms_dir  # noqa: E402

F = os.environ.get("MATCH_CTS_TEXT") or str(comms_dir() / "to_mini/ct_style/cts_netassessment_text.txt")
L = open(F, encoding="utf-8").read().split("\n")
pat = re.compile(r"Center for Technology & Statecraft \| (\d+)\s*$")
page = [0] * len(L)
ends = []
for i, l in enumerate(L):
    m = pat.search(l)
    if m:
        ends.append((i, int(m.group(1))))
j = 0
for i in range(len(L)):
    while j < len(ends) and ends[j][0] < i:
        j += 1
    page[i] = ends[j][1] if j < len(ends) else (ends[-1][1] + 1)
if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2])
    for i in range(a - 1, b):
        print(f"{i + 1}:p{page[i]}: {L[i]}")
