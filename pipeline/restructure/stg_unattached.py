"""The staged rows whose quote evkit could not locate in their capture (D-RS-STG-01c), with where the quote sits (the second-model
check's reading where the row was in its 10% sample, else the staged locator), for the hand-attach decision.
Writes validation/restructure/stgingest/STG_UNATTACHED.csv. Usage: python -m pipeline.restructure.stg_unattached [STAGED_DIR]"""

import glob
import sys

import pandas as pd
from pipeline.paths import comms_dir

O = "validation/restructure/stgingest/"
R = pd.read_csv(O + "STG_ROWS.csv", dtype=str, keep_default_na=False)
F = pd.read_csv(O + "STG_SAMPLE_FABLE.csv", dtype=str, keep_default_na=False).set_index("stg_id")
S = pd.concat(
    [
        pd.read_csv(f, dtype=str, keep_default_na=False)
        for f in glob.glob((sys.argv[1] if len(sys.argv) > 1 else str(comms_dir() / "to_mini" / "claims_staged")) + "/claims_*.csv")
    ]
).set_index("claim_id")
u = R[R.capture_unattached != ""]
rows = []
for r in u.itertuples():
    s = S.loc[r.stg_id]
    f = F.loc[r.stg_id] if r.stg_id in F.index else None
    rows.append(
        dict(
            stg_id=r.stg_id,
            house_id=r.house_id,
            capture_file=r.capture_file,
            capture_kind=r.capture_file.rsplit(".", 1)[-1] if r.capture_file else "",
            locator_failure=r.capture_unattached,
            staged_page_or_figure=s.page_or_figure,
            quote=s.quote,
            in_fable_sample="Y" if f is not None else "N",
            fable_quote_result=f.quote_result if f is not None else "",
            fable_locator=f.locator_ok if f is not None else "",
            fable_comment=f.comment if f is not None else "",
            where_quote_sits=(f"Fable: {f.locator_ok} {f.comment}".strip() if f is not None else f"not sampled by Fable; staged locator: {s.page_or_figure}"),
            status="ingested UNVERIFIED, no capture attached; main decides on a hand-attach",
        )
    )
pd.DataFrame(rows).to_csv(O + "STG_UNATTACHED.csv", index=False)
print(len(rows), sum(x["in_fable_sample"] == "Y" for x in rows))
