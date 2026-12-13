"""Unit tests: extraction schema validation branches (registry/model.py).

``validate_extraction_schema`` is on the trust path (promote re-runs
validation and refuses on schema failure), so its refusal branches are pinned
here. (The former private ``_schema_ok`` helper had no callers and was removed
as dead code during the 2026-12-13 coverage pass.)
"""

from __future__ import annotations

import pytest

from pybamm_closed_loop.registry.model import validate_extraction_schema


def _valid_payload(**overrides):
    payload = {
        "parameter_name": "particle radius",
        "value": 5.86,
        "unit": "um",
        "definition": "particle radius",
        "material": "graphite",
        "temperature": None,
        "cell_config": "LG M50",
        "measurement_method": "SEM",
        "qualifier": "measured",
        "context": "measurement",
        "source": {"document_id": "paper", "quote": "measurement"},
        "reported_uncertainty": None,
    }
    payload.update(overrides)
    return payload


class TestValidateExtractionSchema:
    def test_valid_payload(self):
        ok, reason = validate_extraction_schema(_valid_payload())
        assert ok is True
        assert reason == "ok"

    def test_non_dict_payload(self):
        ok, reason = validate_extraction_schema(["not", "a", "dict"])
        assert ok is False
        assert reason == "payload is not an object"

    def test_missing_keys_listed(self):
        payload = _valid_payload()
        del payload["unit"]
        del payload["value"]
        ok, reason = validate_extraction_schema(payload)
        assert ok is False
        assert "missing required keys" in reason
        assert "unit" in reason and "value" in reason

    @pytest.mark.parametrize("bad", [True, None, [1.0], {"v": 1}])
    def test_non_numeric_value_refused(self, bad):
        ok, reason = validate_extraction_schema(_valid_payload(value=bad))
        assert ok is False
        assert reason == "value is not numeric"

    def test_string_value_must_be_numeric(self):
        ok, reason = validate_extraction_schema(_valid_payload(value="abc"))
        assert ok is False
        assert reason == "value is not numeric"

    def test_numeric_string_value_accepted(self):
        ok, _ = validate_extraction_schema(_valid_payload(value="5.86"))
        assert ok is True

    def test_int_value_accepted(self):
        ok, _ = validate_extraction_schema(_valid_payload(value=5))
        assert ok is True

    def test_invalid_qualifier_refused(self):
        ok, reason = validate_extraction_schema(_valid_payload(qualifier="guessed"))
        assert ok is False
        assert "qualifier must be one of" in reason

    @pytest.mark.parametrize(
        "source",
        [
            "not-a-dict",
            {},
            {"document_id": ""},
            {"quote": "no document id"},
            None,
        ],
    )
    def test_source_without_document_id_refused(self, source):
        ok, reason = validate_extraction_schema(_valid_payload(source=source))
        assert ok is False
        assert reason == "source must carry a document_id"
