"""Score every labelled Juliet alert with the saved classical verifier for the dashboard.

Uses the same data and model as experiments/run_calibration_check.py, so the scores are
identical to the ones behind results/system_c.json and results/calibration_raw.json.

Usage (from the repository root):
    python dashboard/export_scores.py
Outputs: dashboard/data/alert_scores.csv, dashboard/data/alert_scores_meta.json
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from codeverdict.data.juliet_eval import git_commit  # noqa: E402
from codeverdict.verifiers.classical import ClassicalVerifier  # noqa: E402

# Candidate column names in juliet_alerts.parquet, in order of preference.
CANDIDATES = {
    "alert_id": ["alert_id", "id", "uid"],
    "cwe": ["juliet_cwe", "cwe_class", "cwe", "cwe_id"],
    "rule": ["rule", "rule_id", "ruleId", "query_id", "query"],
    "file": ["file", "path", "file_path", "uri", "source_file"],
    "line": ["line", "start_line", "startLine", "alert_line"],
    "message": ["message", "msg"],
    "family": ["family", "family_id"],
    "context": ["masked_context", "context_masked", "masked_code", "masked", "context", "function_code"],
    "context_start": ["context_start", "context_start_line", "func_start", "function_start", "func_start_line",
                      "start_line_func"],
}


def first(v):
    """CWE columns may hold a list of tags; keep the first one."""
    if hasattr(v, "__len__") and not isinstance(v, str):
        return v[0] if len(v) else "unknown"
    return v


def pick(df: pd.DataFrame, names):
    for n in names:
        if n in df.columns:
            return n
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--alerts", default=str(ROOT / "data/processed/juliet_alerts.parquet"))
    ap.add_argument("--model", default=str(ROOT / "data/processed/models/classical_v1.joblib"))
    ap.add_argument("--out", default=str(ROOT / "dashboard/data/alert_scores.csv"))
    args = ap.parse_args(argv)

    df = pd.read_parquet(args.alerts)
    model = ClassicalVerifier.load(args.model)
    scores = model.score_many(df.to_dict("records"))

    used = {k: pick(df, v) for k, v in CANDIDATES.items()}
    out = pd.DataFrame({
        "alert_id": df[used["alert_id"]] if used["alert_id"] else [f"A{i:05d}" for i in range(len(df))],
        "split": df["split"].replace({"val": "validation"}),
        "cwe": df[used["cwe"]].map(first) if used["cwe"] else "unknown",
        "rule": df[used["rule"]] if used["rule"] else "unknown",
        "file": df[used["file"]] if used["file"] else "",
        "line": df[used["line"]] if used["line"] else 0,
        "label": df["label"].astype(int),
        "score": [round(float(x), 6) for x in scores],
    })
    for opt in ("message", "family", "context", "context_start"):
        if used[opt]:
            col = df[used[opt]]
            if opt == "context":
                col = col.map(lambda v: v if isinstance(v, str) or not hasattr(v, "__len__") else "\n".join(map(str, v)))
            out[opt] = col.values

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    meta = {
        "commit": git_commit(),
        "created": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "model": str(Path(args.model).relative_to(ROOT)) if Path(args.model).is_relative_to(ROOT) else args.model,
        "verifier": getattr(model, "kind", "unknown"),
        "rows": int(len(out)),
        "per_split": {k: int(v) for k, v in out["split"].value_counts().items()},
        "columns_used": used,
    }
    Path(args.out).with_name("alert_scores_meta.json").write_text(json.dumps(meta, indent=2))

    print("parquet columns:", list(df.columns))
    print("columns used:", json.dumps(used))
    missing = [k for k in ("alert_id", "cwe", "rule", "file", "line") if not used[k]]
    if missing:
        print("WARNING: no column found for:", ", ".join(missing))
    test = out[out["split"] == "test"]
    kept = test[test["score"] >= 0.5]
    print(f"test: {len(test)} alerts, kept at 0.5: {int(kept['label'].sum())} real, {int((kept['label'] == 0).sum())} false")
    print(f"-> {args.out} ({len(out)} rows)")


if __name__ == "__main__":
    main()
