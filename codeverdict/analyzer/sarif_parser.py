"""Parse CodeQL SARIF into one alert record per result (pack sections 8.3 and 8.4).

Usage:
    python -m codeverdict.analyzer.sarif_parser IN.sarif OUT.jsonl --project juliet_cwe476
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def cwe_numbers(tags):
    """'external/cwe/cwe-476' -> 476. Returns a sorted list of unique ints."""
    nums = set()
    for tag in tags:
        if tag.startswith("external/cwe/cwe-"):
            tail = tag.rsplit("-", 1)[-1]
            if tail.isdigit():
                nums.add(int(tail))
    return sorted(nums)


def _rules_by_id(run):
    """CodeQL may list rules under tool.driver or tool.extensions; read both."""
    tool = run.get("tool", {})
    rules = {}
    for component in [tool.get("driver", {})] + tool.get("extensions", []):
        for rule in component.get("rules", []):
            rules.setdefault(rule["id"], rule)
    return rules


def _region(phys):
    region = phys.get("region", {})
    start = region.get("startLine")
    return start, region.get("endLine", start)


def _trace(result):
    """Source-to-sink steps; empty list when the query gives no code flow."""
    steps = []
    for code_flow in result.get("codeFlows", []):
        for thread_flow in code_flow.get("threadFlows", []):
            for step in thread_flow.get("locations", []):
                loc = step.get("location", {})
                phys = loc.get("physicalLocation", {})
                start, _ = _region(phys)
                steps.append({
                    "file": phys.get("artifactLocation", {}).get("uri"),
                    "line": start,
                    "msg": loc.get("message", {}).get("text", ""),
                })
    return steps


def parse_sarif(path, project=""):
    """Return one dict per alert. Only fields that exist in SARIF are kept."""
    with open(path, encoding="utf-8") as fh:
        sarif = json.load(fh)
    alerts = []
    for run in sarif.get("runs", []):
        rules = _rules_by_id(run)
        for result in run.get("results", []):
            rule_id = result.get("ruleId") or result.get("rule", {}).get("id")
            props = rules.get(rule_id, {}).get("properties", {})
            locations = result.get("locations") or [{}]
            phys = locations[0].get("physicalLocation", {})
            start, end = _region(phys)
            severity = props.get("security-severity")
            n = len(alerts)
            alerts.append({
                "alert_id": f"{project}-{n:05d}" if project else f"a{n:05d}",
                "project": project,
                "rule": rule_id,
                "cwe": cwe_numbers(props.get("tags", [])),
                "security_severity": float(severity) if severity is not None else None,
                "message": result.get("message", {}).get("text", ""),
                "file": phys.get("artifactLocation", {}).get("uri"),
                "line": start,
                "end_line": end,
                "trace": _trace(result),
            })
    return alerts


def write_jsonl(alerts, out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        for alert in alerts:
            fh.write(json.dumps(alert) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="CodeQL SARIF -> alert records (JSONL)")
    ap.add_argument("sarif")
    ap.add_argument("out")
    ap.add_argument("--project", default="")
    args = ap.parse_args(argv)
    alerts = parse_sarif(args.sarif, args.project)
    write_jsonl(alerts, args.out)
    with_trace = sum(1 for a in alerts if a["trace"])
    print(f"{len(alerts)} alerts written to {args.out} ({with_trace} with a trace)")


if __name__ == "__main__":
    main()
