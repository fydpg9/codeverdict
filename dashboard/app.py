"""CodeVerdict results dashboard. Run from the repository root: streamlit run dashboard/app.py"""

import subprocess
import sys

import streamlit as st

st.set_page_config(page_title="CodeVerdict", page_icon="🛡️", layout="wide", initial_sidebar_state="expanded")

from common import CAN_RESCORE, HERE, ROOT, load_scores, load_summary  # noqa: E402
import ui  # noqa: E402
from views import (alerts, confidence, dataset, overview, reports, roadmap, system_a,  # noqa: E402
                   tests, verifier)

PAGES = [
    (overview.render, "Overview", ":material/dashboard:", "overview"),
    (dataset.render, "Dataset", ":material/table_chart:", "dataset"),
    (system_a.render, "System A: CodeQL", ":material/track_changes:", "system-a"),
    (verifier.render, "Verifier & System C", ":material/verified_user:", "verifier"),
    (reports.render, "Alert reports", ":material/description:", "reports"),
    (roadmap.render, "Roadmap", ":material/map:", "roadmap"),
]

# Hidden pages: not in the sidebar, opened by address, e.g. /p1 or /alerts
HIDDEN = [
    (alerts.render, "Dataset alerts", ":material/code:", "alerts", "p1"),
    (confidence.render, "Confidence quality", ":material/speed:", "confidence", "p2"),
    (tests.render, "Tests & reproducibility", ":material/science:", "tests", "p3"),
]


def toggle_theme() -> None:
    st.session_state["theme"] = "dark" if ui.theme_name() == "light" else "light"


def rescore() -> None:
    r = subprocess.run([sys.executable, str(HERE / "export_scores.py")], cwd=ROOT,
                       capture_output=True, text=True, timeout=900)
    st.session_state["rescore_log"] = (r.returncode, (r.stdout + "\n" + r.stderr).strip())
    st.cache_data.clear()


@st.dialog("Data sources", width="large")
def data_sources() -> None:
    s = load_summary()
    st.caption("Result files behind every number in CodeVerdict v0.1. A file is re-read automatically when it changes.")
    rows = []
    for x in s["sources"]:
        kind = {"live": "measured", "fallback": "planned"}.get(x["Status"], "neutral")
        rows.append([f'<code>{ui.esc(x["File"])}</code>', ui.esc(x["Data"]), f'<span class="cv-mono">{ui.esc(x["Commit"])}</span>',
                     ui.esc(x["Modified"]), ui.badge_html(kind, x["Status"])])
    ui.table(["File", "Data", "Commit", "Modified", "Status"], rows)
    c1, c2 = st.columns(2)
    if c1.button("Reload results", icon=":material/refresh:", type="primary"):
        st.cache_data.clear()
        st.rerun()
    if c2.button("Rescore alerts", icon=":material/calculate:", disabled=not CAN_RESCORE,
                 help="Runs dashboard/export_scores.py with the saved model" if CAN_RESCORE
                 else "Available when the dashboard runs inside the project environment with the trained model"):
        with st.spinner("Scoring every labelled alert with the saved model..."):
            rescore()
    if "rescore_log" in st.session_state:
        code, log = st.session_state["rescore_log"]
        (st.success if code == 0 else st.error)("Rescoring finished." if code == 0 else "Rescoring failed.")
        with st.expander("Rescore output"):
            st.code(log[-3000:] or "(no output)")


ui.theme_name()
ui.inject_css()
summary = load_summary()
load_scores()

page_objs = [st.Page(fn, title=title, icon=icon, url_path=path, default=(i == 0))
             for i, (fn, title, icon, path) in enumerate(PAGES)]
hidden_objs = []
for fn, title, icon, name, short in HIDDEN:
    for path in (name, short):
        hidden_objs.append((st.Page(lambda fn=fn: fn(), title=title, icon=icon, url_path=path), icon))
nav = st.navigation(page_objs + [p for p, _ in hidden_objs], position="hidden")
active = next((i for i, p in enumerate(page_objs) if p is nav), None)

with st.sidebar:
    ui.html('<div class="cv-brand"><div class="cv-logo">&lt;/&gt;</div><div><div class="cv-brand-name">CodeVerdict</div>'
            '<div class="cv-brand-sub">RESULTS · V0.1</div></div></div>')
    for i, p in enumerate(page_objs):
        with st.container(key=f"nav_{i}"):
            st.page_link(p, label=p.title, icon=PAGES[i][2])
    if active is None:
        with st.container(key=f"nav_{len(page_objs)}"):
            cur = next(x for x in hidden_objs if x[0] is nav)
            st.page_link(cur[0], label=cur[0].title, icon=cur[1])
    ui.html('<div class="cv-side-foot">AI Assisted Verification and Explanation of Software Security Findings'
            '<span class="cv-mono">Final Year Design Project</span></div>')
ui.nav_css(len(page_objs) if active is None else active)

meta = summary.get("meta", {})
top = st.columns([7.2, 1.35, 0.5], vertical_alignment="center")
with top[0]:
    chips = [meta.get("dataset", "Juliet C/C++ 1.3"), meta.get("codeql", "CodeQL 2.27.6"),
             "CWE-121 · CWE-122 · CWE-416 · CWE-476", f"seed {meta.get('seed', 42)}", meta.get("version", "v0.1")]
    ui.html('<div class="cv-chips">' + "".join(f'<span class="cv-chip">{ui.esc(c)}</span>' for c in chips) + "</div>")
with top[1]:
    if st.button("Data sources", icon=":material/database:", key="btn_sources"):
        data_sources()
with top[2]:
    st.button(":material/dark_mode:" if ui.theme_name() == "light" else ":material/light_mode:",
              key="btn_theme", on_click=toggle_theme, help="Switch between light and dark theme")
ui.html('<div class="cv-topline"></div>')

nav.run()
ui.footer()
