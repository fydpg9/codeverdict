"""Shared data loading, colours and small UI helpers for the CodeVerdict dashboard.

Numbers are read live from the repository's result files every time one of them changes.
dashboard/data/summary.json is only used for facts that no script writes (for example the
hand check or the test plan) and as a fallback when a result file is missing.
"""

import copy
import importlib.util
import datetime as dt
import json
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = ROOT / "results"
DATA = HERE / "data"
SCORES_CSV = DATA / "alert_scores.csv"
SCORES_META = DATA / "alert_scores_meta.json"

# Actions that need the full project environment (not available on a hosted copy of the dashboard).
CAN_RESCORE = (importlib.util.find_spec("codeverdict") is not None
               and (ROOT / "data/processed/models/classical_v1.joblib").exists())
CAN_TEST = importlib.util.find_spec("pytest") is not None and (ROOT / "tests").exists()

RESULT_FILES = {
    "system_a": "system_a.json",
    "system_c": "system_c.json",
    "baseline": "baseline_v1.json",
    "verifier": "classical_verifier.json",
    "calibration": "calibration_raw.json",
}

SCORE_COLUMNS = ["alert_id", "split", "cwe", "rule", "file", "line", "label", "score"]
CLASS_KEYS = ["121", "122", "416", "476"]
MODEL_NAMES = {"logreg": "Logistic regression", "rf": "Random forest (300 trees)"}
RULE_FEATURES = {"msg_len", "n_cwe_tags", "security_severity"}


# ----------------------------------------------------------------------------- loading

def _watched_files():
    files = [RESULTS / f for f in RESULT_FILES.values()] + [SCORES_CSV, SCORES_META, DATA / "summary.json"]
    return tuple((str(p), p.stat().st_mtime if p.exists() else 0.0) for p in files)


def _read_json(path: Path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _class_rows(per_class: dict) -> list:
    rows = []
    for key in CLASS_KEYS + ["all"]:
        c = per_class.get(key)
        if not c:
            continue
        rows.append({
            "cwe": "All classes" if key == "all" else f"CWE-{key}",
            "families": c.get("families"), "alerts": c.get("alerts"),
            "real": c.get("real_alerts"), "false": c.get("false_alerts"),
            "precision": c.get("precision"),
            "bad_found": c.get("bad_functions_with_real_alert"), "bad_total": c.get("bad_functions"),
            "func_recall": c.get("function_recall"), "case_recall": c.get("testcase_recall"),
        })
    return rows


def _system_row(code: str, name: str, a: dict) -> dict:
    return {"system": code, "name": name, "kept": a["alerts"], "real_kept": a["real_alerts"],
            "false_kept": a["false_alerts"], "precision": a["precision"],
            "func_recall": a["function_recall"], "case_recall": a["testcase_recall"]}


def _feature_row(name: str, imp: float) -> dict:
    if name.startswith("cat__rule_"):
        rule = name[len("cat__rule_"):]
        return {"feature": f"rule = {rule.split('/')[-1]}", "meaning": f"Alert comes from {rule}",
                "importance": imp, "describes": "rule"}
    base = name.split("__", 1)[-1]
    return {"feature": base, "meaning": base, "importance": imp,
            "describes": "rule" if base in RULE_FEATURES else "code"}


def _norm_cwe(v) -> str:
    s = str(v).strip()
    if s.upper().startswith("CWE"):
        s = s[3:].lstrip("-_ ")
    return f"CWE-{s}"


def _read_scores():
    if not SCORES_CSV.exists():
        return None, None
    df = pd.read_csv(SCORES_CSV)
    missing = [c for c in SCORE_COLUMNS if c not in df.columns]
    if missing:
        return None, f"{SCORES_CSV.name} is missing the columns: {', '.join(missing)}"
    df["label"] = df["label"].astype(int)
    df["score"] = df["score"].astype(float)
    df["split"] = df["split"].replace({"val": "validation"})
    df["cwe"] = df["cwe"].map(_norm_cwe)
    return df, None


@st.cache_data(show_spinner=False)
def _load_all(watch):
    static = _read_json(DATA / "summary.json") or {}
    s = copy.deepcopy(static)
    src = []

    def note(label, fname, data, used):
        p = RESULTS / fname
        modified = dt.datetime.fromtimestamp(p.stat().st_mtime).strftime("%d %b %H:%M") if p.exists() else "missing"
        src.append({"Data": label, "File": f"results/{fname}", "Commit": (data or {}).get("commit", "n/a"),
                    "Modified": modified, "Status": "live" if used else "fallback"})

    files = {k: _read_json(RESULTS / f) for k, f in RESULT_FILES.items()}
    base = files["baseline"] or {}

    a = files["system_a"] or ({"per_class": base["A"], "commit": base.get("commit")} if "A" in base else None)
    c = files["system_c"] or ({"per_class": base["C"], "commit": base.get("commit")} if "C" in base else None)
    if a:
        s["system_a"] = _class_rows(a["per_class"])
    if c:
        s["system_c"] = _class_rows(c["per_class"])
    if a and c and "all" in a["per_class"] and "all" in c["per_class"]:
        s["systems"] = [_system_row("A", "CodeQL alone", a["per_class"]["all"]),
                        _system_row("C", "CodeQL + classical verifier (raw score at least 0.5)", c["per_class"]["all"])]
        s.setdefault("pipeline", {})["test_alerts"] = a["per_class"]["all"]["alerts"]
        s["pipeline"]["test_families"] = a["per_class"]["all"]["families"]
    note("System A", RESULT_FILES["system_a"], a, bool(a))
    note("System C", RESULT_FILES["system_c"], c, bool(c))

    v = files["verifier"]
    if v:
        s["model_selection"] = [
            {"model": MODEL_NAMES.get(k, k), **{m: val[m] for m in ("precision", "recall", "f1", "auroc")},
             "selected": k == v.get("chosen")}
            for k, val in v.get("validation", {}).items()
        ]
        t = v.get("test", {})
        s["verifier_test"] = {"precision": t.get("precision"), "recall": t.get("recall"), "f1": t.get("f1"),
                              "auroc": t.get("auroc"), "threshold": v.get("threshold", 0.5)}
        s["feature_importance"] = [_feature_row(n, float(i)) for n, i in v.get("top_features", [])]
        s.setdefault("meta", {})["seed"] = v.get("seed", s.get("meta", {}).get("seed"))
    note("Classical verifier", RESULT_FILES["verifier"], v, bool(v))

    cal = files["calibration"]
    if cal:
        out = {}
        for key, name in (("val", "validation"), ("test", "test")):
            sp = cal.get("splits", {}).get(key)
            if not sp:
                continue
            bins = [[b["count"], b["mean_confidence"], b["accuracy"]] for b in sp.get("bins", [])
                    if b.get("count") and b.get("mean_confidence") is not None]
            out[name] = {"alerts": sp["n"], "ece": sp["ece"], "brier": sp["brier"],
                         "share_099": sp.get("share_scores_ge_0.99"), "bins": bins}
        s["calibration"].update(out)
    note("Confidence quality", RESULT_FILES["calibration"], cal, bool(cal))

    scores, err = _read_scores()
    meta = _read_json(SCORES_META) or {}
    if scores is not None:
        _apply_scores(s, scores)
        p = SCORES_CSV
        src.append({"Data": "Per-alert scores", "File": f"dashboard/data/{p.name}", "Commit": meta.get("commit", "n/a"),
                    "Modified": dt.datetime.fromtimestamp(p.stat().st_mtime).strftime("%d %b %H:%M"), "Status": "live"})
    else:
        src.append({"Data": "Per-alert scores", "File": f"dashboard/data/{SCORES_CSV.name}", "Commit": "n/a",
                    "Modified": "missing", "Status": "not exported"})
    s["sources"] = src
    s["scores_meta"] = meta
    s["scores_error"] = err
    return s, scores


def _apply_scores(s: dict, df: pd.DataFrame) -> None:
    """Counts that can be recomputed from the per-alert file replace the stored ones."""
    splits = set(df["split"])
    if {"train", "validation", "test"} <= splits:
        p = s.setdefault("pipeline", {})
        p["alerts_labelled"] = int(len(df))
        p["alerts_real"] = int(df["label"].sum())
        p["alerts_false"] = int((df["label"] == 0).sum())
        left_out = {c["cwe"]: c.get("left_out", 0) for c in s.get("classes", [])}
        names = {c["cwe"]: c.get("name", "") for c in s.get("classes", [])}
        g = df.groupby("cwe")["label"].agg(real="sum", n="count").reset_index()
        s["classes"] = [{"cwe": r.cwe, "name": names.get(r.cwe, ""), "real": int(r.real), "false": int(r.n - r.real),
                         "left_out": int(left_out.get(r.cwe, 0))} for r in g.itertuples()]
        rows = []
        for cwe, d in df.groupby("cwe"):
            row = {"cwe": cwe}
            for sp, short in (("train", "train"), ("validation", "val"), ("test", "test")):
                x = d[d["split"] == sp]
                row[f"{short}_real"] = int(x["label"].sum())
                row[f"{short}_false"] = int((x["label"] == 0).sum())
            rows.append(row)
        s["splits"] = rows

    test = df[df["split"] == "test"]
    if len(test):
        thr = s.get("verifier_test", {}).get("threshold", 0.5) or 0.5
        g = test.groupby("rule")["label"].agg(real="sum", n="count").reset_index()
        g["false"] = g["n"] - g["real"]
        g = g.sort_values(["false", "real"], ascending=False)
        noisy = g[g["false"] > 0]
        quiet = g[g["false"] == 0]
        s["per_rule"] = {
            "rules": [{"rule": r.rule, "real": int(r.real), "false": int(r.false)} for r in g.itertuples()],
            "noisy_rules": list(noisy["rule"]),
            "noisy_rule": noisy["rule"].iloc[0] if len(noisy) == 1 else None,
            "noisy_real": int(noisy["real"].sum()), "noisy_false": int(noisy["false"].sum()),
            "other_rules": int(len(quiet)), "other_real": int(quiet["real"].sum()), "other_false": 0,
            "rule_filter_real_kept": int(quiet["real"].sum()),
            "verifier_real_kept": int(test.loc[test["score"] >= thr, "label"].sum()),
        }


def load_summary() -> dict:
    return _load_all(_watched_files())[0]


def load_scores():
    s, df = _load_all(_watched_files())
    if s.get("scores_error"):
        st.error(s["scores_error"])
    return df


# ----------------------------------------------------------------------------- analysis helpers

def underconfident(bins, min_n: int = 10, gap: float = 0.1):
    """Bins below 0.5 whose share of real alerts exceeds the mean score by more than `gap`."""
    sel = [b for b in bins if b[0] >= min_n and b[1] < 0.5 and b[2] - b[1] > gap]
    if not sel:
        return None
    n = sum(b[0] for b in sel)
    return {"n": n, "lo": min(b[1] for b in sel), "hi": max(b[1] for b in sel),
            "share": sum(b[0] * b[2] for b in sel) / n}


def decide(score: float, t_dismiss: float, t_keep: float) -> str:
    if pd.isna(score):
        return "Human review"
    if score >= t_keep:
        return "Keep"
    if score < t_dismiss:
        return "Dismiss"
    return "Human review"
