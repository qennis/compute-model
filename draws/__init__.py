"""The shared draw index (SPEC_v1 section 2). Import from `draws`; see draws/index.py for the scheme and draws/README.md."""

from .index import (
    N_PER_SEED,
    SEEDS,
    SEP,
    batch_values,
    build,
    dollar_step_table,
    draw_ids,
    load_cfg,
    load_table,
    meta,
    module_matrix,
    read,
    shared_matrix,
)

__all__ = [
    "N_PER_SEED",
    "SEEDS",
    "SEP",
    "batch_values",
    "build",
    "dollar_step_table",
    "draw_ids",
    "load_cfg",
    "load_table",
    "meta",
    "module_matrix",
    "read",
    "shared_matrix",
]
