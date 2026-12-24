"""Unit tests for the sensitivity inventory and OAT screening arithmetic."""

from __future__ import annotations

import numpy as np
import pytest

from pybamm_closed_loop.calibration.sensitivity import (
    CATEGORY_GEOMETRY,
    CATEGORY_KINETIC,
    CATEGORY_OTHER,
    CATEGORY_THERMAL,
    CATEGORY_THERMODYNAMIC,
    CATEGORY_TRANSPORT,
    build_inventory,
    category_of,
    correlation_matrix,
    elasticity_index,
    max_abs_index,
    mean_abs_index,
    numerical_noise,
    qr_redundancy,
    rank_parameters,
)

# --- classification ---------------------------------------------------------


@pytest.mark.parametrize(
    "name,expected",
    [
        ("Negative electrode thickness [m]", CATEGORY_GEOMETRY),
        ("Negative particle radius [m]", CATEGORY_GEOMETRY),
        ("Separator porosity", CATEGORY_GEOMETRY),
        ("Negative electrode active material volume fraction", CATEGORY_GEOMETRY),
        ("Negative electrode OCP [V]", CATEGORY_THERMODYNAMIC),
        ("Maximum concentration in positive electrode [mol.m-3]", CATEGORY_THERMODYNAMIC),
        ("Negative electrode exchange-current density [A.m-2]", CATEGORY_KINETIC),
        ("Negative electrode charge transfer coefficient", CATEGORY_KINETIC),
        ("Negative particle diffusivity [m2.s-1]", CATEGORY_TRANSPORT),
        ("Cation transference number", CATEGORY_TRANSPORT),
        ("Negative electrode Bruggeman coefficient (electrode)", CATEGORY_TRANSPORT),
        ("Ambient temperature [K]", CATEGORY_THERMAL),
        ("Total heat transfer coefficient [W.m-2.K-1]", CATEGORY_THERMAL),
        ("Nominal cell capacity [A.h]", CATEGORY_OTHER),
        ("Current function [A]", CATEGORY_OTHER),
    ],
)
def test_category_of_matches_verified_keys(name: str, expected: str) -> None:
    assert category_of(name) == expected


def test_category_of_never_returns_unknown_category() -> None:
    # Any verified key must land in a known category (no silent drop).
    specs = build_inventory("Chen2020")
    known = {
        CATEGORY_GEOMETRY, CATEGORY_THERMODYNAMIC, CATEGORY_KINETIC,
        CATEGORY_TRANSPORT, CATEGORY_THERMAL, CATEGORY_OTHER,
    }
    assert specs, "inventory must not be empty"
    for spec in specs:
        assert spec.category in known


# --- inventory --------------------------------------------------------------


def test_build_inventory_matches_installed_set() -> None:
    from pybamm_closed_loop.pybamm_engine.engine import installed_value_kinds

    kinds = installed_value_kinds("Chen2020")
    specs = build_inventory("Chen2020")
    assert len(specs) == len(kinds)
    by_name = {s.pybamm_name: s for s in specs}
    assert set(by_name) == set(kinds)
    for name, kind in kinds.items():
        assert by_name[name].kind == kind
    n_scalar = sum(1 for s in specs if s.kind == "scalar")
    n_function = sum(1 for s in specs if s.kind == "function")
    n_other = sum(1 for s in specs if s.kind == "other")
    assert n_scalar == 86 and n_function == 6
    assert n_scalar + n_function + n_other == len(specs)


def test_build_inventory_joins_registry_provenance() -> None:
    specs = {s.pybamm_name: s for s in build_inventory("Chen2020")}
    diffusivity = specs["Negative particle diffusivity [m2.s-1]"]
    # This key is a seeded registry record; provenance must be joined, not guessed.
    assert diffusivity.canonical_id is not None
    assert diffusivity.status is not None
    assert diffusivity.source_id is not None


def test_build_inventory_does_not_invent_values() -> None:
    specs = build_inventory("Chen2020")
    for spec in specs:
        if spec.kind == "scalar":
            assert isinstance(spec.baseline_value, float)
            assert np.isfinite(spec.baseline_value)
        elif spec.kind == "function":
            assert str(spec.baseline_value).startswith("<callable:")
        else:
            assert spec.baseline_value is None


def test_build_inventory_unknown_set_raises() -> None:
    from pybamm_closed_loop.pybamm_engine.engine import UnknownParameterSetError

    with pytest.raises(UnknownParameterSetError):
        build_inventory("NoSuchSet")


# --- screening arithmetic ---------------------------------------------------


def test_elasticity_index_matches_formula() -> None:
    y0_scale = 2.0
    s = elasticity_index(np.array([3.0, 3.0]), np.array([1.0, 1.0]), y0_scale, 0.05)
    # (3-1) / (2*0.05*2) = 10
    assert np.allclose(s, 10.0)
    assert max_abs_index(s) == pytest.approx(10.0)
    assert mean_abs_index(s) == pytest.approx(10.0)


def test_elasticity_index_rejects_bad_inputs() -> None:
    with pytest.raises(ValueError, match="shapes differ"):
        elasticity_index(np.ones(3), np.ones(4), 1.0, 0.05)
    with pytest.raises(ValueError, match="rel"):
        elasticity_index(np.ones(3), np.ones(3), 1.0, 0.0)
    with pytest.raises(ValueError, match="y_scale"):
        elasticity_index(np.ones(3), np.ones(3), 0.0, 0.05)


def test_rank_parameters_orders_by_magnitude_and_puts_missing_last() -> None:
    names = ["a", "b", "c", "d"]
    indices = {"a": 0.1, "b": 0.9, "c": None, "d": float("nan")}
    ranked = rank_parameters(names, indices)
    assert ranked[:2] == ["b", "a"]
    assert set(ranked[2:]) == {"c", "d"}  # missing/NaN last, deterministic order


def test_rank_parameters_is_deterministic_on_ties() -> None:
    names = ["zeta", "alpha", "beta"]
    indices = {n: 1.0 for n in names}
    assert rank_parameters(names, indices) == ["alpha", "beta", "zeta"]
    # independent of input order
    assert rank_parameters(list(reversed(names)), indices) == ["alpha", "beta", "zeta"]


def test_numerical_noise_zero_for_identical_traces() -> None:
    y = np.linspace(3.0, 4.0, 11)
    noise = numerical_noise(y, y.copy())
    assert noise["max_abs"] == 0.0
    assert noise["mean_abs"] == 0.0
    assert noise["max_rel"] == 0.0


def test_numerical_noise_reports_difference() -> None:
    y = np.linspace(3.0, 4.0, 11)
    noise = numerical_noise(y, y + 0.01)
    assert noise["max_abs"] == pytest.approx(0.01)
    assert noise["max_rel"] == pytest.approx(0.01 / noise["scale"])


def test_correlation_matrix_shape_and_single_column() -> None:
    jac = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])
    corr = correlation_matrix(jac)
    assert corr.shape == (2, 2)
    assert np.allclose(np.diag(corr), 1.0)
    assert np.allclose(np.abs(corr[0, 1]), 1.0)  # perfectly collinear columns
    single = correlation_matrix(np.array([[1.0], [2.0]]))
    assert single.shape == (1, 1)


def test_qr_redundancy_detects_duplicate_column() -> None:
    base = np.linspace(1.0, 2.0, 8)
    jac = np.column_stack([base, 2.0 * base, np.cos(np.linspace(0, 3, 8))])
    names = ["a", "b", "c"]
    result = qr_redundancy(jac, names)
    assert result["rank"] == 2
    # exactly one of the duplicate pair is kept; the other (and nothing else)
    # is flagged redundant. With unit-normalised columns the pivot order itself
    # is arbitrary among equal-norm columns, so only the redundancy set matters.
    assert len(result["redundant"]) == 1
    assert set(result["redundant"]) <= {"a", "b"}
    assert set(result["pivot_order"]) == {"a", "b", "c"}
    assert "c" in result["pivot_order"]


def test_qr_redundancy_rejects_shape_mismatch() -> None:
    with pytest.raises(ValueError, match="columns"):
        qr_redundancy(np.ones((5, 3)), ["a", "b"])
