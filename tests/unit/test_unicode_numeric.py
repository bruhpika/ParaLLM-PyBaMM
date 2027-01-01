"""Unit tests for the opt-in Unicode scientific-notation normalizer."""

from __future__ import annotations

import json

import pytest

from pybamm_closed_loop.cli import main
from pybamm_closed_loop.validation.checks import check_value_unit
from pybamm_closed_loop.validation.unicode_numeric import (
    normalize_numeric_text,
    parse_numeric_value,
)


def test_normalize_middle_dot_and_unicode_minus():
    raw = "3.42\u00b710\u22126"
    assert normalize_numeric_text(raw) == "3.42e-6"
    assert parse_numeric_value(raw) == pytest.approx(3.42e-6)
    # raw string itself is untouched (strings are immutable; callers keep it)
    assert raw == "3.42\u00b710\u22126"


def test_normalize_times_and_unicode_minus():
    raw = "1.0\u00d710\u22124"
    assert normalize_numeric_text(raw) == "1.0e-4"
    assert parse_numeric_value(raw) == pytest.approx(1.0e-4)


def test_normalize_leading_unicode_minus_positive_exponent():
    raw = "\u22122.5\u00b710+3"
    assert normalize_numeric_text(raw) == "-2.5e+3"
    assert parse_numeric_value(raw) == pytest.approx(-2500.0)


def test_normalize_superscript_exponent_and_unicode_spaces():
    assert normalize_numeric_text("3.42\u00d710\u207b\u2076") == "3.42e-6"
    assert parse_numeric_value("3.42\u00d710\u207b\u2076") == pytest.approx(3.42e-6)
    assert normalize_numeric_text(" 3.42\u00a0\u00b7\u00a010\u22126 ") == "3.42e-6"
    assert normalize_numeric_text("\u0663.\u0664\u0662\u00d7\u0661\u0660\u207b\u0666") == (
        "3.42e-6"
    )


def test_ascii_values_are_preserved():
    for raw in ("3.42e-6", "-2.5", "+1.0e+3", "0.5", "42"):
        assert normalize_numeric_text(raw) == raw
        assert parse_numeric_value(raw) == pytest.approx(float(raw))


def test_non_numeric_strings_are_left_unchanged():
    for raw in (
        "",
        "   ",
        "not a number",
        "3.42 m",
        "UNRESOLVED",
        "1\u20132",
        "3.42\u00b7106",  # ambiguous exponent sign is not guessed
        "nan",
        "inf",
        "-infinity",
    ):
        assert normalize_numeric_text(raw) == raw
        assert parse_numeric_value(raw) is None


def test_parse_rejects_non_finite_and_non_string_inputs():
    assert parse_numeric_value("1e9999") is None
    assert parse_numeric_value(None) is None  # type: ignore[arg-type]
    assert parse_numeric_value(3.42) is None  # type: ignore[arg-type]


def test_check_value_unit_still_rejects_raw_unicode_by_default():
    with pytest.raises(ValueError):
        check_value_unit({"value": "3.42\u00b710\u22126", "unit": "m"})


def _unicode_payload() -> dict:
    raw = "3.42\u00b710\u22126"
    return {
        "parameter_name": "positive particle radius",
        "value": raw,
        "raw_value_text": raw,
        "unit": "m",
        "definition": "mean particle radius",
        "material": "graphite",
        "temperature": 298.15,
        "cell_config": "LG M50",
        "measurement_method": "SEM",
        "qualifier": "measured",
        "context": f"radius {raw} m",
        "source": {
            "document_id": "paper",
            "locator": "Table II",
            "quote": f"radius {raw} m",
        },
        "reported_uncertainty": None,
    }


def test_cli_opt_in_normalizes_without_overwriting_raw_text(tmp_path, capsys):
    path = tmp_path / "payload.json"
    path.write_text(json.dumps([_unicode_payload()]), encoding="utf-8")

    # Default path remains frozen: rejects the raw Unicode literal.
    assert main(["--json", "validate", str(path)]) == 1
    default_result = json.loads(capsys.readouterr().out)["data"]["results"][0]
    assert default_result["state"] == "REJECTED"
    default_hash = default_result["candidate_hash"]

    # Opt-in path validates the normalized value but preserves raw text.
    assert main(
        ["--json", "validate", str(path), "--normalize-unicode-numbers"]
    ) == 0
    data = json.loads(capsys.readouterr().out)["data"]
    result = data["results"][0]
    assert result["state"] == "NEEDS_REVIEW"
    assert result["candidate_hash"] == default_hash
    checks = {c["name"]: c for c in result["checks"]}
    assert checks["schema"]["level"] == "PASSED"
    assert checks["unit_conversion"]["level"] == "PASSED"
    assert "3.42e-06 m" in checks["unit_conversion"]["detail"]
    assert result["value_normalization"] == {
        "field": "value",
        "raw": "3.42\u00b710\u22126",
        "normalized": "3.42e-6",
    }
    emitted = data["candidates"][0]
    assert emitted["value"] == "3.42\u00b710\u22126"
    assert emitted["raw_value_text"] == "3.42\u00b710\u22126"
