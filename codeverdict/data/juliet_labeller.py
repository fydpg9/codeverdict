"""Juliet labeller (S10, pack section 5.7). Rules: docs/juliet_labelling_rules.md.

label 1 = alert in a BAD function and its CWE matches the test case
label 0 = alert in a GOOD function and its CWE matches the test case
None    = left out (CWE mismatch, no function, not bad/good, not a Juliet test file)

Usage:
    python -m codeverdict.data.juliet_labeller OUT.jsonl CONTEXT1.jsonl [CONTEXT2.jsonl ...] \
        --cwe-map configs/juliet_cwe_map.yaml [--cards 30 --seed 0]
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import re
from pathlib import Path

import yaml

from codeverdict.context.extractor import format_card

# CWE476_NULL_Pointer_Dereference__binary_if_01.c  -> cwe 476, variant binary_if, flow 01
# CWE121_..._Overflow__CWE129_connect_socket_54a.c -> flow 54a (multi-file test case)
# CWE416_Use_After_Free__new_delete_class_81_bad.cpp -> flow 81 (class-based C++ test case)
FILE_RE = re.compile(
    r"^(CWE(\d+)_[A-Za-z0-9_]+?)__(.+)_(\d{2}[a-z]?)(?:_(?:bad|good)\w*)?\.(c|cpp)$")


def parse_juliet_file(path):
    """Folder CWE, test-case family and flow number from a Juliet file name, or None."""
    m = FILE_RE.match(Path(path).name)
    if m is None:
        return None
    return {"juliet_cwe": int(m.group(2)),
            "family": f"{m.group(1)}__{m.group(3)}",
            "flow": m.group(4)}


def function_side(name):
    """'bad', 'good', 'other' (e.g. main, helpers) or 'none' (no function).

    Only the part after the last '__' is checked, so the long test-case prefix
    in names like CWE476_..._char_03_bad cannot cause a false match.
    """
    if not name:
        return "none"
    tail = name.rsplit("__", 1)[-1].lower()
    has_bad, has_good = "bad" in tail, "good" in tail
    if has_bad and not has_good:
        return "bad"
    if has_good and not has_bad:
        return "good"
    return "other"


def load_cwe_map(path):
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    return {int(k): {int(x) for x in v} for k, v in raw.items()}


def label_alert(rec, cwe_map):
    out = dict(rec)
    info = parse_juliet_file(rec["file"])
    side = function_side(rec.get("function_name"))
    out["side"] = side
    if info is None:
        out.update(juliet_cwe=None, family=None, flow=None,
                   label=None, label_reason="not_juliet_testcase_file")
        return out
    out.update(info)
    match = bool(set(rec.get("cwe", [])) & cwe_map.get(info["juliet_cwe"], set()))
    if not rec.get("context_ok"):
        label, reason = None, "no_enclosing_function"
    elif not match:
        label, reason = None, "cwe_mismatch"
    elif side == "bad":
        label, reason = 1, "bad_function_cwe_match"
    elif side == "good":
        label, reason = 0, "good_function_cwe_match"
    else:
        label, reason = None, "not_bad_or_good_function"
    out.update(label=label, label_reason=reason)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Label Juliet alerts automatically")
    ap.add_argument("out")
    ap.add_argument("contexts", nargs="+")
    ap.add_argument("--cwe-map", default="configs/juliet_cwe_map.yaml")
    ap.add_argument("--cards", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    cwe_map = load_cwe_map(args.cwe_map)
    recs = []
    for path in args.contexts:
        with open(path, encoding="utf-8") as fh:
            recs += [label_alert(json.loads(l), cwe_map) for l in fh if l.strip()]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")
    counts = collections.Counter((r["juliet_cwe"], r["label"]) for r in recs)
    print(f"{len(recs)} alerts labelled -> {args.out}")
    for cwe in sorted({c for c, _ in counts}, key=lambda c: (c is None, c)):
        print(f"  CWE {cwe}: real={counts[(cwe, 1)]} false={counts[(cwe, 0)]} "
              f"left_out={counts[(cwe, None)]}")
    print("  reasons:", dict(collections.Counter(r["label_reason"] for r in recs)))
    if args.cards:
        rng = random.Random(args.seed)
        labelled = [r for r in recs if r["label"] is not None]
        for r in rng.sample(labelled, min(args.cards, len(labelled))):
            print(f"\n[LABEL {r['label']} | {r['label_reason']} | family {r['family']}]")
            print(format_card(r))


if __name__ == "__main__":
    main()