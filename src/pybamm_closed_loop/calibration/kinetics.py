"""Pure helpers for the EIS-kinetics identifiability method comparison."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np

KINETICS_PAIR = (
    "Positive electrode exchange-current density [A.m-2]",
    "Negative electrode exchange-current density [A.m-2]",
)
VALID_ARMS = ("trace_3c", "eis", "eis_plus_trace")


def parse_freq_grid(spec: Sequence[float]) -> np.ndarray:
    """Parse ``[f_min_Hz, f_max_Hz, n]`` into a log-spaced frequency grid."""
    if len(spec) != 3:
        raise ValueError(f"eis frequency spec must be [f_min, f_max, n], got {list(spec)!r}")
    f_min, f_max, n = float(spec[0]), float(spec[1]), spec[2]
    if int(n) != n or int(n) < 2:
        raise ValueError("frequency point count must be an integer >= 2")
    if not (0.0 < f_min < f_max):
        raise ValueError("frequency spec must satisfy 0 < f_min < f_max")
    return np.logspace(np.log10(f_min), np.log10(f_max), int(n))


def validate_kinetics_config(cfg: Mapping[str, Any]) -> None:
    """Raise ``ValueError`` when the kinetics-EIS config is incomplete."""
    required = (
        "run_id",
        "parameter_set",
        "model_name",
        "seed",
        "noise_sigma_Z_Ohm",
        "noise_sigma_V",
        "truth_scale_factors",
        "eis",
        "trace",
        "bounds_scale",
        "multi_start",
        "max_nfev",
    )
    for key in required:
        if key not in cfg:
            raise ValueError(f"config missing required key {key!r}")
    truth = cfg["truth_scale_factors"]
    if set(truth) != set(KINETICS_PAIR):
        raise ValueError(
            "truth_scale_factors must cover exactly the kinetics pair "
            f"{sorted(KINETICS_PAIR)}; got {sorted(truth)}"
        )
    for name, scale in truth.items():
        if not np.isfinite(float(scale)) or float(scale) <= 0.0:
            raise ValueError(f"truth scale for {name!r} must be positive and finite")
    if float(cfg["noise_sigma_Z_Ohm"]) <= 0.0 or float(cfg["noise_sigma_V"]) <= 0.0:
        raise ValueError("noise sigmas must be strictly positive")
    for key in ("frequencies_Hz", "initial_soc"):
        if key not in cfg["eis"]:
            raise ValueError(f"eis section missing key {key!r}")
    for key in ("steps", "t_query"):
        if key not in cfg["trace"]:
            raise ValueError(f"trace section missing key {key!r}")
    arms = cfg.get("arms", VALID_ARMS)
    unknown = [a for a in arms if a not in VALID_ARMS]
    if unknown:
        raise ValueError(f"unknown arms {unknown}; valid arms are {VALID_ARMS}")


def eis_residual_vector(result: Any) -> np.ndarray:
    """Concatenate the real and imaginary impedance components (2n values)."""
    z_re = np.asarray(result.z_re_Ohm, dtype=float)
    z_im = np.asarray(result.z_im_Ohm, dtype=float)
    if z_re.ndim != 1 or z_im.ndim != 1 or z_re.shape != z_im.shape or z_re.size == 0:
        raise ValueError("EIS result must provide matching 1-D z_re/z_im arrays")
    if not (np.all(np.isfinite(z_re)) and np.all(np.isfinite(z_im))):
        raise ValueError("EIS result contains non-finite impedance values")
    return np.concatenate([z_re, z_im])


def arm_uses_trace(arm: str) -> bool:
    return arm in ("trace_3c", "eis_plus_trace")


def arm_uses_eis(arm: str) -> bool:
    return arm in ("eis", "eis_plus_trace")
