#!/usr/bin/env python
"""TEC LG M50 forward-simulation feasibility comparison (v0.3, simulation-only).

    .venv/bin/python scripts/v03/run_tec_feasibility.py \
        --config configs/v03/tec_feasibility.yaml

Compares unmodified installed PyBaMM parameter sets (Chen2020 isothermal,
ORegan2022 isothermal and ORegan2022 lumped thermal) against the archived
Warwick TEC LG M50 25 degC constant-current discharges (C/10, C/2, 1C, 2C).

STATUS: forward-simulation feasibility ONLY. Zero parameter fitting, zero
parameter writes, no calibration/validation claim (AGENTS.md rules 7-9; D-2
acquisition decision). All PyBaMM interaction goes through pybamm_engine.
Raw CSVs are read-only and verified by sha256 against the committed manifest.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import platform
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from pybamm_closed_loop import __version__ as package_version  # noqa: E402
from pybamm_closed_loop.pybamm_engine import (  # noqa: E402
    installed_pybamm_version,
    run_galvanostatic_discharge,
)

DEFAULT_CONFIG = REPO_ROOT / "configs/v03/tec_feasibility.yaml"
STATE_FLAG = "forward_simulation_feasibility_only"
SCIENTIFIC_NOTE = (
    "Forward-simulation feasibility only: zero parameter fitting, zero "
    "parameter writes, no calibration and no validation claim. Disagreement "
    "or agreement with measured curves is diagnostic, not identifiability "
    "proof (rule 7) and not experimental validation (rule 9)."
)
CYCLE_NOTE = (
    "Cycle 1 is used for all files: it is complete in all 16 archived files; "
    "cycle 2 is complete in 15/16 files (Cell796 ends during the post-discharge "
    "rest). Repeated logger timestamps inside a discharge segment are collapsed "
    "to the last row at that timestamp (recorded per cell); no values are "
    "edited."
)
TEMP_NOTE = (
    "Temperature comparison is diagnostic only and uses the LogTempMid channel "
    "only (present in 4/16 files, one cell per rate). Files with only "
    "LogTemp001/LogTemp002 record single channels with unidentified sensor "
    "locations; their per-channel maxima are retained in report.json and are "
    "not mixed into the cell-mid diagnostic. The lumped thermal model is not a "
    "spatial thermal validation and no thermal parameter is fitted."
)
MODEL_COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e"]


# --------------------------------------------------------------------------
# paths / hashing / config
# --------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _resolve(path_value: str | Path) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else REPO_ROOT / path


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path.resolve())


def load_config(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"config {path} is not a mapping")
    required = (
        "run_id",
        "status",
        "scientific_scope",
        "dataset",
        "discharge_cutoff_V",
        "rates",
        "models",
        "numerics",
        "outputs",
    )
    for key in required:
        if key not in raw:
            raise ValueError(f"config {path} missing required key {key!r}")
    if raw["status"] != STATE_FLAG:
        raise ValueError(
            f"config status must be {STATE_FLAG!r}, got {raw['status']!r}"
        )
    scope = raw["scientific_scope"]
    if scope.get("fitting_authorized") is not False:
        raise ValueError("this protocol never authorizes fitting")
    if scope.get("validation_claimed") is not False:
        raise ValueError("this protocol never claims validation")
    if scope.get("parameter_writes") is not False:
        raise ValueError("this protocol never writes parameter values")
    rate_names = [str(r["name"]) for r in raw["rates"]]
    if len(set(rate_names)) != len(rate_names) or not rate_names:
        raise ValueError("rates must be non-empty with unique names")
    for rate in raw["rates"]:
        if float(rate["current_A"]) <= 0:
            raise ValueError(f"rate {rate['name']}: current_A must be positive")
    model_ids = [str(m["id"]) for m in raw["models"]]
    if len(set(model_ids)) != len(model_ids) or not model_ids:
        raise ValueError("models must be non-empty with unique ids")
    for model in raw["models"]:
        if model["thermal_option"] not in ("isothermal", "lumped"):
            raise ValueError(
                f"model {model['id']}: unsupported thermal_option "
                f"{model['thermal_option']!r}"
            )
    return raw


# --------------------------------------------------------------------------
# CSV parsing (no PyBaMM)
# --------------------------------------------------------------------------
def parse_discharge_csv(
    path: Path,
    *,
    cycle: str = "1",
    status: str = "DCH",
    diagnostic_temperature_channel: str = "LogTempMid",
) -> dict[str, Any]:
    """Parse one archived CSV discharge segment without modifying the file.

    The files have a free-text header ending at the line beginning
    ``Step,Status,``; the following units row has ``Step == "[]"`` and is
    skipped. Only rows with the requested ``status`` and ``cycle`` are kept.
    """
    if not path.is_file():
        raise FileNotFoundError(path)
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    header_idx = next(
        (i for i, line in enumerate(lines) if line.startswith("Step,Status,")),
        None,
    )
    if header_idx is None:
        raise ValueError(f"{path}: no 'Step,Status,' header found")
    metadata: dict[str, str] = {}
    for line in lines[:header_idx]:
        if "," in line:
            key, value = line.split(",", 1)
            if key.strip():
                metadata[key.strip()] = value.strip()
    reader = csv.DictReader(lines[header_idx:])
    required_cols = {"Step", "Status", "Step Time", "Cycle", "Voltage", "Current"}
    missing = required_cols - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"{path}: missing CSV columns {sorted(missing)}")
    selected = [
        row
        for row in reader
        if row.get("Step") != "[]"
        and row.get("Status") == status
        and str(row.get("Cycle", "")).strip() == str(cycle)
    ]
    if len(selected) < 2:
        raise ValueError(
            f"{path}: expected at least 2 discharge rows for cycle {cycle!r}, "
            f"found {len(selected)}"
        )
    # Some logger rows repeat the exact timestamp (usually identical; at the
    # final cutoff sample the last duplicate can differ slightly). Keep the
    # last row per timestamp so the discharge time axis is strictly increasing;
    # record how many duplicate timestamps were collapsed.
    deduped: list[dict[str, str]] = []
    n_duplicate_timestamps = 0
    for row in selected:
        row_time = float(row["Step Time"])
        if deduped and row_time == float(deduped[-1]["Step Time"]):
            n_duplicate_timestamps += 1
            deduped[-1] = row
            continue
        if deduped and row_time < float(deduped[-1]["Step Time"]):
            raise ValueError(f"{path}: discharge time decreases")
        deduped.append(row)
    selected = deduped
    time_s = np.asarray([float(r["Step Time"]) for r in selected], dtype=float)
    voltage_V = np.asarray([float(r["Voltage"]) for r in selected], dtype=float)
    current_A = np.asarray([float(r["Current"]) for r in selected], dtype=float)
    if not (np.all(np.isfinite(time_s)) and np.all(np.isfinite(voltage_V))
            and np.all(np.isfinite(current_A))):
        raise ValueError(f"{path}: non-finite values in discharge segment")
    if not np.all(np.diff(time_s) > 0):
        raise ValueError(f"{path}: discharge time is not strictly increasing")
    if abs(time_s[0]) > 1.0:
        raise ValueError(f"{path}: discharge does not start at Step Time 0")
    if not np.all(current_A < 0):
        raise ValueError(f"{path}: expected negative discharge current")
    capacity_Ah = np.concatenate(
        ([0.0], np.cumsum(0.5 * (-(current_A[1:] + current_A[:-1]))
                          * np.diff(time_s)) / 3600.0)
    )

    present_temp_channels = [
        str(col) for col in (reader.fieldnames or [])
        if col and col.startswith("LogTemp")
    ]
    channel_stats: dict[str, dict[str, float]] = {}
    channel_values: dict[str, np.ndarray] = {}
    for channel in present_temp_channels:
        try:
            values = np.asarray(
                [float(r[channel]) for r in selected], dtype=float
            )
        except (TypeError, ValueError):
            continue
        if values.size == len(selected) and np.all(np.isfinite(values)):
            channel_values[channel] = values
            channel_stats[channel] = {
                "min_C": float(values.min()),
                "max_C": float(values.max()),
                "end_C": float(values[-1]),
            }
    temp_channel = (
        diagnostic_temperature_channel
        if diagnostic_temperature_channel in channel_values else None
    )
    temperature_C = (
        channel_values[temp_channel] if temp_channel is not None else None
    )
    return {
        "file": path.name,
        "metadata": metadata,
        "time_s": time_s,
        "voltage_V": voltage_V,
        "current_A": current_A,
        "capacity_Ah": capacity_Ah,
        "temperature_channel": temp_channel,
        "temperature_C": temperature_C,
        "temperature_channels_present": present_temp_channels,
        "temperature_channel_stats": channel_stats,
        "n_rows": int(time_s.size),
        "n_duplicate_timestamps": int(n_duplicate_timestamps),
        "t_end_s": float(time_s[-1]),
        "v_start_V": float(voltage_V[0]),
        "v_end_V": float(voltage_V[-1]),
        "median_current_A": float(np.median(current_A)),
        "capacity_exp_Ah": float(capacity_Ah[-1]),
        "temp_max_C": (
            float(temperature_C.max()) if temperature_C is not None else None
        ),
    }


def verify_dataset_archive(
    manifest_path: Path, archive_dir: Path
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Verify every manifest file sha256 against the raw CSV archive."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = list(manifest.get("files") or [])
    if not files:
        raise ValueError(f"{manifest_path}: manifest lists no files")
    verified = []
    for entry in files:
        path = archive_dir / entry["file"]
        if not path.is_file():
            raise FileNotFoundError(f"archived dataset file missing: {path}")
        digest = sha256_file(path)
        if digest != entry["sha256"]:
            raise ValueError(
                f"{entry['file']}: sha256 mismatch "
                f"({digest} != {entry['sha256']})"
            )
        verified.append({**entry, "verified_sha256": digest})
    return manifest, verified


# --------------------------------------------------------------------------
# metrics
# --------------------------------------------------------------------------
def voltage_metrics(
    exp_time_s: np.ndarray,
    exp_voltage_V: np.ndarray,
    sim_time_s: np.ndarray,
    sim_voltage_V: np.ndarray,
) -> dict[str, Any]:
    """Compare simulated and experimental voltage over their common time window."""
    exp_time_s = np.asarray(exp_time_s, dtype=float)
    exp_voltage_V = np.asarray(exp_voltage_V, dtype=float)
    sim_time_s = np.asarray(sim_time_s, dtype=float)
    sim_voltage_V = np.asarray(sim_voltage_V, dtype=float)
    if exp_time_s.ndim != 1 or sim_time_s.ndim != 1:
        raise ValueError("time series must be 1-D")
    if exp_time_s.size < 2 or sim_time_s.size < 2:
        raise ValueError("time series need at least 2 points")
    window_end = float(min(exp_time_s[-1], sim_time_s[-1]))
    mask = exp_time_s <= window_end + 1e-9
    if int(mask.sum()) < 2:
        raise ValueError("no overlapping time window between simulation and data")
    t_window = exp_time_s[mask]
    v_exp = exp_voltage_V[mask]
    v_interp = np.interp(t_window, sim_time_s, sim_voltage_V)
    diff_mV = 1e3 * (v_interp - v_exp)
    return {
        "n_points": int(t_window.size),
        "t_window_end_s": window_end,
        "coverage_fraction": float(window_end / exp_time_s[-1]),
        "voltage_rmse_mV": float(np.sqrt(np.mean(diff_mV ** 2))),
        "voltage_max_abs_mV": float(np.max(np.abs(diff_mV))),
        "voltage_mean_bias_mV": float(np.mean(diff_mV)),
    }


def temperature_metrics(
    exp_time_s: np.ndarray,
    exp_temperature_C: np.ndarray,
    sim_time_s: np.ndarray,
    sim_temperature_K: np.ndarray,
) -> dict[str, Any]:
    """Diagnostic comparison of cell temperature over the common window."""
    window_end = float(min(exp_time_s[-1], sim_time_s[-1]))
    mask = exp_time_s <= window_end + 1e-9
    t_window = exp_time_s[mask]
    exp_C = exp_temperature_C[mask]
    sim_C = np.interp(t_window, sim_time_s, sim_temperature_K - 273.15)
    diff_K = sim_C - exp_C
    return {
        "temperature_rmse_K": float(np.sqrt(np.mean(diff_K ** 2))),
        "temperature_max_abs_K": float(np.max(np.abs(diff_K))),
        "temperature_mean_bias_K": float(np.mean(diff_K)),
        "temperature_exp_max_C": float(np.max(exp_temperature_C)),
        "temperature_sim_max_C": float(np.max(sim_temperature_K) - 273.15),
    }


def _mean_std(values: Sequence[float]) -> dict[str, float | None]:
    arr = np.asarray([v for v in values if v is not None], dtype=float)
    if arr.size == 0:
        return {"mean": None, "std": None, "min": None, "max": None, "n": 0}
    return {
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0,
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "n": int(arr.size),
    }


def aggregate_cell_metrics(cell_metrics: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    keys = (
        "voltage_rmse_mV",
        "voltage_max_abs_mV",
        "voltage_mean_bias_mV",
        "coverage_fraction",
        "capacity_error_Ah",
        "capacity_error_pct",
        "temperature_rmse_K",
        "temperature_exp_max_C",
        "temperature_sim_max_C",
    )
    out: dict[str, Any] = {}
    for key in keys:
        out[key] = _mean_std([m.get(key) for m in cell_metrics.values()])
    return out


def _desc(value: float | None, digits: int = 2) -> str:
    return "n/a" if value is None else f"{value:.{digits}f}"


# --------------------------------------------------------------------------
# plotting
# --------------------------------------------------------------------------
def _downsample(x: np.ndarray, y: np.ndarray, max_points: int = 500):
    if x.size <= max_points:
        return x, y
    idx = np.unique(np.linspace(0, x.size - 1, max_points).astype(int))
    return x[idx], y[idx]


def make_figures(
    report: dict[str, Any],
    experimental: dict[str, dict[str, Any]],
    simulations: dict[str, dict[str, Any]],
    figures: Mapping[str, str],
    out_dir: Path,
) -> dict[str, Path]:
    """Render voltage-vs-capacity and capacity-error figures (SVG + PNG)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cfg = report["config"]
    model_ids = [m["id"] for m in cfg["models"]]
    model_labels = {m["id"]: m.get("label", m["id"]) for m in cfg["models"]}
    colors = {
        model_ids[i]: MODEL_COLORS[i % len(MODEL_COLORS)]
        for i in range(len(model_ids))
    }
    rates = cfg["rates"]
    n_rates = len(rates)
    ncols = 2 if n_rates > 1 else 1
    nrows = int(np.ceil(n_rates / ncols))

    fig, axes = plt.subplots(
        nrows, ncols, figsize=(6.2 * ncols, 4.4 * nrows), squeeze=False
    )
    for ax in axes.flat:
        ax.set_visible(False)
    for idx, rate in enumerate(rates):
        rname = rate["name"]
        ax = axes[idx // ncols][idx % ncols]
        ax.set_visible(True)
        rate_data = experimental[rname]
        for ci, cell in enumerate(rate_data["cells"]):
            x, y = _downsample(cell["capacity_Ah"], cell["voltage_V"])
            ax.plot(
                x, y, color="#9e9e9e", linewidth=0.8, alpha=0.55,
                label="measured cells" if ci == 0 else None,
            )
        for model_id in model_ids:
            sim = simulations[model_id][rname]
            x_cap = sim["current_A"] * sim["time_s"] / 3600.0
            x, y = _downsample(x_cap, sim["voltage_V"])
            ax.plot(
                x, y, color=colors[model_id], linewidth=1.7,
                label=model_labels[model_id],
            )
        temps = [
            c["temp_max_C"] for c in rate_data["cells"]
            if c.get("temp_max_C") is not None
        ]
        if len(temps) == 1:
            temp_text = f"measured cell-mid T max {temps[0]:.1f} °C"
        elif temps:
            temp_text = (
                f"measured cell-mid T max {min(temps):.1f}-{max(temps):.1f} °C"
            )
        else:
            temp_text = "measured temperature not available"
        scope = rate.get("thermal_scope", "")
        caveat = (
            "\nself-heating caveat: isothermal comparison diagnostic only"
            if scope == "self_heating_caveat" else ""
        )
        ax.set_title(
            f"{rname} (I = {rate['current_A']:g} A; {scope})", fontsize=10
        )
        ax.text(
            0.015, 0.03, temp_text + caveat, transform=ax.transAxes,
            fontsize=7.5, color="#333333", va="bottom",
            bbox={"facecolor": "white", "alpha": 0.75, "edgecolor": "none"},
        )
        ax.set_xlabel("Discharge capacity [A.h]")
        ax.set_ylabel("Terminal voltage [V]")
        ax.grid(alpha=0.25, linewidth=0.5)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=min(4, len(labels)),
               fontsize=8, frameon=False)
    fig.suptitle(
        "TEC LG M50 forward-simulation feasibility (zero fitting; "
        "no validation claimed)",
        fontsize=11, y=0.995,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    voltage_svg = out_dir / figures["voltage_svg"]
    voltage_png = out_dir / figures["voltage_png"]
    fig.savefig(voltage_svg, metadata={"Date": None})
    fig.savefig(voltage_png, dpi=150)
    plt.close(fig)

    fig, (ax_cap, ax_err) = plt.subplots(1, 2, figsize=(11.0, 4.4))
    rate_names = [r["name"] for r in rates]
    x = np.arange(len(rate_names))
    width = 0.8 / (len(model_ids) + 1)
    exp_means = [
        experimental[r["name"]]["exp_capacity_Ah_mean"] for r in rates
    ]
    exp_min = [experimental[r["name"]]["exp_capacity_Ah_min"] for r in rates]
    exp_max = [experimental[r["name"]]["exp_capacity_Ah_max"] for r in rates]
    ax_cap.bar(
        x, exp_means, width, color="#9e9e9e", label="measured (mean)",
        yerr=[np.array(exp_means) - np.array(exp_min),
              np.array(exp_max) - np.array(exp_means)],
        capsize=3, error_kw={"elinewidth": 0.8},
    )
    for mi, model_id in enumerate(model_ids):
        vals = [
            report["models"][model_id]["rates"][r["name"]]
            ["simulation"]["capacity_Ah"] for r in rates
        ]
        ax_cap.bar(
            x + (mi + 1) * width, vals, width,
            color=colors[model_id], label=model_labels[model_id],
        )
    ax_cap.set_xticks(x + width * len(model_ids) / 2)
    ax_cap.set_xticklabels(rate_names)
    ax_cap.set_ylabel("Discharge capacity [A.h]")
    ax_cap.set_title("Capacity to 2.5 V: measured vs unmodified parameter sets")
    ax_cap.grid(axis="y", alpha=0.25, linewidth=0.5)
    ax_cap.legend(fontsize=7.5, frameon=False)

    for mi, model_id in enumerate(model_ids):
        errs = [
            report["models"][model_id]["rates"][r["name"]]["aggregate"]
            ["capacity_error_Ah"]["mean"] for r in rates
        ]
        ax_err.bar(
            x + (mi - (len(model_ids) - 1) / 2) * width, errs, width,
            color=colors[model_id], label=model_labels[model_id],
        )
    ax_err.axhline(0.0, color="#222222", linewidth=0.8)
    ax_err.set_xticks(x)
    ax_err.set_xticklabels(rate_names)
    ax_err.set_ylabel("Simulated - measured capacity [A.h]")
    ax_err.set_title("Capacity error (diagnostic; no fitting)")
    ax_err.grid(axis="y", alpha=0.25, linewidth=0.5)
    fig.suptitle(
        "TEC LG M50 capacity comparison — forward-simulation feasibility only",
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    capacity_svg = out_dir / figures["capacity_svg"]
    capacity_png = out_dir / figures["capacity_png"]
    fig.savefig(capacity_svg, metadata={"Date": None})
    fig.savefig(capacity_png, dpi=150)
    plt.close(fig)
    return {
        "voltage_svg": voltage_svg,
        "voltage_png": voltage_png,
        "capacity_svg": capacity_svg,
        "capacity_png": capacity_png,
    }


# --------------------------------------------------------------------------
# report rendering
# --------------------------------------------------------------------------
def render_summary(report: dict[str, Any]) -> str:
    cfg = report["config"]
    lines = [
        f"# TEC LG M50 forward-simulation feasibility — `{report['run_id']}`",
        "",
        "> **STATUS: forward-simulation feasibility ONLY — zero parameter "
        "fitting, zero parameter writes, no calibration and no validation "
        "claimed.**",
        "",
        "## Scope and protocol",
        "",
        f"- **Dataset:** `{cfg['dataset']['dataset_id']}` "
        f"(role `{cfg['scientific_scope']['dataset_role']}`; "
        f"{report['dataset']['n_files_verified']} files sha256-verified "
        "against the archived manifest).",
        f"- **Primary discharge:** cycle 1 (complete in all 16 files). "
        f"{CYCLE_NOTE}",
        f"- **Initial state / alignment:** unmodified parameter-set default "
        f"initial state; simulated at {report['environment']['pybamm_version']} "
        "with 60 points per 1D domain and "
        f"rtol={cfg['numerics']['rtol']:g}, atol={cfg['numerics']['atol']:g}; "
        "time aligned at discharge onset.",
        "- **Models compared:** "
        + ", ".join(
            f"`{m['id']}` ({m['parameter_set']}, {m['thermal_option']})"
            for m in cfg["models"]
        )
        + ".",
        f"- **Split declaration:** executed = "
        f"{str(cfg.get('split_declaration', {}).get('executed', False)).lower()}; "
        "the proposed future split is recorded but not used.",
        "",
        "## Measured dataset summary (cycle 1 discharges)",
        "",
        "| Rate | cells | measured capacity mean [A.h] (min–max) | "
        "measured LogTempMid max [°C] | scope |",
        "|---|---:|---:|---:|---|",
    ]
    for rate in cfg["rates"]:
        rname = rate["name"]
        ds = report["dataset"]["rates"][rname]
        cap = f"{ds['exp_capacity_Ah_mean']:.3f} " \
              f"({ds['exp_capacity_Ah_min']:.3f}–{ds['exp_capacity_Ah_max']:.3f})"
        temps = [
            c["temp_max_C"] for c in ds["cells"]
            if c.get("temp_max_C") is not None
        ]
        temp_txt = (
            f"{float(np.mean(temps)):.1f} (n={len(temps)} cell)"
            if temps else "n/a"
        )
        lines.append(
            f"| {rname} | {ds['n_cells']} | {cap} | {temp_txt} | "
            f"`{rate['thermal_scope']}` |"
        )
    lines += [
        "",
        "Temperature diagnostics below use only the `LogTempMid` channel "
        f"({report['dataset']['n_files_with_diagnostic_temperature_channel']} "
        "of 16 files, one cell per rate). Single-channel `LogTemp001`/"
        "`LogTemp002` recordings are kept in `report.json` with their own "
        "maxima and are not substituted or mixed.",
        "",
        "## Voltage comparison (mean ± std across cells; common time window)",
        "",
        "| Rate | Model | RMSE [mV] | max abs [mV] | mean bias [mV] | "
        "coverage | Capacity sim vs exp [A.h] | Cap. error [A.h] |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for rate in cfg["rates"]:
        rname = rate["name"]
        for model in cfg["models"]:
            mid = model["id"]
            agg = report["models"][mid]["rates"][rname]["aggregate"]
            sim_cap = report["models"][mid]["rates"][rname]["simulation"][
                "capacity_Ah"
            ]
            exp_cap = report["dataset"]["rates"][rname]["exp_capacity_Ah_mean"]
            lines.append(
                f"| {rname} | {model.get('label', mid)} | "
                f"{_desc(agg['voltage_rmse_mV']['mean'])} ± "
                f"{_desc(agg['voltage_rmse_mV']['std'])} | "
                f"{_desc(agg['voltage_max_abs_mV']['mean'])} | "
                f"{_desc(agg['voltage_mean_bias_mV']['mean'])} | "
                f"{_desc(agg['coverage_fraction']['mean'], 3)} | "
                f"{sim_cap:.3f} vs {exp_cap:.3f} | "
                f"{_desc(agg['capacity_error_Ah']['mean'], 3)} |"
            )
    lines += [
        "",
        "## Temperature diagnostic (not fitted; not a thermal validation)",
        "",
        "| Rate | Model | sim max T [°C] | exp max T mean [°C] | "
        "T RMSE [K] (mean) | channel(s) |",
        "|---|---|---:|---:|---:|---|",
    ]
    for rate in cfg["rates"]:
        rname = rate["name"]
        channels = sorted({
            c["temperature_channel"] for c in
            report["dataset"]["rates"][rname]["cells"]
            if c.get("temperature_channel")
        })
        for model in cfg["models"]:
            mid = model["id"]
            agg = report["models"][mid]["rates"][rname]["aggregate"]
            sim_meta = report["models"][mid]["rates"][rname]["simulation"]
            lines.append(
                f"| {rname} | {model.get('label', mid)} | "
                f"{sim_meta['temperature_max_C']:.2f} | "
                f"{_desc(agg['temperature_exp_max_C']['mean'], 2)} | "
                f"{_desc(agg['temperature_rmse_K']['mean'], 2)} | "
                f"{', '.join(channels) if channels else 'n/a'} |"
            )
    lines += [
        "",
        "## Notes and caveats",
        "",
        f"- {SCIENTIFIC_NOTE}",
        f"- {TEMP_NOTE}",
        "- High-rate cells self-heat substantially; the isothermal simulations "
        "cannot represent that and are diagnostic comparisons only.",
        "- The near-isothermal scope (`C/10`, `C/2`) follows the D4 dataset "
        "audit; even there the cells are not strictly isothermal.",
        "- Parameter-set identity/lot equivalence with the Chen2020 cells is "
        "not established and is not assumed.",
        "",
        "## Figures",
        "",
        f"- `{report['outputs']['figures']['voltage_svg']}` — voltage vs "
        "discharge capacity by rate.",
        f"- `{report['outputs']['figures']['capacity_svg']}` — capacity and "
        "capacity error.",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def run(
    config_path: Path, out_dir: Path | None = None, *, force: bool = False
) -> tuple[dict[str, Any], Path]:
    cfg = load_config(config_path)
    dataset_cfg = cfg["dataset"]
    manifest_path = _resolve(dataset_cfg["manifest"])
    archive_dir = _resolve(dataset_cfg["archive_dir"])
    manifest, verified_files = verify_dataset_archive(manifest_path, archive_dir)

    rates = list(cfg["rates"])
    rate_names = [str(r["name"]) for r in rates]
    by_rate: dict[str, list[dict[str, Any]]] = {name: [] for name in rate_names}
    for entry in verified_files:
        rate_name = str(entry.get("c_rate", ""))
        if rate_name in by_rate:
            by_rate[rate_name].append(entry)
    for rate_name in rate_names:
        if not by_rate[rate_name]:
            raise ValueError(
                f"dataset manifest has no files for declared rate {rate_name!r}"
            )

    out_root = Path(out_dir) if out_dir is not None else _resolve(
        cfg["outputs"]["dir"]
    )
    out_root = out_root if out_root.is_absolute() else Path.cwd() / out_root
    out_root.mkdir(parents=True, exist_ok=True)
    report_path = out_root / cfg["outputs"]["report"]
    if report_path.exists() and not force:
        raise FileExistsError(
            f"report already exists at {report_path}; use --force to re-run"
        )

    diagnostic_temperature_channel = str(
        dataset_cfg.get("temperature_channel", "LogTempMid")
    )
    experimental: dict[str, dict[str, Any]] = {}
    for rate in rates:
        rname = str(rate["name"])
        declared_current = float(rate["current_A"])
        cells = []
        for entry in sorted(by_rate[rname], key=lambda e: e["file"]):
            parsed = parse_discharge_csv(
                archive_dir / entry["file"],
                cycle=str(dataset_cfg.get("primary_cycle", "1")),
                status=str(dataset_cfg.get("discharge_status", "DCH")),
                diagnostic_temperature_channel=diagnostic_temperature_channel,
            )
            measured_current = abs(parsed["median_current_A"])
            if abs(measured_current - declared_current) / declared_current > 0.01:
                raise ValueError(
                    f"{entry['file']}: measured median discharge current "
                    f"{measured_current:.4f} A differs >1% from declared "
                    f"{declared_current:.4f} A"
                )
            parsed["sha256"] = entry["sha256"]
            cells.append(parsed)
        exp_caps = [c["capacity_exp_Ah"] for c in cells]
        temps = [c["temp_max_C"] for c in cells if c["temp_max_C"] is not None]
        experimental[rname] = {
            "cells": cells,
            "exp_capacity_Ah_mean": float(np.mean(exp_caps)),
            "exp_capacity_Ah_min": float(np.min(exp_caps)),
            "exp_capacity_Ah_max": float(np.max(exp_caps)),
            "temperature_max_C_mean": (
                float(np.mean(temps)) if temps else None
            ),
            "temperature_max_C_min": (
                float(np.min(temps)) if temps else None
            ),
            "temperature_max_C_max": (
                float(np.max(temps)) if temps else None
            ),
        }

    numerics = cfg["numerics"]
    cutoff_V = float(cfg["discharge_cutoff_V"])
    simulations: dict[str, dict[str, Any]] = {}
    model_reports: dict[str, dict[str, Any]] = {}
    for model in cfg["models"]:
        mid = str(model["id"])
        model_reports[mid] = {
            "label": model.get("label", mid),
            "parameter_set": model["parameter_set"],
            "model_name": model["model_name"],
            "thermal_option": model["thermal_option"],
            "rates": {},
        }
        simulations[mid] = {}
    for rate in rates:
        rname = str(rate["name"])
        for model in cfg["models"]:
            mid = str(model["id"])
            sim = run_galvanostatic_discharge(
                str(model["parameter_set"]),
                current_A=float(rate["current_A"]),
                cutoff_V=cutoff_V,
                model_name=str(model["model_name"]),
                thermal_option=str(model["thermal_option"]),
                var_pts=numerics.get("var_pts"),
                rtol=numerics.get("rtol"),
                atol=numerics.get("atol"),
                output_period_s=float(numerics.get("output_period_s", 10.0)),
            )
            simulations[mid][rname] = {
                "time_s": sim.time_s,
                "voltage_V": sim.voltage_V,
                "temperature_K": sim.temperature_K,
                "current_A": sim.current_A,
            }
            sim_info = {
                **sim.metadata,
                "temperature_max_C": float(sim.temperature_K.max() - 273.15),
                "temperature_end_C": float(sim.temperature_K[-1] - 273.15),
            }
            cell_reports: dict[str, Any] = {}
            for cell in experimental[rname]["cells"]:
                vm = voltage_metrics(
                    cell["time_s"], cell["voltage_V"], sim.time_s, sim.voltage_V
                )
                cap_sim = sim.capacity_Ah
                cap_exp = cell["capacity_exp_Ah"]
                tm = (
                    temperature_metrics(
                        cell["time_s"], cell["temperature_C"],
                        sim.time_s, sim.temperature_K,
                    )
                    if cell["temperature_C"] is not None else {}
                )
                cell_reports[cell["file"]] = {
                    **vm,
                    **tm,
                    "temperature_channel": cell["temperature_channel"],
                    "capacity_sim_Ah": sim.capacity_Ah,
                    "capacity_exp_Ah": cap_exp,
                    "capacity_error_Ah": float(cap_sim - cap_exp),
                    "capacity_error_pct": float(
                        100.0 * (cap_sim - cap_exp) / cap_exp
                    ),
                }
            model_reports[mid]["rates"][rname] = {
                "simulation": sim_info,
                "cells": cell_reports,
                "aggregate": aggregate_cell_metrics(cell_reports),
            }

    dataset_rates_report: dict[str, Any] = {}
    for rate in rates:
        rname = str(rate["name"])
        data = experimental[rname]
        dataset_rates_report[rname] = {
            "current_A": float(rate["current_A"]),
            "thermal_scope": rate["thermal_scope"],
            "n_cells": len(data["cells"]),
            "exp_capacity_Ah_mean": data["exp_capacity_Ah_mean"],
            "exp_capacity_Ah_min": data["exp_capacity_Ah_min"],
            "exp_capacity_Ah_max": data["exp_capacity_Ah_max"],
            "temperature_max_C_mean": data["temperature_max_C_mean"],
            "temperature_max_C_min": data["temperature_max_C_min"],
            "temperature_max_C_max": data["temperature_max_C_max"],
            "cells": [
                {
                    "file": c["file"],
                    "sha256": c["sha256"],
                    "n_rows": c["n_rows"],
                    "n_duplicate_timestamps": c["n_duplicate_timestamps"],
                    "t_end_s": c["t_end_s"],
                    "v_start_V": c["v_start_V"],
                    "v_end_V": c["v_end_V"],
                    "median_current_A": c["median_current_A"],
                    "capacity_exp_Ah": c["capacity_exp_Ah"],
                    "temperature_channel": c["temperature_channel"],
                    "temp_max_C": c["temp_max_C"],
                    "temperature_channels_present":
                        c["temperature_channels_present"],
                    "temperature_channel_stats": c["temperature_channel_stats"],
                    "metadata": c["metadata"],
                }
                for c in data["cells"]
            ],
        }

    config_sha = sha256_file(config_path)
    outputs_cfg = cfg["outputs"]
    report: dict[str, Any] = {
        "run_id": cfg["run_id"],
        "status": STATE_FLAG,
        "description": cfg.get("description", ""),
        "scientific_note": SCIENTIFIC_NOTE,
        "config": cfg,
        "config_path": _rel(config_path),
        "config_sha256": config_sha,
        "environment": {
            "python": platform.python_version(),
            "pybamm_version": installed_pybamm_version(),
            "package_version": package_version,
            "packages": {
                name: importlib.metadata.version(name)
                for name in ("numpy", "matplotlib", "pyyaml")
            },
        },
        "dataset": {
            "dataset_id": dataset_cfg["dataset_id"],
            "manifest_path": _rel(manifest_path),
            "manifest_sha256": sha256_file(manifest_path),
            "archive_dir": _rel(archive_dir),
            "archive_integrity_verified": True,
            "n_files_verified": len(verified_files),
            "diagnostic_temperature_channel": diagnostic_temperature_channel,
            "n_files_with_diagnostic_temperature_channel": len({
                c["file"] for data in experimental.values()
                for c in data["cells"]
                if c["temperature_C"] is not None
            }),
            "primary_cycle": str(dataset_cfg.get("primary_cycle", "1")),
            "cycle_note": CYCLE_NOTE,
            "temperature_note": TEMP_NOTE,
            "rates": dataset_rates_report,
        },
        "models": model_reports,
        "outputs": {
            "dir": _rel(out_root),
            "figures": dict(outputs_cfg["figures"]),
        },
    }
    summary_text = render_summary(report)
    figure_paths = make_figures(
        report, experimental, simulations, outputs_cfg["figures"], out_root
    )
    report["outputs"]["figures_written"] = sorted(
        p.name for p in figure_paths.values()
    )
    report["outputs"]["figure_descriptions"] = {
        "voltage": (
            "Measured cell discharges (gray) vs unmodified parameter sets "
            "(colored), voltage vs discharge capacity."
        ),
        "capacity": (
            "Measured mean capacity (gray, min-max error bars) vs simulated "
            "capacity and capacity error (simulated - measured)."
        ),
    }
    summary_path = out_root / outputs_cfg["summary"]
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary_path.write_text(summary_text, encoding="utf-8")

    output_paths = [report_path, summary_path, *figure_paths.values()]
    manifest_payload = {
        "schema_version": 1,
        "run_id": cfg["run_id"],
        "status": STATE_FLAG,
        "scientific_note": SCIENTIFIC_NOTE,
        "script": _rel(Path(__file__)),
        "generator": {
            "package_version": package_version,
            "pybamm_version": installed_pybamm_version(),
            "python": platform.python_version(),
        },
        "inputs": {
            "config": {"path": _rel(config_path), "sha256": config_sha},
            "dataset_manifest": {
                "path": _rel(manifest_path), "sha256": sha256_file(manifest_path)
            },
            "dataset_files_verified": len(verified_files),
            "dataset_archive": _rel(archive_dir),
        },
        "outputs": {
            "dir": _rel(out_root),
            "sha256": {
                p.name: sha256_file(p) for p in output_paths
            },
        },
        "scope_flags": {
            "forward_simulation_feasibility_only": True,
            "parameter_fitting_performed": False,
            "parameter_writes_performed": False,
            "validation_claimed": False,
            "split_executed": False,
        },
    }
    (out_root / outputs_cfg["manifest"]).write_text(
        json.dumps(manifest_payload, indent=2), encoding="utf-8"
    )
    return report, out_root


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument(
        "--out", default=None,
        help="override output directory (normally read from config)",
    )
    parser.add_argument(
        "--force", action="store_true",
        help="overwrite an existing report/outputs",
    )
    args = parser.parse_args(argv)
    report_path = None
    try:
        report, out_root = run(
            Path(args.config),
            Path(args.out) if args.out else None,
            force=bool(args.force),
        )
        report_path = out_root / report["config"]["outputs"]["report"]
    except FileExistsError as exc:
        print(str(exc))
        return 0
    print(f"status: {report['status']}")
    for rate in report["config"]["rates"]:
        rname = rate["name"]
        for model in report["config"]["models"]:
            mid = model["id"]
            agg = report["models"][mid]["rates"][rname]["aggregate"]
            print(
                f"{rname:>4s} {mid:>26s} "
                f"RMSE={agg['voltage_rmse_mV']['mean']:.2f} mV "
                f"cap_err={agg['capacity_error_Ah']['mean']:+.3f} Ah"
            )
    print(f"wrote {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
