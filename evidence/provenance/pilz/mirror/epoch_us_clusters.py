"""US / West large-cluster table from the captured Epoch AI GPU clusters CSV (deprecated dataset, updated 2026-03-13).
usage: python -I epoch_us_clusters.py CAPTURE_DIR OUT_CSV
Also writes, next to OUT_CSV: epoch_us_datacenters.csv (Epoch AI data centers hub: H100e by year-end from data_center_timelines.csv,
the last timeline row on or before 31 Dec per site, US and all sites) and epoch_owner_shares.csv (Epoch AI chip owners hub: world
cumulative H100e by owner, quarter ends; median column).
Stock at year-end Y = rows with First Operational Date <= Y-12-31, not superseded by a row operational by then (Epoch 'Superseded by',
e.g. xAI Colossus Phase 1 -> 2 -> 3), not decommissioned by then. Rows without a first-operational date are left out of the year series
(counted in n_undated). Size test: 'Total number of AI chips' (else 'Chip quantity (primary)') >= 2000; when no chip count, H100e >= 2000
(size_basis column counts how many large rows used the H100e fallback). Variant owners=private keeps Sector == 'Private' (drops public
HPC/national labs and public/private partnerships), a rough stand-in for 'orgs that train or serve frontier-class models'.
Also reports the cohort (rows first operational within year Y) share, the analogue of a share of NEW additions."""
import sys

import pandas as pd

ALLIES = {"United States of America", "United Kingdom", "Canada", "Australia", "Japan", "South Korea", "Taiwan", "Israel", "France", "Germany",
          "Italy", "Spain", "Netherlands", "Finland", "Sweden", "Poland", "Denmark", "Luxembourg", "Norway", "Iceland", "Switzerland", "Belgium",
          "Austria", "Czech Republic", "Czechia", "Portugal", "Ireland", "Greece", "Slovenia", "Estonia", "Hungary", "Bulgaria", "Croatia",
          "Romania", "Slovakia", "Lithuania", "Latvia", "New Zealand"}
YEARS = range(2019, 2026)


def world_h(d, y, fo_by_name):
    end = pd.Timestamp(f"{y}-12-31")
    sup = d["Superseded by"].map(lambda s: pd.notna(s) and pd.notna(fo_by_name.get(s)) and fo_by_name[s] <= end)
    return d.loc[(d["fo"] <= end) & ~sup & ~(d["dec"] <= end), "h"].sum()


def datacenters(cap, out):
    dc = pd.read_csv(f"{cap}/data_centers.csv")
    t = pd.read_csv(f"{cap}/data_center_timelines.csv")
    t["Date"] = pd.to_datetime(t["Date"])
    t = t.merge(dc[["Name", "Country"]], left_on="Data center", right_on="Name", how="left")
    west = t["Country"].isin({"United States", "United Kingdom", "Norway", "Finland", "Australia", "France", "Portugal", "Iceland"} | ALLIES)
    rows = []
    for y in range(2023, 2031):
        last = t[t["Date"] <= pd.Timestamp(f"{y}-12-31")].sort_values("Date").groupby("Data center").tail(1)
        for region, m in (("us", last["Country"] == "United States"), ("west", west.loc[last.index]), ("world", pd.Series(True, index=last.index))):
            x = last.loc[m & (last["H100 equivalents"] > 0), "H100 equivalents"]
            rows.append(dict(region=region, year_end=y, n_sites_operating=len(x), h100e=round(x.sum()), smallest_site_h100e=round(x.min()) if len(x) else None,
                             latest_timeline_row=str(t["Date"].max().date())))
    pd.DataFrame(rows).to_csv(out, index=False)
    print(pd.DataFrame(rows).to_string())


def owner_shares(cap, out):
    d = pd.read_csv(f"{cap}/ai_chip_owners_cumulative_by_designer.csv")
    d["End date"] = pd.to_datetime(d["End date"])
    g = d.groupby(["End date", "Owner"])["Compute estimate in H100e (median)"].sum().unstack(fill_value=0)
    g["world"] = g.sum(axis=1)
    big = ["Google", "Microsoft", "Amazon", "Meta", "Oracle", "CoreWeave", "xAI"]
    china = [c for c in g.columns if c.startswith("China")]
    g["named_large_owners"] = g[[c for c in big if c in g.columns]].sum(axis=1)
    g["non_china"] = g["world"] - g[china].sum(axis=1)
    g["large_share_of_non_china"] = (g["named_large_owners"] / g["non_china"]).round(4)
    g["other_share_of_non_china"] = (g["Other"] / g["non_china"]).round(4)
    g = g.reset_index()
    g["End date"] = g["End date"].dt.date
    g.to_csv(out, index=False)
    print(g[["End date", "world", "non_china", "named_large_owners", "large_share_of_non_china", "other_share_of_non_china"]].to_string())


def main(cap, out):
    d = pd.read_csv(f"{cap}/gpu_clusters.csv")
    d["fo"] = pd.to_datetime(d["First Operational Date"], errors="coerce")
    d["dec"] = pd.to_datetime(d["Decommissioned Date (if applicable)"], errors="coerce")
    chips = d["Total number of AI chips"].fillna(d["Chip quantity (primary)"])
    d["h"] = d["H100 equivalents"].fillna(0.0)
    d["big"] = (chips >= 2000) | (chips.isna() & (d["h"] >= 2000))
    d["big_by_h"] = chips.isna() & (d["h"] >= 2000)
    fo_by_name = dict(zip(d["Name"], d["fo"]))
    countries = d["Country"].fillna("").str.split(r"\s*,\s*")
    d["us"] = countries.apply(lambda c: "United States of America" in c)
    d["west"] = countries.apply(lambda c: any(x in ALLIES for x in c))
    rows = []
    for region in ("us", "west"):
        for owners in ("all", "private"):
            sub = d[d[region] & ((d["Sector"] == "Private") if owners == "private" else True)]
            for y in YEARS:
                end = pd.Timestamp(f"{y}-12-31")
                sup_live = sub["Superseded by"].map(lambda s: pd.notna(s) and pd.notna(fo_by_name.get(s)) and fo_by_name[s] <= end)
                live = sub[(sub["fo"] <= end) & ~sup_live & ~(sub["dec"] <= end)]
                coh = sub[(sub["fo"].dt.year == y)]
                big = live[live["big"]]
                rows.append(dict(region=region, owners=owners, year_end=y, n_clusters=len(live), n_ge2k=len(big),
                                 h100e_all=round(live["h"].sum()), h100e_ge2k=round(big["h"].sum()),
                                 share_ge2k=round(big["h"].sum() / live["h"].sum(), 4) if live["h"].sum() else None,
                                 n_ge2k_sized_by_h100e=int(big["big_by_h"].sum()),
                                 cohort_h100e_all=round(coh["h"].sum()), cohort_h100e_ge2k=round(coh[coh["big"]]["h"].sum()),
                                 cohort_share_ge2k=round(coh[coh["big"]]["h"].sum() / coh["h"].sum(), 4) if coh["h"].sum() else None,
                                 n_undated=int(sub["fo"].isna().sum()), h100e_undated=round(sub.loc[sub["fo"].isna(), "h"].sum()),
                                 latest_first_op=str(sub["fo"].max().date()),
                                 region_share_of_dataset_h100e=round(live["h"].sum() / world_h(d, y, fo_by_name), 4)))
    t = pd.DataFrame(rows)
    t.to_csv(out, index=False)
    print(t.to_string())
    from pathlib import Path
    datacenters(cap, Path(out).with_name("epoch_us_datacenters.csv"))
    owner_shares(cap, Path(out).with_name("epoch_owner_shares.csv"))


if __name__ == "__main__":
    main(*sys.argv[1:3])
