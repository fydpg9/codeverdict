"""PrimeVul preparation (T-07): read the released splits AS RELEASED and count them.

The splits are never reshuffled (PrimeVul uses a chronological split).
Field names are NOT assumed: run --show-keys first, then pass the real names.

Usage:
  python -m codeverdict.data.primevul_prep --dir data/raw/primevul --show-keys
  python -m codeverdict.data.primevul_prep --dir data/raw/primevul --label-field NAME \
      [--cwe-field NAME] [--project-field NAME]
"""
import argparse
import collections
import json
from pathlib import Path

SPLIT_FILES = {"train": "primevul_train.jsonl", "valid": "primevul_valid.jsonl",
               "test": "primevul_test.jsonl", "test_paired": "primevul_test_paired.jsonl"}


def iter_jsonl(path):
    """Yield (record or None, line number); None = a line that is not valid JSON."""
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line), n
            except json.JSONDecodeError:
                yield None, n


def load_split(path):
    """All valid records in file order (the order as released)."""
    return [r for r, _ in iter_jsonl(path) if r is not None]


def first_record(path):
    for rec, _ in iter_jsonl(path):
        if rec is not None:
            return rec
    return None


def _values(v):
    """A field may hold one value or a list of values."""
    if isinstance(v, list):
        return [str(x) for x in v] or ["(empty list)"]
    return ["(missing)" if v is None else str(v)]


def split_stats(path, label_field=None, cwe_field=None, project_field=None, top=10):
    n = bad = 0
    keys = collections.Counter()
    labels, cwes, projects = collections.Counter(), collections.Counter(), collections.Counter()
    for rec, _ in iter_jsonl(path):
        if rec is None:
            bad += 1
            continue
        n += 1
        keys.update(rec.keys())
        if label_field:
            labels.update(_values(rec.get(label_field)))
        if cwe_field:
            cwes.update(_values(rec.get(cwe_field)))
        if project_field:
            projects.update(_values(rec.get(project_field)))
    out = {"records": n, "invalid_lines": bad, "fields": sorted(keys)}
    if label_field:
        out["label_counts"] = dict(labels.most_common())
    if cwe_field:
        out["top_cwes"] = dict(cwes.most_common(top))
        out["distinct_cwes"] = len(cwes)
    if project_field:
        out["top_projects"] = dict(projects.most_common(top))
        out["distinct_projects"] = len(projects)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="PrimeVul statistics, splits kept as released")
    ap.add_argument("--dir", default="data/raw/primevul")
    ap.add_argument("--show-keys", action="store_true")
    ap.add_argument("--label-field")
    ap.add_argument("--cwe-field")
    ap.add_argument("--project-field")
    ap.add_argument("--out", default="results/primevul_stats.json")
    args = ap.parse_args(argv)

    present = {s: Path(args.dir) / f for s, f in SPLIT_FILES.items()
               if (Path(args.dir) / f).exists()}
    missing = [f for s, f in SPLIT_FILES.items() if s not in present]
    if missing:
        print("missing files:", missing)
    if not present:
        return 1

    if args.show_keys:
        for split, path in present.items():
            rec = first_record(path)
            print(f"== {split} ({path.name}) keys: {sorted(rec) if rec else 'no valid record'}")
            for k, v in (rec or {}).items():
                print(f"   {k}: {str(v)[:80]!r}")
        return 0

    stats = {split: split_stats(path, args.label_field, args.cwe_field, args.project_field)
             for split, path in present.items()}
    result = {"source_dir": args.dir, "split_policy": "as released (chronological), not reshuffled",
              "fields_used": {"label": args.label_field, "cwe": args.cwe_field,
                              "project": args.project_field},
              "missing_files": missing, "splits": stats}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=2))
    for split, s in stats.items():
        print(f"{split}: {s['records']} records, invalid lines {s['invalid_lines']}, "
              f"labels {s.get('label_counts')}")
    print(f"-> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())