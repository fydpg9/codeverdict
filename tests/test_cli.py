"""T-09 fail-safe decisions, T-11 CLI end to end, T-12 report contents."""
import json
import shutil
import subprocess

import numpy as np
import pytest

from codeverdict.cli import main
from codeverdict.pipeline import score_alerts
from codeverdict.report.builder import decide
from codeverdict.verifiers.classical import ClassicalVerifier


def _universal_ctags():
    if shutil.which("ctags") is None:
        return False
    return "Universal Ctags" in subprocess.run(["ctags", "--version"],
                                               capture_output=True, text=True).stdout


needs_ctags = pytest.mark.skipif(not _universal_ctags(), reason="universal-ctags needed")

C_SRC = "int main(void)\n{\n    int *p = 0;\n    *p = 1;\n    return 0;\n}\n#define X 1\n"


@pytest.fixture
def project(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "t.c").write_text(C_SRC)
    rules = [{"id": "cpp/missing-null-test",
              "properties": {"tags": ["external/cwe/cwe-476"], "security-severity": "7.5"}}]

    def res(line):
        return {"ruleId": "cpp/missing-null-test", "message": {"text": "Value may be null"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": "t.c"},
                                                    "region": {"startLine": line}}}]}
    sarif = tmp_path / "r.sarif"
    sarif.write_text(json.dumps({"version": "2.1.0", "runs": [
        {"tool": {"driver": {"name": "CodeQL", "rules": rules}}, "results": [res(4), res(7)]}]}))
    return sarif, src


@pytest.fixture
def model_path(tmp_path):
    recs = [{"rule": "cpp/missing-null-test", "cwe": [476], "function_start": 1, "line": 2,
             "function_code_m": "a;\n" * (i % 7 + 1), "message_m": "m" * (i % 5 + 1),
             "trace_len": 0} for i in range(30)]
    path = tmp_path / "m.joblib"
    ClassicalVerifier("logreg").fit(recs, np.array([i % 2 for i in range(30)])).save(path)
    return path


def test_T09_decide():
    assert decide(0.9) == "keep"
    assert decide(0.1) == "dismiss"
    assert decide(None) == "human_review"
    assert decide(0.99, failed=True) == "human_review"


class Broken:
    def score(self, rec):
        raise RuntimeError("model crashed")


@needs_ctags
def test_T09_verifier_failure_goes_to_human_review(project):
    sarif, src = project
    recs = score_alerts(sarif, src, Broken())
    assert {r["decision"] for r in recs} == {"human_review"}
    assert all(r["error"] for r in recs)


@needs_ctags
def test_T11_cli_writes_alerts_json(project, model_path, tmp_path):
    sarif, src = project
    out = tmp_path / "report"
    assert main(["scan", "--sarif", str(sarif), "--src", str(src),
                 "--out", str(out), "--model", str(model_path)]) == 0
    alerts = json.loads((out / "alerts.json").read_text())
    assert len(alerts) == 2
    for a in alerts:
        assert {"alert_id", "rule", "cwe", "file", "line", "score", "decision"} <= set(a)
    by_line = {a["line"]: a for a in alerts}
    assert by_line[4]["decision"] in ("keep", "dismiss") and 0.0 <= by_line[4]["score"] <= 1.0
    assert by_line[7]["decision"] == "human_review"      # outside any function -> fail-safe


@needs_ctags
def test_T12_html_lists_every_alert(project, model_path, tmp_path):
    sarif, src = project
    out = tmp_path / "report"
    main(["scan", "--sarif", str(sarif), "--src", str(src),
          "--out", str(out), "--model", str(model_path)])
    page = (out / "report.html").read_text()
    for a in json.loads((out / "alerts.json").read_text()):
        assert a["alert_id"] in page and a["decision"] in page