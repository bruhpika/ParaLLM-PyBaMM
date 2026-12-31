"""Synthetic observation generation with recorded ground truth.

Generates observations from a known parameter set via PyBaMM, adds controlled
noise via pybop.add_noise with an explicitly passed generator (isolated legacy
state for the third-party call), and returns
pybop.Dataset objects ready for fitting. Ground truth is always carried
alongside the data - synthetic recovery is a method check, never experimental
validation (scientific rule 8).
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass
from typing import Any

import numpy as np
import pybop

from pybamm_closed_loop.pybamm_engine.engine import (
    build_experiment,
    build_model_by_name,
    build_simulation_from_parts,
    load_parameter_values,
)

from .rng import isolated_numpy_seed, legacy_seed

# Parameters whose value is estimated; names must match PyBaMM keys exactly.


@dataclass
class SyntheticCondition:
    """One operating condition, expressed as PyBaMM experiment steps.

    Only fixed-duration steps are allowed for fitting workflows: PyBOP removes
    voltage events, so event-terminated ('until ... V') protocols would change
    meaning between generation and fitting.
    """

    name: str
    steps: list[str]

    def validate(self) -> None:
        if not self.steps:
            raise ValueError(f"condition '{self.name}' has no steps")
        for step in self.steps:
            if " until " in step.lower():
                raise ValueError(
                    f"condition '{self.name}': event-terminated step {step!r} is "
                    "not allowed for fitting workflows (use fixed-duration steps)"
                )


@dataclass
class SyntheticSpec:
    """Configuration of a synthetic recovery experiment."""

    parameter_set: str
    model_name: str
    true_values: dict[str, float]
    conditions: list[SyntheticCondition]
    noise_sigma_V: float
    seed: int
    description: str = ""
    solver: Any | None = None
    var_pts: dict[str, int] | None = None

    def validate(self) -> None:
        if not self.true_values:
            raise ValueError("true_values must not be empty")
        if not self.conditions:
            raise ValueError("at least one condition is required")
        if self.noise_sigma_V < 0:
            raise ValueError("noise_sigma_V must be >= 0")
        for cond in self.conditions:
            cond.validate()

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "SyntheticSpec":
        conditions = [SyntheticCondition(**c) for c in raw.pop("conditions", [])]
        spec = cls(conditions=conditions, **raw)
        spec.validate()
        return spec


def _build_model(model_name: str) -> Any:
    return build_model_by_name(model_name)


def _true_parameter_values(spec: SyntheticSpec) -> Any:
    """ParameterValues with ground-truth overrides applied as plain floats."""
    pv = load_parameter_values(spec.parameter_set)
    for name, value in spec.true_values.items():
        if name not in pv.keys():
            raise KeyError(
                f"true_values key '{name}' is not a parameter of {spec.parameter_set}"
            )
        pv.update({name: float(value)})
    return pv


def generate_dataset(
    spec: SyntheticSpec,
    condition: SyntheticCondition,
    *,
    rng: np.random.Generator | None = None,
) -> tuple[pybop.Dataset, dict[str, Any]]:
    """Generate one noisy observation set from the ground-truth model.

    ``rng``, when supplied, is the explicit source of randomness; otherwise a
    ``default_rng`` is derived from the per-condition seed. ``pybop.add_noise``
    only accepts numpy's legacy global RNG, so it is called under an isolated
    seed and the caller's global state is restored afterwards.

    Returns (dataset, metadata) where metadata records truth, noise and seed.
    """
    spec.validate()
    model = _build_model(spec.model_name)
    pv = _true_parameter_values(spec)
    experiment = build_experiment(condition.steps)
    sim = build_simulation_from_parts(
        model,
        parameter_values=pv,
        experiment=experiment,
        solver=spec.solver,
        var_pts=spec.var_pts,
    )
    solution = sim.solve()
    t = np.asarray(solution.t, dtype=float)

    # Per-condition noise seed, derived deterministically from spec.seed and
    # the condition name: independent noise across conditions, reproducible
    # runs. Recorded in metadata alongside the base seed.
    noise_seed = int(spec.seed) + zlib.crc32(condition.name.encode("utf-8")) % (
        2**31
    )
    generator = rng if rng is not None else np.random.default_rng(noise_seed)
    # Preserve the historical bit stream when no generator is injected: the
    # default path seeds the isolated legacy RNG with the recorded noise_seed.
    legacy = noise_seed if rng is None else legacy_seed(generator)
    voltage_clean = np.asarray(solution["Terminal voltage [V]"](t), dtype=float)
    current = np.asarray(solution["Current [A]"](t), dtype=float)
    with isolated_numpy_seed(legacy):
        voltage_noisy = pybop.add_noise(voltage_clean, spec.noise_sigma_V)

    dataset = pybop.Dataset(
        {"Time [s]": t, "Current [A]": current, "Voltage [V]": np.asarray(voltage_noisy)}
    )
    metadata = {
        "condition": condition.name,
        "steps": list(condition.steps),
        "true_values": dict(spec.true_values),
        "noise_sigma_V": spec.noise_sigma_V,
        "seed": spec.seed,
        "noise_seed": noise_seed,
        "rng_seed_used": legacy,
        "n_points": int(t.size),
        "t_end_s": float(t[-1]),
        "voltage_clean_range_V": [float(voltage_clean.min()), float(voltage_clean.max())],
    }
    return dataset, metadata


def generate_datasets(
    spec: SyntheticSpec,
    *,
    rng: np.random.Generator | None = None,
) -> list[tuple[str, pybop.Dataset, dict[str, Any]]]:
    """Generate one dataset per condition (independent deterministic noise per
    condition, derived from spec.seed and the condition name, or from ``rng``)."""
    return [
        (cond.name, *generate_dataset(spec, cond, rng=rng)) for cond in spec.conditions
    ]
