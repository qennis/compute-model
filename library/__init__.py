"""The shock library (SPEC_v1 section 1): one YAML file per policy, retaliation or response, library/<kind dir>/<id>.yaml.

Public API (import from `library`, nowhere deeper):
    load_library(root=library/, ctx=None, extra=None) -> Library      validate + resolve every file; raises LibraryError
    validate_file(path, ctx=None, library_root=None) -> list[str]      one file's errors ([] when valid)
    load_file(path) -> dict                                            a file as written
    default_context(root=repo, strict_sources=True, extra_rows=(), extra_source_ids=()) -> Context
    to_model_inputs(entry) -> ModelInputs(c_A, c_Z, west_econ, cfg_model, timing, leakage, triggers)
    refuse_unmapped(mi, entry_id) -> mi, or ValueError on a non-default timing / leakage (no engine reads them)
    combo_id(entry, *others, lib=None) -> str                          'match_s4281+retal_tc+realloc_none'
    Library.get(id) -> resolved entry; Library.ids(kind=None, status=None) -> [id]
The schema and the value rule: library/schema.py; the key vocabulary (read from the model): library/vocab.py; README.md here.
"""

from .loader import (
    KIND_ORDER,
    Library,
    LibraryError,
    ModelInputs,
    combo_id,
    default_context,
    load_file,
    load_library,
    refuse_unmapped,
    to_model_inputs,
    unwrap,
    validate_file,
)
from .schema import KINDS, STATUSES, Context
from .vocab import Vocab, load_vocab
from . import triggers  # noqa: E402  (the trigger evaluator: library.triggers.expand / fires / at_q)

__all__ = [
    "KINDS",
    "KIND_ORDER",
    "STATUSES",
    "Context",
    "Library",
    "LibraryError",
    "ModelInputs",
    "Vocab",
    "combo_id",
    "refuse_unmapped",
    "default_context",
    "load_file",
    "load_library",
    "to_model_inputs",
    "unwrap",
    "validate_file",
    "load_vocab",
    "triggers",
]
