"""Opt-in, zero-new-dependency, deterministic table-aware chunking.

The default ingestion path in :mod:`pybamm_closed_loop.literature.ingest` is
unchanged. This module is an explicitly opt-in chunker for building compact
retrieval units (target ~300-450 tokens) without adding any dependency or
model download.

Design rules:

- Table regions come from :func:`pybamm_closed_loop.literature.tables.detect_table_blocks`.
  Small tables are kept intact; over-budget tables are split on row boundaries
  and every piece keeps its caption/header context for indexing.
- Prose is split on paragraph, line and sentence boundaries before any hard
  token/character split. Optional overlap is taken from whole trailing units.
- ``Chunk.text`` is always a verbatim slice of the source text with exact
  character offsets into that source. Contextual metadata (document id,
  section heading, table caption/header) lives in ``context_prefix`` and is
  combined with the verbatim body only by ``Chunk.index_text``.
- Token counts use a deterministic, documented lexical proxy
  (``estimate_tokens``), not a model tokenizer: no model is loaded here.

All functions are pure and deterministic for a fixed input and configuration.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .tables import TableBlock, detect_table_blocks

_TOKEN_RE = re.compile(r"[A-Za-z]+|\d+|[^\sA-Za-z0-9]")
_HEADING_RE = re.compile(r"^[A-Z][^\n]{0,110}$")
_CAPTION_HEADING_RE = re.compile(r"^(?:Table|Figure)\s+[IVXLC0-9]+", re.IGNORECASE)
_SENTENCE_END_RE = re.compile(r"[.!?]")
_BLANK_LINE_RE = re.compile(r"\n\s*\n")
_SECTION_PREFIX = "["
DEFAULT_MAX_TOKENS = 384
DEFAULT_OVERLAP_TOKENS = 48
DEFAULT_MAX_CHARS = 2400


def estimate_tokens(text: str) -> int:
    """Deterministic lexical token-count proxy (no tokenizer dependency).

    Counts alphabetic runs, digit runs and non-whitespace punctuation/symbol
    characters separately. It is intentionally conservative for numbers such
    as ``5.86e-15`` while staying cheap and completely deterministic.
    """
    return len(_TOKEN_RE.findall(text))


@dataclass
class Chunk:
    """A verbatim source slice plus deterministic indexing context."""

    chunk_id: str
    document_id: str
    char_start: int
    char_end: int
    text: str
    heading: str | None = None
    table_caption: str | None = None
    table_header: tuple[str, ...] = ()
    is_table: bool = False
    context_prefix: str = ""
    token_count: int = 0

    @property
    def index_text(self) -> str:
        if self.context_prefix:
            return f"{self.context_prefix}\n{self.text}"
        return self.text

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "char_start": self.char_start,
            "char_end": self.char_end,
            "text": self.text,
            "heading": self.heading,
            "table_caption": self.table_caption,
            "table_header": list(self.table_header),
            "is_table": self.is_table,
            "context_prefix": self.context_prefix,
            "token_count": self.token_count,
        }


@dataclass
class _Heading:
    offset: int
    text: str


@dataclass
class _Pending:
    char_start: int
    char_end: int
    text: str
    heading: str | None = None
    table_caption: str | None = None
    table_header: tuple[str, ...] = ()
    is_table: bool = False
    context_prefix: str = ""


def _trim_span(text: str, start: int, end: int) -> tuple[int, int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end


def _scan_headings(text: str, blocks: list[TableBlock] | None = None) -> list[_Heading]:
    headings: list[_Heading] = []
    ranges = [(block.start, block.end) for block in blocks or []]
    pos = 0
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        inside_table = any(a <= pos < b for a, b in ranges)
        if (
            stripped
            and not inside_table
            and not _CAPTION_HEADING_RE.match(stripped)
            and _HEADING_RE.match(stripped)
            and not stripped.endswith((".", "!", "?", ";", ":"))
            and (not headings or headings[-1].text != stripped)
        ):
            headings.append(_Heading(offset=pos, text=stripped))
        pos += len(line)
    return headings


def _heading_at(headings: list[_Heading], offset: int) -> str | None:
    current: str | None = None
    for heading in headings:
        if heading.offset > offset:
            break
        current = heading.text
    return current


def _build_prefix(
    document_id: str,
    heading: str | None,
    table_caption: str | None = None,
    table_header: tuple[str, ...] = (),
) -> str:
    parts = [document_id]
    if heading:
        parts.append(heading)
    if table_caption:
        parts.append(" ".join(table_caption.split())[:200])
    prefix = _SECTION_PREFIX + " | ".join(parts) + "]"
    if table_header:
        prefix = prefix + "\n" + "\n".join(table_header)
    return prefix


def _prefix_for(
    document_id: str,
    headings: list[_Heading],
    offset: int,
    table_caption: str | None = None,
    table_header: tuple[str, ...] = (),
) -> str:
    return _build_prefix(
        document_id,
        _heading_at(headings, offset),
        table_caption=table_caption,
        table_header=table_header,
    )


def _fits(
    text: str,
    start: int,
    end: int,
    prefix: str,
    max_tokens: int,
    max_chars: int,
) -> bool:
    body = text[start:end]
    indexed = f"{prefix}\n{body}" if prefix else body
    return estimate_tokens(indexed) <= max_tokens and len(indexed) <= max_chars


def _hard_split(
    text: str,
    start: int,
    end: int,
    max_tokens: int,
    max_chars: int,
) -> list[tuple[int, int]]:
    """Split an over-budget span into budget-respecting pieces."""
    pieces: list[tuple[int, int]] = []
    cursor = start
    while cursor < end:
        while cursor < end and text[cursor].isspace():
            cursor += 1
        if cursor >= end:
            break
        limit = min(end, cursor + max(1, max_chars))
        chosen_end: int | None = None
        for count, match in enumerate(_TOKEN_RE.finditer(text, cursor, limit), 1):
            if count > max_tokens:
                break
            chosen_end = match.end()
        if chosen_end is None or chosen_end <= cursor:
            chosen_end = min(end, cursor + 1)
        pieces.append((cursor, chosen_end))
        cursor = chosen_end
    return pieces


def _paragraph_spans(text: str, start: int, end: int) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    pos = start
    for match in _BLANK_LINE_RE.finditer(text, start, end):
        spans.append((pos, match.start()))
        pos = match.end()
    spans.append((pos, end))
    trimmed = [_trim_span(text, a, b) for a, b in spans]
    return [(a, b) for a, b in trimmed if a < b]


def _line_spans(text: str, start: int, end: int) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    pos = start
    for line in text[start:end].splitlines(keepends=True):
        a, b = _trim_span(text, pos, pos + len(line))
        if a < b:
            spans.append((a, b))
        pos += len(line)
    return spans


def _sentence_spans(text: str, start: int, end: int) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    pos = start
    for match in _SENTENCE_END_RE.finditer(text, start, end):
        piece_end = match.end()
        if piece_end < end and not text[piece_end].isspace():
            continue
        a, b = _trim_span(text, pos, piece_end)
        if a < b:
            spans.append((a, b))
        pos = piece_end
    if pos < end:
        a, b = _trim_span(text, pos, end)
        if a < b:
            spans.append((a, b))
    return spans


def _split_atomic(
    text: str,
    start: int,
    end: int,
    *,
    document_id: str,
    headings: list[_Heading],
    max_tokens: int,
    max_chars: int,
) -> list[tuple[int, int]]:
    start, end = _trim_span(text, start, end)
    if start >= end:
        return []
    prefix = _prefix_for(document_id, headings, start)
    if _fits(text, start, end, prefix, max_tokens, max_chars):
        return [(start, end)]

    for splitter in (_paragraph_spans, _line_spans, _sentence_spans):
        parts = splitter(text, start, end)
        if len(parts) > 1:
            out: list[tuple[int, int]] = []
            for a, b in parts:
                out.extend(
                    _split_atomic(
                        text,
                        a,
                        b,
                        document_id=document_id,
                        headings=headings,
                        max_tokens=max_tokens,
                        max_chars=max_chars,
                    )
                )
            return out

    prefix_tokens = estimate_tokens(prefix) + 1 if prefix else 0
    prefix_chars = len(prefix) + 1 if prefix else 0
    body_tokens = max(1, max_tokens - prefix_tokens)
    body_chars = max(1, max_chars - prefix_chars)
    return _hard_split(text, start, end, body_tokens, body_chars)


def _emit_prose_chunk(
    text: str,
    units: list[tuple[int, int]],
    *,
    document_id: str,
    headings: list[_Heading],
) -> _Pending:
    start = units[0][0]
    end = units[-1][1]
    heading = _heading_at(headings, start)
    prefix = _build_prefix(document_id, heading)
    return _Pending(
        char_start=start,
        char_end=end,
        text=text[start:end],
        heading=heading,
        context_prefix=prefix,
    )


def _prose_pending_chunks(
    text: str,
    start: int,
    end: int,
    *,
    document_id: str,
    headings: list[_Heading],
    max_tokens: int,
    max_chars: int,
    overlap_tokens: int,
) -> list[_Pending]:
    units = _split_atomic(
        text,
        start,
        end,
        document_id=document_id,
        headings=headings,
        max_tokens=max_tokens,
        max_chars=max_chars,
    )
    if not units:
        return []
    pending: list[_Pending] = []
    current: list[tuple[int, int]] = []
    index = 0
    while index < len(units):
        unit = units[index]
        if not current:
            current = [unit]
            index += 1
            continue
        cand_start = current[0][0]
        cand_end = unit[1]
        prefix = _prefix_for(document_id, headings, cand_start)
        if _fits(text, cand_start, cand_end, prefix, max_tokens, max_chars):
            current.append(unit)
            index += 1
            continue

        pending.append(
            _emit_prose_chunk(
                text, current, document_id=document_id, headings=headings
            )
        )
        # Whole trailing units within the overlap budget, never partial units.
        overlap: list[tuple[int, int]] = []
        overlap_count = 0
        if overlap_tokens > 0:
            for previous in reversed(current):
                tokens = estimate_tokens(text[previous[0] : previous[1]])
                if tokens <= 0 or overlap_count + tokens > overlap_tokens:
                    break
                overlap.insert(0, previous)
                overlap_count += tokens
        while overlap:
            overlap_start = overlap[0][0]
            prefix = _prefix_for(document_id, headings, overlap_start)
            if _fits(text, overlap_start, unit[1], prefix, max_tokens, max_chars):
                break
            overlap.pop(0)
        current = overlap + [unit]
        index += 1

    if current:
        pending.append(
            _emit_prose_chunk(text, current, document_id=document_id, headings=headings)
        )
    return pending


def _expand_block_end(text: str, block: TableBlock, limit: int) -> int:
    """Ensure the span covers caption/header/rows/footnotes.

    ``detect_table_blocks`` normally sets ``end`` correctly, but for a table
    at EOF without a trailing blank line it can stop inside the final row.
    Extending only to the already-detected fields' real line ends keeps the
    source offsets exact without changing the shared detector.
    """
    fields: list[str] = []
    if block.caption:
        fields.append(block.caption)
    fields.extend(block.header)
    fields.extend(block.rows)
    fields.extend(block.footnotes)
    cursor = block.start
    end = min(max(block.end, block.start), limit)
    for raw in fields:
        needle = raw.strip()
        if not needle:
            continue
        found = text.find(needle, cursor, limit)
        if found < 0:
            break
        cursor = found + len(needle)
        end = max(end, cursor)
    return min(end, limit)


def _map_table_fields(
    text: str, block: TableBlock
) -> list[tuple[int, int, str]] | None:
    """Locate the block's caption/header/row fields in source order."""
    fields: list[tuple[str, str]] = []
    if block.caption:
        fields.append((block.caption, "caption"))
    fields.extend((line, "header") for line in block.header)
    fields.extend((line, "row") for line in block.rows)
    fields.extend((line, "footnote") for line in block.footnotes)
    cursor = block.start
    mapped: list[tuple[int, int, str]] = []
    for raw, kind in fields:
        needle = raw.strip()
        if not needle:
            continue
        found = text.find(needle, cursor, block.end)
        if found < 0:
            return None
        mapped.append((found, found + len(needle), kind))
        cursor = found + len(needle)
    return mapped or None


def _table_pending_chunks(
    text: str,
    block: TableBlock,
    *,
    document_id: str,
    headings: list[_Heading],
    max_tokens: int,
    max_chars: int,
) -> list[_Pending]:
    start, end = _trim_span(text, block.start, min(block.end, len(text)))
    if start >= end:
        return []
    heading = _heading_at(headings, start)
    caption = block.caption or None
    header = tuple(block.header)
    whole_prefix = _build_prefix(document_id, heading, table_caption=caption)
    if _fits(text, start, end, whole_prefix, max_tokens, max_chars):
        return [
            _Pending(
                char_start=start,
                char_end=end,
                text=text[start:end],
                heading=heading,
                table_caption=caption,
                table_header=header,
                is_table=True,
                context_prefix=whole_prefix,
            )
        ]

    prefix = _build_prefix(
        document_id, heading, table_caption=caption, table_header=header
    )
    if not _fits(text, start, start, prefix, max_tokens, max_chars):
        # Degrade context rather than silently truncate table rows.
        prefix = _build_prefix(document_id, heading, table_caption=caption)
    if not _fits(text, start, start, prefix, max_tokens, max_chars):
        prefix = _build_prefix(document_id, heading)

    mapped = _map_table_fields(text, block)
    if mapped is None:
        prefix_tokens = estimate_tokens(prefix) + 1 if prefix else 0
        prefix_chars = len(prefix) + 1 if prefix else 0
        pieces = _hard_split(
            text,
            start,
            end,
            max(1, max_tokens - prefix_tokens),
            max(1, max_chars - prefix_chars),
        )
        return [
            _Pending(
                char_start=a,
                char_end=b,
                text=text[a:b],
                heading=heading,
                table_caption=caption,
                table_header=header,
                is_table=True,
                context_prefix=prefix,
            )
            for a, b in pieces
        ]

    context_kinds = {"caption", "header"}
    body_fields = [item for item in mapped if item[2] not in context_kinds]
    pending: list[_Pending] = []
    group: list[tuple[int, int, str]] = []

    def flush() -> None:
        nonlocal group
        if not group:
            return
        group_start = group[0][0]
        group_end = group[-1][1]
        pending.append(
            _Pending(
                char_start=group_start,
                char_end=group_end,
                text=text[group_start:group_end],
                heading=heading,
                table_caption=caption,
                table_header=header,
                is_table=True,
                context_prefix=prefix,
            )
        )
        group = []

    for field_start, field_end, kind in body_fields:
        candidate_start = group[0][0] if group else field_start
        if group and not _fits(
            text, candidate_start, field_end, prefix, max_tokens, max_chars
        ):
            flush()
            candidate_start = field_start
        if not _fits(
            text, candidate_start, field_end, prefix, max_tokens, max_chars
        ):
            # A single oversized table row: hard-split it with the context
            # prefix repeated for every resulting piece.
            prefix_tokens = estimate_tokens(prefix) + 1 if prefix else 0
            prefix_chars = len(prefix) + 1 if prefix else 0
            pieces = _hard_split(
                text,
                field_start,
                field_end,
                max(1, max_tokens - prefix_tokens),
                max(1, max_chars - prefix_chars),
            )
            for a, b in pieces:
                pending.append(
                    _Pending(
                        char_start=a,
                        char_end=b,
                        text=text[a:b],
                        heading=heading,
                        table_caption=caption,
                        table_header=header,
                        is_table=True,
                        context_prefix=prefix,
                    )
                )
            group = []
            continue
        group.append((field_start, field_end, kind))

    if group:
        flush()
    if not pending:
        # Table had no mapped body fields (e.g. caption only): keep the block.
        pending.append(
            _Pending(
                char_start=start,
                char_end=end,
                text=text[start:end],
                heading=heading,
                table_caption=caption,
                table_header=header,
                is_table=True,
                context_prefix=prefix,
            )
        )
    return pending


def chunk_document(
    document_id: str,
    text: str,
    *,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    overlap_tokens: int = DEFAULT_OVERLAP_TOKENS,
    max_chars: int = DEFAULT_MAX_CHARS,
    table_aware: bool = True,
) -> list[Chunk]:
    """Chunk one document into deterministic, budget-respecting chunks.

    Parameters are opt-in and explicit so existing ingestion/benchmarks remain
    unchanged. ``max_tokens`` and ``max_chars`` bound ``Chunk.index_text``
    (including the deterministic context prefix). Table-aware splitting keeps
    whole tables intact when they fit and otherwise splits on row boundaries
    with caption/header context repeated for every table chunk.
    """
    if not document_id:
        raise ValueError("document_id must be non-empty")
    if max_tokens <= 0:
        raise ValueError("max_tokens must be positive")
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    if overlap_tokens < 0:
        raise ValueError("overlap_tokens must be non-negative")
    if overlap_tokens >= max_tokens:
        raise ValueError("overlap_tokens must be smaller than max_tokens")

    blocks = detect_table_blocks(text) if table_aware else []
    headings = _scan_headings(text, blocks)
    pending: list[_Pending] = []
    cursor = 0
    for block_index, block in enumerate(blocks):
        block_start = max(block.start, cursor)
        next_start = (
            blocks[block_index + 1].start
            if block_index + 1 < len(blocks)
            else len(text)
        )
        limit = max(block_start, min(next_start, len(text)))
        expanded_end = _expand_block_end(text, block, limit)
        block_end = min(max(expanded_end, block_start), len(text))
        if block_start >= block_end:
            continue
        if block_start > cursor:
            pending.extend(
                _prose_pending_chunks(
                    text,
                    cursor,
                    block_start,
                    document_id=document_id,
                    headings=headings,
                    max_tokens=max_tokens,
                    max_chars=max_chars,
                    overlap_tokens=overlap_tokens,
                )
            )
        adjusted = TableBlock(
            start=block_start,
            end=block_end,
            caption=block.caption,
            header=list(block.header),
            rows=list(block.rows),
            footnotes=list(block.footnotes),
        )
        pending.extend(
            _table_pending_chunks(
                text,
                adjusted,
                document_id=document_id,
                headings=headings,
                max_tokens=max_tokens,
                max_chars=max_chars,
            )
        )
        cursor = block_end
    if cursor < len(text):
        pending.extend(
            _prose_pending_chunks(
                text,
                cursor,
                len(text),
                document_id=document_id,
                headings=headings,
                max_tokens=max_tokens,
                max_chars=max_chars,
                overlap_tokens=overlap_tokens,
            )
        )

    chunks: list[Chunk] = []
    for index, item in enumerate(pending):
        chunk = Chunk(
            chunk_id=f"{document_id}#chunk{index:05d}",
            document_id=document_id,
            char_start=item.char_start,
            char_end=item.char_end,
            text=item.text,
            heading=item.heading,
            table_caption=item.table_caption,
            table_header=item.table_header,
            is_table=item.is_table,
            context_prefix=item.context_prefix,
            token_count=estimate_tokens(item.text),
        )
        chunks.append(chunk)
    return chunks


@dataclass
class ChunkingReport:
    """Aggregate preflight checklist for a chunk list."""

    n_chunks: int = 0
    n_table_chunks: int = 0
    n_over_token_budget: int = 0
    n_over_char_budget: int = 0
    max_tokens: int = 0
    max_chars: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_chunks": self.n_chunks,
            "n_table_chunks": self.n_table_chunks,
            "n_over_token_budget": self.n_over_token_budget,
            "n_over_char_budget": self.n_over_char_budget,
            "max_tokens": self.max_tokens,
            "max_chars": self.max_chars,
            "metadata": dict(self.metadata),
        }


def audit_chunks(
    chunks: list[Chunk],
    *,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> ChunkingReport:
    """Check that emitted indexed chunks respect the declared budgets."""
    report = ChunkingReport(metadata={"max_tokens": max_tokens, "max_chars": max_chars})
    for chunk in chunks:
        indexed = chunk.index_text
        tokens = estimate_tokens(indexed)
        chars = len(indexed)
        report.n_chunks += 1
        if chunk.is_table:
            report.n_table_chunks += 1
        if tokens > max_tokens:
            report.n_over_token_budget += 1
        if chars > max_chars:
            report.n_over_char_budget += 1
        report.max_tokens = max(report.max_tokens, tokens)
        report.max_chars = max(report.max_chars, chars)
    return report
