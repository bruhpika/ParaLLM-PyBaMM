"""Deterministic unit tests for table-aware chunking and weighted RRF."""

from __future__ import annotations

import pytest

from pybamm_closed_loop.literature.chunking import (
    Chunk,
    audit_chunks,
    chunk_document,
    estimate_tokens,
)
from pybamm_closed_loop.literature.dense import hybrid_ids, reciprocal_rank_fusion

TABLE_DOC = """Intro prose about the cell.

Table 1. Values at 298 K.
Parameter Unit Value Ref
radius um 5.86 2.0 1
porosity - 0.25 1.0 2
thickness um 75.0 3.0 3
diffusivity 1e-14 2.1 4

Closing prose after the table.
"""


def test_chunk_document_is_deterministic_and_preserves_offsets():
    first = chunk_document(
        "doc", TABLE_DOC, max_tokens=35, max_chars=180, overlap_tokens=0
    )
    second = chunk_document(
        "doc", TABLE_DOC, max_tokens=35, max_chars=180, overlap_tokens=0
    )
    assert [c.to_dict() for c in first] == [c.to_dict() for c in second]
    assert [c.chunk_id for c in first] == [
        f"doc#chunk{i:05d}" for i in range(len(first))
    ]
    for chunk in first:
        assert isinstance(chunk, Chunk)
        assert chunk.text == TABLE_DOC[chunk.char_start : chunk.char_end]
        assert chunk.text


def test_prose_chunks_respect_token_and_character_budgets_with_overlap():
    text = " ".join(
        f"Sentence {i} discusses electrode porosity and diffusivity values."
        for i in range(40)
    )
    chunks = chunk_document(
        "prose", text, max_tokens=30, max_chars=180, overlap_tokens=12
    )
    assert len(chunks) > 1
    assert all(not c.is_table for c in chunks)
    for chunk in chunks:
        assert estimate_tokens(chunk.index_text) <= 30
        assert len(chunk.index_text) <= 180
        assert chunk.text == text[chunk.char_start : chunk.char_end]
    # Consecutive chunks overlap at a whole-unit boundary.
    for left, right in zip(chunks, chunks[1:], strict=False):
        assert right.char_start < left.char_end
        assert right.text[0] == text[right.char_start]
    report = audit_chunks(chunks, max_tokens=30, max_chars=180)
    assert report.n_over_token_budget == 0
    assert report.n_over_char_budget == 0


def test_small_table_is_kept_intact_as_one_table_chunk():
    chunks = chunk_document(
        "doc", TABLE_DOC, max_tokens=200, max_chars=1000, overlap_tokens=0
    )
    table_chunks = [c for c in chunks if c.is_table]
    assert len(table_chunks) == 1
    table = table_chunks[0]
    assert table.text == TABLE_DOC[table.char_start : table.char_end]
    for expected in (
        "Table 1. Values at 298 K.",
        "Parameter Unit Value Ref",
        "radius um 5.86 2.0 1",
        "diffusivity 1e-14 2.1 4",
    ):
        assert expected in table.text
    assert table.table_caption == "Table 1. Values at 298 K."
    assert table.table_header == ("Parameter Unit Value Ref",)
    assert "Table 1. Values at 298 K." in table.index_text


def test_large_table_splits_on_row_boundaries_with_header_context():
    rows = [
        f"row{i} r{i} {i + 1}.0 {i + 2}.0 {i + 3}.0"
        for i in range(12)
    ]
    text = (
        "Table 2. Long table.\n"
        "Parameter Symbol Value Unit Ref\n"
        + "\n".join(rows)
        + "\n"
    )
    chunks = chunk_document(
        "tab", text, max_tokens=50, max_chars=240, overlap_tokens=0
    )
    table_chunks = [c for c in chunks if c.is_table]
    assert len(table_chunks) > 1
    for chunk in table_chunks:
        assert "Table 2. Long table." in chunk.index_text
        assert "Parameter Symbol Value Unit Ref" in chunk.index_text
        assert estimate_tokens(chunk.index_text) <= 50
        assert len(chunk.index_text) <= 240
        assert chunk.text == text[chunk.char_start : chunk.char_end]
        # Every row stays whole (it fits within budget on its own).
        for line in chunk.text.splitlines():
            assert line in rows
    covered = "\n".join(c.text for c in table_chunks)
    for row in rows:
        assert row in covered
    assert audit_chunks(table_chunks, max_tokens=50, max_chars=240).n_over_token_budget == 0


def test_rrf_default_is_unchanged_and_weights_change_ranking():
    assert reciprocal_rank_fusion([["a", "b"], ["b", "a"]])[:2] == ["a", "b"]
    equal = reciprocal_rank_fusion([["a", "b"], ["b", "a"]], weights=[1.0, 1.0])
    assert equal == reciprocal_rank_fusion([["a", "b"], ["b", "a"]])
    bm25_heavy = reciprocal_rank_fusion(
        [["a", "b"], ["b", "a"]], weights=[3.0, 1.0]
    )
    dense_heavy = reciprocal_rank_fusion(
        [["a", "b"], ["b", "a"]], weights=[1.0, 3.0]
    )
    assert bm25_heavy[:2] == ["a", "b"]
    assert dense_heavy[:2] == ["b", "a"]
    assert hybrid_ids(["a", "b"], ["c", "a"], weights=[1.0, 0.0])[:2] == ["a", "b"]


def test_rrf_rejects_bad_weights_and_k():
    with pytest.raises(ValueError):
        reciprocal_rank_fusion([["a"], ["b"]], weights=[1.0])
    with pytest.raises(ValueError):
        reciprocal_rank_fusion([["a"]], weights=[-1.0])
    with pytest.raises(ValueError):
        reciprocal_rank_fusion([["a"]], weights=[float("nan")])
    with pytest.raises(ValueError):
        reciprocal_rank_fusion([["a"]], k=-1)


def test_chunk_document_validates_configuration():
    with pytest.raises(ValueError):
        chunk_document("", "text")
    with pytest.raises(ValueError):
        chunk_document("d", "text", max_tokens=0)
    with pytest.raises(ValueError):
        chunk_document("d", "text", max_chars=0)
    with pytest.raises(ValueError):
        chunk_document("d", "text", overlap_tokens=-1)
    with pytest.raises(ValueError):
        chunk_document("d", "text", max_tokens=10, overlap_tokens=10)
