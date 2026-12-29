"""Compare a regenerated analysis 34 ledger to the published table by test key."""
import argparse
import csv
import math
from pathlib import Path

KEY = ("notebook", "family", "unit", "test", "metric")
AUTO = ("p_auto", "p_holm_auto")
def read(path):
    rows = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = tuple(row[k] for k in KEY)
            if key in rows:
                raise ValueError(f"Duplicate entry {key} in {path}")
            rows[key] = row
    return rows

def same(a, b):
    if a == b:
        return True
    try:
        return math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=0.0)
    except ValueError:
        return False

def compare(original, replay):
    ref, new = read(original), read(replay)
    if len(ref) != 292 or ref.keys() != new.keys():
        raise ValueError(f"Expected all 292 keys. Missing {len(ref.keys()-new.keys())}, extra {len(new.keys()-ref.keys())}.")
    issues = []
    for k, row in ref.items():
        if new[k].keys() != row.keys():
            raise ValueError(f"Column mismatch at {k}")
        for col in row:
            if col not in AUTO and not same(row[col], new[k][col]):
                issues.append((k, col, row[col], new[k][col]))
    for col in AUTO:
        changed = [k for k in ref if ref[k][col] != new[k][col]]
        passed = [k for k in changed if (float(ref[k][col]) < .05) != (float(new[k][col]) < .05)]
        print(f"{col}: {len(changed)} different strings, {len(passed)} changes of side at .05")
        for k in passed:
            print(k, ref[k][col], '->', new[k][col])
    if issues:
        for issue in issues[:20]:
            print(issue)
        raise ValueError(f"{len(issues)} differences outside the automatic p columns")
    print("All 292 rows agree outside the two automatic p columns (numeric relative tolerance 1e-12).")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('replay', type=Path)
    parser.add_argument('--original', type=Path, default=Path(__file__).resolve().parent/'results/34/34_ledger.csv')
    args = parser.parse_args()
    compare(args.original, args.replay)
