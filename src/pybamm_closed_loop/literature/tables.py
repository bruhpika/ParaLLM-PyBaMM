"""Table-region detection helpers for evidence windows (V2.5).

Pure structural extraction from ``literature/evidence.py`` — no logic change.
The deterministic table-detection primitives and their regexes live here, and
``evidence.py`` re-exports every symbol so all existing imports keep working.

This module must NOT import from ``evidence.py`` (that would create a circular
import); it depends only on ``re``, the standard library and
``registry.textnorm``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from ..registry.textnorm import ascii_fold

# Opt-in cell-product patterns (V2.5 evidence expansion). Default-off so the
# frozen v25/v26/v27/v28 evidence stays byte-identical. These are literal
# product names from the source documents, never generated values.
_CELL_PRODUCT_RE = re.compile(
    r"\b(?:inr\s?21700\s?[-–—]\s?(?:50e|30t)|2032\s+coin\s+cells?)\b",
    re.IGNORECASE,
)

_TABLE_CAPTION_RE = re.compile(r"^\s*(?:Table|Tab\.|TABLE)\s*\d+", re.IGNORECASE)
_NUMERIC_RE = re.compile(r"[-+]?\d[\d.,]*\s*(?:[·x×]\s*10\s*[−-]?\s*\d+)?")
_FOOTNOTE_RE = re.compile(r"^\s*[a-z]\)|\([a-z]\)|^\s*\d+\)\s", re.IGNORECASE)


@dataclass
class TableBlock:
    """A detected table region: caption, header rows, body rows and footnotes."""

    start: int
    end: int
    caption: str
    header: list[str] = field(default_factory=list)
    rows: list[str] = field(default_factory=list)
    footnotes: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        parts = [self.caption] + self.header + self.rows + self.footnotes
        return "\n".join(p for p in parts if p)

    def to_dict(self) -> dict[str, Any]:
        return {
            "start": self.start,
            "end": self.end,
            "caption": " ".join(self.caption.split())[:300],
            "n_header": len(self.header),
            "n_rows": len(self.rows),
            "n_footnotes": len(self.footnotes),
        }


def detect_table_blocks(text: str, max_gap: int = 2) -> list[TableBlock]:
    """Detect table regions in extracted PDF text (deterministic heuristic).

    Two entry signals are used, because published tables are inconsistent:

    1. an explicit caption (``Table N`` / ``Tab. N``), or
    2. a run of >= 2 consecutive lines that each carry >= 2 numeric tokens
       (the numeric body of a table), optionally preceded by up to 3
       descriptive/header lines.

    Trailing footnote lines (``a)``, ``(1)`` ...) are attached, and the first
    body row is kept as the header when it carries unit/symbol words.
    """
    lines = text.splitlines(keepends=True)
    offsets: list[int] = []
    pos = 0
    for line in lines:
        offsets.append(pos)
        pos += len(line)

    def numeric_count(line: str) -> int:
        return len(_NUMERIC_RE.findall(line))

    blocks: list[TableBlock] = []
    i = 0
    n = len(lines)
    while i < n:
        if _TABLE_CAPTION_RE.match(lines[i]):
            caption = lines[i].strip()
            j = i + 1
            body: list[str] = []
            gap = 0
            while j < n:
                line = lines[j]
                if not line.strip():
                    gap += 1
                    if gap > max_gap:
                        break
                    j += 1
                    continue
                gap = 0
                if _FOOTNOTE_RE.match(line):
                    break
                if numeric_count(line) < 2:
                    if not body and j - i <= 3:
                        body.append(line.strip())
                        j += 1
                        continue
                    break
                body.append(line.strip())
                j += 1
            if body:
                blocks.append(
                    _make_block(text, offsets, i, j, caption, body)
                )
            i = max(j, i + 1)
            continue

        # signal 2: a numeric body run, with up to 3 preceding descriptive lines
        if numeric_count(lines[i]) >= 2:
            j = i
            run: list[str] = []
            while j < n and lines[j].strip() and numeric_count(lines[j]) >= 2:
                run.append(lines[j].strip())
                j += 1
            if len(run) >= 2 and j - i <= 30:
                head_start = i
                while head_start > 0 and i - head_start < 3 and lines[head_start].strip():
                    if numeric_count(lines[head_start]) >= 2:
                        break
                    head_start -= 1
                head = [lines[h].strip() for h in range(head_start, i) if lines[h].strip()]
                # a two-line numeric run is only a table when a real header
                # (unit/symbol/parameter words) precedes it
                has_header = any(
                    re.search(r"\b(unit|symbol|parameter|property|quantity)\b", h, re.IGNORECASE)
                    for h in head
                )
                if len(run) < 3 and not has_header:
                    i = j
                    continue
                blocks.append(_make_block(text, offsets, head_start, j, "", head + run))
                i = j
                continue
        i += 1
    return blocks


def _make_block(
    text: str,
    offsets: list[int],
    start_i: int,
    end_i: int,
    caption: str,
    body: list[str],
) -> TableBlock:
    """Split a detected region into caption / header / rows / footnotes."""
    footnotes: list[str] = []
    k = end_i
    while k < len(offsets) and offsets[k] < len(text):
        line = text[offsets[k] : text.find("\n", offsets[k]) if text.find("\n", offsets[k]) != -1 else len(text)]
        if not line.strip() or not _FOOTNOTE_RE.match(line):
            break
        footnotes.append(line.strip())
        k += 1
    header: list[str] = []
    rows = list(body)
    if body and re.search(r"\b(unit|symbol|parameter|property|quantity)\b", body[0], re.IGNORECASE):
        header = [body[0]]
        rows = body[1:]
    end = offsets[min(k, len(offsets)) - 1] if k > start_i else offsets[start_i]
    return TableBlock(
        start=offsets[start_i],
        end=min(len(text), end + 1),
        caption=caption,
        header=header,
        rows=rows,
        footnotes=footnotes,
    )


def table_window(text: str, probe: str, radius: int = 260) -> tuple[str, bool]:
    """Expand a probe window to the enclosing table block when the probe is
    inside a table row. Returns (text, used_table)."""
    folded = ascii_fold(text)
    idx = folded.find(ascii_fold(probe))
    if idx < 0:
        raise ValueError(f"probe {probe!r} not found")
    for block in detect_table_blocks(text):
        if block.start <= idx <= block.end:
            lo = min(block.start, max(0, idx - radius))
            hi = max(block.end, min(len(text), idx + len(probe) + radius))
            return text[lo:hi], True
    lo = max(0, idx - radius)
    hi = min(len(text), idx + len(probe) + radius)
    return text[lo:hi], False


def table_header_context(raw_text: str, probe: str, max_chars: int = 400) -> str:
    """Verbatim caption/header lines of the probe's own table (opt-in).

    ``detect_table_blocks`` anchors a block at its first numeric row, so the
    product-name line two rows above the value is normally cut off. This
    helper recovers that line from the *same* table only, selected by probe
    location (never by gold label or item id). Returns empty when the probe is
    not inside a detected table block.
    """
    folded = ascii_fold(raw_text)
    probe_index = folded.find(ascii_fold(probe))
    if probe_index < 0:
        return ""
    lines = raw_text.splitlines()
    for block in detect_table_blocks(raw_text):
        if not (block.start <= probe_index <= block.end):
            continue
        start_line = _line_index_at_offset(lines, raw_text, block.start)
        header: list[str] = []
        cursor = start_line - 1
        while cursor >= 0 and len("\n".join(header)) < max_chars:
            candidate = lines[cursor].strip()
            if not candidate:
                break
            if detect_table_blocks("\n".join(lines[cursor : cursor + 3])):
                header.insert(0, lines[cursor])
                cursor -= 1
                continue
            if len(candidate) < 200 and (
                _CELL_PRODUCT_RE.search(ascii_fold(candidate))
                or "Parameter" in candidate
                or "Symbol" in candidate
                or "Unit" in candidate
                or candidate.upper().startswith("TABLE")
            ):
                header.insert(0, lines[cursor])
                cursor -= 1
                continue
            break
        if header:
            return "\n".join(header)[:max_chars]
        if block.caption:
            return block.caption[:max_chars]
        if block.header:
            return "\n".join(block.header)[:max_chars]
    return ""


def _line_index_at_offset(lines: list[str], text: str, offset: int) -> int:
    position = 0
    for index, line in enumerate(text.splitlines(keepends=True)):
        if position >= offset:
            return index
        position += len(line)
    return len(lines) - 1
