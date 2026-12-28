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


def _numerics_kwargs(
    model: Any,
    *,
    var_pts: Mapping[str, int] | None,
    rtol: float | None,
    atol: float | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build verified mesh/solver overrides for ``pybamm.Simulation``.

    Returns ``(simulation_kwargs, recorded_numerics)``. ``var_pts`` keys are
    checked against the model's own ``default_var_pts`` so a typo can never be
    silently ignored; omitted keys keep the installed default.
    """
    import pybamm

    sim_kwargs: dict[str, Any] = {}
    recorded: dict[str, Any] = {
        "var_pts": None,
        "solver": "pybamm default",
        "rtol": None,
        "atol": None,
    }
    if var_pts is not None:
        defaults = getattr(model, "default_var_pts", {})
        cleaned: dict[str, int] = {}
        for key, value in var_pts.items():
            if key not in defaults:
                raise KeyError(
                    f"var_pts key {key!r} is not in the model's default_var_pts"
                )
            if int(value) != value or int(value) < 1:
                raise ValueError(f"var_pts[{key!r}] must be a positive integer")
            cleaned[str(key)] = int(value)
        # PyBaMM 26.8.0.0 BaseSimulation uses `var_pts or model.default_var_pts`
        # (no merge), so partial overrides would raise pybamm.Mesh KeyError.
        effective = {str(k): int(v) for k, v in defaults.items()}
        effective.update(cleaned)
        sim_kwargs["var_pts"] = effective
        recorded["var_pts"] = cleaned
        recorded["var_pts_effective"] = effective
    if rtol is not None or atol is not None:
        solver_kwargs: dict[str, Any] = {}
        if rtol is not None:
            solver_kwargs["rtol"] = float(rtol)
            recorded["rtol"] = float(rtol)
        if atol is not None:
            solver_kwargs["atol"] = float(atol)
            recorded["atol"] = float(atol)
        sim_kwargs["solver"] = pybamm.IDAKLUSolver(**solver_kwargs)
        recorded["solver"] = "IDAKLUSolver"
    return sim_kwargs, recorded


def run_voltage_trace(
    parameter_set: str,
    model_name: str,
    steps: list[str],
    t_query: np.ndarray,
    *,
    scalar_overrides: Mapping[str, float] | None = None,
    function_scale_factors: Mapping[str, float] | None = None,
    var_pts: Mapping[str, int] | None = None,
    rtol: float | None = None,
    atol: float | None = None,
) -> np.ndarray:
    """Solve one experiment and return terminal voltage sampled at ``t_query``.

    ``model_name`` must be a verified class name of ``pybamm.lithium_ion``
    (``DFN``, ``SPMe``, ``SPM``); ``steps`` are PyBaMM experiment step strings.
    Returns a 1-D array of length ``len(t_query)``.

    Optional ``var_pts`` / ``rtol`` / ``atol`` override the default mesh and
    solver for numerical-convergence studies; ``None`` preserves the default
    behaviour used by the committed screen.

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
    sim_kwargs, _ = _numerics_kwargs(model, var_pts=var_pts, rtol=rtol, atol=atol)
    simulation = pybamm.Simulation(
        model, parameter_values=pv, experiment=experiment, **sim_kwargs
    )
    solution = simulation.solve()
    voltage = np.asarray(solution["Terminal voltage [V]"](t=t), dtype=float)
    return voltage
