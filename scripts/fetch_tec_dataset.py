#!/usr/bin/env python
"""Archive and verify the Brosa Planella (2021) LG M50 25 degC validation data.

Candidate selection is recorded in ``docs/DECISION_RECORD_2026-12-13.md`` and
audited in ``docs/D4_DATASET_CANDIDATE_TEC.md``. This script never trusts a
download: every file must match its pinned sha256 before it is copied into the
local (gitignored) experimental archive, and a manifest of what was verified is
written to ``data/registry/``.

Two modes (mirroring ``scripts/fetch_chen2020.py``):

  --source-dir DIR   verify + archive files from an already-cloned
                     brosaplanella/TEC-reduced-model checkout (no network);
  --download         clone the pinned v1.0 tag yourself into a temp dir first.

Usage:
    .venv/bin/python scripts/fetch_tec_dataset.py --source-dir /path/to/TEC-reduced-model
    .venv/bin/python scripts/fetch_tec_dataset.py --download

Raw CSVs are NEVER committed (see .gitignore); the manifest is. Nothing here
fits, calibrates or validates anything (scientific rules 8/9): this is data
acquisition with verification only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

SOURCE_URL = "https://github.com/brosaplanella/TEC-reduced-model.git"
PINNED_COMMIT = "978f8c38005892d98f1204b71422f6ff64c32acd"  # tag v1.0
DATASET_ID = "tec_lgm50_2021"
ARCHIVE_DIR = REPO_ROOT / "data" / "experimental" / DATASET_ID
MANIFEST_PATH = REPO_ROOT / "data" / "registry" / f"dataset_{DATASET_ID}.json"

# sha256 of every 25 degC file at the pinned commit (verified 2026-12-13).
EXPECTED_SHA256: dict[str, str] = {
    "Cell781_0p1C_25degC.csv": "8a55538774f4106b6f98cc49ebc10978d1bef247dc1e585a3c3ed2e8482595e2",
    "Cell782_0p1C_25degC.csv": "d70ad9b1f2b91197e016f448231bec7699c3223ce7316b1295308ccc92afebb2",
    "Cell783_0p1C_25degC.csv": "ec6ee88ea50e6a8df77d0eb8927f9054d0cf07655b2ab03b7892cfceba585656",
    "Cell784_0p1C_25degC.csv": "81d9ca8db66651c51107e6ed7bbb98386c390ea173f3d5d806e4c965c6e3c958",
    "Cell785_0p5C_25degC.csv": "9be11091243ab1585a1e337e4be8fbb831765db8247d5d21a196e821e164170c",
    "Cell786_0p5C_25degC.csv": "bc0aebe017a06458407a92e0284dbc9269cfe8313ac356af45c1385ca670d6f8",
    "Cell787_0p5C_25degC.csv": "4fd58337a6b8fc94cdc6d6c33f83cb28d8c720bab80c61bace592e126014980b",
    "Cell788_0p5C_25degC.csv": "43c68c66851189b7fe1bd2f731a40f0112f66ade386f46320dc27cc9f8cbb30e",
    "Cell789_1C_25degC.csv": "641c89e6a5221939cc20e194c1e8565a71c4e3fbc7a870f935f5b787db9c3713",
    "Cell790_1C_25degC.csv": "d50ad6da00d54d7aadf8e7c680f4885580e8bce263756fe8bfd4c0ec0720a4f5",
    "Cell791_1C_25degC.csv": "6823c6812b5d8afb76091a11f156613b0c7a619882d944dbec61768934386e7f",
    "Cell792_1C_25degC.csv": "52fa3f318ce2d96ed70468ace6c941f4b9a505c6615cbd4ebb6c36b78c9a3afa",
    "Cell793_2C_25degC.csv": "a08459e63be8fadf155f65c1f80de294989ade52e6b2a7076046159140dd445b",
    "Cell794_2C_25degC.csv": "beee0a5d6f2a96806eb52212f3a4e4061bcdfef9b39e22e26a4eab00ac1a77f0",
    "Cell795_2C_25degC.csv": "39cbc59e7b343050f0804fe1a3d45a1c47290b676eeb916ff98f8e87fe893ee7",
    "Cell796_2C_25degC.csv": "2ca02a7654dbb2692a8a1cf59051206c2fc7ef9c09f96c2abe17cc0cbb438cad",
}

CRATE_BY_FILE = {
    "0p1C": "C/10", "0p5C": "C/2", "1C": "1C", "2C": "2C",
}


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def crate_for(filename: str) -> str:
    for marker, crate in CRATE_BY_FILE.items():
        if f"_{marker}_" in filename:
            return crate
    raise ValueError(f"cannot derive C-rate from {filename}")


def verify(source_dir: Path) -> list[dict[str, object]]:
    """Verify every pinned file in ``source_dir/data/25degC`` and return records."""
    records: list[dict[str, object]] = []
    for name, expected in sorted(EXPECTED_SHA256.items()):
        path = source_dir / "data" / "25degC" / name
        if not path.is_file():
            raise SystemExit(f"missing from source: {path}")
        observed = sha256_of(path)
        if observed != expected:
            raise SystemExit(
                f"sha256 mismatch for {name}: expected {expected}, observed {observed}. "
                "Refusing to archive; the upstream file does not match the pinned v1.0."
            )
        records.append(
            {
                "file": name,
                "sha256": observed,
                "bytes": path.stat().st_size,
                "c_rate": crate_for(name),
                "temperature_K": 298.15,
            }
        )
    return records


def download_pinned(tmp: Path) -> Path:
    checkout = tmp / "TEC-reduced-model"
    subprocess.run(
        ["git", "clone", "--quiet", SOURCE_URL, str(checkout)], check=True
    )
    subprocess.run(
        ["git", "-C", str(checkout), "checkout", "--quiet", PINNED_COMMIT], check=True
    )
    head = subprocess.run(
        ["git", "-C", str(checkout), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    if head != PINNED_COMMIT:
        raise SystemExit(f"checkout is {head}, expected the pinned {PINNED_COMMIT}")
    return checkout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=None,
                        help="existing TEC-reduced-model checkout to verify (no network)")
    parser.add_argument("--download", action="store_true",
                        help="clone the pinned v1.0 tag into a temp dir first")
    args = parser.parse_args(argv)

    if args.source_dir is None and not args.download:
        parser.error("give --source-dir DIR or --download")

    with tempfile.TemporaryDirectory(prefix="tec_fetch_") as tmp:
        if args.download:
            source = download_pinned(Path(tmp))
        else:
            source = args.source_dir.resolve()
            if not (source / "data" / "25degC").is_dir():
                raise SystemExit(f"{source} has no data/25degC directory")

        records = verify(source)

        ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
        for record in records:
            src = source / "data" / "25degC" / str(record["file"])
            dst = ARCHIVE_DIR / str(record["file"])
            if dst.exists() and sha256_of(dst) != record["sha256"]:
                raise SystemExit(f"refusing to overwrite divergent {dst}")
            if not dst.exists():
                shutil.copy2(src, dst)

    manifest = {
        "dataset_id": DATASET_ID,
        "status": "acquired_for_feasibility_only",
        "description": (
            "LG M50 25 degC validation discharges (C/10, C/2, 1C, 2C; 4 cells "
            "per rate) from Brosa Planella, Sheikh & Widanage (2021), "
            "Electrochimica Acta 388:138524."
        ),
        "source": {
            "repository": SOURCE_URL,
            "pinned_commit": PINNED_COMMIT,
            "tag": "v1.0",
            "doi": "10.5281/zenodo.4864437",
            "paper_doi": "10.1016/j.electacta.2021.138524",
            "license": "BSD-3-Clause (repository LICENSE, copyright 2020 Ferran Brosa Planella)",
        },
        "retrieved_on": date.today().isoformat(),
        "archive": str(ARCHIVE_DIR.relative_to(REPO_ROOT)) + "/",
        "files": records,
        "provenance_note": (
            "Raw CSVs are archived locally and gitignored; this manifest is the "
            "committed record. Selection, caveats and eligibility: "
            "docs/D4_DATASET_CANDIDATE_TEC.md and docs/DECISION_RECORD_2026-12-13.md. "
            "Not calibration or validation data: no fitting has been performed."
        ),
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"verified {len(records)} files; archive: {ARCHIVE_DIR}")
    print(f"manifest: {MANIFEST_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
