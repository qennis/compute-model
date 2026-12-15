# A10 paired servicing-fade loss (D-RS-A10PAIR-01)

The grey bars of A10: the output of China's non-AI fleet that the FY27 NDAA package's servicing cut takes, per calendar year,
measured against the same package with model.service_mode none on the grid's own draws (seeds 1-5 x 2,000), static China, China
only, valued at the drawn econ.cn.rest_value_usd_bn_yr (grade D). Replaces the capped upper reading (D-RS-GRID-27).

    PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore validation/restructure/a10pair/src/a10_paired.py --grid-csv grid/GRID.csv --out OUT
    python validation/restructure/artfig2/src/fig_a10.py grid/GRID.csv FIG_OUT bb59b233 OUT/A10PAIR_keys.csv

data/: per-draw values (A10PAIR_draws.csv), keys (A10PAIR_keys.csv), meta with the parity check against the reference grid's
capped cells (grid-20261209-bb59b233: exact), and the run log. figures/: A10.png, A10.svg, A10_data.csv.
Paired, 5th-95th percentile, USD: 2028 $0-6.1bn, 2030 $2.0-11bn (capped reading: $0-7.3bn and $3.7-17bn).
