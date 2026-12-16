import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import report_reader as rp
from pdf_report import build_pdf
import ui
from common import ROOT

DEC_ORDER = ["Keep", "Human review", "Dismiss"]
DEC_KIND = {"Keep": "keep", "Dismiss": "dismiss", "Human review": "review"}


@st.cache_data(show_spinner=False)
def _load_path(path: str, mtime: float):
    return rp.load(path)


def render():
    ui.page_header("Alerts · Reports", "Alert reports",
                   "Reports written by <code>codeverdict scan</code>: every alert with its verifier score and decision "
                   "(keep, dismiss or human review), plus the HTML report the tool produced. Pick a report found in the "
                   "repository or upload one.")

    found = rp.find_reports()
    with ui.panel("rp_source"):
        c1, c2 = st.columns([1, 2.4], vertical_alignment="bottom")
        with c1:
            src = st.segmented_control("Source", ["Repository", "Upload"],
                                       default="Repository" if found else "Upload", key="rp_src") or "Repository"
        html_text, json_bytes, name = None, None, ""
        with c2:
            if src == "Repository":
                if not found:
                    st.info("No `alerts.json` found in the repository yet. Run `codeverdict scan` (it writes "
                            "`alerts.json` and an HTML report) or upload a report.")
                    return
                i = st.selectbox("Report", range(len(found)), format_func=lambda k: rp.label(found[k]), key="rp_pick")
                rep = found[i]
                df, meta = _load_path(str(rep["json"]), rep["mtime"])
                json_bytes = rep["json"].read_bytes()
                name = str(rep["folder"].relative_to(ROOT)) if rep["folder"] != ROOT else "."
                if rep["html"]:
                    html_text = rep["html"].read_text(encoding="utf-8", errors="replace")
            else:
                u1, u2 = st.columns(2)
                jf = u1.file_uploader("alerts.json", type=["json"], key="rp_up_json")
                hf = u2.file_uploader("HTML report (optional)", type=["html", "htm"], key="rp_up_html")
                if jf is None:
                    st.info("Upload an `alerts.json` written by `codeverdict scan`.")
                    return
                json_bytes = jf.getvalue()
                try:
                    df, meta = rp.parse(json.loads(json_bytes.decode("utf-8")))
                except ValueError as e:
                    st.error(f"Could not read this file as JSON: {e}")
                    return
                name = jf.name
                if hf is not None:
                    html_text = hf.getvalue().decode("utf-8", errors="replace")

    if df.empty:
        st.warning("This report contains no alert records.")
        return

    counts = df["decision"].value_counts()
    sc = df["score"].dropna()
    ui.kpis([
        ("Alerts in report", f"{len(df):,}", ui.esc(name), None),
        ("Keep", f"{counts.get('Keep', 0):,}", "verifier says real", "primary"),
        ("Human review", f"{counts.get('Human review', 0):,}", "uncertain or failed, never dismissed", "planned"),
        ("Dismiss", f"{counts.get('Dismiss', 0):,}", "verifier says false alarm", "real"),
        ("Mean score", f"{sc.mean():.3f}" if len(sc) else "n/a", f"{df['file'].nunique()} files · {df['rule'].nunique()} rules",
         None),
    ])
    if meta:
        ui.html('<div class="cv-chips">' + "".join(
            f'<span class="cv-chip">{ui.esc(k)}: {ui.esc(v)}</span>' for k, v in list(meta.items())[:8]) + "</div>")

    base = (name.replace("\\", "/").strip("./").replace("/", "_") or "codeverdict") + "_report"
    if not html_text:
        cols = [c for c in ("alert_id", "decision", "score", "cwe", "rule", "file", "line", "function", "message")
                if c in df.columns]
        html_text = ("<html><head><meta charset='utf-8'><title>CodeVerdict scan report</title><style>"
                     "body{font-family:Arial,sans-serif;margin:24px}table{border-collapse:collapse}"
                     "td,th{border:1px solid #999;padding:4px 8px;font-size:13px}</style></head><body>"
                     f"<h2>CodeVerdict scan report</h2><p>{ui.esc(name)}: {len(df)} alerts</p>"
                     + df[cols].to_html(index=False, na_rep="") + "</body></html>")
    with ui.panel("rp_download"):
        ui.ptitle("Download this report", "PDF, HTML or the original alerts.json from codeverdict scan")
        d = st.columns(3)
        try:
            d[0].download_button("Download PDF", build_pdf(df, name, meta), file_name=f"{base}.pdf",
                                 mime="application/pdf", icon=":material/picture_as_pdf:", type="primary",
                                 use_container_width=True, key="dl_pdf")
        except Exception as e:  # never break the page over the PDF
            d[0].warning(f"PDF could not be built: {e}")
        d[1].download_button("Download HTML", html_text, file_name=f"{base}.html", mime="text/html",
                             icon=":material/html:", use_container_width=True, key="dl_html")
        d[2].download_button("Download JSON", json_bytes, file_name=f"{base}.json", mime="application/json",
                             icon=":material/data_object:", use_container_width=True, key="dl_json")

    tabs = st.tabs(["Alerts", "Summary", "HTML report", "Raw JSON"])

    with tabs[0]:
        f = st.columns([1, 1, 1, 1.6])
        dsel = f[0].selectbox("Decision", ["All"] + [d for d in DEC_ORDER if d in set(df["decision"])], key="rp_dec")
        rules = sorted(df["rule"].dropna().astype(str).unique())
        rsel = f[1].selectbox("Rule", ["All"] + rules, key="rp_rule")
        cwes = sorted(c for c in df["cwe"].astype(str).unique() if c)
        csel = f[2].selectbox("Class", ["All"] + cwes, key="rp_cwe")
        q = f[3].text_input("Search file, function or message", key="rp_q")
        v = df
        if dsel != "All":
            v = v[v["decision"] == dsel]
        if rsel != "All":
            v = v[v["rule"].astype(str) == rsel]
        if csel != "All":
            v = v[v["cwe"].astype(str) == csel]
        if q:
            hay = (v["file"].astype(str) + " " + v["function"].astype(str) + " " + v["message"].astype(str))
            v = v[hay.str.contains(q, case=False, regex=False)]
        if v.empty:
            st.info("No alert matches these filters.")
        else:
            left, right = st.columns([1.25, 1], gap="medium")
            with left, ui.panel("rp_list"):
                ui.ptitle("Alerts", f"{len(v)} shown, lowest score first")
                vs = v.sort_values("score", na_position="first").head(400)
                rows = [[f'<span class="cv-mono">{ui.esc(r.alert_id)}</span>',
                         ui.esc(str(r.rule).replace("cpp/", "")) if r.rule else "",
                         ui.esc(str(r.file).split("/")[-1]) + (f":{r.line}" if r.line is not None else ""),
                         "n/a" if pd.isna(r.score) else f"{r.score:.3f}",
                         ui.badge_html(DEC_KIND.get(r.decision, "neutral"), r.decision)] for r in vs.itertuples()]
                ui.table(["Alert", "Rule", "Location", "Score", "Decision"], rows, right=(3,), mono=(3,), max_height=520)
            with right, ui.panel("rp_detail"):
                pick = st.selectbox("Open alert", list(vs.index), key="rp_open", format_func=lambda k: (
                    f"{df.at[k, 'alert_id']} · {str(df.at[k, 'file']).split('/')[-1]}:{df.at[k, 'line']} · "
                    f"{df.at[k, 'decision']}"))
                r = df.loc[pick]
                ui.html(f'<div style="margin:.2rem 0 .6rem 0">{ui.badge_html(DEC_KIND.get(r["decision"], "neutral"), r["decision"])}</div>')
                fields = [["Score", "n/a" if pd.isna(r["score"]) else f"{r['score']:.3f}"],
                          ["Rule", f"<code>{ui.esc(r['rule'])}</code>"], ["Class", ui.esc(r["cwe"])],
                          ["File", f"<code>{ui.esc(r['file'])}</code>"], ["Line", ui.esc(r["line"])]]
                for k in ("function", "message", "reason"):
                    if r.get(k) not in (None, "") and not (isinstance(r.get(k), float) and pd.isna(r.get(k))):
                        fields.append([k.capitalize(), ui.esc(r[k])])
                ui.table(["Field", "Value"], fields)
                if isinstance(r.get("context"), str) and r["context"].strip():
                    try:
                        start = int(r["context_start"]) if r.get("context_start") is not None else int(r["line"] or 1)
                    except (TypeError, ValueError):
                        start = 1
                    hit = int(r["line"]) if str(r["line"]).isdigit() else None
                    ui.html('<div class="cv-flowlabel">Code</div>')
                    ui.code_view(r["context"], start, hit)
                with st.expander("Full record"):
                    st.json(r["raw"], expanded=False)

    with tabs[1]:
        c = ui.colors()
        cols = {"Keep": c["teal"], "Human review": c["amber"], "Dismiss": c["real"]}
        l, r_ = st.columns([1.3, 1], gap="medium")
        with l, ui.panel("rp_by_rule"):
            ui.ptitle("Decisions per rule")
            g = df.groupby(["rule", "decision"]).size().unstack(fill_value=0)
            g = g.loc[g.sum(axis=1).sort_values(ascending=False).index]
            names = [str(x).replace("cpp/", "") for x in g.index]
            fig = go.Figure()
            for d in DEC_ORDER:
                if d in g.columns:
                    fig.add_bar(name=d, y=names, x=g[d], orientation="h", marker_color=cols[d])
            fig.update_layout(barmode="stack", yaxis=dict(autorange="reversed"))
            ui.plot(fig, "rp_rule_chart", 90 + 28 * len(g))
        with r_, ui.panel("rp_scores"):
            ui.ptitle("Score distribution", "Coloured by decision")
            fig = go.Figure()
            for d in DEC_ORDER:
                x = df.loc[df["decision"] == d, "score"].dropna()
                if len(x):
                    fig.add_histogram(x=x, name=d, marker_color=cols[d], xbins=dict(start=0, end=1.0001, size=.05))
            fig.update_layout(barmode="stack", xaxis=dict(range=[0, 1.01], title="Verifier score"))
            ui.plot(fig, "rp_hist", 300)
        rev = df[df["decision"] == "Human review"]
        if len(rev):
            with ui.panel("rp_review"):
                ui.ptitle("Sent to human review", "The fail-safe rule: an alert is never dismissed when the tool is unsure or fails")
                reasons = rev["reason"].fillna("no reason recorded").astype(str).value_counts()
                ui.table(["Reason", "Alerts"], [[ui.esc(k), n] for k, n in reasons.items()], right=(1,), mono=(1,))

    with tabs[2]:
        if html_text:
            components.html(html_text, height=760, scrolling=True)
            st.download_button("Download HTML report", html_text, file_name="report.html", mime="text/html",
                               icon=":material/download:")
        else:
            st.info("No HTML report next to this alerts.json.")

    with tabs[3]:
        st.download_button("Download alerts.json", json_bytes, file_name="alerts.json", mime="application/json",
                           icon=":material/download:")
        with st.expander("Show raw JSON"):
            st.code(json_bytes.decode("utf-8", errors="replace")[:60000], language="json")
