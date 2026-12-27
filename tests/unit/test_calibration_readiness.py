from pybamm_closed_loop.calibration.readiness import build_readiness_report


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
