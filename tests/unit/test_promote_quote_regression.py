"""Step 3 regressions: promote quote/value association.

These are direct tests of the deterministic quote check; no model calls and no
data/results edits. All quote strings are labelled synthetic fixtures.
"""

from __future__ import annotations

import pytest

from pybamm_closed_loop.cli_app.commands.promote import _quote_supports


def _check(name: str, value, unit: str, quote: str, expected_unit: str):
    payload = {"parameter_name": name, "value": value, "unit": unit,
               "source": {"quote": quote, "document_id": "synthetic"}}
    return _quote_supports(payload, quote, expected_unit)


ACCEPT = [
    ("neg_particle_radius", 5.86, "um", "The negative particle radius is 5.86 um.", "m"),
    ("cation_transference_number", 0.26, "dimensionless",
     "The cation transference number is 0.26 in this electrolyte.", "dimensionless"),
    # The candidate value is read in its own unit: 25 % is 0.25 as a fraction.
    ("neg_electrode_porosity", 25, "%",
     "The negative electrode porosity is 25 % in this cell.", "fraction"),
    ("neg_electrode_porosity", 0.25, "dimensionless",
     "The negative electrode porosity is 0.25.", "dimensionless"),
    ("neg_particle_radius", 5.86, "um",
     "The radius of the negative electrode particles is 5.86 um.", "m"),
    ("neg_particle_diffusivity", 3.3e-14, "m2 s-1",
     "negative particle diffusivity is 3.3e-14 m2 s-1.", "m2.s-1"),
    ("neg_particle_diffusivity", 3.3e-14, "m2 s-1",
     "negative particle diffusivity is 3.3 x 10-14 m2 s-1.", "m2.s-1"),
    ("neg_particle_diffusivity", 3.3e-14, "m2 s-1",
     "negative particle diffusivity is 3.3 x 10^-14 m2 s-1.", "m2.s-1"),
]


REFUSE = [
    # A canonical-valued candidate is not silently accepted when its own unit
    # says otherwise: 0.25 % is 0.0025 as a fraction, not 25 %.
    ("neg_electrode_porosity", 0.25, "%",
     "The negative electrode porosity is 25 % in this cell.", "fraction"),
    ("neg_particle_radius", 5.86, "mm", "The negative particle radius is 5.86 um.", "m"),
    ("pos_particle_radius", 5.86, "um", "The particle radius is 5.86 um", "m"),
    ("neg_particle_radius", 5.86, "um", "5.86 um and 9.50 um", "m"),
    ("neg_particle_radius", 5.86, "um", "5.22 and 5.86 um", "m"),
    ("neg_particle_radius", 5.86, "um", "between 5.86 and 9.50 um", "m"),
    ("ambient_temperature", 298.15, "K", "ambient 300.15 K and reference 298.15 K", "K"),
]


@pytest.mark.parametrize("name,value,unit,quote,expected", ACCEPT)
def test_accepted_quotes(name, value, unit, quote, expected):
    ok, why = _check(name, value, unit, quote, expected)
    assert ok, why


@pytest.mark.parametrize("name,value,unit,quote,expected", REFUSE)
def test_refused_quotes(name, value, unit, quote, expected):
    ok, why = _check(name, value, unit, quote, expected)
    assert not ok, f"unexpectedly accepted: {quote}"


# --- refusal branches added with the 2026-12-13 coverage pass ---------------

def test_unknown_unit_refused():
    ok, why = _check("neg_particle_radius", 5.86, "furlongs",
                     "The negative particle radius is 5.86 um.", "m")
    assert not ok
    assert "unknown or incompatible unit" in why


def test_expected_unit_mismatch_refused():
    # Candidate states kelvin (a known unit, canonical "K"); the parameter
    # expects a length. The unit check fires before any value association.
    ok, why = _check("neg_particle_radius", 298.15, "K",
                     "The negative particle radius is 5.86 um.", "m")
    assert not ok
    assert "unit mismatch" in why


def test_non_numeric_candidate_value_refused():
    ok, why = _check("neg_particle_radius", "abc", "um",
                     "The negative particle radius is 5.86 um.", "m")
    assert not ok
    assert why == "candidate value is not numeric"


def test_dimensionless_duplicate_value_accepted():
    # _number_pairs deduplicates identical pairs, so the same dimensionless
    # number stated twice associates to a single value and is unambiguous.
    # (The len(values) > 1 guards in _quote_supports are defence-in-depth
    # behind _associated_values' contract and are not reachable via quotes.)
    ok, why = _check(
        "cation_transference_number", 0.26, "dimensionless",
        "The cation transference number is 0.26 and again 0.26.", "dimensionless")
    assert ok, why


def test_duplicate_value_with_unit_refused():
    ok, why = _check(
        "neg_particle_radius", 5.86, "um",
        "The negative particle radius is 5.86 um, again 5.86 um.", "m")
    assert not ok
    assert "several values with a compatible unit" in why


def test_table_quote_without_header_refused():
    # A table-looking quote (multi-space separated numerics) whose table has
    # no detectable header/caption context cannot support a value claim.
    doc = "Some intro text here.\n5.86  5.90\nmore text follows.\n"
    payload = {"parameter_name": "neg_particle_radius", "value": 5.86,
               "unit": "um",
               "source": {"quote": "5.86  5.90", "document_id": "synthetic"}}
    ok, why = _quote_supports(payload, doc, "m")
    assert not ok
    assert "table quote cannot be checked" in why


def test_verified_pybamm_names_branches():
    from pybamm_closed_loop.cli_app.commands.promote import _verified_pybamm_names

    names, why = _verified_pybamm_names("x", {}, {"A [m]"})
    assert names == [] and "not in the explicit PyBaMM mapping" in why

    names, why = _verified_pybamm_names("x", {"x": ["A [m]"]}, {"B [m]"})
    assert names == [] and "no mapped PyBaMM name" in why

    names, why = _verified_pybamm_names("x", {"x": ["A [m]", "B [m]"]}, {"B [m]"})
    assert names == ["B [m]"] and why == ""


def test_expected_canonical_unit_branches():
    from pybamm_closed_loop.cli_app.commands.promote import _expected_canonical_unit

    # PyBaMM name suffix wins.
    assert _expected_canonical_unit(
        {"parameter_name": "anything"}, ["Negative particle radius [m]"]) == "m"
    # Plausibility-range fallback by parameter name.
    assert _expected_canonical_unit(
        {"parameter_name": "particle radius"}, []) == "m"
    # No signal -> None (no unit expectation imposed).
    assert _expected_canonical_unit(
        {"parameter_name": "zzqq unknown thing"}, []) is None
