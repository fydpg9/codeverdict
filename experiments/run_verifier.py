"""Classical verifier (S15) and System C (S16) on the Juliet splits.

- Train logistic regression and random forest on TRAIN; choose by VALIDATION AUROC.
- System C = CodeQL alerts kept when the verifier's raw score >= 0.5
  (threshold fixed in advance, never tuned on test).
Outputs: results/classical_verifier.json, results/system_c.json,
         results/baseline_v1.json, results/baseline_v1.md,
         data/processed/models/classical_v1.joblib
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score

from codeverdict.data.juliet_eval import evaluate, git_commit
from codeverdict.verifiers.classical import CATEGORICAL, NUMERIC, ClassicalVerifier

THRESHOLD = 0.5
SEED = 42


def alert_metrics(y, s):
    pred = (s >= THRESHOLD).astype(int)
    return {"n": int(len(y)), "real": int(y.sum()),
            "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y, pred, zero_division=0)), 4),
            "f1": round(float(f1_score(y, pred, zero_division=0)), 4),
            "auroc": round(float(roc_auc_score(y, s)), 4) if len(set(y)) == 2 else None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--alerts", default="data/processed/juliet_alerts.parquet")
    ap.add_argument("--universe", default="data/processed/juliet_universe.json")
    ap.add_argument("--out-dir", default="results")
    ap.add_argument("--model-out", default="data/processed/models/classical_v1.joblib")
    args = ap.parse_args(argv)

    df = pd.read_parquet(args.alerts)
    uni = json.load(open(args.universe, encoding="utf-8"))
    recs = df.to_dict("records")
    y = df["label"].to_numpy()
    idx = {s: np.flatnonzero(df["split"].to_numpy() == s) for s in ("train", "val", "test")}

    def take(s):
        return [recs[i] for i in idx[s]]

    models, val = {}, {}
    for kind in ("logreg", "rf"):
        models[kind] = ClassicalVerifier(kind, seed=SEED).fit(take("train"), y[idx["train"]])
        val[kind] = alert_metrics(y[idx["val"]], models[kind].score_many(take("val")))
    best = max(("logreg", "rf"), key=lambda k: (val[k]["auroc"] or 0.0, k == "logreg"))
    model = models[best]
    Path(args.model_out).parent.mkdir(parents=True, exist_ok=True)
    model.save(args.model_out)

    s_test = model.score_many(take("test"))
    test = alert_metrics(y[idx["test"]], s_test)
    test_df = df.iloc[idx["test"]].copy()
    test_df["score"] = s_test
    sys_a = evaluate(df, uni, "test")
    sys_c = evaluate(test_df[test_df["score"] >= THRESHOLD], uni, "test")
    commit = git_commit()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    json.dump({"threshold": THRESHOLD, "seed": SEED, "features": CATEGORICAL + NUMERIC,
               "validation": val, "chosen": best, "test": test,
               "top_features": model.importances(), "commit": commit},
              open(out / "classical_verifier.json", "w"), indent=2)
    json.dump({"system": "C (CodeQL + classical verifier, raw score >= 0.5)",
               "verifier": best, "split": "test", "commit": commit, "per_class": sys_c},
              open(out / "system_c.json", "w"), indent=2)
    json.dump({"A": sys_a, "C": sys_c, "commit": commit},
              open(out / "baseline_v1.json", "w"), indent=2)

    rows = ["| System | Kept alerts | Real kept | False kept | Precision | Function recall | Test-case recall |",
            "|---|---|---|---|---|---|---|"]
    for name, pc in (("A: CodeQL alone", sys_a),
                     ("C: CodeQL + classical verifier (raw score >= 0.5)", sys_c)):
        a = pc["all"]
        rows.append(f"| {name} | {a['alerts']} | {a['real_alerts']} | {a['false_alerts']} | "
                    f"{a['precision']} | {a['function_recall']} | {a['testcase_recall']} |")
    md = "\n".join([
        "# Baseline results (Juliet test split)", "",
        *rows, "",
        f"Classical verifier: **{best}** (chosen by validation AUROC: "
        f"logreg {val['logreg']['auroc']}, rf {val['rf']['auroc']}).",
        f"On test alerts at 0.5: precision {test['precision']}, recall {test['recall']}, "
        f"F1 {test['f1']}, AUROC {test['auroc']} (n={test['n']}, real={test['real']}).", "",
        "Caveat: Juliet is synthetic and easy; these numbers say little about real code.",
        f"Commit: {commit}. Seed {SEED}. Definitions: docs/METRICS.md."])
    (out / "baseline_v1.md").write_text(md + "\n")
    print(md)
    print("\nvalidation:", json.dumps(val, indent=1))
    print("top features:", model.importances())


if __name__ == "__main__":
    main()