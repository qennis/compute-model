"""Lane PX2 (D-RS-PX2-01 3(c)): China's reported imports of lithography machines (HS 84862031 steppers + 84862039 other
lithography), annual 2012-2018, all partners, from UN Comtrade's tariff-line endpoint (China reports 8 digits). The 2019-2026
months are already in trade_data/clean_v2. The key comes from the environment (loaded by the caller from the approved .env);
it is sent only to Comtrade and never written. Responses are saved as returned (no key in them) to research/PX2/data/.
Run: set -a; . ~/match_data/retal_v2/.env; set +a; python research/PX2/pull_comtrade_pre2019.py"""
import json
import os
import time
from pathlib import Path

import requests

OUT = Path(__file__).resolve().parent / "data"
URL = "https://comtradeapi.un.org/data/v1/getTariffline/C/A/HS"
key = os.environ.get("COMTRADE_API_KEY") or os.environ.get("COMTRADE_KEY") or os.environ.get("COMTRADE_PRIMARY_KEY", "")
assert key, "no Comtrade key in the environment"
for y in range(2012, 2019):
    f = OUT / f"comtrade_tl_CHN_M_848620_{y}.json"
    if f.exists():
        continue
    r = requests.get(URL, params=dict(reporterCode=156, period=str(y), cmdCode="84862031,84862039", flowCode="M", includeDesc="true"),
                     headers={"Ocp-Apim-Subscription-Key": key, "User-Agent": "match-trade-research/1.0"}, timeout=120)
    print(y, r.status_code, len(r.text))
    if r.status_code == 200:
        f.write_text(r.text)
    time.sleep(1.5)
