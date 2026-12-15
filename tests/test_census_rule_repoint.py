"""census_rule._repoint on table_value (D-RS-PT-05): a derivation that reads a claims-template row's own column ('value',
'low' or 'high') keeps that column when its first row is corrected; a sourcing row's 'central' / 'low' / 'high' moves to the claims
template's; any other column is refused."""

import pytest

from pipeline.validation import census_rule


class _Ctx:
    def fields(self, eid):
        return {"low": "20", "value": "32", "high": "47"}


@pytest.mark.parametrize("column, want", [("value", "value"), ("low", "low"), ("high", "high"), ("central", "value")])
def test_table_value_repoint_keeps_or_maps_the_column(column, want):
    fn, args, how = census_rule._repoint("p", "table_value", ["A-q1"], {"column": column}, {"A-q1": ["A-q1-g1"]}, _Ctx(), ("", "32", ""))
    assert fn == "table_value" and args["column"] == want and how.startswith("repointed")


def test_table_value_repoint_refuses_an_unknown_column():
    with pytest.raises(SystemExit):
        census_rule._repoint("p", "table_value", ["A-q1"], {"column": "mid"}, {"A-q1": ["A-q1-g1"]}, _Ctx(), ("", "32", ""))
