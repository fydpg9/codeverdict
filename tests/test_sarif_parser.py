"""T-01 and T-02: SARIF parser."""
import json
import os
from pathlib import Path

import pytest

from codeverdict.analyzer.sarif_parser import cwe_numbers, parse_sarif, write_jsonl

RULE = {"id": "cpp/missing-null-test",
        "properties": {"tags": ["security", "external/cwe/cwe-476"],
                       "security-severity": "7.5"}}


def _loc(uri, line, end=None, msg=None):
    region = {"startLine": line}
    if end is not None:
        region["endLine"] = end
    loc = {"physicalLocation": {"artifactLocation": {"uri": uri}, "region": region}}
    if msg is not None:
        loc["message"] = {"text": msg}
    return loc


def _sarif(results, rules=(RULE,), in_extensions=False):
    tool = {"driver": {"name": "CodeQL", "rules": [] if in_extensions else list(rules)}}
    if in_extensions:
        tool["extensions"] = [{"name": "codeql/cpp-queries", "rules": list(rules)}]
    return {"version": "2.1.0", "runs": [{"tool": tool, "results": results}]}


def _write(tmp_path, data):
    p = tmp_path / "t.sarif"
    p.write_text(json.dumps(data))
    return p


def test_T01_alert_with_code_flow(tmp_path):
    result = {
        "ruleId": "cpp/missing-null-test",
        "message": {"text": "Value may be null"},
        "locations": [_loc("a.c", 20, 21)],
        "codeFlows": [{"threadFlows": [{"locations": [
            {"location": _loc("a.c", 10, msg="source")},
            {"location": _loc("a.c", 20, msg="sink")},
        ]}]}],
    }
    [a] = parse_sarif(_write(tmp_path, _sarif([result])), project="demo")
    assert a["alert_id"] == "demo-00000"
    assert a["rule"] == "cpp/missing-null-test"
    assert a["cwe"] == [476]
    assert a["security_severity"] == 7.5
    assert (a["file"], a["line"], a["end_line"]) == ("a.c", 20, 21)
    assert [s["line"] for s in a["trace"]] == [10, 20]
    assert a["trace"][0]["msg"] == "source"


def test_T02_alert_without_code_flow(tmp_path):
    result = {"ruleId": "cpp/missing-null-test", "message": {"text": "m"},
              "locations": [_loc("b.c", 5)]}
    [a] = parse_sarif(_write(tmp_path, _sarif([result])))
    assert a["trace"] == []
    assert a["end_line"] == 5          # endLine missing -> same as startLine
    assert a["alert_id"] == "a00000"


def test_T02_empty_results(tmp_path):
    assert parse_sarif(_write(tmp_path, _sarif([]))) == []


def test_rules_read_from_extensions(tmp_path):
    result = {"ruleId": "cpp/missing-null-test", "message": {"text": "m"},
              "locations": [_loc("c.c", 3)]}
    [a] = parse_sarif(_write(tmp_path, _sarif([result], in_extensions=True)))
    assert a["cwe"] == [476]


def test_cwe_numbers():
    tags = ["external/cwe/cwe-121", "external/cwe/cwe-120", "security",
            "external/cwe/cwe-121", "external/cwe/cwe-x"]
    assert cwe_numbers(tags) == [120, 121]


def test_write_jsonl_one_line_per_alert(tmp_path):
    out = tmp_path / "sub" / "alerts.jsonl"
    write_jsonl([{"alert_id": "a"}, {"alert_id": "b"}], out)
    assert len(out.read_text().splitlines()) == 2


REAL = Path(os.environ.get(
    "CODEVERDICT_REAL_SARIF",
    str(Path.home() / "codeverdict/data/processed/sarif/juliet_cwe476.sarif")))


@pytest.mark.skipif(not REAL.exists(), reason="real SARIF not on this machine")
def test_real_sarif_parses():
    alerts = parse_sarif(REAL, project="juliet_cwe476")
    assert len(alerts) > 0
    for a in alerts:
        assert a["rule"] and a["file"]
        assert isinstance(a["line"], int)
        assert all(isinstance(c, int) for c in a["cwe"])
