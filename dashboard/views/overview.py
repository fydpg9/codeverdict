import ui
from common import load_summary


def render():
    s = load_summary()
    p = s["pipeline"]

    ui.page_header("CodeVerdict · Overview",
                   "AI Assisted Verification and Explanation of Software Security Findings")

    ui.kpis([
        ("Alerts parsed", f"{p['alerts_parsed']:,}", "CodeQL SARIF output", None),
        ("Alerts labelled", f"{p['alerts_labelled']:,}", f"{p['alerts_real']:,} real · {p['alerts_false']:,} false", None),
        ("Test alerts", f"{p['test_alerts']:,}", f"{p['test_families']} families unseen in training", None),
        ("Automated tests", f"{p['tests_passed']}/{p['tests_total']}", "all passing" if p["tests_passed"] == p["tests_total"]
         else "see Tests", "success"),
        ("Reproducibility", "✓", "Reproduced from a clean clone", "success"),
    ])

    with ui.panel("pipeline"):
        ui.ptitle("Pipeline", "Teal = built and running in v0.1. Amber dashed = planned for FYDP II.",
                  ui.badge_html("built") + " " + ui.badge_html("planned"))
        ui.html(
            '<div class="cv-flowlabel">Built · inference path</div>'
            + ui.flow(["C/C++ project", "CodeQL analysis", "SARIF parser", "Context extractor", "Masking",
                       "Classical verifier", "Decision + fail-safe", "Report (JSON + HTML)"])
            + '<div class="cv-flowlabel">Built · training path</div>'
            + ui.flow(["SARIF parser", "Labeller", "Family splits", "Classical verifier"])
            + '<div class="cv-flowlabel">Planned</div>'
            + ui.flow(["CodeBERT verifier", "LLM verifier", "Calibration", "Three-way triage & ranking",
                       "Explanations + line check", "Discovery scanner (PrimeVul)", "Real-alert set"],
                      planned=True, arrows=False)
        )

    with ui.panel("systems"):
        ui.ptitle("The four systems compared")
        cards = [
            ("A", "CodeQL alone", "Static analysis alerts reported as-is.", False),
            ("B", "AI only (discovery scanner)", "Model scans functions without CodeQL (PrimeVul).", True),
            ("C", "CodeQL + AI verification", "Verifier keeps alerts with raw score ≥ 0.5.", False),
            ("D", "Full CodeVerdict", "Calibration, three-way triage, ranking, explanations, discovery.", True),
        ]
        ui.html('<div class="cv-grid" style="grid-template-columns:repeat(4,minmax(0,1fr))">' + "".join(
            f'<div class="cv-sys{" planned" if pl else ""}"><div class="cv-sys-top"><span class="cv-sys-letter">{k}</span>'
            f'{ui.badge_html("planned" if pl else "measured")}</div><b>{ui.esc(t)}</b><span>{ui.esc(d)}</span></div>'
            for k, t, d, pl in cards) + "</div>")
