import plotly.graph_objects as go
import streamlit as st

import ui
from common import load_summary


def render():
    s = load_summary()
    p = s["pipeline"]
    c = ui.colors()
    classes = s["classes"]
    real = sum(x["real"] for x in classes)
    false = sum(x["false"] for x in classes)
    left = sum(x.get("left_out", 0) for x in classes)

    ui.page_header("Dataset", "Labelled CodeQL alerts on Juliet C/C++ 1.3",
                   "Every CodeQL alert is labelled real or false using Juliet's ground truth. Alerts that cannot be "
                   "labelled reliably are left out.")
    ui.kpis([
        ("Real alerts", f"{real:,}", f"{real / (real + false):.0%} of labelled alerts", None),
        ("False alerts", f"{false:,}", "", None),
        ("Left out", f"{left:,}", "outside a bad or good function, or CWE mismatch", None),
        ("Test-case families", f"{p['families']}", "split 60 / 20 / 20", None),
    ])

    left_col, right_col = st.columns(2, gap="medium")
    with left_col, ui.panel("classes"):
        ui.ptitle("Alerts per weakness class", "Real / false / left out")
        x = [k["cwe"] for k in classes]
        fig = go.Figure()
        fig.add_bar(name="Real", x=x, y=[k["real"] for k in classes], marker_color=c["real"])
        fig.add_bar(name="False", x=x, y=[k["false"] for k in classes], marker_color=c["false"])
        fig.add_bar(name="Left out", x=x, y=[k.get("left_out", 0) for k in classes], marker_color=c["amber"])
        fig.update_layout(barmode="stack")
        ui.plot(fig, "ds_classes", 290)
        rows = [[f'<b class="cv-mono">{k["cwe"]}</b> <span class="cv-small">{ui.esc(k.get("name", ""))}</span>',
                 f"{k['real']:,}", f"{k['false']:,}", f"{k.get('left_out', 0):,}"] for k in classes]
        ui.table(["Class", "Real", "False", "Left out"], rows, right=(1, 2, 3), mono=(1, 2, 3),
                 total=["Total", f"{real:,}", f"{false:,}", f"{left:,}"])

    with right_col, ui.panel("splits"):
        head, ctl = st.columns([1.4, 1.6], vertical_alignment="top")
        with head:
            ui.ptitle("Labelled alerts per split", "False / real")
        with ctl:
            choice = st.segmented_control("Class", ["All", "121", "122", "416", "476"], default="All",
                                          key="ds_class", label_visibility="collapsed") or "All"
        sp = s["splits"]
        rows_sel = sp if choice == "All" else [r for r in sp if r["cwe"] == f"CWE-{choice}"]
        names = ["Train", "Validation", "Test"]
        f_vals = [sum(r[f"{k}_false"] for r in rows_sel) for k in ("train", "val", "test")]
        r_vals = [sum(r[f"{k}_real"] for r in rows_sel) for k in ("train", "val", "test")]
        fig = go.Figure()
        fig.add_bar(name="False", x=names, y=f_vals, marker_color=c["false"])
        fig.add_bar(name="Real", x=names, y=r_vals, marker_color=c["real"])
        fig.update_layout(barmode="stack")
        ui.plot(fig, "ds_splits", 290)
        rows = [[n, f"{fv:,}", f"{rv:,}", f"{rv / (fv + rv):.1%}" if fv + rv else "n/a"]
                for n, fv, rv in zip(names, f_vals, r_vals)]
        ui.table(["Split", "False", "Real", "Share real"], rows, right=(1, 2, 3), mono=(1, 2, 3),
                 total=["Total", f"{sum(f_vals):,}", f"{sum(r_vals):,}",
                        f"{sum(r_vals) / (sum(f_vals) + sum(r_vals)):.1%}" if sum(f_vals) + sum(r_vals) else "n/a"])
        if choice in ("416", "476"):
            ui.html('<div class="cv-small">CWE-416 has no false alerts; the CWE-476 false alerts come from too few '
                    'families to reach validation and test without leakage, so they stay in training.</div>')

    h = s["hand_check"]
    with ui.panel("leakage"):
        ui.ptitle("How leakage is prevented")
        items = [
            ("1 · Masking", "Comments are removed and every identifier containing <code>bad</code>, <code>good</code>, "
             "<code>flaw</code> or <code>fix</code> is renamed (masked_1, masked_2…). An automatic check finds <b>zero</b> left."),
            ("2 · Family splits", f"Splits are made by whole test-case family: <b>{p['families']} families</b>, 60/20/20, "
             "and no family appears in two splits."),
            ("3 · Hand check", f"{h['sample']} random labels checked by hand: <b>{h['correct']} correct</b>, "
             f"{h['debatable']} debatable, {h['wrong']} wrong."),
        ]
        ui.html('<div class="cv-grid" style="grid-template-columns:repeat(3,minmax(0,1fr))">' + "".join(
            f'<div class="cv-info" style="background:transparent"><b style="margin-top:0">{t}</b><span>{d}</span></div>'
            for t, d in items) + "</div>")
