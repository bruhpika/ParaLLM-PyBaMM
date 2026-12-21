"""Controlled recalibration requests/execution via the calibration adapter.

No custom optimizers are implemented here. Execution is blocked unless an
explicit approval record is present and valid.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping

from .models import ApprovalDecision, RecalibrationRequest, RecalibrationResult, utc_now


def request_binding_sha256(request: RecalibrationRequest | Mapping[str, Any]) -> str:
    data = request.to_dict() if isinstance(request, RecalibrationRequest) else dict(request)
    # Approval status must not change the semantic binding of what is being approved.
    data = {k: v for k, v in data.items() if k not in {"approval", "status", "created"}}
    canonical = json.dumps(data, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_synthetic_recalibration_request(
    *,
    parameters: list[str],
    pybamm_names: list[str],
    bounds: dict[str, list[float]],
    initial_values: dict[str, float],
    true_values: dict[str, float],
    reason: str,
    parameter_set: str = "Chen2020",
    model_name: str = "DFN",
    conditions: list[dict[str, Any]] | None = None,
    noise_sigma_V: float = 0.001,
    seed: int = 20261127,
    maxiter: int = 40,
    method: str = "L-BFGS-B",
) -> RecalibrationRequest:
    conditions = conditions or [{"name": "1C", "steps": ["Discharge at 1C for 900 s"]}]
    fit_names = list(pybamm_names) or list(parameters)
    spec = {
        "kind": "synthetic",
        "synthetic": True,
        "parameter_set": parameter_set,
        "model_name": model_name,
        "true_values": true_values,
        "conditions": conditions,
        "noise_sigma_V": noise_sigma_V,
        "seed": seed,
        "fit_parameters": [
            {
                "name": name,
                "initial_value": float(initial_values[name]),
                "bounds": [float(bounds[name][0]), float(bounds[name][1])],
            }
            for name in fit_names
        ],
        "optimizer": {"method": method, "maxiter": int(maxiter), "jac": True},
        "cost": "SumSquaredError",
    }
    raw = json.dumps({"parameters": parameters, "pybamm_names": fit_names, "spec": spec, "reason": reason}, sort_keys=True, default=str)
    rid = "rr-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return RecalibrationRequest(
        request_id=rid,
        parameters=list(parameters),
        pybamm_names=list(pybamm_names),
        bounds={k: [float(v[0]), float(v[1])] for k, v in bounds.items()},
        initial_values={k: float(v) for k, v in initial_values.items()},
        objective="minimise voltage SSE on synthetic labelled data (SYNTHETIC demo, not experimental validation)",
        dataset_spec=spec,
        reason=reason,
        created=utc_now(),
        status="proposed",
    )


def approve_request(request: RecalibrationRequest, approval: ApprovalDecision) -> RecalibrationRequest:
    approval.validate()
    binding = request_binding_sha256(request)
    if approval.binding_sha256 and approval.binding_sha256 != binding:
        raise ValueError(
            f"approval binding mismatch: expected {binding}, got {approval.binding_sha256}"
        )
    approval.binding_sha256 = binding
    request.approval = approval
    request.status = "approved" if approval.approved else "rejected"
    return request


def execute_recalibration(request: RecalibrationRequest) -> RecalibrationResult:
    if request.approval is None or not request.approval.approved:
        return RecalibrationResult(
            request=request,
            executed=False,
            error="recalibration blocked: explicit approval is required before execution",
        )
    if request.approval.binding_sha256 != request_binding_sha256(request):
        return RecalibrationResult(
            request=request,
            executed=False,
            error="recalibration blocked: approval binding hash does not match request",
        )
    spec = request.dataset_spec or {}
    if spec.get("kind") != "synthetic":
        return RecalibrationResult(
            request=request,
            executed=False,
            error=f"unsupported dataset_spec.kind {spec.get('kind')!r}; only 'synthetic' is implemented",
        )
    try:
        from ..calibration.fitting import FitSpec, build_problem, run_fit
        from ..calibration.synthetic import SyntheticCondition, SyntheticSpec, generate_datasets
    except Exception as exc:  # pragma: no cover - exercised in env-dependent tests
        return RecalibrationResult(
            request=request,
            executed=False,
            error=(
                "recalibration unavailable in this environment (requires pybop ecosystem): "
                f"{type(exc).__name__}: {exc}"
            ),
        )

    synth = SyntheticSpec(
        parameter_set=spec["parameter_set"],
        model_name=spec["model_name"],
        true_values={k: float(v) for k, v in spec["true_values"].items()},
        conditions=[SyntheticCondition(**c) for c in spec["conditions"]],
        noise_sigma_V=float(spec["noise_sigma_V"]),
        seed=int(spec["seed"]),
        description="SYNTHETIC closed-loop recalibration demo (not experimental validation)",
    )
    datasets = generate_datasets(synth)
    fit = FitSpec(
        parameter_set=spec["parameter_set"],
        model_name=spec["model_name"],
        fit_parameters=[
            # FitSpec/FitParameter imported lazily below
        ],
        cost=spec.get("cost", "SumSquaredError"),
        method=spec.get("optimizer", {}).get("method", "L-BFGS-B"),
        maxiter=int(spec.get("optimizer", {}).get("maxiter", 40)),
        jac=bool(spec.get("optimizer", {}).get("jac", True)),
        description="SYNTHETIC closed-loop recalibration demo (not experimental validation)",
    )
    # Build FitParameter objects without top-level import.
    from ..calibration.fitting import FitParameter
    fit.fit_parameters = [
        FitParameter(p["name"], float(p["initial_value"]), (float(p["bounds"][0]), float(p["bounds"][1])))
        for p in spec["fit_parameters"]
    ]
    fit.validate()

    problem, build_info = build_problem([(name, ds) for name, ds, _meta in datasets], fit)
    report = run_fit(problem, fit, truth=synth.true_values)
    report["synthetic"] = True
    report["label"] = "SYNTHETIC — not experimental validation"
    report["build_info"] = build_info
    report["dataset_meta"] = [meta for _name, _ds, meta in datasets]
    request.status = "executed"
    return RecalibrationResult(request=request, executed=True, report=report)
