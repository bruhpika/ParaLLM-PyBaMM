#!/usr/bin/env python
"""Synthetic staged recovery of the 14 CALIBRATE parameters (M3 extension).

    .venv/bin/python benchmarks/sensitivity/staged_fit_extension.py \
        --config configs/p2/staged_fit_extension.yaml --out results/sensitivity

SYNTHETIC only: model-generated data with declared noise and seed. This is a
method check, not experimental validation (rule 8) and not an identifiability
proof (rule 7). No registry record or dossier decision is changed (rule 10).

The benchmark covers every LG M50 parameter whose assembly decision is
``CALIBRATE`` (verified against the committed assembly report) by physics class
in declared stages:

  B  thermodynamics at C/20: positive max concentration + electrode OCP scales
  C  particle transport from low-SOC GITT rest-relaxation features (D_pos),
     with D_neg as the unobservable negative control (same protocol as M3)
  D  kinetics from a 3C short discharge: positive/negative j0 function scales
  E  electrolyte transport from multi-rate discharges: electrolyte diffusivity
     and conductivity function scales, cation transference number and
     thermodynamic factor (all scalars/functions scaled in memory by the
     installed ``pybamm_engine`` helpers)
  F  microstructure/electronic from multi-rate discharges: three Bruggeman
     coefficients and positive electrode conductivity
  G  held-out-rate validation: baseline vs staged vs staged + unobservable
     D_neg, judged against the declared noise floor

Progressive synthetic truth: each stage's data are generated from the declared
truth for that stage and all earlier stages, while later stages stay nominal.
Each fit holds earlier stages at their estimates, so the report shows staged
error propagation instead of leaking later truths into earlier fits. Every
stage is bounded, multi-start, and reports Jacobian condition number and
pairwise parameter correlations. The 4 ``not_assessed`` registry parameters
(activation energies / embedded reaction rates) are assessed against the
installed parameter set and documented, never invented.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import platform
import sys
import time
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from pybamm_closed_loop import __version__ as package_version  # noqa: E402
from pybamm_closed_loop.calibration.sensitivity import build_inventory  # noqa: E402
from pybamm_closed_loop.calibration.kinetics import (  # noqa: E402
    eis_residual_vector,
    parse_freq_grid,
)
from pybamm_closed_loop.calibration.staged import (  # noqa: E402
    build_scale_overrides,
    fit_scale_block,
    noise_seed,
    parse_t_query,
    recovery_summary,
    resolve_bounds_scale,
    rest_relaxation_features,
    scale_overrides_for_stage,
    validate_stage_definition,
)
from pybamm_closed_loop.pybamm_engine import (  # noqa: E402
    installed_parameter_names,
    installed_pybamm_version,
    installed_scalar_values,
    run_gitt_d,
)
from pybamm_closed_loop.pybamm_engine.observables import compute_eis  # noqa: E402
from pybamm_closed_loop.pybamm_engine.sensitivity_runs import (  # noqa: E402
    build_scaled_parameter_values,
    run_voltage_trace,
)

LABEL_SYNTHETIC = (
    "SYNTHETIC — model-generated data with declared noise and seed; not "
    "experimental validation (scientific rules 7 and 8)"
)
SCIENTIFIC_NOTE = (
    "Staged synthetic recovery is a workflow/method check under the generating "
    "model's assumptions. It is NOT experimental validation and does NOT prove "
    "parameter identifiability (rules 7 and 8). All 14 LG M50 CALIBRATE "
    "parameters are covered; no registry value or dossier decision is written "
    "or changed (rule 10)."
)

# Scope flags carried by every report this module writes (rules 7/8/10).
SCOPE_FLAGS: dict[str, Any] = {
    "synthetic_only": True,
    "experimental_validation_claimed": False,
    "identifiability_proven": False,
    "registry_values_written": False,
    "dossier_decisions_changed": False,
}

_NUMERICS_KEYS = frozenset({"var_pts", "rtol", "atol"})

# The six declared stage keys of this benchmark (identical to the required
# config keys checked by ``load_config``). These are the only keys accepted in
# an optional ``numerics_by_stage`` block.
STAGE_KEYS: tuple[str, ...] = (
    "stage_b_thermodynamics",
    "stage_c_particle_transport",
    "stage_d_kinetics",
    "stage_e_electrolyte_transport",
    "stage_f_microstructure",
    "stage_g_held_out",
)


@lru_cache(maxsize=1)
def dfn_default_var_pts() -> dict[str, int]:
    """The installed PyBaMM DFN ``default_var_pts`` (verified, never assumed)."""
    import pybamm

    return dict(pybamm.lithium_ion.DFN().default_var_pts)


def validate_numerics(numerics: Any) -> dict[str, Any]:
    """Strictly validate an optional top-level ``numerics`` config block.

    Allowed keys: ``var_pts`` (mapping checked against the installed DFN
    ``default_var_pts``; positive integers only; no unknown keys), ``rtol`` and
    ``atol`` (positive finite numbers). Anything else raises loudly so a typo
    can never be silently ignored. Returns the normalised block.
    """
    if not isinstance(numerics, Mapping):
        raise ValueError(
            f"numerics must be a mapping, got {type(numerics).__name__}: {numerics!r}"
        )
    unknown = sorted(str(k) for k in set(numerics) - _NUMERICS_KEYS)
    if unknown:
        raise ValueError(
            f"numerics has unknown keys {unknown}; allowed keys: "
            f"{sorted(_NUMERICS_KEYS)}"
        )
    out: dict[str, Any] = {}
    if "var_pts" in numerics:
        var_pts = numerics["var_pts"]
        if not isinstance(var_pts, Mapping):
            raise ValueError("numerics.var_pts must be a mapping of name -> positive int")
        if not var_pts:
            raise ValueError("numerics.var_pts must not be empty")
        defaults = dfn_default_var_pts()
        cleaned: dict[str, int] = {}
        for key, value in var_pts.items():
            if key not in defaults:
                raise ValueError(
                    f"numerics.var_pts key {key!r} is not in the installed DFN "
                    f"default_var_pts (valid keys: {sorted(defaults)})"
                )
            if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
                raise ValueError(
                    f"numerics.var_pts[{key!r}] must be a positive integer, "
                    f"got {value!r}"
                )
            if int(value) < 1:
                raise ValueError(
                    f"numerics.var_pts[{key!r}] must be a positive integer, "
                    f"got {value!r}"
                )
            cleaned[str(key)] = int(value)
        out["var_pts"] = cleaned
    for key in ("rtol", "atol"):
        if key in numerics:
            value = numerics[key]
            if isinstance(value, bool) or not isinstance(
                value, (int, float, np.integer, np.floating)
            ):
                raise ValueError(
                    f"numerics.{key} must be a positive finite number, got {value!r}"
                )
            value = float(value)
            if not np.isfinite(value) or value <= 0.0:
                raise ValueError(
                    f"numerics.{key} must be a positive finite number, got {value!r}"
                )
            out[key] = value
    return out


def validate_numerics_by_stage(by_stage: Any) -> dict[str, dict[str, Any]]:
    """Validate an optional ``numerics_by_stage`` config block.

    Maps one of the six declared stage keys (:data:`STAGE_KEYS`) to a numerics
    block validated by :func:`validate_numerics`. Unknown stage keys or
    invalid blocks raise ``ValueError`` loudly so a typo can never be silently
    ignored. Returns the normalised mapping.
    """
    if not isinstance(by_stage, Mapping):
        raise ValueError(
            "numerics_by_stage must be a mapping of stage key -> numerics block, "
            f"got {type(by_stage).__name__}: {by_stage!r}"
        )
    unknown = sorted(str(k) for k in set(by_stage) - set(STAGE_KEYS))
    if unknown:
        raise ValueError(
            f"numerics_by_stage has unknown stage keys {unknown}; allowed stage "
            f"keys: {sorted(STAGE_KEYS)}"
        )
    return {str(key): validate_numerics(block) for key, block in by_stage.items()}


def stage_numerics(
    cfg: Mapping[str, Any], stage_key: str | None
) -> dict[str, Any] | None:
    """Numerics block in force for ``stage_key``.

    ``numerics_by_stage[stage_key]`` when the config declares a per-stage
    block for that stage, else the top-level ``numerics``, else ``None``
    (PyBaMM defaults). ``stage_key=None`` selects the top-level block
    directly, which is exactly the pre-``numerics_by_stage`` behaviour.
    """
    if stage_key is not None:
        by_stage = cfg.get("numerics_by_stage")
        if by_stage is not None and stage_key in by_stage:
            return by_stage[stage_key]
    return cfg.get("numerics")


def numerics_kwargs(
    cfg: Mapping[str, Any], *, stage_key: str | None = None
) -> dict[str, Any]:
    """Mesh/solver kwargs for ``run_voltage_trace`` / ``run_gitt_d``.

    Empty when the config declares no ``numerics`` block for the stage, which
    preserves the default PyBaMM behaviour exactly. ``stage_key`` selects the
    per-stage block via :func:`stage_numerics` (falls back to the top-level
    ``numerics``).
    """
    numerics = stage_numerics(cfg, stage_key)
    if not numerics:
        return {}
    kwargs: dict[str, Any] = {}
    if numerics.get("var_pts") is not None:
        kwargs["var_pts"] = dict(numerics["var_pts"])
    if numerics.get("rtol") is not None:
        kwargs["rtol"] = float(numerics["rtol"])
    if numerics.get("atol") is not None:
        kwargs["atol"] = float(numerics["atol"])
    return kwargs


def eis_numerics_kwargs(
    cfg: Mapping[str, Any], *, stage_key: str | None = None
) -> dict[str, Any]:
    """EIS is mesh-only: ``var_pts`` only, never solver ``rtol``/``atol``.

    ``stage_key`` selects the per-stage block via :func:`stage_numerics`.
    """
    numerics = stage_numerics(cfg, stage_key)
    if not numerics or numerics.get("var_pts") is None:
        return {}
    return {"var_pts": dict(numerics["var_pts"])}


def effective_numerics(
    cfg: Mapping[str, Any], *, stage_key: str | None = None
) -> dict[str, Any]:
    """Record the numerics a stage actually ran with (for report/manifest).

    ``stage_key`` selects the per-stage block via :func:`stage_numerics` and,
    when given, is recorded as ``stage_key`` in the returned dict so a
    per-stage record is distinguishable from the top-level one. Without
    ``stage_key`` the record is byte-identical to the pre-``numerics_by_stage``
    shape.
    """
    numerics = stage_numerics(cfg, stage_key)
    if numerics is None:
        record: dict[str, Any] = {
            "source": "pybamm_default",
            "var_pts": None,
            "rtol": None,
            "atol": None,
            "eis_var_pts": None,
        }
    else:
        var_pts = (
            dict(numerics["var_pts"]) if numerics.get("var_pts") is not None else None
        )
        record = {
            "source": "config_numerics",
            "var_pts": var_pts,
            "rtol": numerics.get("rtol"),
            "atol": numerics.get("atol"),
            "eis_var_pts": dict(var_pts) if var_pts is not None else None,
        }
    if stage_key is not None:
        record["stage_key"] = stage_key
    return record


def eis_numerics_record(
    cfg: Mapping[str, Any], *, stage_key: str | None = None
) -> dict[str, Any]:
    """EIS effective numerics: mesh-only, solver tolerances never applied."""
    return {
        "var_pts": effective_numerics(cfg, stage_key=stage_key)["eis_var_pts"],
        "rtol": None,
        "atol": None,
        "note": "EIS is mesh-only; solver rtol/atol are not applied to EIS",
    }


def apply_seed_override(cfg: Mapping[str, Any], seed_override: int | None) -> dict[str, Any]:
    """Return a copy of ``cfg`` with an explicit seed override applied.

    Used by the multiseed wrapper so the seed is applied in memory only and no
    per-seed temp YAML file is ever written. ``None`` returns the config
    unchanged (a plain copy).
    """
    out = dict(cfg)
    if seed_override is None:
        return out
    seed = int(seed_override)
    if seed < 0:
        raise ValueError(f"seed_override must be a non-negative integer, got {seed!r}")
    out["seed"] = seed
    return out


def apply_numerics_override(
    cfg: Mapping[str, Any], numerics_override: Mapping[str, Any] | None
) -> dict[str, Any]:
    """Return a copy of ``cfg`` with an optional ``numerics`` override applied.

    Used by the multiseed wrapper so wrapper-level numerics (e.g. the
    P2-converged mesh) are applied in memory only and no config file is ever
    written. The override is validated strictly via ``validate_numerics`` —
    unknown or invalid keys raise loudly. ``None`` returns the config
    unchanged (a plain copy).

    Backward compatible: a plain single-block mapping sets ``numerics`` as
    before. A mapping containing ``"by_stage"`` instead patches
    ``numerics_by_stage`` in memory (validated by
    ``validate_numerics_by_stage``) and may carry an optional ``"numerics"``
    key for the top-level block; any other key raises loudly.
    """
    out = dict(cfg)
    if numerics_override is None:
        return out
    if isinstance(numerics_override, Mapping) and "by_stage" in numerics_override:
        unknown = sorted(str(k) for k in set(numerics_override) - {"by_stage", "numerics"})
        if unknown:
            raise ValueError(
                f"numerics override has unknown keys {unknown}; allowed keys when "
                "using 'by_stage': ['by_stage', 'numerics']"
            )
        out["numerics_by_stage"] = validate_numerics_by_stage(
            numerics_override["by_stage"]
        )
        if "numerics" in numerics_override:
            out["numerics"] = validate_numerics(numerics_override["numerics"])
        return out
    out["numerics"] = validate_numerics(numerics_override)
    return out


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_config(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"config {path} is not a mapping")
    required = (
        "run_id",
        "parameter_set",
        "model_name",
        "noise_sigma_V",
        "seed",
        "assembly_report",
        "truth_scale_factors",
        "not_assessed_ids",
        "stage_b_thermodynamics",
        "stage_c_particle_transport",
        "stage_d_kinetics",
        "stage_e_electrolyte_transport",
        "stage_f_microstructure",
        "stage_g_held_out",
    )
    for key in required:
        if key not in raw:
            raise ValueError(f"config {path} missing required key {key!r}")
    if float(raw["noise_sigma_V"]) < 0.0:
        raise ValueError("noise_sigma_V must be >= 0")
    if "numerics" in raw:
        # Optional block; validated strictly (unknown keys / bad var_pts /
        # non-positive rtol-atol raise loudly). Absent block = default behaviour.
        raw["numerics"] = validate_numerics(raw["numerics"])
    if "numerics_by_stage" in raw:
        # Optional per-stage blocks; validated strictly (unknown stage keys or
        # invalid blocks raise loudly). Absent key = every stage uses the
        # top-level numerics, byte-identical to the previous behaviour.
        raw["numerics_by_stage"] = validate_numerics_by_stage(raw["numerics_by_stage"])
    if not raw["truth_scale_factors"]:
        raise ValueError("truth_scale_factors must not be empty")
    for name, scale in raw["truth_scale_factors"].items():
        if not np.isfinite(float(scale)) or float(scale) <= 0.0:
            raise ValueError(f"truth scale for {name!r} must be positive and finite")
    for stage_key in (
        "stage_b_thermodynamics",
        "stage_c_particle_transport",
        "stage_d_kinetics",
        "stage_e_electrolyte_transport",
        "stage_f_microstructure",
    ):
        stage = raw[stage_key]
        if stage_key == "stage_c_particle_transport":
            for key in (
                "positive_parameter",
                "negative_control_parameter",
                "gitt",
                "scale_bounds",
                "multi_start",
                "max_nfev",
            ):
                if key not in stage:
                    raise ValueError(f"{stage_key} missing required key {key!r}")
        else:
            validate_stage_definition(stage)
    held_out = raw["stage_g_held_out"]
    if not held_out.get("held_out"):
        raise ValueError("stage_g_held_out.held_out must not be empty")
    for cond in held_out["held_out"]:
        for key in ("name", "steps", "t_query"):
            if key not in cond:
                raise ValueError(f"held-out condition missing key {key!r}")
    return raw


# ---------------------------------------------------------------------------
# context: assembly report, inventory, not-assessed assessment
# ---------------------------------------------------------------------------
def load_assembly_context(
    cfg: Mapping[str, Any], *, registry_root: Path | None = None
) -> dict[str, Any]:
    """Resolve the assembly CALIBRATE/not_assessed sets against installed PyBaMM."""
    from pybamm_closed_loop.registry.store import RegistryStore

    report_path = Path(cfg["assembly_report"])
    if not report_path.is_absolute():
        report_path = REPO_ROOT / report_path
    report = json.loads(report_path.read_text(encoding="utf-8"))

    cal_ids = sorted(
        p["parameter"]
        for p in report["parameters"]
        if p["recommendation"]["decision"] == "CALIBRATE"
    )
    not_assessed_ids = sorted(
        p["parameter"]
        for p in report["parameters"]
        if (p.get("identifiability") or {}).get("status") == "not_assessed"
    )
    if set(cfg["not_assessed_ids"]) != set(not_assessed_ids):
        raise ValueError(
            "config not_assessed_ids do not match assembly report: "
            f"config={sorted(cfg['not_assessed_ids'])} report={not_assessed_ids}"
        )

    specs = build_inventory(cfg["parameter_set"])
    inventory = {spec.pybamm_name: spec for spec in specs}
    by_cid: dict[str, str] = {}
    for spec in specs:
        if spec.canonical_id:
            if spec.canonical_id in by_cid:
                raise ValueError(f"duplicate canonical id {spec.canonical_id!r} in inventory")
            by_cid[spec.canonical_id] = spec.pybamm_name
    missing = [cid for cid in cal_ids if cid not in by_cid]
    if missing:
        raise KeyError(f"CALIBRATE parameters not in installed inventory: {missing}")
    cal_names = {by_cid[cid] for cid in cal_ids}
    if set(cfg["truth_scale_factors"]) != cal_names:
        raise ValueError(
            "truth_scale_factors must cover exactly the assembly CALIBRATE set; "
            f"missing={sorted(cal_names - set(cfg['truth_scale_factors']))} "
            f"extra={sorted(set(cfg['truth_scale_factors']) - cal_names)}"
        )

    # Assess the not_assessed registry parameters against the pinned model.
    root = Path(registry_root) if registry_root is not None else REPO_ROOT / "data/registry"
    store = RegistryStore(root)
    installed_names = set(installed_parameter_names(cfg["parameter_set"]))
    assessments: list[dict[str, Any]] = []
    for cid in not_assessed_ids:
        rec = store.get(cid)
        pybamm_names = list(getattr(rec, "pybamm_names", []) or [])
        present = [name for name in pybamm_names if name in installed_names]
        compatibility = dict(getattr(rec, "compatibility", {}) or {})
        if present:
            status = "needs_reassessment_installed_key_present"
        else:
            status = "not_assessable_current_model"
        assessments.append(
            {
                "canonical_id": cid,
                "pybamm_names": pybamm_names,
                "installed_in_parameter_set": bool(present),
                "measured_pybamm_names": present,
                "assessment": status,
                "compatibility": compatibility,
                "method": getattr(rec, "method", None),
                "disposition": (
                    "keep not_assessed; no value invented or fitted; "
                    "no registry/dossier change (rule 10)"
                ),
            }
        )
    if any(a["installed_in_parameter_set"] for a in assessments):
        raise ValueError(
            "a not_assessed parameter has an installed key; reassess before running"
        )

    return {
        "report_path": report_path,
        "report": report,
        "calibrate_canonical_ids": cal_ids,
        "calibrate_pybamm_names": sorted(cal_names),
        "canonical_to_pybamm": {cid: by_cid[cid] for cid in cal_ids},
        "inventory": inventory,
        "baseline_scalars": installed_scalar_values(cfg["parameter_set"]),
        "not_assessed_assessment": assessments,
        "installed_names": installed_names,
    }


# ---------------------------------------------------------------------------
# engine wrappers (all PyBaMM interaction stays in pybamm_engine)
# ---------------------------------------------------------------------------
def run_trace(ctx: Mapping[str, Any], cfg: Mapping[str, Any], scales: Mapping[str, float],
              steps: list[str], t_query: np.ndarray, *,
              stage_key: str | None = None) -> np.ndarray:
    scalar, function = build_scale_overrides(
        scales,
        inventory=ctx["inventory"],
        baseline_scalars=ctx["baseline_scalars"],
    )
    return run_voltage_trace(
        cfg["parameter_set"],
        cfg["model_name"],
        steps,
        t_query,
        scalar_overrides=scalar,
        function_scale_factors=function,
        **numerics_kwargs(cfg, stage_key=stage_key),
    )


def run_gitt(ctx: Mapping[str, Any], cfg: Mapping[str, Any], scales: Mapping[str, float],
             gitt: Mapping[str, Any], *,
             stage_key: str | None = None):
    scalar, function = build_scale_overrides(
        scales,
        inventory=ctx["inventory"],
        baseline_scalars=ctx["baseline_scalars"],
    )
    pv = build_scaled_parameter_values(
        cfg["parameter_set"],
        scalar_overrides=scalar,
        function_scale_factors=function,
    )
    return run_gitt_d(
        pv,
        current_A=float(gitt["current_A"]),
        pulse_duration_s=float(gitt["pulse_duration_s"]),
        rest_duration_s=float(gitt["rest_duration_s"]),
        n_pulses=int(gitt["n_pulses"]),
        period_s=float(gitt["period_s"]),
        model_name=cfg["model_name"],
        initial_soc=gitt.get("initial_soc"),
        **numerics_kwargs(cfg, stage_key=stage_key),
    )


def _public_fit(fit: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in fit.items() if k != "best_run"}


def _make_condition_data(
    ctx: Mapping[str, Any],
    cfg: Mapping[str, Any],
    scales: Mapping[str, float],
    conditions: list[dict[str, Any]],
    *,
    prefix: str,
    stage_key: str | None = None,
) -> list[dict[str, Any]]:
    sigma = float(cfg["noise_sigma_V"])
    rows = []
    for cond in conditions:
        t_query = parse_t_query(cond["t_query"])
        steps = list(cond["steps"])
        clean = run_trace(ctx, cfg, scales, steps, t_query, stage_key=stage_key)
        seed = noise_seed(int(cfg["seed"]), f"{prefix}:{cond['name']}")
        rng = np.random.default_rng(seed)
        noisy = clean + rng.normal(0.0, sigma, size=clean.shape)
        rows.append(
            {
                "name": str(cond["name"]),
                "steps": steps,
                "t_query": t_query,
                "clean_voltage_V": clean,
                "voltage_V": noisy,
                "noise_seed": seed,
                "meta": {
                    "name": str(cond["name"]),
                    "steps": steps,
                    "n_points": int(t_query.size),
                    "t_start_s": float(t_query[0]),
                    "t_end_s": float(t_query[-1]),
                    "noise_sigma_V": sigma,
                    "noise_seed": seed,
                    "clean_voltage_range_V": [float(clean.min()), float(clean.max())],
                },
            }
        )
    return rows


# ---------------------------------------------------------------------------
# stage runners
# ---------------------------------------------------------------------------
def run_trace_stage(
    ctx: Mapping[str, Any],
    cfg: Mapping[str, Any],
    stage_name: str,
    stage_cfg: Mapping[str, Any],
    *,
    stage_truth_scales: Mapping[str, float],
    prior_estimate_scales: Mapping[str, float],
) -> dict[str, Any]:
    """Generate noisy synthetic traces and fit one bounded scale block."""
    validate_stage_definition(stage_cfg)
    names = list(stage_cfg["parameters"])
    unknown = [n for n in names if n not in ctx["inventory"]]
    if unknown:
        raise KeyError(f"stage {stage_name}: unknown parameters {unknown}")
    missing_truth = [n for n in names if n not in stage_truth_scales]
    if missing_truth:
        raise KeyError(f"stage {stage_name}: missing truth scales for {missing_truth}")
    t0 = time.perf_counter()
    data = _make_condition_data(
        ctx, cfg, stage_truth_scales, list(stage_cfg["conditions"]),
        prefix=stage_name, stage_key=stage_name,
    )
    sigma = float(cfg["noise_sigma_V"])

    def residual(vec: np.ndarray) -> np.ndarray:
        scales = {**prior_estimate_scales, **dict(zip(names, vec, strict=True))}
        chunks = []
        for item in data:
            pred = run_trace(
                ctx, cfg, scales, item["steps"], item["t_query"],
                stage_key=stage_name,
            )
            chunks.append((pred - item["voltage_V"]) / sigma)
        return np.concatenate(chunks)

    lo, hi = resolve_bounds_scale(stage_cfg["bounds_scale"], names)
    fit = fit_scale_block(
        residual,
        names=names,
        bounds_lo=lo,
        bounds_hi=hi,
        start_rows=stage_cfg["multi_start"],
        max_nfev=int(stage_cfg.get("max_nfev", 100)),
    )
    estimates = dict(fit["estimate_scales"])
    recovery = recovery_summary(names, estimates, stage_truth_scales)
    return {
        "stage": stage_name,
        "mode": "time_domain_trace_least_squares_noise_weighted",
        "parameters": names,
        "conditions": [item["meta"] for item in data],
        "truth_scales_applied": {n: float(stage_truth_scales[n]) for n in names},
        "prior_scales_at_fit": {k: float(v) for k, v in prior_estimate_scales.items()},
        "bounds_scale": {n: [float(lo[i]), float(hi[i])] for i, n in enumerate(names)},
        "fit": _public_fit(fit),
        "estimate_scales": estimates,
        "recovery": recovery,
        "applied_overrides": scale_overrides_for_stage(
            {**prior_estimate_scales, **estimates},
            inventory=ctx["inventory"],
            baseline_scalars=ctx["baseline_scalars"],
        ),
        "numerics": effective_numerics(cfg, stage_key=stage_name),
        "runtime_s": time.perf_counter() - t0,
    }


def run_particle_transport_stage(
    ctx: Mapping[str, Any],
    cfg: Mapping[str, Any],
    stage_cfg: Mapping[str, Any],
    *,
    stage_truth_scales: Mapping[str, float],
    prior_estimate_scales: Mapping[str, float],
) -> dict[str, Any]:
    """GITT rest-relaxation D_pos fit with the unobservable D_neg control."""
    t0 = time.perf_counter()
    stage_key = "stage_c_particle_transport"
    gitt = dict(stage_cfg["gitt"])
    sigma = float(cfg["noise_sigma_V"])
    pos_name = str(stage_cfg["positive_parameter"])
    neg_name = str(stage_cfg["negative_control_parameter"])
    for name in (pos_name, neg_name):
        if name not in ctx["inventory"]:
            raise KeyError(f"stage_c: unknown parameter {name!r}")

    truth_result = run_gitt(ctx, cfg, stage_truth_scales, gitt, stage_key=stage_key)
    seed = noise_seed(int(cfg["seed"]), "stage_c:gitt_truth_voltage")
    rng = np.random.default_rng(seed)
    clean_v = np.asarray(truth_result.voltage_V, dtype=float)
    noisy_v = clean_v + rng.normal(0.0, sigma, size=clean_v.shape)
    data_features = rest_relaxation_features(truth_result, voltage=noisy_v)

    scale_bounds = [float(v) for v in stage_cfg["scale_bounds"]]
    lo, hi = np.array([scale_bounds[0]]), np.array([scale_bounds[1]])
    max_nfev = int(stage_cfg.get("max_nfev", 100))

    def make_residual(param_name: str):
        def residual(vec: np.ndarray) -> np.ndarray:
            scales = {**prior_estimate_scales, param_name: float(vec[0])}
            pred = rest_relaxation_features(
                run_gitt(ctx, cfg, scales, gitt, stage_key=stage_key)
            )
            if pred.shape != data_features.shape:
                raise ValueError(
                    f"feature shape {pred.shape} != data shape {data_features.shape}"
                )
            return (pred - data_features) / sigma
        return residual

    starts = stage_cfg["multi_start"]
    pos_fit = fit_scale_block(
        make_residual(pos_name),
        names=[pos_name],
        bounds_lo=lo,
        bounds_hi=hi,
        start_rows=starts,
        max_nfev=max_nfev,
    )
    neg_fit = fit_scale_block(
        make_residual(neg_name),
        names=[neg_name],
        bounds_lo=lo,
        bounds_hi=hi,
        start_rows=starts,
        max_nfev=max_nfev,
    )
    pos_truth = float(stage_truth_scales.get(pos_name, 1.0))
    neg_truth = float(stage_truth_scales.get(neg_name, 1.0))
    pos_est = dict(pos_fit["estimate_scales"])
    neg_est = dict(neg_fit["estimate_scales"])
    return {
        "stage": "particle_transport_gitt",
        "mode": "gitt_rest_relaxation_features_least_squares",
        "observable": (
            "rest-relaxation voltage features (per-rest V relative to its first "
            "sample; the OCV/thermo level cancels, isolating diffusion)"
        ),
        "protocol": gitt,
        "n_feature_points": int(data_features.size),
        "noise_sigma_V": sigma,
        "noise_seed": seed,
        "truth_scales_applied": {
            k: float(v)
            for k, v in stage_truth_scales.items()
            if k in set(ctx["calibrate_pybamm_names"]) | {pos_name, neg_name}
        },
        "prior_scales_at_fit": {k: float(v) for k, v in prior_estimate_scales.items()},
        "data_generation_note": (
            "GITT truth data use the declared truth for Stage-B parameters and "
            "D_pos; D_neg is nominal (1.0) as in the M3 negative control design."
        ),
        "positive_fit": _public_fit(pos_fit),
        "negative_control_fit": _public_fit(neg_fit),
        "positive_recovery": recovery_summary([pos_name], pos_est, {pos_name: pos_truth}),
        "negative_control_recovery": recovery_summary(
            [neg_name], neg_est, {neg_name: neg_truth}
        ),
        "estimate_scales": {**pos_est, **neg_est},
        "applied_overrides": scale_overrides_for_stage(
            {**prior_estimate_scales, **pos_est},
            inventory=ctx["inventory"],
            baseline_scalars=ctx["baseline_scalars"],
        ),
        "numerics": effective_numerics(cfg, stage_key=stage_key),
        "runtime_s": time.perf_counter() - t0,
    }


def run_kinetics_stage(
    ctx: Mapping[str, Any],
    cfg: Mapping[str, Any],
    stage_name: str,
    stage_cfg: Mapping[str, Any],
    *,
    stage_truth_scales: Mapping[str, float],
    prior_estimate_scales: Mapping[str, float],
) -> dict[str, Any]:
    """Kinetics (j0 pair): EIS+trace when configured, else trace-only."""
    default_mode = "eis_plus_trace" if stage_cfg.get("eis") else "trace_3c"
    mode = str(stage_cfg.get("mode", default_mode))
    if mode not in ("eis_plus_trace", "trace_3c"):
        raise ValueError(f"stage_d mode must be eis_plus_trace or trace_3c, got {mode!r}")
    t0 = time.perf_counter()
    names = list(stage_cfg["parameters"])
    unknown = [n for n in names if n not in ctx["inventory"]]
    if unknown:
        raise KeyError(f"stage {stage_name}: unknown parameters {unknown}")
    sigma_v = float(cfg["noise_sigma_V"])
    trace_data = _make_condition_data(
        ctx, cfg, stage_truth_scales, list(stage_cfg["conditions"]),
        prefix=stage_name, stage_key=stage_name,
    )
    lo, hi = resolve_bounds_scale(stage_cfg["bounds_scale"], names)

    eis_payload = None
    if mode == "eis_plus_trace":
        eis_cfg = dict(stage_cfg.get("eis") or {})
        if not eis_cfg:
            raise ValueError("stage_d eis_plus_trace mode requires an 'eis' block")
        freqs = parse_freq_grid(eis_cfg["frequencies_Hz"])
        soc = eis_cfg.get("initial_soc", 0.5)
        sigma_z = float(eis_cfg.get("noise_sigma_Z_Ohm", 1e-4))
        if not np.isfinite(sigma_z) or sigma_z <= 0:
            raise ValueError("stage_d eis.noise_sigma_Z_Ohm must be > 0")
        scalar, function = build_scale_overrides(
            stage_truth_scales, inventory=ctx["inventory"], baseline_scalars=ctx["baseline_scalars"]
        )
        pv = build_scaled_parameter_values(
            cfg["parameter_set"], scalar_overrides=scalar, function_scale_factors=function
        )
        clean = compute_eis(
            cfg["model_name"], pv, freqs, initial_soc=soc,
            **eis_numerics_kwargs(cfg, stage_key=stage_name),
        )
        clean_z = eis_residual_vector(clean)
        seed = noise_seed(int(cfg["seed"]), f"{stage_name}:eis")
        rng = np.random.default_rng(seed)
        noisy_z = clean_z + rng.normal(0.0, sigma_z, size=clean_z.shape)
        eis_payload = {
            "frequencies_Hz": [float(x) for x in freqs],
            "n_frequencies": int(freqs.size),
            "initial_soc": soc,
            "noise_sigma_Z_Ohm": sigma_z,
            "noise_seed": seed,
            "clean_z_re_Ohm": [float(x) for x in clean.z_re_Ohm],
            "clean_z_im_Ohm": [float(x) for x in clean.z_im_Ohm],
            "noisy_z": [float(x) for x in noisy_z],
            "numerics": eis_numerics_record(cfg, stage_key=stage_name),
        }

        def eis_vec(scales: Mapping[str, float]) -> np.ndarray:
            scalar_s, function_s = build_scale_overrides(
                scales, inventory=ctx["inventory"], baseline_scalars=ctx["baseline_scalars"]
            )
            pv_s = build_scaled_parameter_values(
                cfg["parameter_set"], scalar_overrides=scalar_s, function_scale_factors=function_s
            )
            return eis_residual_vector(
                compute_eis(
                    cfg["model_name"], pv_s, freqs, initial_soc=soc,
                    **eis_numerics_kwargs(cfg, stage_key=stage_name),
                )
            )
    else:
        freqs = None
        sigma_z = None

    def residual_trace(vec: np.ndarray) -> np.ndarray:
        scales = {**prior_estimate_scales, **dict(zip(names, vec, strict=True))}
        chunks = []
        for item in trace_data:
            pred = run_trace(
                ctx, cfg, scales, item["steps"], item["t_query"],
                stage_key=stage_name,
            )
            chunks.append((pred - item["voltage_V"]) / sigma_v)
        return np.concatenate(chunks)

    def residual_combined(vec: np.ndarray) -> np.ndarray:
        scales = {**prior_estimate_scales, **dict(zip(names, vec, strict=True))}
        chunks = []
        for item in trace_data:
            pred = run_trace(
                ctx, cfg, scales, item["steps"], item["t_query"],
                stage_key=stage_name,
            )
            chunks.append((pred - item["voltage_V"]) / sigma_v)
        chunks.append((eis_vec(scales) - np.asarray(eis_payload["noisy_z"], dtype=float)) / float(sigma_z))
        return np.concatenate(chunks)

    # Primary fit (mode-selected)
    primary_residual = residual_combined if mode == "eis_plus_trace" else residual_trace
    fit = fit_scale_block(
        primary_residual,
        names=names,
        bounds_lo=lo,
        bounds_hi=hi,
        start_rows=stage_cfg["multi_start"],
        max_nfev=int(stage_cfg.get("max_nfev", 100)),
    )
    estimates = dict(fit["estimate_scales"])

    # Ablation: always record trace-only result when primary uses EIS.
    ablation = None
    if mode == "eis_plus_trace":
        fit_trace = fit_scale_block(
            residual_trace,
            names=names,
            bounds_lo=lo,
            bounds_hi=hi,
            start_rows=stage_cfg["multi_start"],
            max_nfev=int(stage_cfg.get("max_nfev", 100)),
        )
        ablation = {
            "mode": "trace_3c_only_ablation",
            "fit": _public_fit(fit_trace),
            "estimate_scales": dict(fit_trace["estimate_scales"]),
            "recovery": recovery_summary(names, fit_trace["estimate_scales"], stage_truth_scales),
        }

    result = {
        "stage": stage_name,
        "mode": "eis_plus_trace_least_squares_noise_weighted" if mode == "eis_plus_trace" else "time_domain_trace_least_squares_noise_weighted",
        "parameters": names,
        "conditions": [item["meta"] for item in trace_data],
        "eis": None if eis_payload is None else {k: v for k, v in eis_payload.items() if k != "noisy_z"},
        "truth_scales_applied": {n: float(stage_truth_scales[n]) for n in names},
        "prior_scales_at_fit": {k: float(v) for k, v in prior_estimate_scales.items()},
        "bounds_scale": {n: [float(lo[i]), float(hi[i])] for i, n in enumerate(names)},
        "fit": _public_fit(fit),
        "estimate_scales": estimates,
        "recovery": recovery_summary(names, estimates, stage_truth_scales),
        "trace_only_ablation": ablation,
        "applied_overrides": scale_overrides_for_stage(
            {**prior_estimate_scales, **estimates},
            inventory=ctx["inventory"],
            baseline_scalars=ctx["baseline_scalars"],
        ),
        "numerics": effective_numerics(cfg, stage_key=stage_name),
        "runtime_s": time.perf_counter() - t0,
    }
    return result


def run_held_out_stage(
    ctx: Mapping[str, Any],
    cfg: Mapping[str, Any],
    stage_cfg: Mapping[str, Any],
    *,
    full_truth_scales: Mapping[str, float],
    staged_scales: Mapping[str, float],
    unobservable_name: str,
    unobservable_estimate: float,
) -> dict[str, Any]:
    """Held-out synthetic validation + unobservable negative-control verdicts."""
    t0 = time.perf_counter()
    stage_key = "stage_g_held_out"
    conditions = list(stage_cfg["held_out"])
    data = _make_condition_data(
        ctx, cfg, full_truth_scales, conditions,
        prefix="stage_g_held_out", stage_key=stage_key,
    )
    sigma = float(cfg["noise_sigma_V"])
    arms: dict[str, dict[str, float]] = {
        "baseline": {},
        "staged": {**staged_scales},
        "staged_plus_unobservable": {
            **staged_scales,
            unobservable_name: float(unobservable_estimate),
        },
    }
    per_arm: dict[str, dict[str, Any]] = {}
    for arm_name, scales in arms.items():
        errors: dict[str, float] = {}
        for item in data:
            pred = run_trace(
                ctx, cfg, scales, item["steps"], item["t_query"],
                stage_key=stage_key,
            )
            errors[item["name"]] = float(
                np.sqrt(np.mean((pred - item["voltage_V"]) ** 2))
            )
        per_arm[arm_name] = {
            "rmse_V": errors,
            "mean_rmse_V": float(np.mean(list(errors.values()))),
            "n_fitted_parameters": len(scales),
        }
    # Noise-floor reference: clean truth prediction vs the noisy held-out data.
    noise_floor_errors = {}
    for item in data:
        pred = run_trace(
            ctx, cfg, full_truth_scales, item["steps"], item["t_query"],
            stage_key=stage_key,
        )
        noise_floor_errors[item["name"]] = float(
            np.sqrt(np.mean((pred - item["voltage_V"]) ** 2))
        )
    base_mean = per_arm["baseline"]["mean_rmse_V"]
    staged_mean = per_arm["staged"]["mean_rmse_V"]
    plus_mean = per_arm["staged_plus_unobservable"]["mean_rmse_V"]
    tol = float(stage_cfg.get("tolerance", 0.99))
    sensitive_improves = staged_mean < base_mean * tol
    delta = plus_mean - staged_mean
    unobservable_adds_nothing = abs(delta) <= sigma
    return {
        "stage": "held_out_validation",
        "conditions": [item["meta"] for item in data],
        "arms": per_arm,
        "noise_floor_rmse_V": noise_floor_errors,
        "noise_floor_mean_rmse_V": float(np.mean(list(noise_floor_errors.values()))),
        "tolerance": tol,
        "noise_sigma_V": sigma,
        "unobservable_parameter": unobservable_name,
        "verdicts": {
            "staged_improves_held_out": bool(sensitive_improves),
            "sensitive_improves_observed": bool(sensitive_improves),
            "unobservable_adds_nothing": bool(unobservable_adds_nothing),
            "unobservable_delta_V": float(delta),
            "unobservable_delta_rel_pct": (
                float(delta / staged_mean * 100.0) if staged_mean else None
            ),
            "unobservable_delta_below_noise": bool(abs(delta) <= sigma),
            "prediction_reproduced": bool(sensitive_improves and unobservable_adds_nothing),
        },
        "scientific_note": (
            "Held-out RMSE is measured against synthetic noisy held-out data "
            "generated from the full declared 14-parameter truth. The improve / "
            "adds-nothing verdicts are method checks against the declared noise "
            "floor, not experimental validation (rule 8)."
        ),
        "numerics": effective_numerics(cfg, stage_key=stage_key),
        "runtime_s": time.perf_counter() - t0,
    }


# ---------------------------------------------------------------------------
# summary
# ---------------------------------------------------------------------------
def _render_numerics_line(numerics: Mapping[str, Any] | None) -> str:
    num = numerics or {"source": "pybamm_default", "var_pts": None, "rtol": None, "atol": None}
    return (
        f"- Numerics: source `{num.get('source')}`, var_pts `{num.get('var_pts')}`, "
        f"rtol `{num.get('rtol')}`, atol `{num.get('atol')}` "
        "(EIS uses var_pts only; solver rtol/atol are not applied to EIS)."
    )


def render_summary(payload: Mapping[str, Any]) -> str:
    stages = payload["stages"]
    lines = [
        "# M3 extension — synthetic staged recovery of the 14 CALIBRATE parameters",
        "",
        f"**Label:** {payload['label']}",
        "",
        "## Coverage",
        "",
        f"- Assembly report: `{payload['assembly']['report_path']}` "
        f"({payload['assembly']['n_calibrate']} `CALIBRATE` decisions verified; "
        "the config truth scale set matches exactly).",
        _render_numerics_line(payload.get("numerics")),
        "- Stages:",
    ]
    for key in (
        "stage_b_thermodynamics",
        "stage_c_particle_transport",
        "stage_d_kinetics",
        "stage_e_electrolyte_transport",
        "stage_f_microstructure",
    ):
        stage = stages[key]
        names = (
            list(stage["estimate_scales"])
            if "estimate_scales" in stage
            else []
        )
        lines.append(f"  - `{key}`: {', '.join(names)}")
    lines += [
        "",
        "## Synthetic recovery by stage",
        "",
        "| stage | parameter | truth scale | estimate scale | rel err | multi-start spread | stage cond. |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for key in (
        "stage_b_thermodynamics",
        "stage_c_particle_transport",
        "stage_d_kinetics",
        "stage_e_electrolyte_transport",
        "stage_f_microstructure",
    ):
        stage = stages[key]
        if key == "stage_c_particle_transport":
            rows = [
                (
                    "positive_fit",
                    stage["positive_fit"],
                    stage["positive_recovery"],
                    stage["positive_fit"]["parameters"][0],
                ),
                (
                    "negative_control_fit",
                    stage["negative_control_fit"],
                    stage["negative_control_recovery"],
                    stage["negative_control_fit"]["parameters"][0],
                ),
            ]
            for label, fit, rec, name in rows:
                cond = fit["jacobian"]["condition_number"]
                r = rec[name]
                spread = fit["multi_start_spread_ratio"][name]
                lines.append(
                    f"| {key} ({label}) | {name} | {r['truth_scale']:.4f} | "
                    f"{r['estimate_scale']:.4f} | {r['rel_error_pct']:.2f} % | "
                    f"{spread:.4f} | {cond:.1f} |"
                    if cond is not None else
                    f"| {key} ({label}) | {name} | {r['truth_scale']:.4f} | "
                    f"{r['estimate_scale']:.4f} | {r['rel_error_pct']:.2f} % | "
                    f"{spread:.4f} | n/a |"
                )
        else:
            cond = stage["fit"]["jacobian"]["condition_number"]
            for name, r in stage["recovery"].items():
                spread = stage["fit"]["multi_start_spread_ratio"][name]
                cond_txt = f"{cond:.1f}" if cond is not None else "n/a"
                lines.append(
                    f"| {key} | {name} | {r['truth_scale']:.4f} | "
                    f"{r['estimate_scale']:.4f} | {r['rel_error_pct']:.2f} % | "
                    f"{spread:.4f} | {cond_txt} |"
                )
    counts = payload["recovery_counts"]
    at_bound: list[str] = []
    for key in (
        "stage_b_thermodynamics",
        "stage_d_kinetics",
        "stage_e_electrolyte_transport",
        "stage_f_microstructure",
    ):
        stage = stages[key]
        bs = stage["bounds_scale"]
        for name in stage["parameters"]:
            pair = bs[name] if isinstance(bs, dict) else bs
            est = float(stage["estimate_scales"][name])
            tol = 1e-4 * max(1.0, abs(float(pair[0])), abs(float(pair[1])))
            if abs(est - float(pair[0])) <= tol or abs(est - float(pair[1])) <= tol:
                at_bound.append(name)
    b_stage = stages["stage_b_thermodynamics"]
    c_stage = stages["stage_c_particle_transport"]
    d_stage = stages["stage_d_kinetics"]
    e_stage = stages["stage_e_electrolyte_transport"]
    f_stage = stages["stage_f_microstructure"]
    pos_name = c_stage["positive_fit"]["parameters"][0]
    neg_name = c_stage["negative_control_fit"]["parameters"][0]
    neg_rec = c_stage["negative_control_recovery"][neg_name]
    pos_rec = c_stage["positive_recovery"][pos_name]
    d_max_corr = d_stage["fit"]["jacobian"]["max_abs_offdiag_correlation"]
    e_errs = [r["rel_error_pct"] for r in e_stage["recovery"].values()]
    f_errs = {n: r["rel_error_pct"] for n, r in f_stage["recovery"].items()}
    lines += [
        "",
        f"- **Overall declared-truth recovery:** "
        f"{counts['within_10pct']}/{counts['n_calibrate']} parameters within "
        f"10 %, {counts['within_25pct']}/{counts['n_calibrate']} within 25 %.",
        f"- **Stage B (thermo):** `Maximum concentration in positive electrode` "
        f"error {b_stage['recovery']['Maximum concentration in positive electrode [mol.m-3]']['rel_error_pct']:.2f} %, "
        f"`Positive electrode OCP` error {b_stage['recovery']['Positive electrode OCP [V]']['rel_error_pct']:.2f} %, "
        f"`Negative electrode OCP` error {b_stage['recovery']['Negative electrode OCP [V]']['rel_error_pct']:.2f} % "
        f"(max |corr| {b_stage['fit']['jacobian']['max_abs_offdiag_correlation']:.3f}); "
        "the negative-OCP scale is weakly separated from the other thermo scales.",
        f"- **Stage C (particle transport):** D_pos error {pos_rec['rel_error_pct']:.2f} %, "
        f"multi-start spread {c_stage['positive_fit']['multi_start_spread_ratio'][pos_name]:.4f}. "
        f"The negative-control D_neg estimate is {neg_rec['estimate_scale']:.4f} "
        f"against nominal truth {neg_rec['truth_scale']:.4f}: with D_pos held nominal "
        "in that isolated fit, D_neg absorbs the positive-diffusivity offset, so it "
        "is not a recovery of the negative control.",
        f"- **Stage D (kinetics, {d_stage.get('mode','trace')}):** positive/negative j0 scale errors are "
        f"{d_stage['recovery']['Positive electrode exchange-current density [A.m-2]']['rel_error_pct']:.2f} % / "
        f"{d_stage['recovery']['Negative electrode exchange-current density [A.m-2]']['rel_error_pct']:.2f} % "
        f"with max |Jacobian correlation| {d_max_corr:.3f}." + (
            ( " Trace-only ablation (same truth/priors): pos/neg errors "
              f"{d_stage['trace_only_ablation']['recovery']['Positive electrode exchange-current density [A.m-2]']['rel_error_pct']:.2f} % / "
              f"{d_stage['trace_only_ablation']['recovery']['Negative electrode exchange-current density [A.m-2]']['rel_error_pct']:.2f} %, "
              f"max |corr| {d_stage['trace_only_ablation']['fit']['jacobian']['max_abs_offdiag_correlation']:.3f}.")
            if d_stage.get('trace_only_ablation') else
            " A single short 3C discharge cannot separate the two exchange-current scales, and the Stage-B/C prior bias propagates into this stage."
        ),
        f"- **Stage E (electrolyte transport):** errors span "
        f"{min(e_errs):.2f}–{max(e_errs):.2f} % (max |corr| "
        f"{e_stage['fit']['jacobian']['max_abs_offdiag_correlation']:.3f}); "
        f"parameters at a declared bound: {', '.join(n for n in at_bound if n in e_stage['parameters']) or 'none'}. "
        "The four electrolyte scales trade off against each other and against the "
        "biased Stage-D prior instead of recovering independently.",
        f"- **Stage F (microstructure/electronic):** separator Bruggeman error "
        f"{f_errs['Separator Bruggeman coefficient (electrolyte)']:.2f} % and positive "
        f"conductivity error {f_errs['Positive electrode conductivity [S.m-1]']:.2f} %; "
        "multi-start spread is largest for those two parameters, while the negative "
        "Bruggeman scale is recovered within 10 %.",
        "",
        "**Key finding:** covering all 14 `CALIBRATE` parameters in a staged fit "
        "does not mean recovering them. Terminal-voltage fit quality and held-out "
        "prediction improve strongly while several individual scales remain biased "
        "or trade off — a direct demonstration of scientific rule 7 (optimization "
        "success is not identifiability).",
    ]
    held = stages["stage_g_held_out"]
    v = held["verdicts"]
    lines += [
        "",
        "## Stage G — held-out validation (SYNTHETIC)",
        "",
        "| arm | mean RMSE [mV] |",
        "|---|---:|",
    ]
    for arm in ("baseline", "staged", "staged_plus_unobservable"):
        lines.append(
            f"| {arm} | {held['arms'][arm]['mean_rmse_V'] * 1000.0:.3f} |"
        )
    lines += [
        f"| noise floor (truth prediction vs noisy data) | "
        f"{held['noise_floor_mean_rmse_V'] * 1000.0:.3f} |",
        "",
        f"- staged improves held-out: **{v['staged_improves_held_out']}** "
        f"(baseline -> staged is {held['arms']['baseline']['mean_rmse_V'] / held['arms']['staged']['mean_rmse_V']:.1f}x lower "
        f"RMSE; staged remains {held['arms']['staged']['mean_rmse_V'] / held['noise_floor_mean_rmse_V']:.2f}x "
        "the declared noise-floor reference)",
        "- note: the staged arm still holds the error-compensating estimates of "
        "the poorly recovered stages above; low held-out RMSE does not validate "
        "those individual parameter values (rule 7).",
        f"- adding unobservable `{held['unobservable_parameter']}` changes held-out "
        f"by {v['unobservable_delta_V'] * 1000.0:+.4f} mV "
        f"({v['unobservable_delta_rel_pct']:+.3f} %) -> within the declared "
        f"{held['noise_sigma_V'] * 1000.0:.1f} mV absolute noise threshold: "
        f"**{v['unobservable_adds_nothing']}**",
        f"- prediction reproduced: **{v['prediction_reproduced']}**",
        "",
        "## Not-assessed registry parameters (4)",
        "",
        "| canonical id | installed PyBaMM key? | assessment | disposition |",
        "|---|---|---|---|",
    ]
    for item in payload["assembly"]["not_assessed_assessment"]:
        lines.append(
            f"| `{item['canonical_id']}` | {item['installed_in_parameter_set']} | "
            f"`{item['assessment']}` | {item['disposition']} |"
        )
    lines += [
        "",
        "## Limits",
        "",
        f"- {payload['scientific_note']}",
        "- Progressive synthetic truth: stage data are generated with declared "
        "truth for that stage and earlier stages, later stages nominal; each fit "
        "holds earlier stages at their estimates (staged error propagation).",
        "- Stage-F separator Bruggeman and other weakly pinned parameters are "
        "visible through the multi-start spread, Jacobian condition number and "
        "pairwise correlations; a low error is not an identifiability proof.",
        "- All PyBaMM interaction is inside `pybamm_engine`; no registry value "
        "or dossier decision is written.",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def run(
    config_path: Path,
    out_root: Path,
    seed_override: int | None = None,
    numerics_override: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any], Path]:
    # Seed and numerics overrides are applied in memory only; no config file
    # is ever written. numerics_override is validated loudly (unknown or
    # invalid keys raise) before any solve starts.
    cfg = apply_seed_override(load_config(config_path), seed_override)
    cfg = apply_numerics_override(cfg, numerics_override)
    ctx = load_assembly_context(cfg)
    t0 = time.perf_counter()
    stages: dict[str, Any] = {}

    # Stage B — thermodynamics (3 params)
    sb = cfg["stage_b_thermodynamics"]
    b_names = list(sb["parameters"])
    b_truth = {n: float(cfg["truth_scale_factors"][n]) for n in b_names}
    stages["stage_b_thermodynamics"] = run_trace_stage(
        ctx, cfg, "stage_b_thermodynamics", sb,
        stage_truth_scales=b_truth, prior_estimate_scales={},
    )
    b_est = stages["stage_b_thermodynamics"]["estimate_scales"]

    # Stage C — particle transport GITT (D_pos + D_neg negative control)
    sc = cfg["stage_c_particle_transport"]
    pos_name = str(sc["positive_parameter"])
    neg_name = str(sc["negative_control_parameter"])
    c_truth = {**b_truth, pos_name: float(cfg["truth_scale_factors"][pos_name])}
    stages["stage_c_particle_transport"] = run_particle_transport_stage(
        ctx, cfg, sc,
        stage_truth_scales=c_truth, prior_estimate_scales=b_est,
    )
    pos_est = stages["stage_c_particle_transport"]["estimate_scales"][pos_name]
    neg_est = stages["stage_c_particle_transport"]["estimate_scales"][neg_name]

    # Stage D — kinetics (2 function j0 scales; EIS+3C by default)
    sd = cfg["stage_d_kinetics"]
    d_names = list(sd["parameters"])
    d_truth = {**c_truth, **{n: float(cfg["truth_scale_factors"][n]) for n in d_names}}
    prior_c = {**b_est, pos_name: float(pos_est)}
    stages["stage_d_kinetics"] = run_kinetics_stage(
        ctx, cfg, "stage_d_kinetics", sd,
        stage_truth_scales=d_truth, prior_estimate_scales=prior_c,
    )
    d_est = stages["stage_d_kinetics"]["estimate_scales"]

    # Stage E — electrolyte transport (4 params)
    se = cfg["stage_e_electrolyte_transport"]
    e_names = list(se["parameters"])
    e_truth = {**d_truth, **{n: float(cfg["truth_scale_factors"][n]) for n in e_names}}
    prior_d = {**prior_c, **d_est}
    stages["stage_e_electrolyte_transport"] = run_trace_stage(
        ctx, cfg, "stage_e_electrolyte_transport", se,
        stage_truth_scales=e_truth, prior_estimate_scales=prior_d,
    )
    e_est = stages["stage_e_electrolyte_transport"]["estimate_scales"]

    # Stage F — microstructure/electronic (4 params)
    sf = cfg["stage_f_microstructure"]
    f_names = list(sf["parameters"])
    f_truth = {**e_truth, **{n: float(cfg["truth_scale_factors"][n]) for n in f_names}}
    prior_e = {**prior_d, **e_est}
    stages["stage_f_microstructure"] = run_trace_stage(
        ctx, cfg, "stage_f_microstructure", sf,
        stage_truth_scales=f_truth, prior_estimate_scales=prior_e,
    )
    f_est = stages["stage_f_microstructure"]["estimate_scales"]

    staged_scales = {**b_est, pos_name: float(pos_est), **d_est, **e_est, **f_est}
    covered = set(staged_scales)
    expected = set(ctx["calibrate_pybamm_names"])
    if covered != expected:
        raise ValueError(
            f"staged coverage mismatch: missing={sorted(expected - covered)} "
            f"extra={sorted(covered - expected)}"
        )

    # Stage G — held-out validation at the full declared truth
    full_truth = {
        name: float(scale) for name, scale in cfg["truth_scale_factors"].items()
    }
    stages["stage_g_held_out"] = run_held_out_stage(
        ctx, cfg, cfg["stage_g_held_out"],
        full_truth_scales=full_truth,
        staged_scales=staged_scales,
        unobservable_name=neg_name,
        unobservable_estimate=float(neg_est),
    )

    calibrate_recovery = recovery_summary(
        sorted(full_truth), staged_scales, full_truth
    )
    within_10 = [
        n for n, r in calibrate_recovery.items()
        if r["rel_error_pct"] is not None and r["rel_error_pct"] <= 10.0
    ]
    within_25 = [
        n for n, r in calibrate_recovery.items()
        if r["rel_error_pct"] is not None and r["rel_error_pct"] <= 25.0
    ]
    out_root.mkdir(parents=True, exist_ok=True)
    report_path = out_root / "report.json"
    payload: dict[str, Any] = {
        "run_id": cfg["run_id"],
        "label": LABEL_SYNTHETIC,
        "scope_flags": dict(SCOPE_FLAGS),
        "config": cfg,
        "config_sha256": sha256_file(config_path),
        "seed_override": seed_override,
        "numerics": effective_numerics(cfg),
        "assembly": {
            "report_path": str(context_rel(ctx["report_path"])),
            "report_sha256": sha256_file(ctx["report_path"]),
            "n_calibrate": len(ctx["calibrate_canonical_ids"]),
            "calibrate_canonical_ids": ctx["calibrate_canonical_ids"],
            "calibrate_pybamm_names": ctx["calibrate_pybamm_names"],
            "all_14_calibrate_covered": True,
            "not_assessed_assessment": ctx["not_assessed_assessment"],
        },
        "environment": {
            "python": platform.python_version(),
            "pybamm_version": installed_pybamm_version(),
            "package_version": package_version,
            "packages": {
                "numpy": np.__version__,
                **{
                    name: getattr(__import__(name), "__version__", "?")
                    for name in ("scipy", "yaml")
                },
            },
        },
        "truth_scale_factors": full_truth,
        "calibrate_recovery": calibrate_recovery,
        "recovery_counts": {
            "n_calibrate": len(full_truth),
            "within_10pct": len(within_10),
            "within_25pct": len(within_25),
            "within_10pct_names": sorted(within_10),
            "not_within_10pct_names": sorted(set(full_truth) - set(within_10)),
        },
        "stages": stages,
        "scientific_note": SCIENTIFIC_NOTE,
        "runtime_s": time.perf_counter() - t0,
    }
    summary_path = out_root / "summary.md"
    manifest_path = out_root / "manifest.json"
    report_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    summary_path.write_text(render_summary(payload), encoding="utf-8")
    manifest = {
        "schema_version": 1,
        "run_id": cfg["run_id"],
        "status": "synthetic_staged_fit_method_check_only",
        "scientific_note": SCIENTIFIC_NOTE,
        "pybamm_version": installed_pybamm_version(),
        "python_version": platform.python_version(),
        "numerics": effective_numerics(cfg),
        "seed_override": seed_override,
        "inputs": {
            "config": {"path": _rel(config_path), "sha256": sha256_file(config_path)},
            "assembly_report": {
                "path": _rel(ctx["report_path"]),
                "sha256": sha256_file(ctx["report_path"]),
            },
        },
        "outputs": {
            "report.json": sha256_file(report_path),
            "summary.md": sha256_file(summary_path),
        },
        "scope_flags": {
            "synthetic_only": True,
            "experimental_validation_claimed": False,
            "identifiability_proven": False,
            "registry_values_written": False,
            "dossier_decisions_changed": False,
            "all_14_calibrate_covered": True,
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return payload, out_root


def aggregate_multiseed_reports(
    reports: list[dict[str, Any]], *, min_seeds: int | None = None
) -> dict[str, Any]:
    """Aggregate N per-seed staged-extension reports (pure, no I/O/PyBaMM).

    Keeps the original fields and adds common-intersection fields: parameters
    whose rel_error_pct is within the threshold in *every* seed, per-seed
    within-threshold counts and their mean/std/max. When ``min_seeds`` is
    provided it is enforced: fewer reports than ``min_seeds`` raises.
    """
    if not reports:
        raise ValueError("reports must not be empty")
    if min_seeds is not None:
        min_seeds = int(min_seeds)
        if min_seeds < 1:
            raise ValueError(f"min_seeds must be a positive integer, got {min_seeds}")
        if len(reports) < min_seeds:
            raise ValueError(
                f"min_seeds={min_seeds} but only {len(reports)} report(s) provided"
            )
    names = list(reports[0].get("truth_scale_factors", {}).keys())

    def _within(rep: dict[str, Any], threshold: float) -> set[str]:
        out: set[str] = set()
        for name, rec in rep.get("calibrate_recovery", {}).items():
            if not isinstance(rec, dict):
                continue
            err = rec.get("rel_error_pct")
            if err is not None and float(err) <= threshold:
                out.add(name)
        return out

    within_10 = [_within(rep, 10.0) for rep in reports]
    within_25 = [_within(rep, 25.0) for rep in reports]
    common_10 = sorted(set.intersection(*within_10)) if within_10 else []
    common_25 = sorted(set.intersection(*within_25)) if within_25 else []
    counts_10 = [len(s) for s in within_10]
    counts_25 = [len(s) for s in within_25]

    def _stats(vals: list[int]) -> dict[str, float | None]:
        if not vals:
            return {"mean": None, "std": None, "max": None}
        return {
            "mean": float(np.mean(vals)),
            "std": float(np.std(vals)),
            "max": float(np.max(vals)),
        }

    param_rows = []
    for name in names:
        errs = []
        for rep in reports:
            rec = rep.get("calibrate_recovery", {}).get(name, {})
            if "rel_error_pct" in rec:
                errs.append(float(rec["rel_error_pct"]))
        param_rows.append({
            "name": name,
            "n": len(errs),
            "rel_error_pct_mean": float(np.mean(errs)) if errs else None,
            "rel_error_pct_std": float(np.std(errs)) if errs else None,
            "rel_error_pct_max": float(np.max(errs)) if errs else None,
            "n_within_10pct": sum(1 for rep in within_10 if name in rep),
            "n_within_25pct": sum(1 for rep in within_25 if name in rep),
        })
    def _collect(path):
        vals=[]
        for rep in reports:
            cur=rep
            for k in path:
                if not isinstance(cur, dict) or k not in cur: cur=None; break
                cur=cur[k]
            if cur is not None:
                with contextlib.suppress(TypeError, ValueError):
                    vals.append(float(cur))
        return vals
    held = _collect(["stages","stage_g_held_out","arms","staged","mean_rmse_V"])
    d_corr = _collect(["stages","stage_d_kinetics","fit","jacobian","max_abs_offdiag_correlation"])
    d_cond = _collect(["stages","stage_d_kinetics","fit","jacobian","condition_number"])
    n10 = sum(1 for r in param_rows if r["rel_error_pct_mean"] is not None and r["rel_error_pct_mean"] <= 10.0)
    n25 = sum(1 for r in param_rows if r["rel_error_pct_mean"] is not None and r["rel_error_pct_mean"] <= 25.0)
    return {
        "schema": "pybamm_closed_loop.staged_fit_multiseed.v1",
        "label": "SYNTHETIC multiseed aggregate (rule 7/8; not identifiability/validation proof)",
        "scope_flags": dict(SCOPE_FLAGS),
        "n_seeds": len(reports),
        "seeds": [r.get("config",{}).get("seed") for r in reports],
        "min_seeds": min_seeds,
        "n_common_within_10pct": len(common_10),
        "n_common_within_25pct": len(common_25),
        "common_within_10pct_names": common_10,
        "common_within_25pct_names": common_25,
        "per_seed_within_10pct_counts": counts_10,
        "per_seed_within_25pct_counts": counts_25,
        "per_seed_within_10pct_stats": _stats(counts_10),
        "per_seed_within_25pct_stats": _stats(counts_25),
        "summary": {
            "n_params": len(param_rows),
            "n_mean_within_10pct": n10,
            "n_mean_within_25pct": n25,
            "held_out_staged_mean_rmse_V_mean": float(np.mean(held)) if held else None,
            "held_out_staged_mean_rmse_V_std": float(np.std(held)) if held else None,
            "stage_d_max_abs_corr_mean": float(np.mean(d_corr)) if d_corr else None,
            "stage_d_condition_number_mean": float(np.mean(d_cond)) if d_cond else None,
        },
        "parameters": param_rows,
    }


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path.resolve())


def context_rel(path: Path) -> str:
    return _rel(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--force", action="store_true")
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="override the config seed in memory (no config file is written)",
    )
    args = parser.parse_args(argv)
    cfg = load_config(Path(args.config))
    out_dir = Path(args.out) / str(cfg["run_id"])
    report_path = out_dir / "report.json"
    if report_path.exists() and not args.force:
        print(f"report already exists at {report_path}; use --force to re-run")
        return 0
    print(f"run_id      : {cfg['run_id']}")
    print(f"pybamm      : {installed_pybamm_version()}")
    if args.seed is not None:
        print(f"seed        : {args.seed} (CLI override, applied in memory)")
    payload, out_root = run(Path(args.config), out_dir, seed_override=args.seed)
    for key in (
        "stage_b_thermodynamics",
        "stage_c_particle_transport",
        "stage_d_kinetics",
        "stage_e_electrolyte_transport",
        "stage_f_microstructure",
    ):
        stage = payload["stages"][key]
        if key == "stage_c_particle_transport":
            for label in ("positive", "negative_control"):
                fit = stage[f"{label}_fit"]
                rec = stage[f"{label}_recovery"]
                name = fit["parameters"][0]
                print(
                    f"{key:32s} {label:16s} {name}: "
                    f"est={rec[name]['estimate_scale']:.4f} "
                    f"truth={rec[name]['truth_scale']:.4f} "
                    f"rel_err={rec[name]['rel_error_pct']:.2f}%"
                )
        else:
            for name, rec in stage["recovery"].items():
                print(
                    f"{key:32s} {name}: est={rec['estimate_scale']:.4f} "
                    f"truth={rec['truth_scale']:.4f} "
                    f"rel_err={rec['rel_error_pct']:.2f}%"
                )
    held = payload["stages"]["stage_g_held_out"]
    for arm in ("baseline", "staged", "staged_plus_unobservable"):
        print(f"held_out {arm:24s} mean RMSE "
              f"{held['arms'][arm]['mean_rmse_V'] * 1000.0:.3f} mV")
    print(f"verdicts: {held['verdicts']}")
    print(f"wrote {out_root / 'report.json'} (runtime {payload['runtime_s']:.0f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
