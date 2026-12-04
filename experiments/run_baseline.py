"""System A (CodeQL alone) numbers on the Juliet test families (S13).

Definitions: docs/METRICS.md
Usage: python experiments/run_baseline.py   -> results/system_a.json
"""
import argparse
import json
import subprocess
from pathlib import Path

import pandas as pd

from codeverdict.context.extractor import ctags_tags
from codeverdict.data.juliet_labeller import function_side, parse_juliet_file


def bad_functions(files):
    """{(file name, function name): (family, test case)} for every bad function."""
    out = {}
    for f in files:
        info = parse_juliet_file(f)
        for name, kind, _start, _end in ctags_tags(f):
            if kind == "function" and function_side(name) == "bad":
                out[(Path(f).name, name)] = (info["family"], info["flow"][:2])
    return out


def ratio(a, b):
    return round(a / b, 4) if b else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--alerts", default="data/processed/juliet_alerts.parquet")
    ap.add_argument("--universe", default="data/processed/juliet_universe.json")
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", default="results/system_a.json")
    args = ap.parse_args(argv)

    df = pd.read_parquet(args.alerts)
    uni = json.load(open(args.universe, encoding="utf-8"))
    d = df[df["split"] == args.split]

    per_class, totals = {}, dict.fromkeys(
        ["alerts", "real_alerts", "false_alerts", "bad_functions",
         "bad_functions_with_real_alert", "test_cases", "test_cases_with_real_alert",
         "families"], 0)
    for cls in sorted(df["juliet_cwe"].unique()):
        fams = [f for f, v in uni.items() if v["split"] == args.split and v["juliet_cwe"] == cls]
        files = [f for fam in fams for f in uni[fam]["files"]]
        bad = bad_functions(files)
        sub = d[d["juliet_cwe"] == cls]
        real = sub[sub["label"] == 1]
        hit_funcs = {(Path(f).name, fn) for f, fn in zip(real["file"], real["function_name"])}
        hit_cases = {(fam, flow[:2]) for fam, flow in zip(real["family"], real["flow"])}
        bad_cases = set(bad.values())
        c = {
            "families": len(fams),
            "alerts": int(len(sub)),
            "real_alerts": int(len(real)),
            "false_alerts": int((sub["label"] == 0).sum()),
            "bad_functions": len(bad),
            "bad_functions_with_real_alert": len(set(bad) & hit_funcs),
            "test_cases": len(bad_cases),
            "test_cases_with_real_alert": len(bad_cases & hit_cases),
        }
        for k in totals:
            totals[k] += c[k]
        per_class[str(cls)] = c
    per_class["all"] = totals
    for c in per_class.values():
        c["precision"] = ratio(c["real_alerts"], c["alerts"])
        c["function_recall"] = ratio(c["bad_functions_with_real_alert"], c["bad_functions"])
        c["testcase_recall"] = ratio(c["test_cases_with_real_alert"], c["test_cases"])

    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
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