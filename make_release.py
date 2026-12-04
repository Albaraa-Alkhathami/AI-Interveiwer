#!/usr/bin/env python3
"""Package the dataset as release assets, without publishing anything.

    python make_release.py            # verify freshness, write dist/, print the command
    python make_release.py --check    # verify only

Why a release instead of a commit: the CSV is 60 MB and every committed version
adds ~27 MB packed to the repository. A release asset costs the repository
nothing, so future dataset versions belong there.

The bundle holds the CSV, the workbook, the provenance sidecar, the run log, the
data card and the limitations document, zipped, plus a `.sha256` beside it. The script never
creates a tag, pushes, or uploads: publishing is the explicit `gh release create`
line it prints, which needs the owner's authorisation.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import zipfile
from pathlib import Path

import check_freshness as cf

BASE = Path(__file__).resolve().parent
DIST = BASE / "dist"
BUNDLE = [
    "combined_dataset.csv",
    "final_dataset.xlsx",
    "dataset_provenance.csv",
    "generation_runs.csv",
    "DATA_CARD.md",
    "DATA_LIMITATIONS.md",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def row_count(path: Path) -> int:
    """Count CSV records, not lines: answers contain embedded newlines."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return sum(1 for _ in csv.reader(fh)) - 1


def build() -> tuple[Path, int]:
    data = BASE / "combined_dataset.csv"
    rows = row_count(data)
    tag = f"dataset-{rows}-{sha256(data)[:8]}"
    DIST.mkdir(exist_ok=True)
    archive = DIST / f"{tag}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for name in BUNDLE:
            path = BASE / name
            if not path.exists():
                raise SystemExit(f"FATAL: {name} is missing; build it before packaging")
            bundle.write(path, arcname=name)
    (DIST / f"{archive.name}.sha256").write_text(
        f"{sha256(archive)}  {archive.name}\n", encoding="utf-8")
    return archive, rows


def main() -> int:
    ap = argparse.ArgumentParser(description="Package release assets (never publishes)")
    ap.add_argument("--check", action="store_true", help="verify freshness only")
    args = ap.parse_args()

    failed = 0
    for name, check in (("workbook", cf.compare_workbook),
                        ("provenance", cf.compare_provenance),
                        ("index", cf.compare_index)):
        ok, detail = check()
        print(f"{name:<11}: {'PASS' if ok else 'FAIL'} - {detail}")
        failed += 0 if ok else 1
    if failed:
        print("refusing to package stale artefacts; rebuild them first")
        return 1
    if args.check:
        return 0

    archive, rows = build()
    tag = archive.stem
    bundle = archive.relative_to(BASE).as_posix()
    print(f"\nwrote {bundle} ({archive.stat().st_size:,} bytes)")
    print(f"sha256: {(DIST / (archive.name + '.sha256')).read_text(encoding='utf-8').split()[0]}")
    print("\nto publish (needs authorisation; this script did not):")
    print(f"  git tag {tag} && git push origin {tag}")
    print(f"  gh release create {tag} {bundle} {bundle}.sha256 \\")
    print(f"    --title \"Interview questions dataset, {rows:,} rows\" "
          f"--notes-file DATA_CARD.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
