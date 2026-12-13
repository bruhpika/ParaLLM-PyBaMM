"""Step 2 regressions: exact candidate/quote value matching through the CLI.

Every case uses labelled synthetic candidates and documents. The quote is
verbatim in its document and names the quantity and electrode; only the
candidate value/unit pairing under test can cause a refusal. No live model
calls and no data/results edits.
"""

from __future__ import annotations

import io
import json
from contextlib import redirect_stdout
from pathlib import Path

from pybamm_closed_loop.cli import main

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_DIR = ROOT / "data" / "registry"

DIFF_QUOTE = "The negative particle diffusivity is 3.3e-14 m2 s-1 in this synthetic electrolyte."
WIDTH_QUOTE = "The negative electrode width is 5.86 um in this synthetic cell."
REFUSAL = "value is not supported by the recorded quote"


def _config(tmp_path: Path) -> list[str]:
    return ["--config", str(tmp_path / "config.toml")]


def _init(tmp_path: Path) -> None:
    assert main([*_config(tmp_path), "init", "--workspace",
                 str(tmp_path / "ws"), "--non-interactive"]) == 0


def _cli_json(tmp_path: Path, args: list[str]) -> dict:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = main([*_config(tmp_path), "--quiet", "--json", *args])
    output = buf.getvalue()
    assert rc == 0, f"CLI failed: {args}: {output}"
    return json.loads(output[output.index("{"):])


def _payload(name: str, value: float, unit: str, quote: str) -> dict:
    return {
        "parameter_name": name,
        "value": value,
        "unit": unit,
        "definition": f"SYNTHETIC definition for {name}",
        "material": "graphite-SiOx (SYNTHETIC fixture)" if name.startswith("neg_") else "SYNTHETIC",
        "temperature": 298.15,
        "cell_config": "LG M50 21700 (SYNTHETIC fixture)",
        "measurement_method": "measured by SEM (SYNTHETIC fixture)",
        "qualifier": "measured",
        "context": quote,
        "source": {"document_id": "synthetic", "locator": "Synthetic line 1", "quote": quote},
        "reported_uncertainty": None,
    }


def _promote(tmp_path: Path, name: str, value: float, unit: str, quote: str) -> tuple[int, Path, str]:
    _init(tmp_path)
    documents = tmp_path / "docs" / "synthetic"
    documents.mkdir(parents=True, exist_ok=True)
    (documents / "synthetic_fulltext.txt").write_text(
        f"SYNTHETIC FIXTURE -- NOT A REAL PAPER VALUE.\n{quote}\n", encoding="utf-8"
    )
    candidates = tmp_path / "candidates.json"
    candidates.write_text(json.dumps({"candidates": [{
        "payload": _payload(name, value, unit, quote),
    }]}), encoding="utf-8")

    validated_env = _cli_json(tmp_path, [
        "validate", str(candidates), "--documents", str(tmp_path / "docs"),
        "--registry", str(REGISTRY_DIR),
    ])
    result = validated_env["data"]["results"][0]
    assert result["state"] != "REJECTED", result
    validated = tmp_path / "validated.json"
    validated.write_text(json.dumps(validated_env), encoding="utf-8")
    digest = result["candidate_hash"]

    review = tmp_path / "review.json"
    review.write_text(json.dumps({"reviews": [{
        "parameter": name, "candidate_hash": digest,
        "reviewer": "SYNTHETIC-OWNER", "decision": "APPROVED",
        "timestamp": "2026-11-28T00:00:00Z",
        "reason": "SYNTHETIC labelled fixture for exact-value test",
    }]}), encoding="utf-8")

    out = tmp_path / "registry.json"
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = main([*_config(tmp_path), "--quiet", "--json", "promote",
                   str(validated), "--review", str(review),
                   "--documents", str(tmp_path / "docs"), "--out", str(out)])
    return rc, out, buf.getvalue()


def _assert_refused(tmp_path: Path, name: str, value: float, unit: str, quote: str) -> None:
    rc, out, text = _promote(tmp_path, name, value, unit, quote)
    assert rc == 2, text
    diagnostics = json.loads(text[text.index("{"):])["diagnostics"]
    assert diagnostics[0]["why"] == f"{name}: {REFUSAL}", diagnostics
    assert not out.exists()


def test_exact_diffusivity_value_is_promoted(tmp_path):
    rc, out, text = _promote(tmp_path, "neg_particle_diffusivity", 3.3e-14,
                             "m2 s-1", DIFF_QUOTE)
    assert rc == 0, text
    record = next(r for r in json.loads(out.read_text(encoding="utf-8"))
                  if r["canonical_id"] == "neg_particle_diffusivity")
    assert record["value"] == 3.3e-14
    assert record["normalized_value"] == 3.3e-14


def test_larger_diffusivity_value_is_refused(tmp_path):
    _assert_refused(tmp_path, "neg_particle_diffusivity", 9e-13, "m2 s-1", DIFF_QUOTE)


def test_smaller_diffusivity_value_is_refused(tmp_path):
    _assert_refused(tmp_path, "neg_particle_diffusivity", 1.5e-15, "m2 s-1", DIFF_QUOTE)


def test_canonical_value_in_original_unit_is_refused(tmp_path):
    """5.86e-06 um is not 5.86 um; the candidate's own unit is authoritative."""
    _assert_refused(tmp_path, "cell_electrode_width", 5.86e-06, "um", WIDTH_QUOTE)
