"""Unit tests for ``compute_eis`` var_pts plumbing (pinned PyBaMM 26.8.0.0).

Deliberately tiny: two frequencies on an SPM only, so each simulation is
sub-second. No long (e.g. 40-frequency) production EIS runs here — those
belong in tests/integration/. Every result is model-generated, never
experimental validation.
"""

from __future__ import annotations

import numpy as np
import pytest

pybamm = pytest.importorskip("pybamm")

from pybamm_closed_loop.pybamm_engine.observables import (  # noqa: E402
    _numerics_kwargs,
    build_eis_model,
    compute_eis,
)

PARAMETER_SET = "Chen2020"
TINY_FREQUENCIES = np.array([1.0, 10.0])


def _parameter_values():
    return pybamm.ParameterValues(PARAMETER_SET)


@pytest.fixture
def eis_constructor(monkeypatch):
    """Capture ``pybamm.EISSimulation`` constructor args/kwargs, keeping the real API."""
    captured: dict = {}

    class _Spy(pybamm.EISSimulation):
        def __init__(self, *args, **kwargs):
            captured["args"] = args
            captured["kwargs"] = kwargs
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(pybamm, "EISSimulation", _Spy)
    return captured


def test_compute_eis_rejects_unknown_var_pts_key_like_numerics_kwargs():
    bad = {"x_not_a_mesh_key": 10}
    model = build_eis_model("SPM")
    with pytest.raises(KeyError, match="default_var_pts"):
        _numerics_kwargs(model, var_pts=bad, rtol=None, atol=None)
    with pytest.raises(KeyError, match="default_var_pts"):
        compute_eis("SPM", _parameter_values(), TINY_FREQUENCIES, var_pts=bad)


@pytest.mark.parametrize("bad_value", [0, -4, 2.5])
def test_compute_eis_rejects_non_positive_var_pts_like_numerics_kwargs(bad_value):
    with pytest.raises(ValueError, match="positive integer"):
        compute_eis("SPM", _parameter_values(), TINY_FREQUENCIES, var_pts={"x_n": bad_value})
    model = build_eis_model("SPM")
    with pytest.raises(ValueError, match="positive integer"):
        _numerics_kwargs(model, var_pts={"x_n": bad_value}, rtol=None, atol=None)


def test_compute_eis_var_pts_none_preserves_metadata_and_skips_kwarg(eis_constructor):
    result = compute_eis("SPM", _parameter_values(), TINY_FREQUENCIES, initial_soc=0.5)
    # Construction is unchanged: positional model/parameter_values only, no var_pts kwarg.
    assert eis_constructor["kwargs"] == {}
    assert result.frequencies_Hz.shape == TINY_FREQUENCIES.shape
    assert np.all(np.isfinite(result.z_re_Ohm)) and np.all(np.isfinite(result.z_im_Ohm))
    metadata = result.metadata
    assert (
        metadata["api"]
        == "pybamm.EISSimulation.solve(frequencies, inputs=None, initial_soc=None)"
    )
    assert metadata["pybamm_version"] == "26.8.0.0"
    assert metadata["surface_form"] == "differential"
    assert metadata["initial_soc"] == 0.5
    assert metadata["synthetic_only"] is True
    assert metadata["verified_signatures"]["EISSimulation.solve"].startswith(
        "EISSimulation.solve(self, frequencies, inputs=None, initial_soc=None)"
    )
    # New records required by the var_pts extension.
    assert metadata["var_pts"] is None
    assert metadata["var_pts_effective"] is None
    assert metadata["eis_solver_tolerance"] is None
    assert "rtol/atol" in metadata["eis_solver_tolerance_note"]


def test_compute_eis_valid_var_pts_reaches_eissimulation(eis_constructor):
    result = compute_eis(
        "SPM", _parameter_values(), TINY_FREQUENCIES, initial_soc=0.5, var_pts={"x_n": 5}
    )
    # Pinned BaseSimulation does NOT merge partial var_pts, so compute_eis fills
    # omitted keys from the model's own default_var_pts before construction.
    defaults = build_eis_model("SPM").default_var_pts
    passed = eis_constructor["kwargs"].get("var_pts")
    assert passed is not None and passed["x_n"] == 5
    assert passed == {str(k): int(v) for k, v in defaults.items()} | {"x_n": 5}
    assert result.metadata["var_pts"] == {"x_n": 5}
    assert result.metadata["var_pts_effective"]["x_n"] == 5
    assert result.metadata["var_pts_effective"]["x_s"] == defaults["x_s"]
    assert result.metadata["eis_solver_tolerance"] is None
    assert result.frequencies_Hz.shape == TINY_FREQUENCIES.shape
    assert np.all(np.isfinite(result.z_re_Ohm)) and np.all(np.isfinite(result.z_im_Ohm))


def test_compute_eis_valid_var_pts_smoke_on_real_eissimulation():
    """End-to-end: a real (tiny) EIS solve with an explicit mesh override."""
    result = compute_eis(
        "SPM", _parameter_values(), TINY_FREQUENCIES, initial_soc=0.5, var_pts={"x_n": 6, "r_n": 4}
    )
    assert result.metadata["var_pts"] == {"x_n": 6, "r_n": 4}
    assert result.metadata["var_pts_effective"]["x_n"] == 6
    assert result.metadata["var_pts_effective"]["r_n"] == 4
    assert np.all(np.isfinite(result.z_re_Ohm)) and np.all(np.isfinite(result.z_im_Ohm))
