"""T-07: PrimeVul loader keeps splits as released and produces stats on a tiny fake file.

Field names here belong to the fake file only; the real names are read with --show-keys.
"""
import json

from codeverdict.data.primevul_prep import load_split, main, split_stats


def _write(path, rows, extra_lines=()):
    lines = [json.dumps(r) for r in rows] + list(extra_lines)
    path.write_text("\n".join(lines) + "\n")


ROWS = [{"idx": 1, "lab": 1, "cw": ["CWE-476"], "proj": "a"},
        {"idx": 2, "lab": 0, "cw": [], "proj": "a"},
        {"idx": 3, "lab": 0, "cw": ["CWE-416"], "proj": "b"},
        {"idx": 4, "lab": 1, "cw": ["CWE-476", "CWE-787"], "proj": "b"},
        {"idx": 5, "lab": 0, "cw": [], "proj": "c"}]


def test_T07_order_kept_and_counts(tmp_path):
    f = tmp_path / "primevul_train.jsonl"
    _write(f, ROWS, extra_lines=["", "not json"])
    assert [r["idx"] for r in load_split(f)] == [1, 2, 3, 4, 5]   # order as released
    s = split_stats(f, label_field="lab", cwe_field="cw", project_field="proj")
    assert s["records"] == 5 and s["invalid_lines"] == 1
    assert s["label_counts"] == {"0": 3, "1": 2}
    assert s["top_cwes"]["CWE-476"] == 2
    assert s["distinct_projects"] == 3
    assert s["fields"] == ["cw", "idx", "lab", "proj"]


def test_T07_cli_writes_stats_and_reports_missing(tmp_path, capsys):
    _write(tmp_path / "primevul_train.jsonl", ROWS)
    out = tmp_path / "stats.json"
    assert main(["--dir", str(tmp_path), "--label-field", "lab", "--out", str(out)]) == 0
    stats = json.loads(out.read_text())
    assert stats["splits"]["train"]["records"] == 5
    assert "primevul_test.jsonl" in stats["missing_files"]
    assert "missing files" in capsys.readouterr().out


def test_show_keys(tmp_path, capsys):
    _write(tmp_path / "primevul_train.jsonl", ROWS)
    assert main(["--dir", str(tmp_path), "--show-keys"]) == 0
    assert "['cw', 'idx', 'lab', 'proj']" in capsys.readouterr().out