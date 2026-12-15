"""Block TT: parse the UN Comtrade public-preview captures (evkit store) for SME tools (HS 848610, 848620, 848640):
(a) US exports to every partner, 2019-2025; (b) hub reporters' imports from the US and exports/re-exports to China and Hong Kong.
Writes docs/hillclimb/rederive/TT/out/us_tool_exports_by_partner.csv and hub_tools.csv.
Run: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/TT/comtrade_tools.py  (cwd = repo root)"""
import glob, json
from pathlib import Path
import pandas as pd
ROOT = Path.cwd(); OUT = ROOT / "docs/hillclimb/rederive/TT/out"
US = {2019: "C-b364afdf268661fb", 2020: "C-86372416b136603b", 2021: "C-621bcf03ab256efc", 2022: "C-c949fea27d2e0555",
      2023: "C-d684609b271dc12f", 2024: "C-dde51e2197f18ca7", 2025: "C-bae36610048cc1af"}
HUB = """410 2019 C-c8142defdbe31fef;410 2021 C-59cb42ac7d36a1aa;410 2022 C-88c0a4d822d724d3;410 2023 C-c696568e5fdc39b8;410 2024 C-a8eb5a0075636b4b;410 2025 C-63530e1a4c28ed33;
702 2019 C-39a88a98075d20ec;702 2021 C-dbbf87f78cbb0abe;702 2022 C-984940b1106743cd;702 2023 C-d5574776b3ca0058;702 2024 C-93916aee11e45898;702 2025 C-dfe161081b96c1a9;
458 2019 C-d515ac6ff8a36ae1;458 2021 C-c74b4e2fab2e8484;458 2022 C-92622e944bd4daa7;458 2023 C-3c87dd307c06c9ff;458 2024 C-4e20bb83c5cfc4bc;458 2025 C-d43736783097f724;
392 2019 C-327b91a3e1eecd97;392 2021 C-ce6e0dac07a9e656;392 2022 C-574190d6710cc3af;392 2023 C-88ba393224c966f2;392 2024 C-fa1d7f29accc4f31;392 2025 C-a9af38069d1035f7;
764 2019 C-522fae7dfdbbdca0;764 2021 C-0ed8515c1f4357d6;764 2022 C-e2c33fa9a7ec28dc;764 2023 C-8eff4a97b8ef1b1d;764 2024 C-12d45dcb31fc8b5b;764 2025 C-4dc2fe5fcd2a02a3;
704 2019 C-cd08e13adbe13fdb;704 2021 C-5b0d59cdd0f54127;704 2022 C-4893c579df1e9445;704 2023 C-db0e5cb9a704ac63;
784 2019 C-ef1f6a7301d1e1fe;784 2021 C-d9c0c4e3839de818;784 2022 C-5b9f9c50c4116287;784 2023 C-0420707491c463b0;
344 2019 C-8eaf35bdb29e054d;344 2021 C-c660d3fc10fc4590;344 2022 C-9a5fec4b2d0bb42e;344 2023 C-db754d42ddf6e6cf;344 2024 C-0a740e143972b2d2;344 2025 C-5508dba77b682f17"""
NAMES = {0: "World", 156: "CHN", 344: "HKG", 702: "SGP", 458: "MYS", 410: "KOR", 490: "TWN", 392: "JPN", 528: "NLD", 276: "DEU",
         376: "ISR", 704: "VNM", 484: "MEX", 124: "CAN", 372: "IRL", 826: "GBR", 250: "FRA", 764: "THA", 608: "PHL", 356: "IND",
         40: "AUT", 203: "CZE", 784: "ARE", 842: "USA", 360: "IDN", 699: "IND"}


def load(cid):
    f = glob.glob(str(ROOT / "evidence/evkit/store" / cid[2:4] / cid / "payload*"))[0]
    return json.load(open(f))["data"]


def keep(r):
    return r["motCode"] == 0 and r["customsCode"] == "C00" and r["partner2Code"] == 0


def main():
    rows = [{"year": y, "partner": NAMES.get(r["partnerCode"], str(r["partnerCode"])), "cmd": r["cmdCode"], "v": r["primaryValue"] / 1e6}
            for y, cid in US.items() for r in load(cid) if keep(r)]
    u = pd.DataFrame(rows)
    u.to_csv(OUT / "us_tool_exports_long.csv", index=False)
    ux = u.groupby(["partner", "year"]).v.sum().unstack().fillna(0)
    ux = ux.loc[ux[2024].sort_values(ascending=False).index]
    ux.round(1).to_csv(OUT / "us_tool_exports_by_partner.csv")
    pd.set_option("display.width", 250)
    print("US exports of 848610+20+40 by partner, USD m"); print(ux.head(22).round(0))
    print("share of world"); print(ux.div(ux.loc["World"], axis=1).head(14).round(3))
    hr = []
    for item in HUB.replace("\n", "").split(";"):
        rep, y, cid = item.split()
        for r in load(cid):
            if keep(r):
                hr.append({"reporter": NAMES.get(int(rep), rep), "year": int(y), "flow": r["flowCode"], "partner": NAMES.get(r["partnerCode"]),
                           "cmd": r["cmdCode"], "v": r["primaryValue"] / 1e6})
    h = pd.DataFrame(hr)
    h.to_csv(OUT / "hub_tools_long.csv", index=False)
    hp = h.groupby(["reporter", "flow", "partner", "year"]).v.sum().unstack().round(0)
    hp.to_csv(OUT / "hub_tools.csv")
    print("\nHub reporters, tools 848610+20+40, USD m"); print(hp.to_string())


if __name__ == "__main__":
    main()
