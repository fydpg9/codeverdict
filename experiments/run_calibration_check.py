"""Confidence quality of the classical verifier's RAW scores (T-10 metrics).

No calibration is applied here; this only measures how honest the raw scores are.
Outputs: results/calibration_raw.json, results/reliability_raw.png
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from codeverdict.calibration.metrics import brier, ece, reliability_bins
from codeverdict.data.juliet_eval import git_commit
from codeverdict.verifiers.classical import ClassicalVerifier


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--alerts", default="data/processed/juliet_alerts.parquet")
    ap.add_argument("--model", default="data/processed/models/classical_v1.joblib")
    ap.add_argument("--out-dir", default="results")
    args = ap.parse_args(argv)

    df = pd.read_parquet(args.alerts)
    model = ClassicalVerifier.load(args.model)
    out, curves = {}, {}
    for split in ("val", "test"):
        d = df[df["split"] == split]
        p = model.score_many(d.to_dict("records"))
        y = d["label"].to_numpy()
        out[split] = {"n": int(len(y)), "real": int(y.sum()),
                      "ece": round(ece(p, y), 4), "brier": round(brier(p, y), 4),
                      "share_scores_ge_0.99": round(float((p >= 0.99).mean()), 4),
                      "bins": reliability_bins(p, y)}
        curves[split] = out[split]["bins"]

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {"verifier": model.kind, "scores": "raw (not calibrated)",
              "commit": git_commit(), "splits": out}
    (out_dir / "calibration_raw.json").write_text(json.dumps(result, indent=2))

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot([0, 1], [0, 1], linestyle="--", color="grey", label="perfectly calibrated")
    for split, marker in (("val", "o"), ("test", "s")):
        rows = curves[split]
        ax.plot([r["mean_confidence"] for r in rows], [r["accuracy"] for r in rows],
                marker=marker, label=f"{split} (ECE {out[split]['ece']})")
    ax.set_xlabel("mean verifier score in bin (confidence)")
    ax.set_ylabel("share of real alerts in bin (accuracy)")
    ax.set_title("Reliability of raw classical-verifier scores (Juliet)")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "reliability_raw.png", dpi=150)

    for split in ("val", "test"):
        s = out[split]
        print(f"{split}: n={s['n']} real={s['real']} ECE={s['ece']} Brier={s['brier']} "
              f"scores>=0.99: {s['share_scores_ge_0.99']}")
        for r in s["bins"]:
            print(f"   [{r['low']:.1f}-{r['high']:.1f}) n={r['count']:4d} "
                  f"conf={r['mean_confidence']:.3f} acc={r['accuracy']:.3f}")
    print(f"-> {out_dir/'calibration_raw.json'}, {out_dir/'reliability_raw.png'}")


if __name__ == "__main__":
    main()