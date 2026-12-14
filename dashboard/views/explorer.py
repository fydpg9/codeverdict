import pandas as pd
import streamlit as st

import ui
from common import decide, load_scores, load_summary

DEC_KIND = {"Keep": "keep", "Dismiss": "dismiss", "Human review": "review"}
MAX_ROWS = 300


def render():
    ui.page_header("Alerts · Explorer", "Alert explorer",
                   "Every labelled alert with the verifier's raw score and the System C decision at 0.5. Open an alert "
                   "to see the masked code the verifier saw.")
    scores = load_scores()
    if scores is None:
        st.info("Needs the per-alert scores. Run `python dashboard/export_scores.py` in the project (or **Rescore alerts** under **Data sources**) and commit `dashboard/data/alert_scores.csv`.")
        return

    df = scores.copy()
    df["decision"] = df["score"].apply(lambda v: decide(v, 0.5, 0.5))
    df["truth"] = df["label"].map({1: "Real", 0: "False"})
    df["correct"] = ((df["label"] == 1) & (df["decision"] != "Dismiss")) | ((df["label"] == 0) & (df["decision"] == "Dismiss"))

    with ui.panel("ex_filters"):
        f = st.columns([1, 1, 1, 1, 1.4, 1.6])
        splits = sorted(df["split"].unique(), key=lambda x: {"test": 0, "validation": 1, "train": 2}.get(x, 3))
        split = f[0].selectbox("Split", splits)
        cwe = f[1].selectbox("Class", ["All"] + sorted(df["cwe"].unique()))
        truth = f[2].selectbox("Label", ["All", "Real", "False"])
        dec = f[3].selectbox("Decision", ["All", "Keep", "Dismiss"])
        view = f[4].selectbox("Quick view", ["All alerts", "Real but dismissed", "False but kept"])
        q = f[5].text_input("Search file or rule", placeholder="e.g. strncpy, CWE121_…")

    v = df[df["split"] == split]
    if cwe != "All":
        v = v[v["cwe"] == cwe]
    if truth != "All":
        v = v[v["truth"] == truth]
    if dec != "All":
        v = v[v["decision"] == dec]
    if view == "Real but dismissed":
        v = v[(v["label"] == 1) & (v["decision"] == "Dismiss")]
    elif view == "False but kept":
        v = v[(v["label"] == 0) & (v["decision"] == "Keep")]
    if q:
        m = v["file"].astype(str).str.contains(q, case=False, regex=False) | v["rule"].astype(str).str.contains(
            q, case=False, regex=False)
        v = v[m]

    ui.kpis([
        ("Matching alerts", f"{len(v):,}", f"of {int((df['split'] == split).sum()):,} in {split}", None),
        ("Real", f"{int(v['label'].sum()):,}", "", "real"),
        ("Kept at 0.5", f"{int((v['decision'] == 'Keep').sum()):,}", "", "primary"),
        ("Decision correct", f"{v['correct'].mean():.1%}" if len(v) else "n/a", "real kept or false dismissed", None),
    ])
    if v.empty:
        st.info("No alert matches these filters.")
        return

    left, right = st.columns([1.25, 1], gap="medium")
    with left, ui.panel("ex_list"):
        ui.ptitle("Alerts", f"Showing {min(len(v), MAX_ROWS)} of {len(v)}" + (" (refine the filters to see more)"
                                                                              if len(v) > MAX_ROWS else ""))
        shown = v.sort_values("score").head(MAX_ROWS)
        rows = [[f'<span class="cv-mono">{ui.esc(r.alert_id)}</span>', f'<b class="cv-mono">{r.cwe}</b>',
                 ui.esc(str(r.rule).replace("cpp/", "")), ui.esc(str(r.file).split("/")[-1]) + f":{r.line}",
                 f"{r.score:.3f}", ui.badge_html("real" if r.label else "false", r.truth),
                 ui.badge_html(DEC_KIND[r.decision], r.decision)] for r in shown.itertuples()]
        ui.table(["Alert", "Class", "Rule", "Location", "Score", "Label", "Decision"], rows, right=(4,), mono=(4,),
                 max_height=520)

    with right, ui.panel("ex_detail"):
        opts = list(shown.index)
        pick = st.selectbox("Open alert", opts, format_func=lambda i: (
            f"{df.at[i, 'alert_id']} · {df.at[i, 'cwe']} · {str(df.at[i, 'file']).split('/')[-1]}:{df.at[i, 'line']}"
            f" · {df.at[i, 'score']:.3f}"))
        r = df.loc[pick]
        ui.html(
            f'<div style="display:flex;gap:.4rem;align-items:center;margin:.2rem 0 .6rem 0">'
            f'{ui.badge_html(DEC_KIND[r["decision"]], r["decision"])}'
            f'{ui.badge_html("real" if r["label"] else "false", "ground truth: " + r["truth"])}'
            f'{ui.badge_html("keep" if r["correct"] else "dismiss", "decision correct" if r["correct"] else "decision wrong")}'
            f'</div>'
        )
        ui.kpis([("Verifier score", f"{r['score']:.3f}", "raw, not calibrated", "primary"),
                 ("Class", r["cwe"], "", None)], cols=2)
        ui.table(["Field", "Value"], [["Rule", f"<code>{ui.esc(r['rule'])}</code>"],
                                      ["File", f"<code>{ui.esc(r['file'])}</code>"], ["Line", r["line"]]]
                 + ([["Message", ui.esc(r["message"])]] if "message" in r and pd.notna(r["message"]) else []))
        if "context" in r and pd.notna(r["context"]):
            start = int(r["context_start"]) if "context_start" in r and pd.notna(r["context_start"]) else int(r["line"])
            col = (load_summary().get("scores_meta", {}).get("columns_used", {}) or {}).get("context") or "context"
            ui.html(f'<div class="cv-flowlabel">Code the verifier saw · column <code>{ui.esc(col)}</code></div>')
            ui.code_view(r["context"], start, int(r["line"]))
        else:
            ui.html('<div class="cv-small">No code context in the scores file for this alert.</div>')
