import ui
from common import load_summary, underconfident


def render():
    s = load_summary()
    p = s["pipeline"]
    a, c = s["systems"][0], s["systems"][1]

    ui.page_header(
        "CodeVerdict · Overview",
        "AI Assisted Verification and Explanation of Software Security Findings",
        "Static analysis tools like CodeQL find security weaknesses in C/C++ code, but many alerts are false alarms. "
        "Recent AI filters remove false alarms but also silently drop real bugs, and none of them checks whether their "
        "confidence can be trusted. CodeVerdict runs CodeQL, checks each alert with a verifier model, will calibrate the "
        "verifier's confidence, and will use a three-way triage (keep / human review / dismiss) that keeps at least 90% "
        "of real bugs out of automatic dismissal. This dashboard shows the measured results of v0.1, weaknesses included.",
    )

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

    with ui.panel("findings"):
        ui.ptitle("Key findings (measured, Juliet test split)")
        u = underconfident(s["calibration"]["test"]["bins"])
        honest = (f"{u['n']} alerts scored {u['lo']:.2f} to {u['hi']:.2f} were {u['share']:.0%} real, far above what "
                  "their scores suggest." if u else "See Confidence quality.")
        lost = a["real_kept"] - c["real_kept"]
        items = [
            ("ⓘ", "CodeQL is precise but misses most bugs",
             f"Precision {a['precision']:.3f}, yet it finds only {a['func_recall']:.1%} of vulnerable functions."),
            ("⚠", "The verifier filter drops real bugs",
             f"Removes {a['false_kept'] - c['false_kept']} of {a['false_kept']} false alerts, but drops {lost} real alerts "
             f"and keeps {c['real_kept'] / a['real_kept']:.1%} of real ones."),
            ("◎", "Raw scores are not honest probabilities", honest),
        ]
        ui.html('<div class="cv-grid" style="grid-template-columns:repeat(3,minmax(0,1fr))">' + "".join(
            f'<div class="cv-info"><span class="cv-ic">{ic}</span><b>{ui.esc(t)}</b><span>{ui.esc(d)}</span></div>'
            for ic, t, d in items) + "</div>")
