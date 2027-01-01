"""Local evaluation of opt-in table-aware chunking + weighted hybrid RRF.

This is an explicitly LOCAL (not a committed/held-out benchmark) evaluation on
the frozen ``configs/retrieval/dev_test_split.json`` v3 items. ``--split dev``
(default) evaluates only the v3/dev items; ``--split test`` evaluates only the
v3/test items. It never edits committed results, never downloads a model and
never calls an LLM. The only output is a NEW markdown summary path (default
under ``results/v03/`` with a LOCAL-DEV or LOCAL-TEST label).

Default run (core install, BM25 only):
    .venv/bin/python benchmarks/v2/evaluate_chunking_rrf_dev.py

Hybrid RRF evaluation with the already-cached optional MiniLM model (no
network; use the optional dense venv if present):
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    .venv-dense/bin/python benchmarks/v2/evaluate_chunking_rrf_dev.py --dense

Test split (same offline setup):
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    .venv-dense/bin/python benchmarks/v2/evaluate_chunking_rrf_dev.py \
        --split test
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from pybamm_closed_loop.eval.benchmark_p5 import load_items_v3  # noqa: E402
from pybamm_closed_loop.eval.retrieval_arms import query_for_item  # noqa: E402
from pybamm_closed_loop.literature.chunking import (  # noqa: E402
    DEFAULT_MAX_CHARS,
    DEFAULT_MAX_TOKENS,
    DEFAULT_OVERLAP_TOKENS,
    Chunk,
    audit_chunks,
    chunk_document,
    estimate_tokens,
)
from pybamm_closed_loop.literature.index import BM25Index  # noqa: E402
from pybamm_closed_loop.literature.ingest import DocumentStore, Segment  # noqa: E402
from pybamm_closed_loop.registry.textnorm import ascii_fold  # noqa: E402

ITEMS_PATH = REPO_ROOT / "data/eval/extraction_benchmark_v3.jsonl"
STORE_PATH = REPO_ROOT / "data/literature_store"
SPLIT_PATH = REPO_ROOT / "configs/retrieval/dev_test_split.json"
FROZEN_AUDIT = REPO_ROOT / "results/p5/benchmark_v3/retrieval_recall_audit.json"
DEFAULT_OUT = (
    REPO_ROOT
    / "results/v03/chunking_rrf_v3_dev_LOCAL_DEV.md"
)
SPLIT_OUT = {
    "dev": DEFAULT_OUT,
    "test": REPO_ROOT / "results/v03/chunking_rrf_v3_test_LOCAL_TEST.md",
}
SPLIT_LABELS = {"dev": "LOCAL-DEV", "test": "LOCAL-TEST"}
RECALL_KS = (1, 3, 5, 8, 10)
POOL_K = 10
RRF_K = 60
TUNED_K1 = 1.5
TUNED_B = 0.5
RRF_WEIGHTS = (
    (1.0, 0.0),
    (0.0, 1.0),
    (1.0, 1.0),
    (2.0, 1.0),
    (1.0, 2.0),
    (3.0, 1.0),
    (1.0, 3.0),
)


def _probe_offset(raw_text: str, probe: str) -> int:
    idx = ascii_fold(raw_text).find(ascii_fold(probe))
    if idx < 0:
        raise ValueError(f"probe {probe!r} not found in raw text")
    return idx


def gold_ids_for_spans(
    spans: Sequence[tuple[str, int, int]], probe_start: int, probe_end: int
) -> list[str]:
    """Label chunks/segments overlapping a probe span (evaluation only)."""
    overlapping = [
        sid for sid, start, end in spans if start < probe_end and end > probe_start
    ]
    if overlapping:
        return overlapping
    if not spans:
        return []
    nearest = min(
        spans,
        key=lambda item: min(
            abs(item[1] - probe_start), abs(item[2] - probe_end)
        ),
    )
    return [nearest[0]]


def _chunk_to_segment(chunk: Chunk) -> Segment:
    return Segment(
        segment_id=chunk.chunk_id,
        document_id=chunk.document_id,
        char_start=chunk.char_start,
        char_end=chunk.char_end,
        page=None,
        heading=chunk.heading or chunk.table_caption,
        text=chunk.index_text,
    )


def _load_chunk_corpus(
    store: DocumentStore,
    *,
    max_tokens: int,
    overlap_tokens: int,
    max_chars: int,
) -> tuple[list[Chunk], list[Segment], dict[str, str], dict[str, Any]]:
    raw_by_doc: dict[str, str] = {}
    all_chunks: list[Chunk] = []
    segments: list[Segment] = []
    for record in store.documents():
        raw_path = store.raw_dir / f"{record.document_id}.txt"
        if not raw_path.is_file():
            continue
        raw = raw_path.read_text()
        raw_by_doc[record.document_id] = raw
        chunks = chunk_document(
            record.document_id,
            raw,
            max_tokens=max_tokens,
            overlap_tokens=overlap_tokens,
            max_chars=max_chars,
            table_aware=True,
        )
        all_chunks.extend(chunks)
        segments.extend(_chunk_to_segment(chunk) for chunk in chunks)
    report = audit_chunks(all_chunks, max_tokens=max_tokens, max_chars=max_chars)
    by_doc: dict[str, list[Chunk]] = {}
    for chunk in all_chunks:
        by_doc.setdefault(chunk.document_id, []).append(chunk)
    metadata = {
        "n_documents": len(raw_by_doc),
        "n_chunks": len(all_chunks),
        "n_table_chunks": sum(1 for c in all_chunks if c.is_table),
        "audit": report.to_dict(),
        "by_doc_chunks": by_doc,
        "raw_by_doc": raw_by_doc,
    }
    return all_chunks, segments, raw_by_doc, metadata


def _summarize_hits(
    items: Sequence[Any],
    rank_fn: Any,
    gold_by_item: dict[str, list[str]],
    chars_by_id: dict[str, int],
) -> dict[str, Any]:
    totals = {f"recall@{k}": 0.0 for k in RECALL_KS}
    mrr_total = 0.0
    chars_total = 0.0
    n_items = len(items)
    for item in items:
        item_id = str(item.item_id)
        ranked_ids = rank_fn(item)
        gold = set(gold_by_item[item_id])
        for k in RECALL_KS:
            if gold & set(ranked_ids[:k]):
                totals[f"recall@{k}"] += 1.0
        reciprocal = 0.0
        for rank, sid in enumerate(ranked_ids, 1):
            if sid in gold:
                reciprocal = 1.0 / rank
                break
        mrr_total += reciprocal
        top8 = ranked_ids[:8]
        if top8:
            chars_total += sum(chars_by_id.get(sid, 0) for sid in top8) / len(top8)
    return {
        "n_items": n_items,
        "metrics": {
            key: (value / n_items if n_items else None)
            for key, value in totals.items()
        }
        | {"mrr": (mrr_total / n_items if n_items else None)},
        "mean_chars_top8": (chars_total / n_items if n_items else None),
    }


def _token_stats(
    texts: Sequence[str], tokenizer: Any | None
) -> dict[str, Any]:
    proxy_counts = [estimate_tokens(text) for text in texts]
    stats: dict[str, Any] = {
        "n_texts": len(texts),
        "proxy_over_254": sum(1 for n in proxy_counts if n > 254),
        "proxy_over_512": sum(1 for n in proxy_counts if n > 512),
        "proxy_max": max(proxy_counts) if proxy_counts else 0,
    }
    if tokenizer is not None:
        lengths = [
            len(tokenizer.encode(text, add_special_tokens=False)) for text in texts
        ]
        stats.update(
            {
                "minilm_over_254": sum(1 for n in lengths if n > 254),
                "minilm_over_512": sum(1 for n in lengths if n > 512),
                "minilm_max": max(lengths) if lengths else 0,
                "minilm_mean": (sum(lengths) / len(lengths) if lengths else 0.0),
            }
        )
    return stats


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dense", action="store_true", help="evaluate cached MiniLM dense + weighted RRF")
    ap.add_argument("--split", choices=("dev", "test"), default="dev")
    ap.add_argument("--out", default=None)
    ap.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    ap.add_argument("--overlap-tokens", type=int, default=DEFAULT_OVERLAP_TOKENS)
    ap.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    args = ap.parse_args(argv)
    if args.out is None:
        args.out = str(SPLIT_OUT[args.split])
    label = SPLIT_LABELS[args.split]

    if not ITEMS_PATH.is_file() or not STORE_PATH.is_dir() or not SPLIT_PATH.is_file():
        print(f"{label} v3 split or local store is unavailable; no metrics written.")
        return 2

    split = json.loads(SPLIT_PATH.read_text())
    split_ids = list(split["benchmarks"]["v3"][args.split])
    all_items = {str(it.item_id): it for it in load_items_v3(ITEMS_PATH)}
    items = [all_items[item_id] for item_id in split_ids if item_id in all_items]
    if len(items) != len(split_ids):
        print(f"{label} v3 {args.split} items are incomplete; no metrics written.")
        return 2

    store = DocumentStore(STORE_PATH)
    raw_by_doc: dict[str, str] = {}
    for record in store.documents():
        raw_path = store.raw_dir / f"{record.document_id}.txt"
        if raw_path.is_file():
            raw_by_doc[record.document_id] = raw_path.read_text()

    frozen_audit: dict[str, Any] = {}
    if FROZEN_AUDIT.is_file():
        payload = json.loads(FROZEN_AUDIT.read_text())
        frozen_audit = {row["item_id"]: row for row in payload.get("per_item", [])}

    # Baseline: the existing flat paragraph store, measured on this checkout's
    # local corpus for a same-corpus side-by-side comparison.
    old_segments = store.segments()
    old_spans_by_doc: dict[str, list[tuple[str, int, int]]] = {}
    for segment in old_segments:
        old_spans_by_doc.setdefault(segment.document_id, []).append(
            (segment.segment_id, segment.char_start, segment.char_end)
        )
    old_gold: dict[str, list[str]] = {}
    audit_gold_match = 0
    for item in items:
        item_id = str(item.item_id)
        doc_id = str(item.document_id)
        raw = raw_by_doc[doc_id]
        probe = str(item.passage_probe)
        idx = _probe_offset(raw, probe)
        gold = gold_ids_for_spans(
            old_spans_by_doc.get(doc_id, []), idx, idx + len(probe)
        )
        old_gold[item_id] = gold
        frozen = frozen_audit.get(item_id, {}).get("gold_segment_ids") or []
        if set(gold) & set(frozen):
            audit_gold_match += 1

    old_index = BM25Index(old_segments)
    old_tuned = BM25Index(old_segments, k1=TUNED_K1, b=TUNED_B)
    old_chars = {s.segment_id: len(s.text) for s in old_segments}

    # Chunked corpus built in memory only; no source/store file is modified.
    chunks, chunk_segments, _chunk_raw, chunk_meta = _load_chunk_corpus(
        store,
        max_tokens=args.max_tokens,
        overlap_tokens=args.overlap_tokens,
        max_chars=args.max_chars,
    )
    chunk_by_id = {chunk.chunk_id: chunk for chunk in chunks}
    chunk_spans_by_doc: dict[str, list[tuple[str, int, int]]] = {}
    for chunk in chunks:
        chunk_spans_by_doc.setdefault(chunk.document_id, []).append(
            (chunk.chunk_id, chunk.char_start, chunk.char_end)
        )
    chunk_gold: dict[str, list[str]] = {}
    for item in items:
        item_id = str(item.item_id)
        doc_id = str(item.document_id)
        raw = raw_by_doc[doc_id]
        probe = str(item.passage_probe)
        idx = _probe_offset(raw, probe)
        chunk_gold[item_id] = gold_ids_for_spans(
            chunk_spans_by_doc.get(doc_id, []), idx, idx + len(probe)
        )
    chunk_index = BM25Index(chunk_segments)
    chunk_tuned = BM25Index(chunk_segments, k1=TUNED_K1, b=TUNED_B)
    chunk_index_chars = {s.segment_id: len(s.text) for s in chunk_segments}
    chunk_body_chars = {
        cid: len(c.text) for cid, c in chunk_by_id.items()
    }
    old_gold_retrievable = sum(
        1
        for item in items
        if set(old_gold[str(item.item_id)])
        & {segment.segment_id for segment in old_segments}
    )
    chunk_gold_retrievable = sum(
        1
        for item in items
        if set(chunk_gold[str(item.item_id)])
        & {segment.segment_id for segment in chunk_segments}
    )

    results: dict[str, dict[str, Any]] = {}
    results["baseline_flat_bm25_k1_1.5_b_0.75"] = _summarize_hits(
        items,
        lambda item: [
            seg.segment_id for seg, _score in old_index.search(query_for_item(item), k=POOL_K)
        ],
        old_gold,
        old_chars,
    )
    results["baseline_flat_bm25_tuned_b_0.5"] = _summarize_hits(
        items,
        lambda item: [
            seg.segment_id
            for seg, _score in old_tuned.search(query_for_item(item), k=POOL_K)
        ],
        old_gold,
        old_chars,
    )
    results["chunked_table_aware_bm25_b_0.75"] = _summarize_hits(
        items,
        lambda item: [
            seg.segment_id
            for seg, _score in chunk_index.search(query_for_item(item), k=POOL_K)
        ],
        chunk_gold,
        chunk_index_chars,
    )
    results["chunked_table_aware_bm25_tuned_b_0.5"] = _summarize_hits(
        items,
        lambda item: [
            seg.segment_id
            for seg, _score in chunk_tuned.search(query_for_item(item), k=POOL_K)
        ],
        chunk_gold,
        chunk_index_chars,
    )

    dense_meta: dict[str, Any] | None = None
    tokenizer = None
    if args.dense:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        try:
            from pybamm_closed_loop.literature.dense import DenseEncoder
        except ImportError as exc:  # pragma: no cover
            raise SystemExit(
                f"--dense needs the optional retrieval-dense extra: {exc}"
            ) from exc
        encoder = DenseEncoder()
        model = encoder._load()
        tokenizer = model.tokenizer
        seg_ids = [segment.segment_id for segment in chunk_segments]
        matrix, encode_report = encoder.encode(
            [segment.text for segment in chunk_segments], with_report=True
        )
        query_matrix = encoder.encode([query_for_item(item) for item in items])
        query_vectors = {
            str(item.item_id): query_matrix[i] for i, item in enumerate(items)
        }
        norms = (matrix * matrix).sum(axis=1) ** 0.5

        dense_rankings: dict[str, list[str]] = {}
        for item in items:
            item_id = str(item.item_id)
            qv = query_vectors[item_id]
            qnorm = float((qv * qv).sum() ** 0.5)
            scores = matrix @ qv
            scores = scores / (norms * qnorm + 1e-12)
            order = sorted(
                range(len(seg_ids)),
                key=lambda i: (-float(scores[i]), seg_ids[i]),
            )[:POOL_K]
            dense_rankings[item_id] = [seg_ids[i] for i in order]
        results["chunked_table_aware_dense_minilm"] = _summarize_hits(
            items,
            lambda item: dense_rankings[str(item.item_id)],
            chunk_gold,
            chunk_index_chars,
        )
        from pybamm_closed_loop.literature.dense import reciprocal_rank_fusion

        for bm25_weight, dense_weight in RRF_WEIGHTS:
            label = f"chunked_hybrid_rrf_w{bm25_weight:g}_{dense_weight:g}"
            def rank_fn(item: Any, bw: float = bm25_weight, dw: float = dense_weight) -> list[str]:
                item_id = str(item.item_id)
                bm25_ids = [
                    seg.segment_id
                    for seg, _score in chunk_tuned.search(query_for_item(item), k=POOL_K)
                ]
                return reciprocal_rank_fusion(
                    [bm25_ids, dense_rankings[item_id]],
                    k=RRF_K,
                    weights=[bw, dw],
                )[:POOL_K]
            results[label] = _summarize_hits(items, rank_fn, chunk_gold, chunk_index_chars)
            results[label]["mean_body_chars_top8"] = _summarize_hits(
                items, rank_fn, chunk_gold, chunk_body_chars
            )["mean_chars_top8"]
        dense_meta = {
            "model_id": encoder.model_id,
            "encode_report": encode_report,
        }

    old_token_stats = _token_stats([s.text for s in old_segments], tokenizer)
    chunk_token_stats = _token_stats([s.text for s in chunk_segments], tokenizer)
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.split == "dev":
        split_note = (
            f"Split: `{SPLIT_PATH.relative_to(REPO_ROOT)}` v3/dev "
            f"({len(items)} items; seed {split.get('seed')}). "
            "The v3 test split was not evaluated."
        )
        label_note = (
            "**Label: LOCAL-DEV (development split only; "
            "NOT a held-out or test result).**"
        )
        title = "# LOCAL-DEV — table-aware chunking + weighted hybrid RRF (v3 dev split)"
    else:
        split_note = (
            f"Split: `{SPLIT_PATH.relative_to(REPO_ROOT)}` v3/test "
            f"({len(items)} items; seed {split.get('seed')}). "
            "This is an offline local-corpus evaluation of the frozen test item IDs; "
            "the dev split was not re-evaluated here and no test-specific tuning "
            "or configuration selection was performed."
        )
        label_note = (
            "**Label: LOCAL-TEST (local corpus, not a committed/held-out "
            "benchmark result).**"
        )
        title = "# LOCAL-TEST — table-aware chunking + weighted hybrid RRF (v3 test split)"
    old_seg_counts: dict[str, int] = {}
    for segment in old_segments:
        old_seg_counts[segment.document_id] = (
            old_seg_counts.get(segment.document_id, 0) + 1
        )
    chunk_counts: dict[str, int] = {}
    for chunk in chunks:
        chunk_counts[chunk.document_id] = chunk_counts.get(chunk.document_id, 0) + 1
    corpus_lines = [
        f"  - `{doc_id}`: {old_seg_counts.get(doc_id, 0)} original segments, "
        f"{chunk_counts.get(doc_id, 0)} chunks"
        for doc_id in sorted(raw_by_doc)
    ]
    lines = [
        title,
        "",
        label_note,
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        split_note,
        f"Local store: `{STORE_PATH.relative_to(REPO_ROOT)}` "
        f"({len(raw_by_doc)} documents with raw text present, "
        f"{len(old_segments)} original segments).",
        "",
        "## Exact corpus composition (local store)",
        "",
        *corpus_lines,
        "",
        f"Evaluated item IDs ({len(items)}): {', '.join(str(it.item_id) for it in items)}",
        "",
        "Queries are the leak-safe v3 facet queries (`query_for_item`); probes are used",
        "only after retrieval to label gold segments/chunks and are never part of a query.",
        "",
        "BM25 tuning (`k1=1.5, b=0.5`) is the existing `configs/retrieval/lexical_config.json`;",
        "chunking defaults are the new opt-in defaults "
        f"(`max_tokens={args.max_tokens}`, `overlap_tokens={args.overlap_tokens}`, "
        f"`max_chars={args.max_chars}`, `table_aware=True`).",
        "Queries are the leak-safe v3 facet queries (`query_for_item`); probes are used",
        "only after retrieval to label gold segments/chunks.",
        "",
        "## Corpus / chunking preflight",
        "",
        f"- original segments: {len(old_segments)}; chunks: {len(chunks)} "
        f"({chunk_meta['n_table_chunks']} table chunks)",
        f"- chunk budget audit: {chunk_meta['audit']}",
        f"- original token stats: {old_token_stats}",
        f"- chunked token stats: {chunk_token_stats}",
        f"- gold labels retrievable: original {old_gold_retrievable}/{len(items)}, "
        f"chunked {chunk_gold_retrievable}/{len(items)}",
        f"- probe-derived original gold matches frozen audit labels: "
        f"{audit_gold_match}/{len(items)}",
    ]
    if dense_meta:
        lines += [
            f"- dense model (cached, offline): `{dense_meta['model_id']}`; "
            f"encode report: {dense_meta['encode_report']}",
        ]
    lines += [
        "",
        f"## Retrieval results ({args.split} items, mean per item)",
        "",
        "| configuration | recall@1 | recall@3 | recall@5 | recall@8 | recall@10 | MRR | mean chars top-8 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, payload in results.items():
        metrics = payload["metrics"]
        lines.append(
            f"| {name} | "
            + " | ".join(_fmt(metrics[f'recall@{k}']) for k in RECALL_KS)
            + f" | {_fmt(metrics['mrr'])} | {_fmt(payload['mean_chars_top8'])} |"
        )
    lines += [
        "",
        "Notes:",
        "- Mean chars are indexed segment/chunk text characters (including the",
        "  deterministic context prefix for chunks) over the top-8 hits.",
        "- Hybrid variants fuse tuned BM25 and MiniLM top-10 candidate lists with",
        f"  weighted RRF (`k={RRF_K}`, weight order = BM25, dense). Weights are",
        (
            "  reported as a dev-only diagnostic grid, not selected as a locked test config."
            if args.split == "dev"
            else "  reported as the same diagnostic grid used for dev; they were not"
            " tuned or selected on the test split."
        ),
        "- The local store includes locally-present ignored Chen2020 raw/segment files;",
        "  baseline configurations are re-measured on the same local corpus as chunked",
        "  configurations so the side-by-side is apples-to-apples. Committed results",
        "  under `results/` were not modified.",
        "- This is a retrieval diagnostic only: no LLM calls, no extraction score,",
        "  no validation claim and no parameter identifiability claim.",
        "",
    ]
    out_path.write_text("\n".join(lines))
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
