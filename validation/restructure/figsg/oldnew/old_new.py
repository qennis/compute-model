"""Old -> new (1857fdc1 -> cc616859) for every number in headline.csv and ARTICLE_NUMBERS.csv that moves by > 0.01 (absolute, in the
row's own unit). usage: old_new.py NEW_HEADLINE NEW_ARTICLE_NUMBERS OUT_CSV"""

import sys
from pathlib import Path
import pandas as pd

D = Path(__file__).parent
rows = []


def cmp(name, old, new, key, stats):
    """Append a row for every key/stat that is missing on one side or moves by more than 0.01."""
    o, n = old.set_index(key), new.set_index(key)
    for k in o.index.union(n.index):
        if k not in o.index or k not in n.index:
            rows.append(
                dict(
                    file=name,
                    key=" | ".join(map(str, k)) if isinstance(k, tuple) else k,
                    stat="(row)",
                    old="absent" if k not in o.index else "present",
                    new="absent" if k not in n.index else "present",
                    change="",
                )
            )
            continue
        for s in stats:
            a, b = pd.to_numeric(o.loc[k, s], errors="coerce"), pd.to_numeric(n.loc[k, s], errors="coerce")
            if isinstance(a, pd.Series):
                a, b = a.iloc[0], b.iloc[0]
            if pd.isna(a) and pd.isna(b):
                continue
            if pd.isna(a) or pd.isna(b) or abs(b - a) > 0.01:
                rows.append(
                    dict(
                        file=name,
                        key=" | ".join(map(str, k)) if isinstance(k, tuple) else k,
                        stat=s,
                        old=a,
                        new=b,
                        change=(b - a) if not (pd.isna(a) or pd.isna(b)) else "",
                    )
                )


h_old, h_new = pd.read_csv(D / "headline_1857fdc1.csv"), pd.read_csv(sys.argv[1])
cmp("headline.csv", h_old, h_new, ["quantity", "scenario", "date", "unit"], ["p05", "p10", "p50", "p90", "p95", "share_inf"])
a_old, a_new = pd.read_csv(D / "ARTICLE_NUMBERS_1857fdc1.csv"), pd.read_csv(sys.argv[2])
a_old, a_new = a_old.drop_duplicates("key"), a_new.drop_duplicates("key")
cmp("ARTICLE_NUMBERS.csv", a_old, a_new, ["key"], ["p05", "p25", "p50", "p75", "p95"])
out = pd.DataFrame(rows, columns=["file", "key", "stat", "old", "new", "change"])
out.to_csv(sys.argv[3], index=False)
print(len(out), "changes >0.01 ->", sys.argv[3])
print(out.groupby("file").size().to_string())
