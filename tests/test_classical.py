"""T-08: classical verifier returns a score in [0, 1] and is deterministic with a fixed seed."""
import numpy as np

from codeverdict.verifiers.classical import ClassicalVerifier, features


def _recs(n=60, seed=0):
    rng = np.random.default_rng(seed)
    recs, y = [], []
    for i in range(n):
        lab = int(i % 3 != 0)
        body = ["x = 1;"] * int(rng.integers(3, 15))
        body += ["if (p != NULL)"] if lab == 0 else ["*p = 0;"]
        recs.append({"rule": "cpp/a" if i % 2 else "cpp/b", "cwe": [476],
                     "security_severity": 7.5, "trace_len": int(rng.integers(0, 4)),
                     "function_start": 1, "line": 3, "function_code_m": "\n".join(body),
                     "message_m": "m" * int(rng.integers(5, 40))})
        y.append(lab)
    return recs, np.array(y)


def test_T08_scores_in_unit_interval_and_deterministic():
    recs, y = _recs()
    for kind in ("logreg", "rf"):
        a = ClassicalVerifier(kind, seed=42).fit(recs, y).score_many(recs)
        b = ClassicalVerifier(kind, seed=42).fit(recs, y).score_many(recs)
        assert np.all((a >= 0) & (a <= 1))
        assert np.allclose(a, b)


def test_single_score_is_float():
    recs, y = _recs()
    s = ClassicalVerifier("logreg").fit(recs, y).score(recs[0])
    assert isinstance(s, float) and 0.0 <= s <= 1.0


def test_features_ignore_names_and_files():
    rec = _recs()[0][0]
    a = features(dict(rec, function_name="x_bad", file="CWE476_x_01.c"))
    b = features(dict(rec, function_name="good1", file="other.c"))
    assert a == b


def test_unknown_rule_and_missing_fields():
    recs, y = _recs()
    s = ClassicalVerifier("logreg").fit(recs, y).score({"rule": "cpp/never-seen", "line": 1})
    assert 0.0 <= s <= 1.0