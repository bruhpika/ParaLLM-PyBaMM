"""Edge-case unit tests for the individual checks in validation/checks.py.

Covers the narrow branches that the review-driver tests in
``test_validation_review.py`` only exercise indirectly: unit-suffix
stripping, unparseable Unicode scientific notation (known gap recorded in
``results/real_retrieval/REPORT.md``: ``3.42·10−6``), missing/UNRESOLVED
condition metadata, definition resolution, and qualifier classification.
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
def test_strip_unit_suffix_drops_bracketed_unit():
    assert _strip_unit_suffix("Positive particle radius [m]") == (
        "Positive particle radius"
    )
    assert _strip_unit_suffix("Thermal conductivity [W.m-1.K-1]") == (
        "Thermal conductivity"
    )


def test_strip_unit_suffix_drops_trailing_whitespace_after_bracket():
    # whitespace after the closing bracket is consumed with the suffix
    assert _strip_unit_suffix("Positive particle radius [m]  ") == (
        "Positive particle radius"
    )
    # and the whitespace before the bracket is not left behind
    assert _strip_unit_suffix("porosity [fraction]   ") == "porosity"


def test_strip_unit_suffix_leaves_names_without_suffix_alone():
    assert _strip_unit_suffix("porosity") == "porosity"
    # trailing whitespace with no bracket suffix is preserved verbatim
    # (the regex only ever matches a bracketed suffix)
    assert _strip_unit_suffix("porosity  ") == "porosity  "


# --------------------------------------------------------------------------
# check_value_unit
# --------------------------------------------------------------------------
def test_check_value_unit_rejects_unicode_scientific_notation():
    # known gap: LLM emits "3.42·10−6" (U+00B7 middle dot, U+2212 minus)
    # instead of "3.42e-6"; float() must reject it loudly (rule 6: never
    # silently substitute), surfacing as ValueError from check_value_unit.
    with pytest.raises(ValueError):
        check_value_unit({"value": "3.42\u00b710\u22126", "unit": "m"})


def test_check_value_unit_empty_unit_defaults_to_dimensionless():
    canonical, value, factor = check_value_unit({"value": 1.0, "unit": ""})
    assert canonical == "dimensionless"
    assert value == 1.0
    assert factor == 1.0
    # a falsy (None) unit takes the same default path
    canonical, value, factor = check_value_unit({"value": 2.5, "unit": None})
    assert canonical == "dimensionless"
    assert value == 2.5
    assert factor == 1.0


def test_check_value_unit_unknown_unit_raises_keyerror():
    # unknown units must raise, never map to a guess (rule 6)
    with pytest.raises(KeyError):
        check_value_unit({"value": 1.0, "unit": "parsecs per fortnight"})


# --------------------------------------------------------------------------
# check_conditions
# --------------------------------------------------------------------------
def test_check_conditions_missing_temperature_warns():
    level, detail = check_conditions(
        {"temperature": None, "cell_config": "LG M50 21700"}
    )
    assert level == "warn"
    assert "temperature missing" in detail


def test_check_conditions_missing_cell_config_warns():
    for cfg in (None, "", "UNRESOLVED"):
        level, detail = check_conditions({"temperature": 298.15, "cell_config": cfg})
        assert level == "warn", cfg
        assert "cell configuration missing" in detail


def test_check_conditions_missing_metadata_is_warn_not_fail():
    level, detail = check_conditions(
        {"temperature": None, "cell_config": "UNRESOLVED"}
    )
    assert level == "warn"  # missing metadata alone must never reject
    assert "temperature missing" in detail
    assert "cell configuration missing" in detail


def test_check_conditions_temperature_outside_range_fails():
    for t in (260.0, 350.0):
        level, detail = check_conditions(
            {"temperature": t, "cell_config": "LG M50 21700"}
        )
        assert level == "fail", t
        assert "outside" in detail


def test_check_conditions_out_of_range_wins_over_missing_config():
    # a fatal finding stays fatal even when other metadata is also missing
    level, detail = check_conditions({"temperature": 400.0, "cell_config": None})
    assert level == "fail"
    assert "outside" in detail
    assert "cell configuration missing" in detail


def test_check_conditions_range_boundaries_are_inclusive():
    for t in (273.15, 333.15):
        level, detail = check_conditions(
            {"temperature": t, "cell_config": "LG M50 21700"}
        )
        assert level == "ok", t
        assert detail == "conditions complete"


# --------------------------------------------------------------------------
# check_definition
# --------------------------------------------------------------------------
def test_check_definition_present_is_ok():
    level, detail = check_definition({"definition": "mean particle radius"})
    assert level == "ok"
    assert detail == "definition present"


def test_check_definition_missing_or_unresolved_warns():
    for d in (None, "", "UNRESOLVED"):
        level, detail = check_definition({"definition": d})
        assert level == "warn", d
        assert detail == "physical definition not resolved"
    # key absent entirely takes the same path
    level, detail = check_definition({})
    assert level == "warn"


# --------------------------------------------------------------------------
# check_qualifier
# --------------------------------------------------------------------------
def test_check_qualifier_accepted_values():
    for q in ("measured", "calculated", "assumed"):
        level, detail = check_qualifier({"qualifier": q})
        assert level == "ok", q
        assert detail == f"qualifier {q}"


def test_check_qualifier_fitted_is_ok_with_caution():
    level, detail = check_qualifier({"qualifier": "fitted"})
    assert level == "ok"
    assert "must NOT be recorded" in detail


def test_check_qualifier_unknown_warns():
    for q in ("guessed", "estimated", None):
        level, detail = check_qualifier({"qualifier": q})
        assert level == "warn", q
        assert "qualifier unknown" in detail
