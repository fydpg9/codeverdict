import plotly.graph_objects as go
import streamlit as st

import ui
from common import load_summary


def render():
    s = load_summary()
    c = ui.colors()
    rows = s["system_a"]
    total = next(r for r in rows if r["cwe"] == "All classes")
    per = [r for r in rows if r["cwe"] != "All classes"]

    ui.page_header("System A · Measured", "CodeQL alone on the Juliet test split",
                   f"All {total.get('alerts') or total['real'] + total['false']} test alerts reported as-is, without any "
                   "verification.", badge="measured")
    ui.kpis([
        ("Precision", f"{total['precision']:.3f}", f"{total['real']} real / {total['false']} false alerts", None),
        ("Function-level recall", f"{total['func_recall']:.3f}",
         f"{total['bad_found']:,} of {total['bad_total']:,} vulnerable functions", "real"),
        ("Test-case recall", f"{total['case_recall']:.3f}", "test cases with at least one real alert", "real"),
        ("Test alerts", f"{total['real'] + total['false']}", f"{total['families']} test families", None),
    ])

    left, right = st.columns([1, 1.15], gap="medium")
    with left, ui.panel("sa_chart"):
        ui.ptitle("Precision vs recall per class")
        x = [r["cwe"] for r in per]
        fig = go.Figure()
        for name, key, col in (("Precision", "precision", c["teal"]), ("Function recall", "func_recall", c["real"]),
                               ("Test-case recall", "case_recall", c["amber"])):
            vals = [r[key] for r in per]
            fig.add_bar(name=name, x=x, y=vals, marker_color=col,
                        hovertemplate="%{x}: %{y:.3f}<extra>" + name + "</extra>")
        fig.update_layout(barmode="group", yaxis=dict(range=[0, 1.05], tickvals=[0, .25, .5, .75, 1]))
        ui.plot(fig, "sa_chart", 330)

    with right, ui.panel("sa_table"):
        ui.ptitle("Per-class results")
        trs = []
        for r in per:
            star = '<span class="cv-tone-planned">*</span>' if r["precision"] == 1 else ""
            trs.append([f'<b class="cv-mono">{r["cwe"]}</b>', r["families"], f"{r['real']}/{r['false']}",
                        f"{r['precision']:.3f}{star}", f"{r['bad_found']:,}/{r['bad_total']:,}",
                        f"{r['func_recall']:.3f}", f"{r['case_recall']:.3f}"])
        ui.table(["Class", "Families", "Real/False", "Precision", "Functions", "Func. recall", "TC recall"], trs,
                 right=(1, 2, 3, 4, 5, 6), mono=(1, 2, 3, 4, 5, 6),
                 total=["All", total["families"], f"{total['real']}/{total['false']}", f"{total['precision']:.3f}",
                        f"{total['bad_found']:,}/{total['bad_total']:,}", f"{total['func_recall']:.3f}",
                        f"{total['case_recall']:.3f}"])
        ui.callout("* Precision 1.000 for CWE-416 and CWE-476 carries little weight: CWE-416 has no false alerts and "
                   "CWE-476 is a single family. Juliet is synthetic, so real-world precision will differ.")
        worst = min(per, key=lambda r: r["func_recall"])
        ui.html(f'<div class="cv-small" style="margin-top:.6rem">CodeQL is fairly accurate when it warns (about '
                f'{round(total["precision"] * 100)} of every 100 alerts are real) but flags only '
                f'{total["func_recall"]:.1%} of vulnerable functions, and only {worst["func_recall"]:.1%} for '
                f'{worst["cwe"]}. The verifier can only work with what CodeQL reports, which is why a discovery '
                'path is planned.</div>')
