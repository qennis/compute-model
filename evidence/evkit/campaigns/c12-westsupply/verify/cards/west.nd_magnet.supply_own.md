# Definition card (redacted for the verifier): `west.nd_magnet.supply_own`

- **Definition.** The West's buyers' whole supply capacity of sintered NdFeB magnets (all origins, Chinese included) over their baseline demand at t=0 (2027Q1).
- **What the model does with it.** In model/west.py (`_sites`, west_supply own modes) the ratio sets the West buyers' total supply capacity of the input relative to their t=0 demand; the Chinese part of that supply is removed separately under a cut (china_share, spare_china_share), so this row is total supply (all origins) over demand, not the non-Chinese part. Unit: dimensionless ratio (capacity / demand), at t=0 (2027Q1).
- Current values are withheld from the verifier.
