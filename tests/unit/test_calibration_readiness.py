import json

from pybamm_closed_loop.calibration.readiness import (
    build_multiseed_readiness_report,
    build_readiness_report,
    name_to_canonical_id,
)


def test_build_readiness_report_joins_and_summarizes() -> None:
    report = build_readiness_report(
        [
            {"name": "a", "status": "CALIBRATE"},
            {"name": "b", "status": "CALIBRATE"},
            {"name": "c", "status": "CALIBRATE"},
            {"name": "d", "status": "CALIBRATE"},
        ],
        observability_rows=[{"name": "a", "bucket": "high"}, {"name": "b", "bucket": "low"}],
        staged_recovery_rows=[
            {"name": "a", "stage": "stage_b", "rel_error_pct": 3.0},
            {"name": "b", "stage": "stage_e", "rel_error_pct": 18.0},
            {"name": "c", "stage": "stage_f", "rel_error_pct": 30.0},
        ],
        data_gaps={"c": "no approved experimental dataset"},
        source_label="test",
    )
    assert report["summary"] == {
        "n_params": 4,
        "n_synthetic_recovered_le_10pct": 1,
        "n_synthetic_recovered_le_25pct": 2,
        "n_synthetic_weak_gt_25pct": 1,
        "n_not_evaluated": 1,
        "n_with_data_gap_note": 1,
    }
    rows = {r["name"]: r for r in report["parameters"]}
    assert rows["a"]["readiness"] == "synthetic_recovered_le_10pct"
    assert rows["b"]["observability"] == "low"
    assert rows["c"]["data_gap_note"] == "no approved experimental dataset"
    assert rows["d"]["readiness"] == "not_evaluated"
    assert "not identifiability" in report["label"]


def _multiseed_fixture() -> tuple[dict, dict]:
    names = name_to_canonical_id()
    cation = "Cation transference number"
    elyte_cond = "Electrolyte conductivity [S.m-1]"
    pos_ocp = "Positive electrode OCP [V]"
    assembly = {
        "parameters": [
            {
                "parameter": names[cation],
                "decision": "CALIBRATE",
                "identifiability": {
                    "status": "OBSERVABLE",
                    "action": "CALIBRATE",
                    "protocols": ["0.5C", "1C", "2C"],
                },
            },
            {
                "parameter": names[elyte_cond],
                "decision": "CALIBRATE",
                "identifiability": {
                    "status": "OBSERVABLE",
                    "action": "CALIBRATE",
                    "protocols": ["0.5C", "1C"],
                },
            },
            {
                "parameter": names[pos_ocp],
                "decision": "CALIBRATE",
                "identifiability": {
                    "status": "OBSERVABLE",
                    "action": "CALIBRATE",
                    "protocols": ["0.5C", "1C", "2C"],
                },
            },
            {
                "parameter": "ambient_temperature",
                "decision": "FIX",
                "identifiability": {
                    "status": "OBSERVABLE",
                    "action": "FIX",
                    "protocols": ["0.5C"],
                },
            },
        ]
    }
    multiseed = {
        "n_seeds": 5,
        "common_within_10pct_names": [],
        "common_within_25pct_names": [elyte_cond],
        "summary": {
            "held_out_staged_mean_rmse_V_mean": 0.003,
            "held_out_staged_mean_rmse_V_std": 0.001,
            "stage_d_max_abs_corr_mean": 0.6,
            "stage_d_condition_number_mean": 9.5,
        },
        "parameters": [
            {
                "name": cation,
                "n": 5,
                "rel_error_pct_mean": 50.0,
                "rel_error_pct_std": 10.0,
                "n_within_10pct": 0,
                "n_within_25pct": 0,
            },
            {
                "name": elyte_cond,
                "n": 5,
                "rel_error_pct_mean": 8.0,
                "rel_error_pct_std": 2.0,
                "n_within_10pct": 4,
                "n_within_25pct": 5,
            },
            {
                "name": pos_ocp,
                "n": 5,
                "rel_error_pct_mean": 20.0,
                "rel_error_pct_std": 1.0,
                "n_within_10pct": 0,
                "n_within_25pct": 4,
            },
        ],
    }
    return assembly, multiseed


def test_build_multiseed_readiness_report_joins_observability_and_multiseed() -> None:
    assembly, multiseed = _multiseed_fixture()
    report = build_multiseed_readiness_report(
        assembly,
        multiseed,
        data_gap_note="gap",
        source_label="unit-test",
    )
    assert report["source_label"] == "unit-test"
    assert report["scope_flags"] == {
        "synthetic_only": True,
        "experimental_validation_claimed": False,
        "identifiability_proven": False,
        "registry_values_written": False,
        "dossier_decisions_changed": False,
    }
    rows = {r["name"]: r for r in report["parameters"]}
    assert len(rows) == 3
    assert "Ambient temperature [K]" not in rows
    elyte = rows["Electrolyte conductivity [S.m-1]"]
    assert elyte["canonical_id"] == "electrolyte_conductivity"
    assert elyte["observability"] == "OBSERVABLE"
    assert elyte["observability_action"] == "CALIBRATE"
    assert elyte["protocols"] == ["0.5C", "1C"]
    assert elyte["rel_error_pct"] == 8.0
    assert elyte["rel_error_pct_std"] == 2.0
    assert elyte["n_seeds"] == 5
    assert elyte["n_within_10pct"] == 4
    assert elyte["n_within_25pct"] == 5
    assert elyte["readiness"] == "synthetic_recovered_le_10pct"
    assert report["summary"]["n_params"] == 3
    assert report["summary"]["n_observability_joined"] == 3
    assert report["summary"]["n_seeds"] == 5
    assert report["summary"]["held_out_staged_mean_rmse_V_mean"] == 0.003
    assert json.loads(json.dumps(report)) == report
    again = build_multiseed_readiness_report(
        assembly,
        multiseed,
        data_gap_note="gap",
        source_label="unit-test",
    )
    assert again == report


def test_build_multiseed_readiness_report_distinguishes_common_intersection_counts() -> None:
    assembly, multiseed = _multiseed_fixture()
    report = build_multiseed_readiness_report(
        assembly,
        multiseed,
        data_gap_note="gap",
        source_label="unit-test",
    )
    summary = report["summary"]
    assert summary["n_synthetic_recovered_le_10pct"] == 1
    assert summary["n_synthetic_recovered_le_25pct"] == 2
    assert summary["n_mean_within_10pct"] == 1
    assert summary["n_mean_within_25pct"] == 2
    assert summary["n_common_within_10pct"] == 0
    assert summary["n_common_within_25pct"] == 1
    rows = {r["name"]: r for r in report["parameters"]}
    assert rows["Cation transference number"]["readiness"] == "synthetic_weak_gt_25pct"
    assert rows["Positive electrode OCP [V]"]["readiness"] == "synthetic_recovered_le_25pct"
    assert rows["Electrolyte conductivity [S.m-1]"]["common_within_25pct"] is True
    assert rows["Positive electrode OCP [V]"]["common_within_25pct"] is False


def test_build_multiseed_readiness_report_passes_data_gap_note_unchanged() -> None:
    assembly, multiseed = _multiseed_fixture()
    note = "No approved experimental dataset in-repo; synthetic only (rules 7/8)."
    report = build_multiseed_readiness_report(
        assembly,
        multiseed,
        data_gap_note=note,
        source_label="unit-test",
    )
    assert {r["data_gap_note"] for r in report["parameters"]} == {note}
    assert report["summary"]["n_with_data_gap_note"] == 3

    no_gap = build_multiseed_readiness_report(
        assembly,
        multiseed,
        data_gap_note=None,
        source_label="unit-test",
    )
    assert {r["data_gap_note"] for r in no_gap["parameters"]} == {None}
    assert no_gap["summary"]["n_with_data_gap_note"] == 0
