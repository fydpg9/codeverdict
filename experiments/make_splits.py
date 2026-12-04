"""Mask + split the labelled Juliet alerts (S11).

Input : data/processed/juliet_alerts_v1.jsonl   (from prepare_juliet.py)
Output: data/processed/juliet_alerts.parquet     (labelled alerts, masked fields, split)
        data/processed/splits_v1.json            (seed, ratios, family -> split)
Note  : 'file' and 'function_name' are kept for tracing only and must NEVER be features.
"""
import argparse
import collections
import json
from pathlib import Path
import zipfile

import pandas as pd

from codeverdict.data.masking import LEAK, mask_record
from codeverdict.data.splits import split_families
from codeverdict.data.juliet_labeller import parse_juliet_file

CLASSES = {121, 122, 416, 476}


def juliet_universe(db_dir):
    """All Juliet test-case files CodeQL actually extracted (from each database's src.zip)."""
    files = set()
    for z in sorted(Path(db_dir).expanduser().glob("juliet_*/src.zip")):
        with zipfile.ZipFile(z) as zf:
            for name in zf.namelist():
                info = parse_juliet_file(name)
                if info and info["juliet_cwe"] in CLASSES:
                    files.add("/" + name.lstrip("/"))
    return sorted(files)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", default="data/processed/juliet_alerts_v1.jsonl")
    ap.add_argument("--out-parquet", default="data/processed/juliet_alerts.parquet")
    ap.add_argument("--out-splits", default="data/processed/splits_v1.json")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--db-dir", default="~/db")
    ap.add_argument("--out-universe", default="data/processed/juliet_universe.json")
    args = ap.parse_args(argv)

    with open(args.inp, encoding="utf-8") as fh:
        recs = [json.loads(l) for l in fh if l.strip()]
    labelled = [r for r in recs if r["label"] is not None]

    # Universe = every Juliet family CodeQL extracted, with or without alerts,
    # so the recall denominator includes bad functions CodeQL never flagged.
    fam_class, fam_files = {}, collections.defaultdict(list)
    for f in juliet_universe(args.db_dir):
        info = parse_juliet_file(f)
        fam_class[info["family"]] = info["juliet_cwe"]
        fam_files[info["family"]].append(f)
    missing = {r["family"] for r in labelled} - set(fam_class)
    assert not missing, f"labelled families not in universe: {sorted(missing)[:5]}"

    # Stratify: families WITH false alerts and WITHOUT are split separately, per class.
    has_false = collections.defaultdict(bool)
    for r in labelled:
        has_false[r["family"]] |= (r["label"] == 0)
    by_group = collections.defaultdict(set)
    for fam, cls in fam_class.items():
        by_group[(cls, has_false[fam])].add(fam)
    fam_split = split_families(by_group, seed=args.seed)
    with open(args.out_universe, "w", encoding="utf-8") as fh:
        json.dump({fam: {"juliet_cwe": fam_class[fam], "split": fam_split[fam],
                         "files": sorted(fam_files[fam])} for fam in fam_class}, fh, indent=1)
    print(f"universe: {len(fam_class)} families, "
          f"{sum(len(v) for v in fam_files.values())} files -> {args.out_universe}")

    rows = []
    for r in labelled:
        m = mask_record(r)
        rows.append({
            "alert_id": r["alert_id"], "project": r["project"], "rule": r["rule"],
            "cwe": r["cwe"], "juliet_cwe": r["juliet_cwe"], "family": r["family"],
            "flow": r["flow"], "file": r["file"], "line": r["line"],
            "function_name": r["function_name"],
            "function_start": r["function_start"], "function_end": r["function_end"],
            "trace_len": len(r.get("trace", [])),
            "security_severity": r.get("security_severity"),
            "label": int(r["label"]), "split": fam_split[r["family"]],
            "function_name_m": m["function_name_m"],
            "function_code_m": m["function_code_m"],
            "message_m": m["message_m"],
            "definitions_m": json.dumps(m["definitions_m"]),
            "trace_m": json.dumps(m["trace_m"]),
        })
    df = pd.DataFrame(rows)
    Path(args.out_parquet).parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(args.out_parquet, index=False)
    with open(args.out_splits, "w", encoding="utf-8") as fh:
        json.dump({"seed": args.seed, "ratios": [0.6, 0.2, 0.2],
                   "n_families": len(fam_split), "family_split": fam_split}, fh, indent=1)

    print(f"{len(df)} labelled alerts, {len(fam_split)} families -> {args.out_parquet}")
    print(pd.crosstab([df["juliet_cwe"], df["split"]], df["label"], margins=True))
    print("max splits per family (must be 1):", df.groupby("family")["split"].nunique().max())
    masked_cols = ["function_name_m", "function_code_m", "message_m", "definitions_m", "trace_m"]
    leaks = sum(df[c].str.contains(LEAK).sum() for c in masked_cols)
    print("masked fields still containing bad/good/flaw/fix (must be 0):", leaks)


if __name__ == "__main__":
    main()