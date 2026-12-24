"""Scaled-parameter-value runs for the ±5% OAT sensitivity screen.

All PyBaMM interaction for the sensitivity screen lives in this module, so the
AGENTS.md rule ("all PyBaMM interaction goes through ``pybamm_engine``") holds
for the new screen code. Callers receive plain numpy arrays; they never touch a
PyBaMM API.

A "scale factor" ``f`` multiplies a parameter by ``f``. Scalars are overridden
directly; function-valued parameters (OCP, exchange-current density, electrolyte
transport) have their output multiplied in memory. Nothing here persists a
parameter change — the original reported values are never overwritten (a
study-only device, same convention as
``benchmarks/identifiability/diffusivity_feasibility.py``).

API usage verified against the pinned PyBaMM 26.8.0.0 (introspected, never
assumed): ``pybamm.ParameterValues``, ``pybamm.Experiment``,
``pybamm.Simulation`` and ``Solution.__getitem__(...)(t=...)``.
"""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np

from pybamm_closed_loop.pybamm_engine.engine import UnknownParameterSetError


def build_scaled_parameter_values(
    parameter_set: str,
    *,
    scalar_overrides: Mapping[str, float] | None = None,
    function_scale_factors: Mapping[str, float] | None = None,
):
    """Return a ``pybamm.ParameterValues`` with study-only perturbations applied.

    ``scalar_overrides`` sets absolute values; ``function_scale_factors`` wraps
    function-valued parameters so their output is multiplied by the factor.
    Raises ``KeyError`` for unknown names and ``TypeError`` when a factor is
    applied to a non-function parameter.
    """
    import pybamm

    if parameter_set not in pybamm.parameter_sets:
        raise UnknownParameterSetError(
            f"parameter set {parameter_set!r} not in installed pybamm"
        )
    pv = pybamm.ParameterValues(parameter_set)

    for name, value in (scalar_overrides or {}).items():
        if name not in pv.keys():
            raise KeyError(f"{name!r} is not a parameter of {parameter_set}")
        pv.update({name: float(value)})

    for name, factor in (function_scale_factors or {}).items():
        if name not in pv.keys():
            raise KeyError(f"{name!r} is not a parameter of {parameter_set}")
        if not callable(pv[name]):
            raise TypeError(f"{name!r} is not function-valued in {parameter_set}")
        if float(factor) == 1.0:
            continue
        original = pv[name]

        def scaled(*args: Any, _orig: Any = original, _f: float = float(factor)) -> Any:
            return _f * _orig(*args)

        pv.update({name: scaled})

    return pv


def run_voltage_trace(
    parameter_set: str,
    model_name: str,
    steps: list[str],
    t_query: np.ndarray,
    *,
    scalar_overrides: Mapping[str, float] | None = None,
    function_scale_factors: Mapping[str, float] | None = None,
) -> np.ndarray:
    """Solve one experiment and return terminal voltage sampled at ``t_query``.

    ``model_name`` must be a verified class name of ``pybamm.lithium_ion``
    (``DFN``, ``SPMe``, ``SPM``); ``steps`` are PyBaMM experiment step strings.
    Returns a 1-D array of length ``len(t_query)``.

    If a perturbation makes the model fail to build or solve, the exception
    propagates so callers can record the failure per parameter.
    """
    import pybamm

    t = np.asarray(t_query, dtype=float)
    if t.ndim != 1 or t.size == 0:
        raise ValueError("t_query must be a non-empty 1-D array")

    pv = build_scaled_parameter_values(
        parameter_set,
        scalar_overrides=scalar_overrides,
        function_scale_factors=function_scale_factors,
    )
    model_cls = getattr(pybamm.lithium_ion, model_name)
    model = model_cls()
    experiment = pybamm.Experiment(list(steps))
    simulation = pybamm.Simulation(model, parameter_values=pv, experiment=experiment)
    solution = simulation.solve()
    voltage = np.asarray(solution["Terminal voltage [V]"](t=t), dtype=float)
    return voltage
