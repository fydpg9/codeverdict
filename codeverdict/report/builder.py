"""Decisions and reports for one scan (keep / dismiss / human_review)."""
import collections
import html
import json
from pathlib import Path

THRESHOLD = 0.5
PUBLIC_FIELDS = ["alert_id", "rule", "cwe", "message", "file", "line", "function_name",
                 "function_start", "function_end", "context_ok", "score", "decision", "error"]
ORDER = {"human_review": 0, "keep": 1, "dismiss": 2}
CSS = """body{font-family:system-ui,sans-serif;margin:24px;color:#222}
table{border-collapse:collapse;width:100%}
th,td{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left;vertical-align:top}
.keep{color:#0a6b2d;font-weight:600}.dismiss{color:#777}.human_review{color:#b35c00;font-weight:600}
pre{background:#f6f6f6;padding:8px;overflow-x:auto;font-size:12px}.hit{background:#ffe9a8}"""


def decide(score, failed=False, threshold=THRESHOLD):
    """Fail-safe: any failure or missing score -> human_review, never dismiss."""
    if failed or score is None:
        return "human_review"
    return "keep" if score >= threshold else "dismiss"


def write_json(records, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump([{k: r.get(k) for k in PUBLIC_FIELDS} for r in records], fh, indent=2)


def _card(r):
    """Original (unmasked) function code with the alert / trace lines highlighted."""
    start = r.get("function_start") or 1
    marks = set(r.get("trace_lines") or [r.get("line")])
    out = []
    for i, text in enumerate((r.get("function_code") or "").splitlines(), start=start):
        cls = ' class="hit"' if i in marks else ""
        out.append(f"<span{cls}>{i:5d} | {html.escape(text)}</span>")
    return "<pre>" + "\n".join(out) + "</pre>"


def write_html(records, path, meta):
    recs = sorted(records, key=lambda r: (ORDER[r["decision"]],
                                          -(r["score"] if r["score"] is not None else 0.0)))
    counts = collections.Counter(r["decision"] for r in records)
    rows = []
    for rank, r in enumerate(recs, 1):
        score = "-" if r["score"] is None else f"{r['score']:.3f}"
        err = f"<br><small>{html.escape(r['error'])}</small>" if r.get("error") else ""
        rows.append(
            f"<tr><td>{rank}</td><td class=\"{r['decision']}\">{r['decision']}</td>"
            f"<td>{score}</td>"
            f"<td>{html.escape(str(r['rule']))}<br><small>CWE {html.escape(str(r['cwe']))}</small></td>"
            f"<td>{html.escape(str(r['file']))}:{r['line']}<br>"
            f"<small>{html.escape(r.get('message') or '')}</small>{err}"
            f"<details><summary>{html.escape(str(r.get('function_name')))}</summary>"
            f"{_card(r)}</details></td>"
            f"<td>{html.escape(r['alert_id'])}</td></tr>")
    meta_html = "".join(f"<li><b>{html.escape(k)}</b>: {html.escape(str(v))}</li>"
                        for k, v in meta.items())
    doc = (f"<!DOCTYPE html><html><head><meta charset=\"utf-8\"><title>CodeVerdict report</title>"
           f"<style>{CSS}</style></head><body><h1>CodeVerdict report</h1>"
           f"<p>{len(records)} alerts: keep {counts['keep']}, human_review "
           f"{counts['human_review']}, dismiss {counts['dismiss']}</p><ul>{meta_html}</ul>"
           f"<table><tr><th>#</th><th>Decision</th><th>Score</th><th>Rule</th>"
           f"<th>Location / evidence</th><th>Alert</th></tr>{''.join(rows)}</table>"
           f"<p><small>Scores are raw verifier scores (not calibrated). keep if score &ge; "
           f"{THRESHOLD}, otherwise dismiss; any failure goes to human_review.</small></p>"
           f"</body></html>")
    Path(path).write_text(doc, encoding="utf-8")