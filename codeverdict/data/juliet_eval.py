"""Juliet evaluation shared by System A and System C (definitions: docs/METRICS.md)."""
import subprocess
from pathlib import Path

from codeverdict.context.extractor import ctags_tags
from codeverdict.data.juliet_labeller import function_side, parse_juliet_file

COUNT_KEYS = ["families", "alerts", "real_alerts", "false_alerts", "bad_functions",
              "bad_functions_with_real_alert", "test_cases", "test_cases_with_real_alert"]


def bad_functions(files):
    """{(file name, function name): (family, test case)} for every bad function."""
    out = {}
    for f in files:
        info = parse_juliet_file(f)
        for name, kind, _start, _end in ctags_tags(f):
            if kind == "function" and function_side(name) == "bad":
                out[(Path(f).name, name)] = (info["family"], info["flow"][:2])
    return out


def ratio(a, b):
    return round(a / b, 4) if b else None


def evaluate(df, universe, split="test"):
    """df = the labelled alerts a system KEEPS (System A keeps all of them)."""
    d = df[df["split"] == split]
    per_class, totals = {}, dict.fromkeys(COUNT_KEYS, 0)
    for cls in sorted({v["juliet_cwe"] for v in universe.values()}):
        fams = [f for f, v in universe.items() if v["split"] == split and v["juliet_cwe"] == cls]
        bad = bad_functions([f for fam in fams for f in universe[fam]["files"]])
        sub = d[d["juliet_cwe"] == cls]
        real = sub[sub["label"] == 1]
        hit_funcs = {(Path(f).name, fn) for f, fn in zip(real["file"], real["function_name"])}
        hit_cases = {(fam, str(flow)[:2]) for fam, flow in zip(real["family"], real["flow"])}
        bad_cases = set(bad.values())
        c = {"families": len(fams), "alerts": int(len(sub)), "real_alerts": int(len(real)),
             "false_alerts": int((sub["label"] == 0).sum()), "bad_functions": len(bad),
             "bad_functions_with_real_alert": len(set(bad) & hit_funcs),
             "test_cases": len(bad_cases),
             "test_cases_with_real_alert": len(bad_cases & hit_cases)}
        for k in COUNT_KEYS:
            totals[k] += c[k]
        per_class[str(cls)] = c
    per_class["all"] = totals
    for c in per_class.values():
        c["precision"] = ratio(c["real_alerts"], c["alerts"])
        c["function_recall"] = ratio(c["bad_functions_with_real_alert"], c["bad_functions"])
        c["testcase_recall"] = ratio(c["test_cases_with_real_alert"], c["test_cases"])
    return per_class


def git_commit():
    return subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True).stdout.strip()