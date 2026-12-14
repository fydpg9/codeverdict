"""Find and read the alert reports written by `codeverdict scan` (alerts.json plus an HTML report).

The reader is tolerant: it accepts a list of alert records or an object holding one, and maps common
field names onto one table, so it keeps working if the report format gains or renames fields.
"""

import datetime as dt
import json
import os
from pathlib import Path

import pandas as pd

from common import ROOT

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "data", "databases", "codeql-db", "juliet",
             "dashboard", ".streamlit", "results", "tests"}
MAX_DEPTH = 4

FIELDS = {
    "alert_id": ["alert_id", "id", "uid", "key"],
    "decision": ["decision", "verdict", "action", "triage"],
    "score": ["score", "probability", "p", "confidence", "verifier_score"],
    "rule": ["rule", "rule_id", "ruleId", "query"],
    "cwe": ["cwe", "cwes", "cwe_ids", "juliet_cwe"],
    "file": ["file", "path", "uri", "file_path"],
    "line": ["line", "start_line", "startLine"],
    "function": ["function", "func_name", "function_name", "enclosing_function"],
    "message": ["message", "msg"],
    "reason": ["reason", "review_reason", "error", "note"],
    "context": ["context", "masked_context", "code", "function_code", "snippet"],
    "context_start": ["context_start", "func_start", "function_start", "start", "start_line_func"],
}

DECISION_MAP = {"keep": "Keep", "kept": "Keep", "true": "Keep", "dismiss": "Dismiss", "dismissed": "Dismiss",
                "false": "Dismiss", "review": "Human review", "human_review": "Human review",
                "human review": "Human review", "human-review": "Human review", "needs_review": "Human review"}


def find_reports() -> list:
    """Folders under the repository that contain an alerts.json, newest first."""
    found = []
    root_depth = len(ROOT.parts)
    for dirpath, dirnames, filenames in os.walk(ROOT):
        p = Path(dirpath)
        dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS and not d.startswith(".")]
        if len(p.parts) - root_depth >= MAX_DEPTH:
            dirnames[:] = []
        if "alerts.json" in filenames:
            j = p / "alerts.json"
            htmls = sorted(p.glob("*.html"))
            found.append({"folder": p, "json": j, "html": htmls[0] if htmls else None,
                          "mtime": j.stat().st_mtime})
    found.sort(key=lambda r: r["mtime"], reverse=True)
    return found


def label(rep: dict) -> str:
    rel = rep["folder"].relative_to(ROOT) if rep["folder"] != ROOT else Path(".")
    when = dt.datetime.fromtimestamp(rep["mtime"]).strftime("%d %b %Y %H:%M")
    return f"{rel}/  ·  {when}"


def _pick(rec: dict, names):
    for n in names:
        if n in rec and rec[n] is not None:
            return rec[n]
    return None


def _first(v):
    if isinstance(v, (list, tuple)):
        return v[0] if v else None
    return v


def _norm_decision(v) -> str:
    if v is None:
        return "Human review"
    if isinstance(v, bool):
        return "Keep" if v else "Dismiss"
    return DECISION_MAP.get(str(v).strip().lower(), str(v).strip().capitalize())


def parse(data) -> tuple:
    """Returns (alerts DataFrame, metadata dict) from a parsed alerts.json."""
    meta = {}
    recs = data
    if isinstance(data, dict):
        meta = {k: v for k, v in data.items() if not isinstance(v, (list, dict))}
        recs = next((data[k] for k in ("alerts", "results", "findings", "items") if isinstance(data.get(k), list)), [])
    rows = []
    for i, r in enumerate(recs or []):
        if not isinstance(r, dict):
            continue
        flat = dict(r)
        for nest in ("location", "alert", "verifier", "context_info"):
            if isinstance(r.get(nest), dict):
                for k, v in r[nest].items():
                    flat.setdefault(k, v)
        row = {k: _pick(flat, names) for k, names in FIELDS.items()}
        row["alert_id"] = row["alert_id"] if row["alert_id"] is not None else f"#{i + 1}"
        row["decision"] = _norm_decision(row["decision"])
        cwe = _first(row["cwe"])
        if cwe is not None and str(cwe).isdigit():
            cwe = f"CWE-{cwe}"
        row["cwe"] = cwe or ""
        ctx = row["context"]
        if isinstance(ctx, (list, tuple)):
            row["context"] = "\n".join(map(str, ctx))
        elif isinstance(ctx, dict):
            row["context"] = ctx.get("code") or ctx.get("text") or json.dumps(ctx, indent=1)
        try:
            row["score"] = float(row["score"]) if row["score"] is not None else None
        except (TypeError, ValueError):
            row["score"] = None
        row["raw"] = r
        rows.append(row)
    return pd.DataFrame(rows), meta


def load(path: Path) -> tuple:
    with open(path, encoding="utf-8") as f:
        return parse(json.load(f))
