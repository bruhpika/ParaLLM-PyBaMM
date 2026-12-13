"""Unit tests: table-aware evidence detection (literature/evidence.py).

Deterministic coverage for ``detect_table_blocks``, ``table_header_context``
and ``table_window`` with synthetic text. One known limitation is pinned
deliberately: the signal-2 preceding-header walk starts at the numeric line
itself, so ``head`` is always empty and two-line numeric runs are never
detected even when a header precedes them (only 3+ line runs are). Fixing
that changes evidence windows for the frozen V2.5 benchmarks, so it is
recorded here as a limitation, not patched over in a coverage pass.
"""

from __future__ import annotations

from pybamm_closed_loop.literature.evidence import (
    detect_table_blocks,
    table_header_context,
    table_window,
)

CAPTION_TABLE = (
    "Measurements were made on the LG M50 cell.\n"
    "Parameter Symbol Value Unit\n"
    "Table 1. Particle properties of the electrodes.\n"
    "Particle radius r 5.86 um\n"
    "Porosity eps 0.25 -\n"
    "a) Measured at 298 K.\n"
    "All values at 298 K.\n"
)

FOOTNOTE_TABLE = (
    "Table 3. Values.\n"
    "Parameter Unit Value\n"
    "radius um 5.86 2.0\n"
    "porosity - 0.25 1.0\n"
    "a) Measured at 298 K.\n"
)


class TestDetectTableBlocks:
    def test_caption_table_detected_with_header_row(self):
        blocks = detect_table_blocks(FOOTNOTE_TABLE)
        assert len(blocks) == 1
        block = blocks[0]
        assert block.caption.startswith("Table 3")
        assert block.header == ["Parameter Unit Value"]
        assert block.rows == ["radius um 5.86 2.0", "porosity - 0.25 1.0"]

    def test_caption_table_first_numeric_row_kept(self):
        blocks = detect_table_blocks(CAPTION_TABLE)
        assert len(blocks) == 1
        assert blocks[0].caption.startswith("Table 1")
        assert "Particle radius r 5.86 um" in blocks[0].text

    def test_footnote_attached_after_rows(self):
        blocks = detect_table_blocks(FOOTNOTE_TABLE)
        assert blocks[0].footnotes == ["a) Measured at 298 K."]

    def test_three_line_numeric_run_without_caption(self):
        text = (
            "radius 5.86 um 2.0\n"
            "porosity 0.25 1.0\n"
            "thickness 3.4 m 1.5\n"
        )
        blocks = detect_table_blocks(text)
        assert len(blocks) == 1
        assert blocks[0].header == []
        assert len(blocks[0].rows) == 3

    def test_two_line_run_without_header_rejected(self):
        # Guard: a two-line numeric run needs a preceding header (and see the
        # module docstring: the header walk is currently dead, so this also
        # covers the with-header case below).
        text = "radius 5.86 um 2.0\nporosity 0.25 1.0\n"
        assert detect_table_blocks(text) == []

    def test_two_line_run_with_header_currently_rejected(self):
        # KNOWN LIMITATION (pinned 2026-12-13): the head_start walk breaks on
        # the numeric line itself, so the header is never captured.
        text = (
            "Parameter Unit Value\n"
            "radius um 5.86 2.0\n"
            "porosity - 0.25 1.0\n"
        )
        assert detect_table_blocks(text) == []

    def test_plain_prose_no_blocks(self):
        assert detect_table_blocks("Just prose.\nNo tables here at all.\n") == []


class TestTableHeaderContext:
    def test_header_line_above_block_returned(self):
        ctx = table_header_context(CAPTION_TABLE, "Particle radius r 5.86 um")
        assert ctx == "Parameter Symbol Value Unit"

    def test_caption_fallback_when_no_lines_above(self):
        text = (
            "Table 2. Stuff.\n"
            "radius um 5.86 2.0\n"
            "porosity - 0.25 1.0\n"
        )
        assert table_header_context(text, "radius um 5.86 2.0") == "Table 2. Stuff."

    def test_probe_not_found_returns_empty(self):
        assert table_header_context(CAPTION_TABLE, "not present anywhere") == ""


class TestTableWindow:
    def test_probe_inside_row_expands_to_block(self):
        window, used = table_window(CAPTION_TABLE, "Particle radius r 5.86 um")
        assert used is True
        assert "Table 1" in window
        assert "Particle radius" in window

    def test_probe_outside_table_not_expanded(self):
        _, used = table_window(CAPTION_TABLE, "Measurements were made")
        assert used is False
