#!/usr/bin/env python3
"""One-time correction of the RPM column in raw capture CSVs.

Why this exists
---------------
The first JGA25-370 firmware used ``ENCODER_CPR = 330`` -- 11 encoder pulses per
MOTOR revolution multiplied by **30**, which was read off the motor's *rated
output speed* (30 rpm) instead of its *gear ratio*.  The real reduction on this
unit is about **1:282** (the 12 V / 27 rpm variant), so the true constant is

    CPR = 11 PPR x 282 = 3102 counts per output-shaft revolution

Every RPM value in the affected CSVs is therefore too high by 330/3102 = 9.4x.
Because RPM is computed as ``pulses * 60 / (CPR * dt)``, correcting the constant
is a *pure scale factor* -- no recapture is needed.  This script rewrites the
stored column with exactly that scale, keeps an untouched backup of every
original file, and is safe to run twice.

Usage
-----
    python scripts/fix_rpm_units.py                       # data/raw/jga25
    python scripts/fix_rpm_units.py --dir data/raw/jga25_old
    python scripts/fix_rpm_units.py --old-cpr 330 --new-cpr 3102 --dry-run

After running it, re-run the training pipeline (preprocess -> train -> export)
so that the model's RPM normaliser matches the corrected units.
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIR = REPO_ROOT / "data" / "raw" / "jga25"
DEFAULT_BACKUP = REPO_ROOT / "data" / "raw" / "jga25_rpm330_backup"

OLD_CPR = 330.0     # 11 PPR x "30"  (wrong: the 30 was the rated rpm)
NEW_CPR = 3102.0    # 11 PPR x 282   (the actual gear ratio of this unit)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", default=str(DEFAULT_DIR), help="folder of capture CSVs")
    ap.add_argument("--backup", default=str(DEFAULT_BACKUP),
                    help="where to keep untouched originals")
    ap.add_argument("--old-cpr", type=float, default=OLD_CPR)
    ap.add_argument("--new-cpr", type=float, default=NEW_CPR)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    data_dir = Path(args.dir)
    if not data_dir.is_dir():
        raise SystemExit(f"not a directory: {data_dir}")

    files = sorted(data_dir.glob("*.csv"))
    if not files:
        raise SystemExit(f"no CSVs in {data_dir}")

    scale = args.old_cpr / args.new_cpr
    print(f"scale = old_cpr / new_cpr = {args.old_cpr:g} / {args.new_cpr:g} = {scale:.6f}")
    print(f"files: {len(files)} in {data_dir}\n")

    backup_dir = Path(args.backup)
    fixed = already = 0

    for path in files:
        df = pd.read_csv(path)
        if "rpm" not in df.columns:
            print(f"  skip {path.name}: no rpm column")
            continue

        before = float(df["rpm"].mean())
        if before == 0.0:
            print(f"  skip {path.name}: rpm is all zero")
            continue
        if before < 100.0:
            print(f"  skip {path.name}: already in output-shaft units (mean {before:.1f})")
            already += 1
            continue

        if args.dry_run:
            print(f"  would fix {path.name}: {before:7.1f} -> {before * scale:6.2f} rpm")
            fixed += 1
            continue

        backup_dir.mkdir(parents=True, exist_ok=True)
        dest = backup_dir / path.name
        if not dest.exists():
            shutil.copy2(path, dest)

        df["rpm"] = (df["rpm"] * scale).round(2)
        df.to_csv(path, index=False)
        fixed += 1
        print(f"  fixed {path.name}: {before:7.1f} -> {float(df['rpm'].mean()):6.2f} rpm")

    print(f"\nfixed={fixed}  already-correct={already}  backup={backup_dir}")
    if fixed and not args.dry_run:
        print("Next: python src/training/preprocess.py (then train.py, export, headers)")


if __name__ == "__main__":
    main()
