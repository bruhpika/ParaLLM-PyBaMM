"""Parameter inventory and ±5% OAT screening arithmetic (sensitivity screen, M1).

Pure-logic layer for the sensitivity screen. It catalogues PyBaMM parameters
(values are read from the installed parameter set, never invented) and attaches
provenance (canonical id / status / source) from the project registry when a
matching record exists. It also implements the screening arithmetic: the
one-at-a-time elasticity index, ranking, pivoted-QR redundancy detection and
the duplicate-run numerical noise floor.

No PyBaMM API is called here: parameter introspection goes through
:mod:`pybamm_closed_loop.pybamm_engine.engine`, so the AGENTS.md rule "all
PyBaMM interaction goes through ``pybamm_engine``" holds for screen code.

Classification (``category_of``) is deterministic and name-based; it never
invents a parameter or a value, it only labels a verified key. A parameter that
no rule matches is reported as ``other`` rather than silently dropped.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

# --- categories -------------------------------------------------------------
CATEGORY_GEOMETRY = "geometry"
CATEGORY_THERMODYNAMIC = "thermodynamic"
CATEGORY_KINETIC = "kinetic"
CATEGORY_TRANSPORT = "transport"
CATEGORY_THERMAL = "thermal"
CATEGORY_OTHER = "other"

CATEGORY_ORDER: tuple[str, ...] = (
    CATEGORY_GEOMETRY,
    CATEGORY_THERMODYNAMIC,
    CATEGORY_KINETIC,
    CATEGORY_TRANSPORT,
    CATEGORY_THERMAL,
    CATEGORY_OTHER,
)

# Ordered substring rules; first match wins. Substrings are matched
# case-insensitively against a verified parameter key.
_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        CATEGORY_GEOMETRY,
        (
            "thickness",
            "radius",
            "height",
            "width",
            "porosity",
            "volume fraction",
            "crack",
            "number of electrodes",
            "number of cells",
            "expansion coefficient",
            "cell volume",
        ),
    ),
    (
        CATEGORY_THERMODYNAMIC,
        (
            "ocp",
            "stoichiometry",
            "open-circuit",
            "entropic change",
            "maximum concentration",
            "initial concentration in negative",
            "initial concentration in positive",
            "initial concentration in electrolyte",
            "lithium interstitial reference concentration",
        ),
    ),
    (
        CATEGORY_KINETIC,
        (
            "exchange-current",
            "exchange current",
            "charge transfer coefficient",
            "sei kinetic",
            "sei reaction",
            "sei electron conductivity",
            "sei growth",
            "sei open-circuit",
            "reaction-driven lam",
            "double-layer capacity",
            "plating",
            "ratio of lithium",
        ),
    ),
    (
        CATEGORY_TRANSPORT,
        (
            "diffusivity",
            "conductivity",
            "transference",
            "bruggeman",
            "resistivity",
            "thermodynamic factor",
        ),
    ),
    (
        CATEGORY_THERMAL,
        (
            "ambient temperature",
            "initial temperature",
            "reference temperature",
            "thermal conductivity",
            "specific heat",
            "heat transfer coefficient",
            "cooling surface",
        ),
    ),
)


@dataclass(frozen=True)
class ParameterSpec:
    """One screenable parameter with its source and classification."""

    pybamm_name: str
    kind: str  # "scalar" | "function" | "other"
    category: str
    baseline_value: Any  # float for scalars; function name for callables
    canonical_id: str | None = None
    status: str | None = None
    source_id: str | None = None
    notes: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "pybamm_name": self.pybamm_name,
            "kind": self.kind,
            "category": self.category,
            "baseline_value": self.baseline_value,
            "canonical_id": self.canonical_id,
            "status": self.status,
            "source_id": self.source_id,
            "notes": list(self.notes),
        }


def category_of(pybamm_name: str, kind: str = "scalar") -> str:
    """Classify a verified parameter key into a screening category.

    Deterministic substring rules (see ``_RULES``). ``kind`` is not used for
    classification but is kept in the signature so callers pass the
    introspected kind explicitly (a function-valued parameter is classified
    the same way — its *role* is what matters).
    """
    lowered = pybamm_name.lower()
    for category, needles in _RULES:
        if any(needle in lowered for needle in needles):
            return category
    return CATEGORY_OTHER


def _default_registry_root() -> Path:
    """Repo-relative default for the provenance registry (``data/registry``)."""
    # src/pybamm_closed_loop/calibration/sensitivity.py -> repo root is parents[3]
    return Path(__file__).resolve().parents[3] / "data" / "registry"


def build_inventory(
    parameter_set: str = "Chen2020",
    registry_root: str | Path | None = None,
) -> list[ParameterSpec]:
    """Catalogue every parameter of ``parameter_set`` with category + provenance.

    Values come from the installed PyBaMM set (never invented). Provenance is
    joined from ``data/registry/registry.json`` when a record carries the
    matching ``pybamm_name``; unmatched parameters keep ``canonical_id=None``
    (explicitly unjoined, never guessed).

    ``registry_root`` points at the directory holding ``registry.json``;
    pass ``None`` to use the repo default, or an empty path to skip the join.
    """
    from pybamm_closed_loop.pybamm_engine.engine import (
        installed_function_names,
        installed_parameter_names,
        installed_scalar_values,
        installed_value_kinds,
    )
    from pybamm_closed_loop.registry.store import RegistryStore

    kinds = installed_value_kinds(parameter_set)
    scalars = installed_scalar_values(parameter_set)
    functions = installed_function_names(parameter_set)
    names = installed_parameter_names(parameter_set)

    # pybamm_name -> (canonical_id, status, source_id) from the provenance registry
    provenance: dict[str, tuple[str | None, str | None, str | None]] = {}
    root = Path(registry_root) if registry_root is not None else _default_registry_root()
    if root.is_dir() and (root / "registry.json").is_file():
        store = RegistryStore(root)
        for rec in store.all_records():
            for pybamm_name in rec.pybamm_names:
                provenance.setdefault(
                    str(pybamm_name),
                    (
                        str(rec.canonical_id),
                        str(getattr(rec.status, "value", rec.status)),
                        str(rec.source_id) if rec.source_id else None,
                    ),
                )

    specs: list[ParameterSpec] = []
    for name in names:
        kind = kinds[name]
        if kind == "scalar":
            baseline: Any = float(scalars[name])
        elif kind == "function":
            baseline = f"<callable:{functions.get(name, name)}>"
        else:
            baseline = None
        cid, status, source_id = provenance.get(name, (None, None, None))
        specs.append(
            ParameterSpec(
                pybamm_name=name,
                kind=kind,
                category=category_of(name, kind),
                baseline_value=baseline,
                canonical_id=cid,
                status=status,
                source_id=source_id,
            )
        )
    return specs


def elasticity_index(
    y_plus: Any, y_minus: Any, y_scale: float, rel: float
) -> np.ndarray:
    """Dimensionless one-at-a-time elasticity S(t).

    ``S = (y₊ − y₋) / (2·rel·y_scale)`` — the relative output change per
    relative parameter change, at perturbation ``rel``. ``y_scale`` is the
    baseline output scale (e.g. ``std(y0)``); the convention matches the
    committed P2 feasibility study so rankings stay comparable.
    """
    yp = np.asarray(y_plus, dtype=float)
    ym = np.asarray(y_minus, dtype=float)
    if yp.shape != ym.shape:
        raise ValueError(f"y_plus and y_minus shapes differ: {yp.shape} vs {ym.shape}")
    if not (float(rel) > 0.0):
        raise ValueError(f"rel must be > 0, got {rel!r}")
    y_scale = float(y_scale)
    if not (y_scale > 0.0):
        raise ValueError(f"y_scale must be > 0, got {y_scale!r}")
    return (yp - ym) / (2.0 * float(rel) * y_scale)


def mean_abs_index(index: Any) -> float:
    """Mean absolute elasticity over the trace."""
    return float(np.abs(np.asarray(index, dtype=float)).mean())


def max_abs_index(index: Any) -> float:
    """Maximum absolute elasticity over the trace."""
    return float(np.abs(np.asarray(index, dtype=float)).max())


def rank_parameters(
    names: Sequence[str], indices: Mapping[str, float | None]
) -> list[str]:
    """Rank parameter names by descending mean |elasticity|.

    Parameters without a finite index (simulation failures) sort last;
    ties are broken alphabetically so the order is deterministic.
    """

    def sort_key(name: str) -> tuple[float, str]:
        value = indices.get(name)
        if value is None or not np.isfinite(float(value)):
            return (float("inf"), name)  # missing sorts last
        return (-float(value), name)

    return sorted(names, key=sort_key)


def numerical_noise(y_a: Any, y_b: Any) -> dict[str, float]:
    """Duplicate-run noise floor (zero-perturbation control).

    Compares two identical-solve traces; the solver is deterministic in
    double precision, so a non-zero floor indicates non-determinism or a
    sampling artefact and must be reported before any sensitivity is called
    meaningful.
    """
    a = np.asarray(y_a, dtype=float)
    b = np.asarray(y_b, dtype=float)
    if a.shape != b.shape:
        raise ValueError(f"traces shapes differ: {a.shape} vs {b.shape}")
    delta = np.abs(a - b)
    scale = float(np.std(a)) or 1.0
    return {
        "max_abs": float(delta.max()) if delta.size else 0.0,
        "mean_abs": float(delta.mean()) if delta.size else 0.0,
        "max_rel": float(delta.max() / scale) if delta.size else 0.0,
        "scale": scale,
    }


def correlation_matrix(jac: Any) -> np.ndarray:
    """Parameter-to-parameter correlation of sensitivity columns (NaN -> 0).

    Constant columns (a parameter with no effect, hence a zero-sensitivity
    trace) give an undefined correlation; they are reported as 0 rather than
    NaN so the matrix stays JSON-serialisable.
    """
    jac = np.asarray(jac, dtype=float)
    if jac.ndim != 2 or jac.shape[1] < 1:
        raise ValueError(f"jac must be 2-D with >=1 column, got shape {jac.shape}")
    if jac.shape[1] == 1:
        return np.array([[1.0]])
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = np.corrcoef(jac, rowvar=False)
    return np.nan_to_num(np.asarray(corr, dtype=float))


def qr_redundancy(
    jac: Any, names: Sequence[str], tol: float = 1e-8
) -> dict[str, Any]:
    """Pivoted-QR redundancy detection on a column-normalised sensitivity matrix.

    Columns are normalised to unit norm first so units/magnitudes do not drive
    the pivot. Returns ``pivot_order`` (most important first), the numerical
    ``rank`` and the trailing ``redundant`` parameters that add no independent
    direction — the correlated/structurally redundant set to fix rather than fit.
    """
    from scipy.linalg import qr as scipy_qr

    jac = np.asarray(jac, dtype=float)
    names = list(names)
    if jac.ndim != 2 or jac.shape[1] != len(names):
        raise ValueError(
            f"jac must have {len(names)} columns, got shape {jac.shape}"
        )
    norms = np.linalg.norm(jac, axis=0)
    safe = np.where(norms > 0.0, norms, 1.0)
    jac_n = jac / safe
    _, r, piv = scipy_qr(jac_n, mode="economic", pivoting=True)
    diag = np.abs(np.diag(r))
    if diag.size == 0:
        rank = 0
    else:
        threshold = tol * float(diag.max())
        rank = int(np.sum(diag > threshold))
    order = [names[int(i)] for i in piv]
    return {
        "pivot_order": order,
        "rank": int(rank),
        "tol": float(tol),
        "redundant": order[rank:],
        "column_norms": [float(v) for v in norms],
    }
