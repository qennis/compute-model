# Reproduction: 20261015-233013 against 20261015-162419

Files compared: 122 of the reference (steps audit,p6,p6robust); 122 in the new run.

| Status | Files |
|---|---|
| identical | 114 |
| differs | 8 |

## Files that differ

| File | Explained by | Detail | Columns | Largest numeric difference |
|---|---|---|---|---|
| config.yaml | run folder location (runs_dir), not a model setting | keys differ: runs_dir |  |  |
| slice_p-central_op-defect/p5_draw_info.csv | FIX-001 | 11 cells in 10 of 1000 rows | west_stage|TC; west_stage|TCf; west_stage|R2w; west_stage|TC6; west_stage|R4 | 0 |
| slice_p-central_op-defect/p5_draws.csv | FIX-001 | 11 cells in 10 of 1000 rows | west_stage|TC; west_stage|TCf; west_stage|R2w; west_stage|TC6; west_stage|R4 | 0 |
| slice_p-central_op-litho/p5_draw_info.csv | FIX-001 | 5 cells in 5 of 1000 rows | west_stage|R2w; west_stage|TC6; west_stage|R4 | 0 |
| slice_p-high_op-defect/p5_draw_info.csv | FIX-001 | 8 cells in 7 of 1000 rows | west_stage|TC; west_stage|TCf; west_stage|R2w; west_stage|R4 | 0 |
| slice_p-high_op-litho/p5_draw_info.csv | FIX-001 | 10 cells in 9 of 1000 rows | west_stage|TC; west_stage|TCf; west_stage|R2w; west_stage|TC6; west_stage|R4 | 0 |
| slice_p-low_op-defect/p5_draw_info.csv | FIX-001 | 3 cells in 3 of 1000 rows | west_stage|R4 | 0 |
| slice_p-low_op-litho/p5_draw_info.csv | FIX-001 | 9 cells in 9 of 1000 rows | west_stage|R2w; west_stage|TC6; west_stage|R4 | 0 |

Every difference is explained by a logged fix.
