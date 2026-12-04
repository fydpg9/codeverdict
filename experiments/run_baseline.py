"""System A (CodeQL alone) numbers on the Juliet test families (S13).

Definitions: docs/METRICS.md
Usage: python experiments/run_baseline.py   -> results/system_a.json
"""
import argparse
import json
from pathlib import Path

import pandas as pd

from codeverdict.data.juliet_eval import evaluate, git_commit


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--alerts", default="data/processed/juliet_alerts.parquet")
    ap.add_argument("--universe", default="data/processed/juliet_universe.json")
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", default="results/system_a.json")
    args = ap.parse_args(argv)
    df = pd.read_parquet(args.alerts)
    uni = json.load(open(args.universe, encoding="utf-8"))
    per_class = evaluate(df, uni, args.split)
    commit = git_commit()
    result = {"system": "A (CodeQL alone)", "split": args.split, "codeql": "2.27.6",
              "query_set": "cpp-security-extended + 4 NULL queries (docs/decisions.md)",
              "commit": commit, "per_class": per_class}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    print(json.dumps(per_class, indent=2))
    print(f"-> {args.out} (commit {commit})")


if __name__ == "__main__":
    main()