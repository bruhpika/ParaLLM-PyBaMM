#!/usr/bin/env python
"""Forward-only mesh/solver convergence gate for the staged-extension designs.

    .venv/bin/python benchmarks/sensitivity/protocol_convergence.py \
        --config configs/p2/protocol_convergence.yaml --out results/sensitivity

Unlike the older screen check (convergence_check.py, 0.5C/1C/2C + GITT), this
gate covers the EXACT protocols of configs/p2/staged_fit_extension.yaml:
Stage-B C/20 thermodynamics, Stage-C GITT, Stage-D 3C kinetics + EIS,
Stage-E/F 0.5C/1C/2C multi-rate traces and Stage-G held-out traces.

Forward-only: clean deterministic observables are solved at every declared
mesh/solver level and compared against the declared reference level. There is
no fitting and no noise generation (the seed and noise floors are provenance
metadata; no RNG is consumed). Verdicts per condition/level are pass / weak /
fail against thresholds declared a priori in the config.

The gate level is the optional top-level config key ``gate_level``; it
defaults to ``mesh_60`` when absent (so the original T1 config
configs/p2/protocol_convergence.yaml and its committed artifact stay
reproducible) and, when declared explicitly, must name one of the declared
levels or loading fails loudly. Generic gate keys: ``gate_converged`` is
true only when every condition passes at the declared gate level, and
``gate_verdict`` is ``UNRESOLVED_MESH_NOT_CONVERGED`` when the gate does not
converge and ``MESH_CONVERGED`` when it does — except that the legacy string
``MESH_60_CONVERGED`` is retained when the gate level is ``mesh_60`` so the
committed T1 verdict string is unchanged. The legacy key
``mesh_60_converged`` is kept for backward compatibility: it equals
``gate_converged`` if and only if the gate level is ``mesh_60``, and is
``None`` (JSON ``null``) when any other gate level is declared, i.e. the
``mesh_60`` gate was not assessed. EIS is compared MESH-ONLY:
``EISSimulation.solve`` in the pinned PyBaMM 26.8.0.0 accepts no rtol/atol,
so ``solver_tolerance_assessed`` is recorded as false.

This is not parameter fitting, not an identifiability proof (rule 7) and not
experimental validation (rule 8); no registry value or dossier decision is
written (rule 10). All PyBaMM calls go through pybamm_engine
(``run_voltage_trace``, ``run_gitt_d``, ``compute_eis`` — which wraps
``extract_eis_arrays`` — and ``gitt_relaxation_summary``).
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import platform
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from pybamm_closed_loop.calibration.kinetics import parse_freq_grid  # noqa: E402
from pybamm_closed_loop.calibration.staged import parse_t_query  # noqa: E402
from pybamm_closed_loop.pybamm_engine.engine import (  # noqa: E402
    installed_pybamm_version,
)
from pybamm_closed_loop.pybamm_engine.observables import (  # noqa: E402
    compute_eis,
    gitt_relaxation_summary,
    run_gitt_d,
)
from pybamm_closed_loop.pybamm_engine.sensitivity_runs import (  # noqa: E402
    build_scaled_parameter_values,
    run_voltage_trace,
)

LABEL_SYNTHETIC = (
    "SYNTHETIC — forward-only mesh/solver convergence gate on the exact "
    "staged-extension protocols; model-generated clean observables with no "
    "noise and no fit; not experimental validation (scientific rules 7 and 8)"
)
SCIENTIFIC_NOTE = (
    "Forward-only numerical convergence gate: agreement between mesh/solver "
    "levels on the declared synthetic protocols does not prove parameter "
    "identifiability (rule 7) and is not experimental validation (rule 8). "
    "No parameter is fitted, no noise is generated, no parameter value is "
    "written and no dossier decision is changed (rule 10)."
)
SCOPE_FLAG_KEYS = (
    "synthetic_only",
    "experimental_validation_claimed",
    "identifiability_proven",
    "registry_values_written",
    "dossier_decisions_changed",
)

# Default gate level used when the config does not declare ``gate_level``;
# kept as "mesh_60" so the committed T1 config (and its artifact) remains
# reproducible. An explicitly declared ``gate_level`` must name one of the
# declared levels (validated in load_config and again in build_verdicts); the
# *default* is deliberately NOT validated against the level list so that a
# config without the legacy gate level still loads and honestly reports
# gate_level_present=false / UNRESOLVED_MESH_NOT_CONVERGED.
DEFAULT_GATE_LEVEL = "mesh_60"

EIS_SOLVER_NOTE = (
    "EISSimulation.solve in the pinned PyBaMM 26.8.0.0 accepts no rtol/atol; "
    "the EIS condition is therefore compared MESH-ONLY across levels and "
    "solver_tolerance_assessed is false."
)

THRESHOLD_KEYS = (
    "trace_rmse_mV",
    "trace_max_abs_mV",
    "gitt_feature_rmse_mV",
    "gitt_feature_max_abs_mV",
    "eis_rmse_Ohm",
    "eis_max_abs_Ohm",
)

# Which metrics of a condition kind are checked against which declared
# thresholds (GITT checks both the interpolated voltage trace and the
# end-of-rest relaxation features; EIS checks the complex impedance).
KIND_THRESHOLD_PAIRS: dict[str, tuple[tuple[str, str], ...]] = {
    "trace": (
        ("rmse_mV", "trace_rmse_mV"),
        ("max_abs_mV", "trace_max_abs_mV"),
    ),
    "gitt": (
        ("rmse_mV", "trace_rmse_mV"),
        ("max_abs_mV", "trace_max_abs_mV"),
        ("feature_rmse_mV", "gitt_feature_rmse_mV"),
        ("feature_max_abs_mV", "gitt_feature_max_abs_mV"),
    ),
    "eis": (
        ("rmse_Ohm", "eis_rmse_Ohm"),
        ("max_abs_Ohm", "eis_max_abs_Ohm"),
    ),
}

REQUIRED_KEYS = (
    "run_id",
    "description",
    "model_name",
    "parameter_set",
    "source_staged_config",
    "seed",
    "noise_sigma_V",
    "noise_sigma_Z_Ohm",
    "reference_level",
    "weak_multiplier",
    "thresholds",
    "levels",
    "conditions",
)

_TEMP_DIR_NAMES = frozenset({"tmp", "temp", ".tmp", ".temp", "tempfile"})


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_config_path(raw: str | Path, *, repo_root: Path = REPO_ROOT) -> Path:
    """Resolve ``raw`` and fail fast unless it is a committed in-repo config.

    Refuses any path outside the repository and any path inside a system or
    in-repo temp directory, so a transient throwaway config can never be
    mistaken for the committed gate configuration.
    """
    repo = repo_root.resolve()
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    path = path.resolve()
    if not path.is_relative_to(repo):
        raise ValueError(f"config path {path} is outside the repository {repo}")
    system_tmp = Path(tempfile.gettempdir()).resolve()
    if not repo.is_relative_to(system_tmp) and path.is_relative_to(system_tmp):
        raise ValueError(
            f"config path {path} is inside the system temp directory {system_tmp}"
        )
    for part in path.relative_to(repo).parts:
        if part.lower() in _TEMP_DIR_NAMES:
            raise ValueError(
                f"config path {path} is inside a temp directory ({part!r})"
            )
    if not path.is_file():
        raise FileNotFoundError(f"config file not found: {path}")
    return path


def _rel(path: Path) -> str:
    return str(path.resolve().relative_to(REPO_ROOT.resolve()))


def load_config(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"config {path} is not a mapping")
    for key in REQUIRED_KEYS:
        if key not in raw:
            raise ValueError(f"config {path} missing required key {key!r}")

    thresholds = raw["thresholds"]
    if not isinstance(thresholds, dict):
        raise ValueError("thresholds must be a mapping")
    for key in THRESHOLD_KEYS:
        if key not in thresholds:
            raise ValueError(f"thresholds missing required key {key!r}")
        value = float(thresholds[key])
        if not math.isfinite(value) or value <= 0.0:
            raise ValueError(f"thresholds[{key!r}] must be positive and finite")

    weak = float(raw["weak_multiplier"])
    if not math.isfinite(weak) or weak < 1.0:
        raise ValueError("weak_multiplier must be >= 1 and finite")
    if int(raw["seed"]) != raw["seed"]:
        raise ValueError("seed must be an integer")
    if float(raw["noise_sigma_V"]) < 0.0 or float(raw["noise_sigma_Z_Ohm"]) < 0.0:
        raise ValueError("noise floors must be >= 0")

    levels = raw["levels"]
    if not levels:
        raise ValueError("levels must not be empty")
    names = [str(level.get("name")) for level in levels]
    if len(set(names)) != len(names):
        raise ValueError("level names must be unique")
    if str(raw["reference_level"]) not in names:
        raise ValueError(
            f"reference_level {raw['reference_level']!r} not in levels {names}"
        )
    # Optional top-level gate_level: strict when declared (must name a level),
    # defaulted to DEFAULT_GATE_LEVEL when absent or null.
    if raw.get("gate_level") is not None and str(raw["gate_level"]) not in names:
        raise ValueError(f"gate_level {raw['gate_level']!r} not in levels {names}")
    for level in levels:
        var_pts = level.get("var_pts")
        if var_pts is None:
            continue
        if not isinstance(var_pts, dict) or not var_pts:
            raise ValueError(
                f"level {level.get('name')!r}: var_pts must be null or a mapping"
            )
        for key, value in var_pts.items():
            if int(value) != value or int(value) < 1:
                raise ValueError(
                    f"level {level.get('name')!r}: var_pts[{key!r}] "
                    "must be a positive integer"
                )

    conditions = raw["conditions"]
    if not conditions:
        raise ValueError("conditions must not be empty")
    cond_names = [str(condition.get("name")) for condition in conditions]
    if None in cond_names or len(set(cond_names)) != len(cond_names):
        raise ValueError("conditions need unique names")
    for condition in conditions:
        name = condition.get("name")
        kind = str(condition.get("kind", "trace"))
        if kind not in KIND_THRESHOLD_PAIRS:
            raise ValueError(f"condition {name!r}: unsupported kind {kind!r}")
        if kind == "trace":
            if "steps" not in condition or "t_query" not in condition:
                raise ValueError(f"trace condition {name!r} needs steps and t_query")
            if not condition["steps"]:
                raise ValueError(f"trace condition {name!r}: steps must not be empty")
            parse_t_query(condition["t_query"])  # validates [start, stop, n]
        elif kind == "gitt":
            for key in (
                "current_A",
                "pulse_duration_s",
                "rest_duration_s",
                "n_pulses",
                "period_s",
                "initial_soc",
            ):
                if key not in condition:
                    raise ValueError(f"gitt condition {name!r} missing {key!r}")
            if float(condition["current_A"]) <= 0.0:
                raise ValueError(f"gitt condition {name!r}: current_A must be > 0")
            if int(condition["n_pulses"]) < 1:
                raise ValueError(f"gitt condition {name!r}: n_pulses must be >= 1")
        else:  # eis
            for key in ("frequencies_Hz", "initial_soc"):
                if key not in condition:
                    raise ValueError(f"eis condition {name!r} missing {key!r}")
            parse_freq_grid(condition["frequencies_Hz"])  # validates [f_min, f_max, n]
    return raw


def level_kwargs(level: dict[str, Any]) -> dict[str, Any]:
    return {
        "var_pts": level.get("var_pts"),
        "rtol": level.get("rtol"),
        "atol": level.get("atol"),
    }


def reference_level(cfg: dict[str, Any]) -> dict[str, Any]:
    for level in cfg["levels"]:
        if str(level["name"]) == str(cfg["reference_level"]):
            return level
    raise ValueError("reference level missing")


def gate_level_of(cfg: dict[str, Any]) -> str:
    """Declared gate level (``DEFAULT_GATE_LEVEL`` = ``mesh_60`` if absent).

    An explicit value must name one of the declared levels; that strict check
    lives in ``load_config`` (fail fast when the config is read) and in
    ``build_verdicts`` (fail loudly even for hand-built configs). The default
    is not checked here because it may legitimately be missing from ``levels``
    (e.g. the integration smoke config), which is reported honestly as
    ``gate_level_present=false``.
    """
    raw = cfg.get("gate_level")
    return DEFAULT_GATE_LEVEL if raw is None else str(raw)


def classify_metrics(
    metrics: dict[str, float] | None,
    kind: str,
    thresholds: dict[str, Any],
    weak_multiplier: float,
) -> str:
    """Classify one condition/level as pass / weak / fail (or error).

    ``pass``: every metric at or below its declared threshold.
    ``weak``: every metric at or below weak_multiplier x threshold.
    ``fail``: at least one metric above the weak bound.
    ``error``: metrics missing or non-finite (recorded honestly, never
    silently treated as a pass).
    """
    if kind not in KIND_THRESHOLD_PAIRS:
        raise ValueError(f"unsupported condition kind {kind!r}")
    if not metrics:
        return "error"
    observed: list[tuple[float, float]] = []
    for metric_key, threshold_key in KIND_THRESHOLD_PAIRS[kind]:
        if metric_key not in metrics or threshold_key not in thresholds:
            return "error"
        value = float(metrics[metric_key])
        limit = float(thresholds[threshold_key])
        if not math.isfinite(value) or not math.isfinite(limit) or limit <= 0.0:
            return "error"
        observed.append((value, limit))
    if all(value <= limit for value, limit in observed):
        return "pass"
    if all(value <= float(weak_multiplier) * limit for value, limit in observed):
        return "weak"
    return "fail"


def build_verdicts(
    cfg: dict[str, Any], results: dict[str, Any]
) -> dict[str, Any]:
    """Per-level condition verdicts plus the declared gate-level verdict.

    The gate level is read from the optional top-level config key
    ``gate_level`` (default ``DEFAULT_GATE_LEVEL`` = ``mesh_60``). An
    explicitly declared gate level that does not name a declared level fails
    loudly here as well as in ``load_config``.

    Keys exposed: generic ``gate_level`` / ``gate_converged`` /
    ``gate_verdict`` plus the legacy ``mesh_60_converged``, which equals
    ``gate_converged`` if and only if the gate level is ``mesh_60`` and is
    ``None`` (JSON ``null``) for any other gate level, because the ``mesh_60``
    gate was not assessed there. Thresholds and condition definitions are
    never modified.
    """
    thresholds = copy.deepcopy(dict(cfg["thresholds"]))
    weak = float(cfg["weak_multiplier"])
    gate_level = gate_level_of(cfg)
    level_names = [str(level["name"]) for level in cfg["levels"]]
    if cfg.get("gate_level") is not None and gate_level not in level_names:
        raise ValueError(f"gate_level {gate_level!r} not in levels {level_names}")
    per_level: dict[str, Any] = {}
    for level in cfg["levels"]:
        level_name = str(level["name"])
        rows: dict[str, str] = {}
        for cond_name, block in results.items():
            entry = block["levels"].get(level_name)
            if entry is None or entry.get("error"):
                rows[cond_name] = "error"
            else:
                rows[cond_name] = classify_metrics(
                    entry.get("metrics"), str(block["kind"]), thresholds, weak
                )
        per_level[level_name] = {
            "conditions": rows,
            "n_pass": sum(1 for v in rows.values() if v == "pass"),
            "n_weak": sum(1 for v in rows.values() if v == "weak"),
            "n_fail": sum(1 for v in rows.values() if v == "fail"),
            "n_error": sum(1 for v in rows.values() if v == "error"),
            "all_pass": bool(rows) and all(v == "pass" for v in rows.values()),
        }
    gate_row = per_level.get(gate_level)
    gate_present = gate_row is not None
    gate_ok = bool(gate_present and gate_row["all_pass"])
    if not gate_ok:
        gate_verdict = "UNRESOLVED_MESH_NOT_CONVERGED"
    elif gate_level == DEFAULT_GATE_LEVEL:
        # Legacy verdict string for the original mesh_60 gate (backward
        # compatibility with the committed T1 artifact and verdict readers).
        gate_verdict = "MESH_60_CONVERGED"
    else:
        gate_verdict = "MESH_CONVERGED"
    # Legacy key: True iff the gate converged AT mesh_60; False when the gate
    # level is mesh_60 but did not converge; None (JSON null) when a
    # different gate level is declared, i.e. the mesh_60 gate was not
    # assessed. Never silently reported as True for another gate level.
    legacy_mesh_60 = gate_ok if gate_level == DEFAULT_GATE_LEVEL else None
    return {
        "thresholds": thresholds,
        "weak_multiplier": weak,
        "reference_level": str(cfg["reference_level"]),
        "gate_level": gate_level,
        "gate_level_present": gate_present,
        "per_level": per_level,
        "gate_converged": gate_ok,
        "gate_verdict": gate_verdict,
        "mesh_60_converged": legacy_mesh_60,
        "solver_tolerance_assessed": False,
        "eis_comparison": "mesh_only",
        "eis_solver_note": EIS_SOLVER_NOTE,
    }


def _rmse(diff: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(diff))))


def _max_abs(diff: np.ndarray) -> float:
    return float(np.max(np.abs(diff)))


def _summary_by_index(result: Any) -> dict[int, float]:
    """End-of-rest voltage per titration via gitt_relaxation_summary."""
    rows = gitt_relaxation_summary(result)
    summary = {int(row["titration_index"]): float(row["voltage_V"]) for row in rows}
    if not summary:
        raise ValueError("GITT relaxation summary has no end-of-rest points")
    return summary


def _run_raw(
    cfg: dict[str, Any], condition: dict[str, Any], level: dict[str, Any]
) -> dict[str, Any]:
    """Solve one condition at one level; returns plain arrays (no PyBaMM types)."""
    kind = str(condition.get("kind", "trace"))
    kwargs = level_kwargs(level)
    if kind == "trace":
        t_query = parse_t_query(condition["t_query"])
        voltage = run_voltage_trace(
            cfg["parameter_set"],
            cfg["model_name"],
            list(condition["steps"]),
            t_query,
            **kwargs,
        )
        return {"t_query": t_query, "voltage_V": voltage}
    if kind == "gitt":
        pv = build_scaled_parameter_values(cfg["parameter_set"])
        result = run_gitt_d(
            pv,
            current_A=float(condition["current_A"]),
            pulse_duration_s=float(condition["pulse_duration_s"]),
            rest_duration_s=float(condition["rest_duration_s"]),
            n_pulses=int(condition["n_pulses"]),
            period_s=float(condition["period_s"]),
            model_name=str(cfg["model_name"]),
            initial_soc=float(condition["initial_soc"]),
            **kwargs,
        )
        return {"result": result}
    if kind == "eis":
        # Exact staged frequency grid ([f_min, f_max, n] -> n log-spaced points).
        frequencies = parse_freq_grid(condition["frequencies_Hz"])
        pv = build_scaled_parameter_values(cfg["parameter_set"])
        # var_pts only: EISSimulation.solve has no rtol/atol in 26.8.0.0, so
        # solver tolerances are deliberately not passed here (mesh-only).
        eis = compute_eis(
            cfg["model_name"],
            pv,
            frequencies,
            initial_soc=float(condition["initial_soc"]),
            var_pts=level.get("var_pts"),
        )
        return {
            "frequencies_Hz": np.asarray(eis.frequencies_Hz, dtype=float),
            "z_Ohm": (
                np.asarray(eis.z_re_Ohm, dtype=float)
                + 1j * np.asarray(eis.z_im_Ohm, dtype=float)
            ),
        }
    raise ValueError(f"unsupported condition kind {kind!r}")


def _compare(
    kind: str, raw: dict[str, Any], raw_ref: dict[str, Any]
) -> dict[str, float]:
    """Metrics of ``raw`` vs the reference ``raw`` for one condition kind."""
    if kind == "trace":
        voltage = np.asarray(raw["voltage_V"], dtype=float)
        voltage_ref = np.asarray(raw_ref["voltage_V"], dtype=float)
        if voltage.shape != voltage_ref.shape:
            raise ValueError(
                f"trace shape {voltage.shape} != reference {voltage_ref.shape}"
            )
        diff_mV = 1e3 * (voltage - voltage_ref)
        return {
            "rmse_mV": _rmse(diff_mV),
            "max_abs_mV": _max_abs(diff_mV),
            "n_points": int(diff_mV.size),
        }
    if kind == "gitt":
        result = raw["result"]
        result_ref = raw_ref["result"]
        time_ref = np.asarray(result_ref.time_s, dtype=float)
        voltage_ref = np.asarray(result_ref.voltage_V, dtype=float)
        # Interpolate this level's voltage onto the reference time grid.
        voltage = np.interp(
            time_ref,
            np.asarray(result.time_s, dtype=float),
            np.asarray(result.voltage_V, dtype=float),
        )
        diff_mV = 1e3 * (voltage - voltage_ref)
        summary = _summary_by_index(result)
        summary_ref = _summary_by_index(result_ref)
        if set(summary) != set(summary_ref):
            raise ValueError(
                "GITT titration indices differ between levels: "
                f"{sorted(summary)} vs {sorted(summary_ref)}"
            )
        feature_diff_mV = np.array(
            [1e3 * (summary[i] - summary_ref[i]) for i in sorted(summary_ref)],
            dtype=float,
        )
        return {
            "rmse_mV": _rmse(diff_mV),
            "max_abs_mV": _max_abs(diff_mV),
            "n_points": int(diff_mV.size),
            "feature_rmse_mV": _rmse(feature_diff_mV),
            "feature_max_abs_mV": _max_abs(feature_diff_mV),
            "n_feature_points": int(feature_diff_mV.size),
        }
    if kind == "eis":
        frequencies = np.asarray(raw["frequencies_Hz"], dtype=float)
        frequencies_ref = np.asarray(raw_ref["frequencies_Hz"], dtype=float)
        if frequencies.shape != frequencies_ref.shape or not np.array_equal(
            frequencies, frequencies_ref
        ):
            raise ValueError("EIS frequency grids differ between levels")
        dz = np.asarray(raw["z_Ohm"], dtype=complex) - np.asarray(
            raw_ref["z_Ohm"], dtype=complex
        )
        return {
            "rmse_Ohm": _rmse(np.abs(dz)),
            "max_abs_Ohm": _max_abs(np.abs(dz)),
            "n_frequencies": int(dz.size),
        }
    raise ValueError(f"unsupported condition kind {kind!r}")


def run_all(cfg: dict[str, Any]) -> dict[str, Any]:
    """Run every condition at every level; reference level first per condition.

    Failures are recorded honestly per (condition, level) instead of being
    dropped: a level error sets ``error`` and its verdict becomes ``error``;
    a reference-level error marks the condition's other levels as
    unreferenced errors.
    """
    results: dict[str, Any] = {}
    ref_level = reference_level(cfg)
    ref_name = str(ref_level["name"])
    for condition in cfg["conditions"]:
        cond_name = str(condition["name"])
        kind = str(condition.get("kind", "trace"))
        block: dict[str, Any] = {"kind": kind, "levels": {}}

        start = time.perf_counter()
        try:
            raw_ref = _run_raw(cfg, condition, ref_level)
            metrics_ref = _compare(kind, raw_ref, raw_ref)  # zeros by construction
            ref_error = None
        except Exception as exc:  # noqa: BLE001 - recorded, never hidden
            raw_ref = None
            metrics_ref = None
            ref_error = f"{type(exc).__name__}: {exc}"
        block["levels"][ref_name] = {
            "metrics": metrics_ref,
            "error": ref_error,
            "runtime_s": time.perf_counter() - start,
            "solver_tolerance_applied": kind != "eis",
        }

        for level in cfg["levels"]:
            level_name = str(level["name"])
            if level_name == ref_name:
                continue
            if ref_error is not None:
                block["levels"][level_name] = {
                    "metrics": None,
                    "error": f"reference level failed: {ref_error}",
                    "runtime_s": 0.0,
                    "solver_tolerance_applied": kind != "eis",
                }
                continue
            start = time.perf_counter()
            try:
                raw = _run_raw(cfg, condition, level)
                metrics = _compare(kind, raw, raw_ref)
                error = None
            except Exception as exc:  # noqa: BLE001 - recorded, never hidden
                metrics = None
                error = f"{type(exc).__name__}: {exc}"
            block["levels"][level_name] = {
                "metrics": metrics,
                "error": error,
                "runtime_s": time.perf_counter() - start,
                "solver_tolerance_applied": kind != "eis",
            }
        results[cond_name] = block
    return results


def collect_environment() -> dict[str, Any]:
    return {
        "python": platform.python_version(),
        "pybamm_version": installed_pybamm_version(),
        "packages": {
            name: getattr(__import__(name), "__version__", "?")
            for name in ("numpy", "scipy", "yaml")
        },
    }


def assemble_report(
    cfg: dict[str, Any],
    *,
    config_path: str,
    config_sha256: str,
    results: dict[str, Any],
    verdicts: dict[str, Any],
    environment: dict[str, Any],
    runtime_s: float,
) -> dict[str, Any]:
    """Build the report payload (pure; thresholds are deep-copied, immutable)."""
    return {
        "run_id": cfg["run_id"],
        "label": LABEL_SYNTHETIC,
        "description": cfg.get("description", ""),
        "config_path": config_path,
        "config_sha256": config_sha256,
        "source_staged_config": cfg.get("source_staged_config"),
        "seed": cfg.get("seed"),  # metadata only; no RNG is consumed
        "noise_sigma_V": cfg.get("noise_sigma_V"),  # declared design floor, unused
        "noise_sigma_Z_Ohm": cfg.get("noise_sigma_Z_Ohm"),  # unused
        "config": copy.deepcopy(cfg),
        "thresholds": copy.deepcopy(dict(cfg["thresholds"])),
        "environment": environment,
        "results": results,
        "verdicts": verdicts,
        "scientific_note": SCIENTIFIC_NOTE,
        **{key: key == "synthetic_only" for key in SCOPE_FLAG_KEYS},
        "scope_flags": {key: key == "synthetic_only" for key in SCOPE_FLAG_KEYS},
        "runtime_s": float(runtime_s),
    }


def _format_metrics(kind: str, metrics: dict[str, float] | None) -> str:
    if not metrics:
        return "error"
    if kind == "eis":
        return (
            f"rmse {metrics['rmse_Ohm']:.3e} Ohm, "
            f"max {metrics['max_abs_Ohm']:.3e} Ohm"
        )
    text = (
        f"rmse {metrics['rmse_mV']:.4f} mV, max {metrics['max_abs_mV']:.4f} mV"
    )
    if kind == "gitt" and "feature_rmse_mV" in metrics:
        text += (
            f"; features rmse {metrics['feature_rmse_mV']:.4f} mV, "
            f"max {metrics['feature_max_abs_mV']:.4f} mV"
        )
    return text


def render_summary(report: dict[str, Any]) -> str:
    cfg = report["config"]
    verdicts = report["verdicts"]
    thresholds = cfg["thresholds"]
    # Generic gate wording; the legacy mesh_60_converged key is only named in
    # the summary when the declared gate level actually is mesh_60 (so the
    # prose does not hardcode mesh_60 for any other declared gate level).
    if str(verdicts["gate_level"]) == DEFAULT_GATE_LEVEL:
        gate_line = (
            f"- **Gate verdict:** **{verdicts['gate_verdict']}** "
            f"(gate_converged = {verdicts['gate_converged']}; "
            f"mesh_60_converged = {verdicts['mesh_60_converged']})"
        )
    else:
        gate_line = (
            f"- **Gate verdict:** **{verdicts['gate_verdict']}** "
            f"(gate_level = `{verdicts['gate_level']}`, "
            f"gate_converged = {verdicts['gate_converged']})"
        )
    lines = [
        f"# Protocol convergence gate — {report['run_id']}",
        "",
        f"- **Label:** {report['label']}",
        f"- **Source staged config:** `{report['source_staged_config']}`",
        f"- **Reference level:** `{verdicts['reference_level']}` "
        f"(gate level: `{verdicts['gate_level']}`)",
        f"- **Thresholds:** trace RMSE ≤ {thresholds['trace_rmse_mV']} mV / "
        f"max ≤ {thresholds['trace_max_abs_mV']} mV; GITT features RMSE ≤ "
        f"{thresholds['gitt_feature_rmse_mV']} mV / max ≤ "
        f"{thresholds['gitt_feature_max_abs_mV']} mV; EIS RMSE ≤ "
        f"{thresholds['eis_rmse_Ohm']} Ohm / max ≤ "
        f"{thresholds['eis_max_abs_Ohm']} Ohm; weak = ×"
        f"{verdicts['weak_multiplier']}",
        gate_line,
        f"- **EIS solver tolerance assessed:** "
        f"{verdicts['solver_tolerance_assessed']} (mesh-only comparison)",
        "",
        "## Per-condition metrics vs reference",
        "",
        "| condition | kind | level | metrics | verdict |",
        "|---|---|---|---|---|",
    ]
    for cond_name, block in report["results"].items():
        kind = str(block["kind"])
        for level in cfg["levels"]:
            level_name = str(level["name"])
            entry = block["levels"].get(level_name, {})
            metrics = entry.get("metrics")
            if entry.get("error"):
                cell = f"error: {entry['error']}"
            else:
                cell = _format_metrics(kind, metrics)
            verdict = verdicts["per_level"].get(level_name, {}).get(
                "conditions", {}
            ).get(cond_name, "error")
            lines.append(
                f"| {cond_name} | {kind} | `{level_name}` | {cell} | {verdict} |"
            )
    lines += [
        "",
        f"_{report['scientific_note']}_",
        "",
    ]
    return "\n".join(lines)


def write_outputs(
    out_dir: Path, report: dict[str, Any], cfg: dict[str, Any]
) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "report.json"
    summary_path = out_dir / "summary.md"
    manifest_path = out_dir / "manifest.json"
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True), encoding="utf-8"
    )
    summary_path.write_text(render_summary(report), encoding="utf-8")
    flags = {key: bool(report[key]) for key in SCOPE_FLAG_KEYS}
    manifest = {
        "schema_version": 1,
        "run_id": report["run_id"],
        "label": report["label"],
        "status": "synthetic_mesh_solver_convergence_gate_only",
        "scientific_note": SCIENTIFIC_NOTE,
        "inputs": {
            "config": {
                "path": report["config_path"],
                "sha256": report["config_sha256"],
            },
        },
        "outputs": {
            "report.json": sha256_file(report_path),
            "summary.md": sha256_file(summary_path),
            "manifest.json": "written last; not self-hashed",
        },
        "files": ["report.json", "summary.md", "manifest.json"],
        "pybamm_version": report["environment"]["pybamm_version"],
        "python_version": report["environment"]["python"],
        "environment": report["environment"],
        "scope_flags": flags,
        "gate": {
            "gate_level": report["verdicts"]["gate_level"],
            "gate_level_present": report["verdicts"]["gate_level_present"],
            "gate_converged": report["verdicts"]["gate_converged"],
            "mesh_60_converged": report["verdicts"]["mesh_60_converged"],
            "gate_verdict": report["verdicts"]["gate_verdict"],
            "solver_tolerance_assessed": report["verdicts"][
                "solver_tolerance_assessed"
            ],
            "eis_comparison": report["verdicts"]["eis_comparison"],
        },
        "runtime_s": report["runtime_s"],
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
    )
    return {"report": report_path, "summary": summary_path, "manifest": manifest_path}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    # Fail fast: the config must be a committed in-repo file (never a temp
    # path), before any output directory or simulation is created.
    config_path = resolve_config_path(args.config)
    cfg = load_config(config_path)

    out_dir = Path(args.out) / str(cfg["run_id"])
    report_path = out_dir / "report.json"
    if report_path.exists() and not args.force:
        print(f"report already exists at {report_path}; use --force to re-run")
        return 0

    start = time.perf_counter()
    results = run_all(cfg)
    verdicts = build_verdicts(cfg, results)
    environment = collect_environment()
    report = assemble_report(
        cfg,
        config_path=_rel(config_path),
        config_sha256=sha256_file(config_path),
        results=results,
        verdicts=verdicts,
        environment=environment,
        runtime_s=time.perf_counter() - start,
    )
    write_outputs(out_dir, report, cfg)

    print(f"gate level: {verdicts['gate_level']}")
    print(f"gate converged: {verdicts['gate_converged']}")
    print(f"gate verdict: {verdicts['gate_verdict']}")
    print(f"mesh_60_converged: {verdicts['mesh_60_converged']}")
    print(f"wrote {report_path} (runtime {report['runtime_s']:.1f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
