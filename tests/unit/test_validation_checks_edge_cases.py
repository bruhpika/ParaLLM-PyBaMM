"""Edge-case unit tests for validation/checks.py (pure functions, no fixtures).

Documents current behaviour of the deterministic checks, including the
known Unicode-scientific-notation gap recorded in
results/real_retrieval/REPORT.md (V5-reaction-rates: "3.42·10−6" rejected
as non-numeric by the frozen validator; these tests lock that behaviour,
they do not change it).
"""

import pytest

from pybamm_closed_loop.validation.checks import (
    _strip_unit_suffix,
    check_conditions,
    check_definition,
    check_qualifier,
    check_value_unit,
)


# --------------------------------------------------------------------------
# _strip_unit_suffix
# --------------------------------------------------------------------------
def test_strip_unit_suffix_removes_bracketed_unit():
    assert _strip_unit_suffix("Positive particle radius [m]") == "Positive particle radius"


def test_strip_unit_suffix_removes_trailing_whitespace_after_suffix():
    assert _strip_unit_suffix("Positive particle radius [m]   ") == "Positive particle radius"


def test_strip_unit_suffix_without_suffix_is_unchanged():
    assert _strip_unit_suffix("Separator porosity") == "Separator porosity"


# --------------------------------------------------------------------------
# check_value_unit
# --------------------------------------------------------------------------
def test_check_value_unit_rejects_unicode_scientific_notation():
    # Known gap: paper typography uses U+00B7 (·) and U+2212 (−), which
    # float() cannot parse; the check must raise, never silently coerce.
    with pytest.raises(ValueError):
        check_value_unit({"value": "3.42·10−6", "unit": "m2.s-1"})


def test_check_value_unit_accepts_ascii_scientific_notation_string():
    assert check_value_unit({"value": "3.42e-6", "unit": "m2.s-1"}) == (
        "m2.s-1",
        3.42e-6,
        1.0,
    )


@pytest.mark.parametrize("unit", ["", None])
def test_check_value_unit_empty_or_null_unit_defaults_to_dimensionless(unit):
    assert check_value_unit({"value": 0.6, "unit": unit}) == ("dimensionless", 0.6, 1.0)


def test_check_value_unit_missing_unit_key_defaults_to_dimensionless():
    assert check_value_unit({"value": 0.6}) == ("dimensionless", 0.6, 1.0)


def test_check_value_unit_unknown_unit_raises_keyerror():
    with pytest.raises(KeyError):
        check_value_unit({"value": 1.0, "unit": "parsecs"})


# --------------------------------------------------------------------------
# check_conditions
# --------------------------------------------------------------------------
def _cond(**over):
    p = dict(temperature=298.15, cell_config="LG M50 21700")
    p.update(over)
    return p


def test_check_conditions_complete_is_ok():
    assert check_conditions(_cond()) == ("ok", "conditions complete")


def test_check_conditions_range_bounds_are_inclusive():
    assert check_conditions(_cond(temperature=273.15))[0] == "ok"
    assert check_conditions(_cond(temperature=333.15))[0] == "ok"


def test_check_conditions_missing_temperature_warns():
    level, detail = check_conditions(_cond(temperature=None))
    assert level == "warn"
    assert "temperature missing" in detail


@pytest.mark.parametrize("cfg", ["", "UNRESOLVED"])
def test_check_conditions_missing_cell_config_warns(cfg):
    level, detail = check_conditions(_cond(cell_config=cfg))
    assert level == "warn"
    assert "cell configuration missing" in detail


def test_check_conditions_out_of_range_temperature_fails():
    level, detail = check_conditions(_cond(temperature=350.0))
    assert level == "fail"
    assert "outside" in detail


# --------------------------------------------------------------------------
# check_definition
# --------------------------------------------------------------------------
def test_check_definition_present_is_ok():
    assert check_definition({"definition": "volume-averaged particle radius"}) == (
        "ok",
        "definition present",
    )


@pytest.mark.parametrize("definition", [None, "", "UNRESOLVED"])
def test_check_definition_missing_or_unresolved_warns(definition):
    level, detail = check_definition({} if definition is None else {"definition": definition})
    assert level == "warn"
    assert "not resolved" in detail


# --------------------------------------------------------------------------
# check_qualifier
# --------------------------------------------------------------------------
@pytest.mark.parametrize("qualifier", ["measured", "calculated", "assumed"])
def test_check_qualifier_accepted_qualifiers_are_ok(qualifier):
    level, detail = check_qualifier({"qualifier": qualifier})
    assert level == "ok"
    assert detail == f"qualifier {qualifier}"


def test_check_qualifier_fitted_is_ok_with_caution_detail():
    level, detail = check_qualifier({"qualifier": "fitted"})
    assert level == "ok"
    assert "must NOT be recorded" in detail


@pytest.mark.parametrize("payload", [{}, {"qualifier": "estimated"}])
def test_check_qualifier_missing_or_unknown_warns(payload):
    level, detail = check_qualifier(payload)
    assert level == "warn"
    assert "qualifier unknown" in detail
