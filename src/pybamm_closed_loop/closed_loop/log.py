"""Append-only hash-chained iteration log for the closed loop.

The log is replayable in the sense that every iteration/event can be verified
and reloaded in order from the JSONL file without hidden state.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

GENESIS_HASH = "0" * 64


def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def event_hash(*, seq: int, prev_hash: str, event: dict[str, Any]) -> str:
    payload = {"seq": seq, "prev_hash": prev_hash, "event": event}
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


class IterationLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, event: dict[str, Any]) -> dict[str, Any]:
        last = self.last()
        seq = (int(last["seq"]) + 1) if last else 0
        prev_hash = str(last["event_hash"]) if last else GENESIS_HASH
        record = {
            "seq": seq,
            "prev_hash": prev_hash,
            "event": event,
            "event_hash": event_hash(seq=seq, prev_hash=prev_hash, event=event),
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(_canonical(record) + "\n")
        return record

    def iter_records(self) -> Iterable[dict[str, Any]]:
        if not self.path.exists():
            return []
        records: list[dict[str, Any]] = []
        with self.path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                records.append(json.loads(line))
        return records

    def last(self) -> dict[str, Any] | None:
        last = None
        for rec in self.iter_records():
            last = rec
        return last

    def verify(self) -> dict[str, Any]:
        prev_hash = GENESIS_HASH
        count = 0
        for rec in self.iter_records():
            seq = int(rec["seq"])
            if seq != count:
                return {"ok": False, "count": count, "error": f"sequence mismatch at {count}: got {seq}"}
            if rec.get("prev_hash") != prev_hash:
                return {"ok": False, "count": count, "error": f"prev_hash mismatch at seq {seq}"}
            expected = event_hash(seq=seq, prev_hash=prev_hash, event=rec["event"])
            if rec.get("event_hash") != expected:
                return {"ok": False, "count": count, "error": f"event_hash mismatch at seq {seq}"}
            prev_hash = str(rec["event_hash"])
            count += 1
        return {"ok": True, "count": count, "last_hash": prev_hash}

    def replay(self) -> list[dict[str, Any]]:
        verification = self.verify()
        if not verification["ok"]:
            raise ValueError(f"cannot replay invalid log: {verification['error']}")
        return [rec["event"] for rec in self.iter_records()]
