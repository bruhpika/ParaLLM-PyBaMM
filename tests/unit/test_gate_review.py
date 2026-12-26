"""Unit tests for the human-readable approval gate review sheet."""

from __future__ import annotations

import json
from pathlib import Path

from pybamm_closed_loop.assembly.gate_review import render_gate_review


def _dossier(param: str, decision: str, value: float, unit: str) -> dict:
    return {
        "parameter": param,
        "decision": decision,
        "selected": {"value": value, "unit": unit, "method_class": "measured"},
        "evidence": {"source_id": "doc", "locator": "Table I"},
        "literature_value": {"method": "measured"},
        "recommendation": {"next_step": "human-resolved FIX: hold"},
    }


def test_render_gate_review_lists_pending_and_non_exportable():
    report = {
        "parameters": [
            _dossier("use_param", "USE", 17038.0, "mol.m-3"),
            _dossier("fix_param", "FIX", 0.75, "dimensionless"),
            _dossier("fit_param", "CALIBRATE", 1.0, "dimensionless"),
            _dossier("review_param", "REVIEW", 2.0, "dimensionless"),
        ]
    }
    pending = {
        "target": "t",
        "rubric_version": "rubric-v6",
        "generated": "2026-12-26T00:00:00+00:00",
        "approvals": [
            {
                "parameter": "use_param",
                "decision": "USE",
                "approved": False,
                "binding_sha256": "a" * 64,
            },
            {
                "parameter": "fix_param",
                "decision": "FIX",
                "approved": False,
                "binding_sha256": "b" * 64,
            },
        ],
    }
    text = render_gate_review(report, pending)
    assert "Pending entries:** 2" in text
    assert "## USE — 1 pending" in text
    assert "## FIX — 1 pending" in text
    assert "`use_param`" in text and "17038.0 mol.m-3" in text
    assert "`fix_param`" in text and "0.75 dimensionless" in text
    assert "Not in the gate — 2 parameter(s)" in text
    assert "`fit_param`" in text and "`review_param`" in text
    # The sheet never claims any human approval exists.
    assert "approved=true" not in text
    assert "all unapproved" in text.lower()


def test_render_gate_review_does_not_duplicate_non_exportable_in_gate():
    report = {"parameters": [_dossier("p", "FIX", 1.0, "V")]}
    pending = {
        "approvals": [
            {"parameter": "p", "decision": "FIX", "binding_sha256": "c" * 64}
        ]
    }
    text = render_gate_review(report, pending)
    assert "Not in the gate" not in text


def test_assemble_writes_gate_review_sheet(tmp_path, capsys):
    from pybamm_closed_loop.cli import main

    repo = Path(__file__).resolve().parents[2]
    assert main([
        "--config", str(tmp_path / "config.toml"), "init",
        "--workspace", str(tmp_path / "ws"), "--non-interactive",
    ]) == 0
    capsys.readouterr()
    out = tmp_path / "assembly"
    assert main([
        "--config", str(tmp_path / "config.toml"), "--quiet", "assemble",
        "--target", str(repo / "configs" / "v2" / "target_lgm50.yaml"),
        "--registry", str(repo / "data" / "registry" / "registry.json"),
        "--out", str(out),
    ]) == 0
    review = (out / "gate.review.md").read_text(encoding="utf-8")
    pending = json.loads((out / "gate.pending.json").read_text(encoding="utf-8"))
    assert "Approval gate review" in review
    for record in pending["approvals"][:5]:
        assert f"`{record['parameter']}`" in review
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert "gate.review.md" in manifest["outputs"]
    assert "gate.review.md" in manifest["outputs_sha256"]
