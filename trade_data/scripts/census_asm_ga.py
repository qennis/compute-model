"""US Annual Survey of Manufactures: value added and shipments for NAICS 334413 (semiconductors and related devices) and
334419 (other electronic components), 2019-2022 (AREF block, item 8: the gallium/germanium using industries). L7.

The key is read by common.env_key (CENSUS_API_KEY), never printed or cached (cache_params exclude it).
Run from trade_data/scripts: python census_asm_ga.py
"""
from __future__ import annotations

import json

from census import census_key
from common import CLEAN, cached_get

URL = "https://api.census.gov/data/timeseries/asm/industry"


def main():
    key = census_key()
    if not key:
        raise SystemExit("No Census key; skipping.")
    out = []
    for yr in ("2016", "2017", "2018", "2019", "2020", "2021", "2022"):
        for code in ("334413", "334419"):
            p = {"get": "NAICS_TTL,RCPTOT,VALADD", "for": "us:*", "time": yr, "NAICS": code}
            txt = cached_get("census_asm", URL, {**p, "key": key}, cache_params=p, min_gap=0.5)
            if txt is None:
                print(yr, code, "no data"); continue
            rows = json.loads(txt)
            hdr = rows[0]
            for r in rows[1:]:
                out.append(dict(zip(hdr, r)))
    f = CLEAN / "census_asm_334413_334419.json"
    f.write_text(json.dumps(out, indent=1))
    for r in out:
        print(r.get("time"), r.get("NAICS"), r.get("RCPTOT"), r.get("VALADD"))


if __name__ == "__main__":
    main()
