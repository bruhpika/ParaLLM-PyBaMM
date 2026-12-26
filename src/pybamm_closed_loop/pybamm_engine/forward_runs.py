"""Galvanostatic forward-discharge runs for feasibility comparisons.

All PyBaMM interaction for the TEC feasibility pilot lives in this module so
callers never touch a PyBaMM API directly (AGENTS.md). The runner builds an
unmodified installed parameter set, runs a constant-current DFN discharge to a
declared voltage cutoff and returns plain numpy arrays plus recorded numerical
settings.

Verified against the pinned PyBaMM 26.8.0.0 (introspected, never assumed)::

    pybamm.lithium_ion.DFN(options={"thermal": "lumped"})
    pybamm.Experiment(["Discharge at 0.5 A until 2.5 V"], period="10 s")
    pybamm.Simulation(..., var_pts=..., solver=pybamm.IDAKLUSolver(rtol=..., atol=...))
    solution["Time [s]"], solution["Terminal voltage [V]"],
    solution["X-averaged cell temperature [K]"]

No parameter value is modified or written: the thermal model reads the
parameter set's own thermal properties and ambient/initial temperature.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

import numpy as np

from pybamm_closed_loop.pybamm_engine.engine import (
    UnknownParameterSetError,
    installed_pybamm_version,
)
from pybamm_closed_loop.pybamm_engine.sensitivity_runs import _numerics_kwargs

_VERIFIED_THERMAL_OPTIONS = ("isothermal", "lumped")
_TEMPERATURE_VARIABLE = "X-averaged cell temperature [K]"


@dataclass
class DischargeResult:
    """Constant-current forward discharge sampled on the solver output grid."""

    parameter_set: str
    model_name: str
    current_A: float
    cutoff_V: float
    time_s: np.ndarray
    voltage_V: np.ndarray
    temperature_K: np.ndarray
    t_end_s: float
    capacity_Ah: float
    metadata: dict[str, Any] = field(default_factory=dict)


def run_galvanostatic_discharge(
    parameter_set: str,
    *,
    current_A: float,
    cutoff_V: float = 2.5,
    model_name: str = "DFN",
    thermal_option: str = "isothermal",
    var_pts: Mapping[str, int] | None = None,
    rtol: float | None = None,
    atol: float | None = None,
    output_period_s: float = 10.0,
) -> DischargeResult:
    """Run one constant-current discharge on an unmodified parameter set.

    Parameters
    ----------
    parameter_set:
        Name of an installed PyBaMM parameter set (verified at run time).
    current_A:
        Positive discharge current magnitude in amperes.
    cutoff_V:
        Lower voltage cutoff in volts (the experiment stops at this voltage).
    model_name:
        Verified class name under ``pybamm.lithium_ion`` (default ``DFN``).
    thermal_option:
        ``"isothermal"`` (default temperature, no thermal state) or
        ``"lumped"`` (``DFN(options={"thermal": "lumped"})``), both verified
        against the pinned PyBaMM model options.
    var_pts, rtol, atol:
        Optional mesh/solver overrides, validated by the shared numerics helper.
    output_period_s:
        Solver output interval for the returned arrays.

    Returns
    -------
    DischargeResult
        Plain arrays and metadata including the effective thermal option,
        numerical settings and end-of-discharge capacity.
    """
    import pybamm

    if parameter_set not in pybamm.parameter_sets:
        raise UnknownParameterSetError(
            f"parameter set {parameter_set!r} not in installed pybamm"
        )
    if not np.isfinite(current_A) or current_A <= 0.0:
        raise ValueError("current_A must be positive and finite")
    if not np.isfinite(cutoff_V) or cutoff_V <= 0.0:
        raise ValueError("cutoff_V must be positive and finite")
    if not np.isfinite(output_period_s) or output_period_s <= 0.0:
        raise ValueError("output_period_s must be positive and finite")
    if thermal_option not in _VERIFIED_THERMAL_OPTIONS:
        raise ValueError(
            f"thermal_option must be one of {_VERIFIED_THERMAL_OPTIONS}, "
            f"got {thermal_option!r}"
        )
    model_cls = getattr(pybamm.lithium_ion, model_name, None)
    if model_cls is None or not isinstance(model_cls, type):
        raise ValueError(f"unknown pybamm.lithium_ion model {model_name!r}")

    options = None if thermal_option == "isothermal" else {"thermal": "lumped"}
    model = model_cls(options=options)
    effective_thermal = str(model.options.get("thermal"))
    pv = pybamm.ParameterValues(parameter_set)

    step = f"Discharge at {current_A:g} A until {cutoff_V:g} V"
    experiment = pybamm.Experiment([step], period=f"{output_period_s:g} s")
    sim_kwargs, numerics = _numerics_kwargs(
        model, var_pts=var_pts, rtol=rtol, atol=atol
    )
    effective_var_pts = {
        str(k): int(v) for k, v in getattr(model, "default_var_pts", {}).items()
    }
    overrides = sim_kwargs.get("var_pts") or {}
    effective_var_pts.update({str(k): int(v) for k, v in overrides.items()})

    simulation = pybamm.Simulation(
        model, parameter_values=pv, experiment=experiment, **sim_kwargs
    )
    solution = simulation.solve()

    time_s = np.asarray(solution["Time [s]"].entries, dtype=float)
    voltage_V = np.asarray(solution["Terminal voltage [V]"].entries, dtype=float)
    if _TEMPERATURE_VARIABLE not in model.variables:
        raise KeyError(f"{_TEMPERATURE_VARIABLE!r} not in {model_name} variables")
    temperature_K = np.asarray(
        solution[_TEMPERATURE_VARIABLE].entries, dtype=float
    )
    if time_s.ndim != 1 or time_s.size < 2 or not np.all(np.diff(time_s) > 0):
        raise ValueError("solver returned a non-increasing discharge time grid")

    t_end_s = float(time_s[-1])
    capacity_Ah = float(current_A * t_end_s / 3600.0)
    metadata: dict[str, Any] = {
        "parameter_set": parameter_set,
        "model_name": model_name,
        "thermal_option": thermal_option,
        "effective_thermal_option": effective_thermal,
        "current_A": float(current_A),
        "cutoff_V": float(cutoff_V),
        "experiment_step": step,
        "output_period_s": float(output_period_s),
        "t_end_s": t_end_s,
        "capacity_Ah": capacity_Ah,
        "final_voltage_V": float(voltage_V[-1]),
        "n_output_points": int(time_s.size),
        "numerics": {
            **numerics,
            "var_pts_overrides": (
                {str(k): int(v) for k, v in overrides.items()} if overrides else None
            ),
            "effective_var_pts": effective_var_pts,
        },
        "parameter_set_modified": False,
        "pybamm_version": installed_pybamm_version(),
    }
    return DischargeResult(
        parameter_set=parameter_set,
        model_name=model_name,
        current_A=float(current_A),
        cutoff_V=float(cutoff_V),
        time_s=time_s,
        voltage_V=voltage_V,
        temperature_K=temperature_K,
        t_end_s=t_end_s,
        capacity_Ah=capacity_Ah,
        metadata=metadata,
    )
