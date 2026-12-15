"""UN Comtrade client: tariff-line (premium) and final (HS6) endpoints, cached."""
from __future__ import annotations

import json

import pandas as pd

from common import cached_get, comtrade_key

TL = "https://comtradeapi.un.org/data/v1/getTariffline/C/{freq}/HS"
FINAL = "https://comtradeapi.un.org/data/v1/get/C/{freq}/HS"

# M49 codes. Taiwan = 490 "Other Asia, nes".
M49 = {"CHN": 156, "JPN": 392, "NLD": 528, "USA": 842, "KOR": 410, "DEU": 276, "SGP": 702,
       "MYS": 458, "TWN": 490, "MEX": 484, "THA": 764, "VNM": 704, "HKG": 344, "WLD": 0}
ISO = {v: k for k, v in M49.items()}


def _get(kind: str, url: str, p: dict) -> pd.DataFrame:
    p = {k: v for k, v in p.items() if v is not None}
    txt = cached_get(f"comtrade_{kind}", url, p,
                     headers={"Ocp-Apim-Subscription-Key": comtrade_key()},
                     cache_params={"kind": kind, "url": url.split("/C/")[1], **p}, min_gap=0.25)
    if not txt:
        return pd.DataFrame()
    j = json.loads(txt)
    rows = j.get("data") or []
    if len(rows) >= 100_000:
        raise RuntimeError(f"hit record cap; split query: {p}")
    return pd.DataFrame(rows)


def tariffline(freq: str, period: str, reporter: int, cmd: str, flow: str | None = None,
               partner: int | None = None) -> pd.DataFrame:
    """Tariff-line rows. `cmd` is an HS prefix/code list; period e.g. '202401' or '2024'."""
    return _get("tl", TL.format(freq=freq), dict(
        reporterCode=reporter, period=period, cmdCode=cmd, flowCode=flow, partnerCode=partner,
        includeDesc="true"))


def final(freq: str, period: str, reporter: int | str, cmd: str, flow: str | None = None,
          partner: int | str | None = None) -> pd.DataFrame:
    return _get("final", FINAL.format(freq=freq), dict(
        reporterCode=reporter, period=period, cmdCode=cmd, flowCode=flow, partnerCode=partner,
        partner2Code=0, customsCode="C00", motCode=0, includeDesc="true"))
