"""Build the labelled Juliet alert set: parse -> context -> label (S7 + S9 + S10).

Usage (from the repo root):
    python experiments/prepare_juliet.py
"""
import argparse
import collections
import json
import re
from pathlib import Path

from codeverdict.analyzer.sarif_parser import parse_sarif
from codeverdict.context.extractor import extract_context
from codeverdict.data.juliet_labeller import label_alert, load_cwe_map

FOLDERS = {"121": "CWE121_Stack_Based_Buffer_Overflow",
           "122": "CWE122_Heap_Based_Buffer_Overflow",
           "416": "CWE416_Use_After_Free",
           "476": "CWE476_NULL_Pointer_Dereference"}
NAME_RE = re.compile(r"^juliet_cwe(\d+)(?:_(s\d+))?$")


def src_root(testcases, name):
    """juliet_cwe121_s03 -> .../CWE121_Stack_Based_Buffer_Overflow/s03"""
    m = NAME_RE.match(name)
    if m is None or m.group(1) not in FOLDERS:
        return None
    root = Path(testcases) / FOLDERS[m.group(1)]
    return root / m.group(2) if m.group(2) else root


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sarif-dir", default="data/processed/sarif_A")
    ap.add_argument("--testcases", default="data/raw/juliet/C/testcases")
    ap.add_argument("--cwe-map", default="configs/juliet_cwe_map.yaml")
    ap.add_argument("--out", default="data/processed/juliet_alerts_v1.jsonl")
    args = ap.parse_args(argv)
    cwe_map = load_cwe_map(args.cwe_map)
    if not list(Path(args.sarif_dir).glob("juliet_*.sarif")):
        raise SystemExit(f"No SARIF files in {args.sarif_dir}: run experiments/analyze_system_a.sh "
                         "first and wait until it prints ALL DONE.")
    recs = []
    for sarif in sorted(Path(args.sarif_dir).glob("juliet_*.sarif")):
        root = src_root(args.testcases, sarif.stem)
        if root is None:
            print(f"skip {sarif.name} (unknown folder)")
            continue
        alerts = parse_sarif(sarif, project=sarif.stem)
        recs += [label_alert(extract_context(a, root), cwe_map) for a in alerts]
        print(f"{sarif.stem}: {len(alerts)} alerts")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")
    counts = collections.Counter((r["juliet_cwe"], r["label"]) for r in recs)
    print(f"\n{len(recs)} alerts -> {args.out}")
    for cwe in sorted({c for c, _ in counts if c is not None}):
        print(f"  CWE {cwe}: real={counts[(cwe, 1)]} false={counts[(cwe, 0)]} "
              f"left_out={counts[(cwe, None)]}")
    print("  reasons:", dict(collections.Counter(r["label_reason"] for r in recs)))


if __name__ == "__main__":
    main()