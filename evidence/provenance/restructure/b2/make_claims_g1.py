"""Lane B2 correction after the second-model check (validation/restructure/CHECK_b2.csv, e8cc941): RC-034 (Epoch's Ascend 910C cost,
20,000 USD) is regraded B -> C. Epoch's own note derives it from a reported negotiation (about 28k a chip, possibly including system
costs) and a CloudMatrix system price (about 21k), then rounds. Same values, quote and source; written to claims_b2_g1.csv and
ingested with `supersedes` (the evidence table is append-only)."""
import csv
from pathlib import Path

src = Path(__file__).with_name("claims_b2.csv")
rows = [r for r in csv.DictReader(open(src, newline="")) if r["claim_id"] == "RC-034"]
assert len(rows) == 1
r = dict(rows[0])
r.update(claim_id="RC-034-g1", grade="C", supersedes="RC-034",
         notes=r["notes"] + " Regraded B -> C (CHECK_b2, e8cc941): Epoch's cell note synthesises 20k from a reported ~28k negotiation "
         "price (possibly with system costs) and a ~21k CloudMatrix system price, rounded.")
with open(Path(__file__).with_name("claims_b2_g1.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, list(r))
    w.writeheader()
    w.writerow(r)
print("1 claim")
