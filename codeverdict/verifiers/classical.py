"""Classical verifier (S15, pack 5.2).

Features come ONLY from the masked context and the CodeQL alert itself:
no function names, no comments, no file names. Interface: fit(records, labels),
score(record) -> float in [0, 1], score_many(records) -> array.
"""
import re

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SINKS = re.compile(r"\b(memcpy|memmove|strcpy|strncpy|strcat|strncat|sprintf|snprintf|"
                   r"wcscpy|wcsncpy|wcscat|wcsncat)\b")
NULL_CMP = re.compile(r"(==|!=)\s*NULL|NULL\s*(==|!=)")   # p == NULL, NULL != p, ...
IF = re.compile(r"\bif\s*\(")
LOOP = re.compile(r"\b(for|while)\s*\(")
SIZE_CMP = re.compile(r"\bif\s*\(.*(<|>).*\)")             # an if with < or > on one line

CATEGORICAL = ["rule"]
NUMERIC = ["n_cwe_tags", "security_severity", "trace_len", "func_lines", "alert_pos",
           "n_if", "n_loops", "n_null_cmp", "null_cmp_before", "size_cmp_before",
           "n_malloc", "n_free", "n_sizeof", "n_sinks", "n_index", "msg_len"]


def features(rec):
    """One alert record (dict) -> feature dict. Uses masked fields only."""
    code = rec.get("function_code_m") or ""
    lines = code.splitlines()
    start = rec.get("function_start") or 1
    idx = max(0, min(len(lines), (rec.get("line") or start) - start))
    before = "\n".join(lines[:idx])                      # code above the alert line
    n = max(1, len(lines))
    cwe = rec.get("cwe")
    sev = rec.get("security_severity")
    sev = 0.0 if sev is None or sev != sev else float(sev)   # None / NaN -> 0
    tl = rec.get("trace_len")
    tl = len(rec.get("trace") or []) if tl is None else int(tl)
    return {
        "rule": rec.get("rule") or "",
        "n_cwe_tags": 0 if cwe is None else len(cwe),
        "security_severity": sev,
        "trace_len": tl,
        "func_lines": n,
        "alert_pos": idx / n,
        "n_if": len(IF.findall(code)),
        "n_loops": len(LOOP.findall(code)),
        "n_null_cmp": len(NULL_CMP.findall(code)),
        "null_cmp_before": len(NULL_CMP.findall(before)),
        "size_cmp_before": len(SIZE_CMP.findall(before)),
        "n_malloc": code.count("malloc("),
        "n_free": code.count("free("),
        "n_sizeof": code.count("sizeof"),
        "n_sinks": len(SINKS.findall(code)),
        "n_index": code.count("["),
        "msg_len": len(rec.get("message_m") or ""),
    }


def feature_frame(records):
    return pd.DataFrame([features(r) for r in records], columns=CATEGORICAL + NUMERIC)


class ClassicalVerifier:
    def __init__(self, kind="logreg", seed=42):
        assert kind in ("logreg", "rf")
        self.kind, self.seed, self.model = kind, seed, None

    def _pipeline(self):
        pre = ColumnTransformer([
            ("num", StandardScaler(), NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL)])
        if self.kind == "logreg":
            clf = LogisticRegression(max_iter=5000, class_weight="balanced",
                                     random_state=self.seed)
        else:
            clf = RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
                                         class_weight="balanced",
                                         random_state=self.seed, n_jobs=-1)
        return Pipeline([("pre", pre), ("clf", clf)])

    def fit(self, records, labels):
        self.model = self._pipeline().fit(feature_frame(records), np.asarray(labels))
        return self

    def score_many(self, records):
        return self.model.predict_proba(feature_frame(records))[:, 1]

    def score(self, record):
        return float(self.score_many([record])[0])

    def importances(self, top=10):
        """Most influential features (logreg: |coefficient|, rf: importance)."""
        names = self.model.named_steps["pre"].get_feature_names_out()
        clf = self.model.named_steps["clf"]
        vals = clf.coef_[0] if self.kind == "logreg" else clf.feature_importances_
        order = np.argsort(-np.abs(vals))[:top]
        return [(str(names[i]), round(float(vals[i]), 4)) for i in order]

    def save(self, path):
        joblib.dump({"kind": self.kind, "seed": self.seed, "model": self.model}, path)

    @classmethod
    def load(cls, path):
        d = joblib.load(path)
        v = cls(d["kind"], d["seed"])
        v.model = d["model"]
        return v