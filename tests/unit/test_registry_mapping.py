"""Unit tests: registry mapping helpers (registry/mapping.py).

Branch coverage for the explicit PyBaMM mapping loader, the PyBOP
declaration filter and the ParameterValues overlay. A duck-typed stub store
is used where only ``all_records()`` matters; the real ``RegistryStore`` path
is covered by ``test_registry_model.py``.
"""

from __future__ import annotations

import json

import pytest

from pybamm_closed_loop.registry import mapping
from pybamm_closed_loop.registry.mapping import (
    approved_pair,
    build_pybamm_name_index,
    canonical_for_pybamm,
    load_explicit_pybamm_mapping,
    overlay_to_parameter_values,
    pybop_declarations,
)
from pybamm_closed_loop.registry.model import (
    ParameterRecord,
    ParameterStatus as PS,
    ReviewState as RS,
    SourceRef,
    ValueEntry,
)
from pybamm_closed_loop.registry.store import RegistryStore

NAME = "Negative electrode active material volume fraction"


def _record(cid="neg_x", *, names=(NAME,), value=0.5, pybop_mapping=None,
            compatibility=None):
    return ParameterRecord(
        canonical_id=cid,
        pybamm_names=list(names),
        pybop_mapping=pybop_mapping,
        definition="test",
        value=value,
        value_unit="dimensionless",
        normalized_value=value if isinstance(value, (int, float)) else None,
        normalized_value_unit="fraction",
        status=PS.LITERATURE_DERIVED,
        source_id="10.x/test",
        source_location="Table I",
        evidence=ValueEntry(
            value=value if isinstance(value, (int, float)) else 0.5,
            unit="-",
            source=SourceRef(document_id="doc1", locator="Table I"),
            kind=PS.LITERATURE_DERIVED,
        ),
        conditions={},
        method="measured",
        reported_uncertainty=None,
        validation_state=RS.ACCEPTED,
        compatibility=compatibility or {},
    )


class _StubStore:
    def __init__(self, records):
        self._records = list(records)

    def all_records(self):
        return list(self._records)

    def get(self, canonical_id):
        for record in self._records:
            if record.canonical_id == canonical_id:
                return record
        raise KeyError(canonical_id)


def _write_mapping(tmp_path, payload):
    path = tmp_path / "mapping.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class TestLoadExplicitMapping:
    def test_non_list_refused(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mapping, "EXPLICIT_MAPPING_PATH", _write_mapping(tmp_path, {"a": 1}))
        with pytest.raises(ValueError, match="not a JSON list"):
            load_explicit_pybamm_mapping()

    def test_records_without_canonical_id_filtered(self, tmp_path, monkeypatch):
        path = _write_mapping(tmp_path, [
            {"canonical_id": "a", "pybamm_names": ["A [m]"]},
            {"pybamm_names": ["orphan [m]"]},
            "not-a-record",
            {"canonical_id": "b"},  # no pybamm_names -> empty list
        ])
        monkeypatch.setattr(mapping, "EXPLICIT_MAPPING_PATH", path)
        result = load_explicit_pybamm_mapping()
        assert result == {"a": ["A [m]"], "b": []}


class TestNameIndex:
    def test_index_and_lookup(self, tmp_path):
        store = RegistryStore(tmp_path)
        store.upsert(_record("neg_x"), actor="tester", note="t")
        index = build_pybamm_name_index(store)
        assert index[NAME] == "neg_x"
        assert canonical_for_pybamm(store, NAME) == "neg_x"

    def test_unknown_name_returns_none(self, tmp_path):
        store = RegistryStore(tmp_path)
        store.upsert(_record("neg_x"), actor="tester", note="t")
        assert canonical_for_pybamm(store, "No such parameter [m]") is None


def _pybop_record(cid="neg_x", **kwargs):
    kwargs.setdefault("pybop_mapping", {
        "applicable": True, "recommended": True,
        "bounds": [0.0, 1.0], "initial_guesses": [0.5], "notes": "n",
    })
    return _record(cid, **kwargs)


class TestPybopDeclarations:
    def test_happy_path_fields(self):
        decls = pybop_declarations(_StubStore([_pybop_record()]))
        assert len(decls) == 1
        assert decls[0]["canonical_id"] == "neg_x"
        assert decls[0]["pybamm_name"] == NAME
        assert decls[0]["bounds"] == [0.0, 1.0]
        assert decls[0]["initial_guesses"] == [0.5]

    def test_id_filter_excludes_others(self):
        store = _StubStore([_pybop_record("keep"), _pybop_record("skip")])
        decls = pybop_declarations(store, canonical_ids=["keep"])
        assert [d["canonical_id"] for d in decls] == ["keep"]

    def test_not_applicable_excluded(self):
        rec = _record(pybop_mapping={"applicable": False, "recommended": True})
        assert pybop_declarations(_StubStore([rec])) == []

    def test_missing_mapping_excluded(self):
        assert pybop_declarations(_StubStore([_record(pybop_mapping=None)])) == []

    def test_unrecommended_excluded_unless_included(self):
        rec = _record(pybop_mapping={"applicable": True, "recommended": False})
        store = _StubStore([rec])
        assert pybop_declarations(store) == []
        assert len(pybop_declarations(store, include_unrecommended=True)) == 1

    def test_no_pybamm_names_excluded(self):
        rec = _pybop_record(names=())
        assert pybop_declarations(_StubStore([rec])) == []

    def test_function_valued_excluded(self):
        rec = _pybop_record(compatibility={"function_valued": True})
        assert pybop_declarations(_StubStore([rec])) == []


class TestOverlay:
    def test_differing_scalar_included_equal_excluded(self):
        store = _StubStore([_record(value=0.5)])
        assert overlay_to_parameter_values(store, {NAME: 0.9}) == {NAME: 0.5}
        assert overlay_to_parameter_values(store, {NAME: 0.5}) == {}

    def test_name_not_in_values_skipped(self):
        store = _StubStore([_record(value=0.5)])
        assert overlay_to_parameter_values(store, {"Other [m]": 1.0}) == {}

    def test_callable_current_skipped(self):
        store = _StubStore([_record(value=0.5)])
        assert overlay_to_parameter_values(store, {NAME: lambda x: x}) == {}

    def test_callable_record_value_skipped(self):
        store = _StubStore([_record(value=lambda x: x)])
        assert overlay_to_parameter_values(store, {NAME: 0.9}) == {}

    def test_non_numeric_values_skipped(self):
        store = _StubStore([_record(value="not-a-number")])
        assert overlay_to_parameter_values(store, {NAME: 0.9}) == {}
        store2 = _StubStore([_record(value=0.5)])
        assert overlay_to_parameter_values(store2, {NAME: "not-a-number"}) == {}


class TestApprovedPair:
    def test_pair_resolved(self, tmp_path):
        store = RegistryStore(tmp_path)
        store.upsert(_record("neg_electrode_active_material_volume_fraction"),
                     actor="tester", note="t")
        store.upsert(_record("pos_electrode_active_material_volume_fraction"),
                     actor="tester", note="t")
        neg, pos = approved_pair(store)
        assert neg.canonical_id == "neg_electrode_active_material_volume_fraction"
        assert pos.canonical_id == "pos_electrode_active_material_volume_fraction"
