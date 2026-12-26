"""Unit tests for the EIS-kinetics method-comparison helpers."""

from __future__ import annotations

import numpy as np
import pytest

from pybamm_closed_loop.calibration.kinetics import (
    KINETICS_PAIR,
    arm_uses_eis,
    arm_uses_trace,
    eis_residual_vector,
    parse_freq_grid,
    validate_kinetics_config,
)


def _cfg() -> dict:
    return {
        "run_id": "k",
        "parameter_set": "Chen2020",
        "model_name": "DFN",
        "seed": 1,
        "noise_sigma_Z_Ohm": 1e-4,
        "noise_sigma_V": 0.002,
        "truth_scale_factors": {KINETICS_PAIR[0]: 1.2, KINETICS_PAIR[1]: 0.85},
        "eis": {"frequencies_Hz": [1.0e-2, 1.0e4, 40], "initial_soc": 0.5},
        "trace": {"steps": ["Discharge at 3C for 90 s"], "t_query": [0.0, 90.0, 61]},
        "bounds_scale": [0.5, 2.0],
        "multi_start": [[1.0, 1.0]],
        "max_nfev": 10,
    }


def test_parse_freq_grid_log_spaced():
    f = parse_freq_grid([1e-2, 1e4, 40])
    assert f.shape == (40,)
    assert f[0] == pytest.approx(1e-2)
    assert f[-1] == pytest.approx(1e4)
    assert np.all(np.diff(f) > 0)
    with pytest.raises(ValueError):
        parse_freq_grid([1e4, 1e-2, 40])  # reversed
    with pytest.raises(ValueError):
        parse_freq_grid([0.0, 1.0, 10])


def test_validate_kinetics_config_happy_and_bad():
    validate_kinetics_config(_cfg())
    bad = _cfg()
    bad["truth_scale_factors"] = {KINETICS_PAIR[0]: 1.2}  # missing pair
    with pytest.raises(ValueError, match="exactly"):
        validate_kinetics_config(bad)
    bad2 = _cfg()
    bad2["noise_sigma_V"] = 0.0
    with pytest.raises(ValueError, match="positive"):
        validate_kinetics_config(bad2)
    bad3 = _cfg()
    bad3["arms"] = ["trace_3c", "bogus"]
    with pytest.raises(ValueError, match="unknown arms"):
        validate_kinetics_config(bad3)


def test_arm_membership():
    assert arm_uses_trace("trace_3c") is True and arm_uses_eis("trace_3c") is False
    assert arm_uses_trace("eis") is False and arm_uses_eis("eis") is True
    assert arm_uses_trace("eis_plus_trace") is True and arm_uses_eis("eis_plus_trace") is True


def test_eis_residual_vector_concatenates():
    class R:
        z_re_Ohm = np.array([1.0, 2.0])
        z_im_Ohm = np.array([-0.1, -0.2])
    v = eis_residual_vector(R())
    assert np.allclose(v, [1.0, 2.0, -0.1, -0.2])
    with pytest.raises(ValueError):
        eis_residual_vector(type("R", (), {"z_re_Ohm": np.array([1.0]), "z_im_Ohm": np.array([1.0, 2.0])})())
