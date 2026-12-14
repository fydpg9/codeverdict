import streamlit as st

import ui
from common import load_summary

KIND = {"Done": "done", "Partial": "partial", "Planned": "planned"}


def render():
    s = load_summary()
    obj = s["objectives"]
    ui.page_header("Plan · FYDP II", "Roadmap",
                   "What is built and measured at v0.1, and the order of the remaining work. Planned items are never "
                   "presented as finished.")
    n = {k: sum(1 for o in obj if o[1] == k) for k in KIND}
    ui.kpis([
        ("Objectives done", f"{n['Done']} of {len(obj)}", "", "success"),
        ("In progress", f"{n['Partial']} of {len(obj)}", "", "planned"),
        ("Not started", f"{n['Planned']} of {len(obj)}", "", None),
        ("Experiments complete", "Jan 2027", "thesis Feb to May 2027", None),
    ])

    left, right = st.columns([1.15, 1], gap="medium")
    with left, ui.panel("rm_obj"):
        ui.ptitle("Objectives", "Status at v0.1")
        rows = [[ui.esc(o[0]), ui.badge_html(KIND[o[1]], o[1]), f'<span class="cv-small">{ui.esc(o[2])}</span>'] for o in obj]
        ui.table(["Objective", "Status", "Detail"], rows)
    with right, ui.panel("rm_plan"):
        ui.ptitle("FYDP II work plan", "In order; the discovery scanner is cut first if time runs short")
        ui.html('<div class="cv-grid">' + "".join(
            f'<div class="cv-sys planned" style="min-height:0;padding:.6rem .8rem"><div class="cv-sys-top">'
            f'<span class="cv-mono" style="color:var(--cv-planned);font-weight:600">Step {k}</span>'
            f'<span class="cv-small">{ui.esc(out)}</span></div><span>{ui.esc(work)}</span></div>'
            for k, work, out in s["fydp2_plan"]) + "</div>")

    with ui.panel("rm_compare"):
        ui.ptitle("What the final comparison will show")
        ui.html('<div class="cv-grid" style="grid-template-columns:repeat(2,minmax(0,1fr))">'
                '<div class="cv-sys"><div class="cv-sys-top"><span class="cv-sys-letter">A → C</span>'
                f'{ui.badge_html("measured")}</div><b>Value of AI verification</b><span>Measured now with the classical '
                'verifier; repeated with CodeBERT and the local LLM on Juliet and on real alerts.</span></div>'
                '<div class="cv-sys planned"><div class="cv-sys-top"><span class="cv-sys-letter">C → D</span>'
                f'{ui.badge_html("planned")}</div><b>Value of calibration, triage, explanations and discovery</b>'
                '<span>At least 90% of real bugs kept out of automatic dismissal, honest confidence (ECE, Brier, '
                'reliability) and explanations whose cited lines are checked.</span></div></div>')
