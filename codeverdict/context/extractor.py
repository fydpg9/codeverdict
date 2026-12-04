"""Context extractor (S9, pack section 5.1).

For each parsed alert: enclosing function (name, start, end, code), trace lines,
and #defines / typedefs used by that function (same file + Juliet's std_testcase.h).
Function boundaries come from universal-ctags.

Usage:
    python -m codeverdict.context.extractor ALERTS.jsonl OUT.jsonl --src-root DIR
    python -m codeverdict.context.extractor ALERTS.jsonl OUT.jsonl --src-root DIR --cards 20
"""
from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
from functools import lru_cache
from pathlib import Path

KIND = {"f": "function", "function": "function",
        "d": "macro", "macro": "macro",
        "t": "typedef", "typedef": "typedef"}
IDENT = re.compile(r"[A-Za-z_]\w*")


@lru_cache(maxsize=4096)
def ctags_tags(path: str):
    """Functions, macros and typedefs in one file: list of (name, kind, start, end)."""
    cmd = ["ctags", "--sort=no", "--excmd=number", "--fields=+neK",
           "--kinds-C=fdt", "--kinds-C++=fdt", "-f", "-", path]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    tags = []
    for row in out.splitlines():
        if not row or row.startswith("!_"):
            continue
        parts = row.split("\t")
        kind, fields = None, {}
        for p in parts[3:]:
            if ":" in p:
                key, value = p.split(":", 1)
                fields[key] = value
            else:
                kind = p
        kind = KIND.get(fields.get("kind", kind))
        if kind is None or "line" not in fields:
            continue
        start = int(fields["line"])
        end = int(fields["end"]) if fields.get("end", "").isdigit() else None
        tags.append((parts[0], kind, start, end))
    return tags


@lru_cache(maxsize=4096)
def read_lines(path: str):
    return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()


def resolve_path(uri, src_root):
    if uri.startswith("file://"):
        return Path(uri[len("file://"):])
    p = Path(uri)
    return p if p.is_absolute() else Path(src_root) / p


def enclosing_function(path, line):
    """Innermost function whose [start, end] contains line, or None."""
    best = None
    for name, kind, start, end in ctags_tags(str(path)):
        if kind == "function" and end is not None and start <= line <= end:
            if best is None or (end - start) < (best[2] - best[1]):
                best = (name, start, end)
    return best


def find_support_header(path):
    for parent in Path(path).resolve().parents:
        cand = parent / "testcasesupport" / "std_testcase.h"
        if cand.exists():
            return cand
    return None


def _definition_text(lines, kind, start, end):
    if kind == "macro":                       # follow backslash continuations
        stop = start
        while stop < len(lines) and lines[stop - 1].rstrip().endswith("\\"):
            stop += 1
        chunk = lines[start - 1:stop]
    else:
        chunk = lines[start - 1:(end or start)]
    return "\n".join(chunk[:20])


def definitions_used(path, code):
    """#defines and typedefs whose name appears in code (best effort)."""
    words = set(IDENT.findall(code))
    found = {}
    sources = [Path(path)]
    header = find_support_header(path)
    if header is not None:
        sources.append(header)
    for src in sources:
        lines = read_lines(str(src))
        for name, kind, start, end in ctags_tags(str(src)):
            if kind in ("macro", "typedef") and name in words and name not in found:
                found[name] = _definition_text(lines, kind, start, end)
    return found


def extract_context(alert, src_root):
    rec = dict(alert)
    path = resolve_path(alert["file"], src_root)
    if not path.exists():
        rec.update(context_ok=False, context_error=f"file not found: {path}")
        return rec
    lines = read_lines(str(path))
    func = enclosing_function(path, alert["line"])
    trace_lines = sorted({alert["line"]} | {
        s["line"] for s in alert.get("trace", [])
        if s.get("line") and s.get("file") == alert["file"]})
    if func is None:
        lo = max(1, alert["line"] - 5)
        hi = min(len(lines), alert["line"] + 5)
        rec.update(context_ok=False, context_error="no enclosing function",
                   function_name=None, function_start=lo, function_end=hi,
                   function_code="\n".join(lines[lo - 1:hi]),
                   trace_lines=trace_lines, definitions={})
        return rec
    name, start, end = func
    code = "\n".join(lines[start - 1:end])
    rec.update(context_ok=True, src_path=str(path),
               function_name=name, function_start=start, function_end=end,
               function_code=code, trace_lines=trace_lines,
               definitions=definitions_used(path, code))
    return rec


def format_card(rec):
    """Readable card for checking by eye: alert header + numbered function code."""
    head = (f"== {rec['alert_id']} | {rec['rule']} | CWE {rec['cwe']} | "
            f"{rec['file']}:{rec['line']}\n   {rec['message']}\n"
            f"   function: {rec.get('function_name')} "
            f"[{rec.get('function_start')}-{rec.get('function_end')}]"
            f"  context_ok={rec.get('context_ok')}")
    marks = set(rec.get("trace_lines", [rec["line"]]))
    body = []
    for i, text in enumerate((rec.get("function_code") or "").splitlines(),
                             start=rec.get("function_start") or 1):
        body.append(f"{'>>' if i in marks else '  '} {i:5d} | {text}")
    defs = "\n".join(f"   def {k}: {v.splitlines()[0]}"
                     for k, v in rec.get("definitions", {}).items())
    return "\n".join([head] + body + ([defs] if defs else []))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Add code context to parsed alerts")
    ap.add_argument("alerts")
    ap.add_argument("out")
    ap.add_argument("--src-root", required=True)
    ap.add_argument("--cards", type=int, default=0, help="print N random cards")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    with open(args.alerts, encoding="utf-8") as fh:
        alerts = [json.loads(line) for line in fh if line.strip()]
    recs = [extract_context(a, args.src_root) for a in alerts]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")
    ok = sum(r["context_ok"] for r in recs)
    print(f"{len(recs)} alerts, {ok} with an enclosing function, {len(recs) - ok} without")
    if args.cards:
        rng = random.Random(args.seed)
        for r in rng.sample(recs, min(args.cards, len(recs))):
            print("\n" + format_card(r))


if __name__ == "__main__":
    main()
