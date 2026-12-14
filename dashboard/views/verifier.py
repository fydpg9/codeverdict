import plotly.graph_objects as go
import streamlit as st

import ui
from common import load_scores, load_summary


def render():
    s = load_summary()
    c = ui.colors()
    a, sc = s["systems"][0], s["systems"][1]
    vt = s["verifier_test"]
    thr = vt.get("threshold", 0.5)
    lost = a["real_kept"] - sc["real_kept"]
    removed = a["false_kept"] - sc["false_kept"]

    ui.page_header("System C · Measured", "Verifier & System C",
                   f"A classical verifier (random forest on 17 features of the masked context and the alert) scores every "
                   f"CodeQL alert. System C keeps an alert when its raw score is at least {thr}; the threshold was fixed "
                   "before the test split was used.", badge="measured")
    ui.kpis([
        ("Precision", f"{sc['precision']:.3f}", f"{sc['precision'] - a['precision']:+.3f} vs System A", "success"),
        ("False alerts kept", f"{sc['false_kept']}", f"{removed} of {a['false_kept']} removed", None),
        ("Real alerts lost", f"{lost}", f"keeps {sc['real_kept'] / a['real_kept']:.1%} of real alerts", "real"),
        ("Function-level recall", f"{sc['func_recall']:.3f}", f"{a['func_recall']:.3f} for System A", "real"),
        ("AUROC (test)", f"{vt['auroc']:.3f}", f"F1 {vt['f1']:.3f} at {thr}", None),
    ])

    l, r = st.columns([1.15, 1], gap="medium")
    with l, ui.panel("vc_ac"):
        ui.ptitle("System A vs System C", "Juliet test split")
        metrics = ["Alert precision", "Function-level recall", "Test-case recall"]
        fig = go.Figure()
        for sysd, col in ((a, c["false"]), (sc, c["teal"])):
            vals = [sysd["precision"], sysd["func_recall"], sysd["case_recall"]]
            fig.add_bar(name=f"System {sysd['system']} ({sysd['kept']} kept)", x=metrics, y=vals, marker_color=col,
                        text=[f"{v:.3f}" for v in vals], textposition="outside", textfont=dict(color=c["fg"], size=11))
        fig.update_layout(barmode="group", yaxis=dict(range=[0, 1.15]))
        ui.plot(fig, "vc_ac", 300)
    with r, ui.panel("vc_flow"):
        ui.ptitle(f"Where the {a['kept']} test alerts went", f"Decision at raw score {thr}")
        cats = ["Real alerts", "False alerts"]
        kept = [sc["real_kept"], sc["false_kept"]]
        dism = [lost, removed]
        fig = go.Figure()
        fig.add_bar(name="Kept", y=cats, x=kept, orientation="h", marker_color=c["teal"], text=kept,
                    textposition="inside", insidetextfont=dict(color="#fff"))
        fig.add_bar(name="Dismissed", y=cats, x=dism, orientation="h", marker_color=c["real"], text=dism,
                    textposition="inside", insidetextfont=dict(color="#fff"))
        fig.update_layout(barmode="stack", yaxis=dict(autorange="reversed"), bargap=0.45)
        ui.plot(fig, "vc_flow", 300)

    ui.callout(f"<b>The lost real bugs problem, measured on our own data.</b> The filter removed {removed} of "
               f"{a['false_kept']} false alerts but also {lost} real ones, so the share of vulnerable functions found fell "
               f"from {a['func_recall']:.1%} to {sc['func_recall']:.1%}. Retention of {sc['real_kept'] / a['real_kept']:.1%} "
               "compares with the 75% to 88% reported by the Tencent study (different data, not directly comparable).",
               "red")

    if "system_c" in s:
        with ui.panel("vc_class"):
            ui.ptitle("Per weakness class", "System A → System C")
            A = {x["cwe"]: x for x in s["system_a"]}
            rows = []
            for x in s["system_c"]:
                y = A.get(x["cwe"], x)
                name = f'<b class="cv-mono">{x["cwe"]}</b>' if x["cwe"] != "All classes" else "<b>All classes</b>"
                rows.append([name, f"{y['real']} → {x['real']}", f"{y['false']} → {x['false']}",
                             f"{y['precision']:.3f} → {x['precision']:.3f}",
                             f"{y['func_recall']:.3f} → {x['func_recall']:.3f}",
                             f"{y['case_recall']:.3f} → {x['case_recall']:.3f}"])
            ui.table(["Class", "Real kept", "False kept", "Precision", "Function recall", "Test-case recall"], rows,
                     right=(1, 2, 3, 4, 5), mono=(1, 2, 3, 4, 5), highlight=len(rows) - 1)

    _per_rule(s, a, sc, c)

    l2, r2 = st.columns([1, 1.1], gap="medium")
    with l2, ui.panel("vc_models"):
        ui.ptitle("Model selection", f"Validation split, threshold {thr}; chosen by AUROC")
        rows = [[ui.esc(m["model"]) + (" " + ui.badge_html("measured", "selected") if m["selected"] else ""),
                 f"{m['precision']:.3f}", f"{m['recall']:.3f}", f"{m['f1']:.3f}", f"{m['auroc']:.3f}"]
                for m in s["model_selection"]]
        ui.table(["Model", "Precision", "Recall", "F1", "AUROC"], rows, right=(1, 2, 3, 4), mono=(1, 2, 3, 4))
        ui.html(f'<div class="cv-small" style="margin-top:.6rem">Test split: precision {vt["precision"]:.3f}, recall '
                f'{vt["recall"]:.3f}, F1 {vt["f1"]:.3f}, AUROC {vt["auroc"]:.3f}. Trained with balanced class weights and '
                f'seed {s["meta"]["seed"]}. The verifier never sees function names, comments or file names.</div>')
    with r2, ui.panel("vc_fi"):
        fi = s["feature_importance"]
        share = sum(f["importance"] for f in fi if f["describes"] == "rule") / sum(f["importance"] for f in fi)
        ui.ptitle(f"Top {len(fi)} feature importances",
                  f"Amber describes the CodeQL rule or its message ({share:.0%} of the importance shown); teal describes the code")
        fr = list(reversed(fi))
        fig = go.Figure(go.Bar(x=[f["importance"] for f in fr], y=[f["feature"] for f in fr], orientation="h",
                               marker_color=[c["amber"] if f["describes"] == "rule" else c["teal"] for f in fr],
                               text=[f"{f['importance']:.3f}" for f in fr], textposition="outside",
                               textfont=dict(color=c["fg"], size=11),
                               customdata=[f["meaning"] for f in fr], hovertemplate="%{customdata}<extra></extra>"))
        fig.update_layout(xaxis=dict(range=[0, max(f["importance"] for f in fi) * 1.25]))
        ui.plot(fig, "vc_fi", 60 + 26 * len(fi), legend=False)

    scores = load_scores()
    if scores is not None:
        test = scores[scores["split"] == "test"]
        if len(test):
            k = test[test["score"] >= thr]
            rk, fk = int(k["label"].sum()), int((k["label"] == 0).sum())
            ok = len(test) == a["kept"] and rk == sc["real_kept"] and fk == sc["false_kept"]
            ui.callout(f"Cross-check from {len(test)} per-alert test scores: {rk} real and {fk} false kept at {thr}. "
                       + ("Matches <code>results/system_c.json</code>." if ok else
                          "Does not match <code>results/system_c.json</code>; rerun the experiments and rescore."),
                       "teal" if ok else "red", "✓" if ok else "⚠")


def _per_rule(s, a, sc, c):
    r = s.get("per_rule", {})
    with ui.panel("vc_rule"):
        ui.ptitle("Why precision is 1.000" if sc["precision"] == 1 else "Where the false alerts come from",
                  "Test alerts per CodeQL rule")
        left, right = st.columns([1, 1], gap="medium")
        with left:
            rules = r.get("rules")
            if rules:
                names = [x["rule"].replace("cpp/", "") for x in rules]
                fig = go.Figure()
                fig.add_bar(name="Real", y=names, x=[x["real"] for x in rules], orientation="h", marker_color=c["real"])
                fig.add_bar(name="False", y=names, x=[x["false"] for x in rules], orientation="h", marker_color=c["false"])
                fig.update_layout(barmode="stack", yaxis=dict(autorange="reversed"))
                ui.plot(fig, "vc_rule", 80 + 30 * len(rules))
            else:
                names = [r["noisy_rule"], f"Other {r['other_rules']} rules"]
                fig = go.Figure()
                fig.add_bar(name="Real", x=names, y=[r["noisy_real"], r["other_real"]], marker_color=c["real"])
                fig.add_bar(name="False", x=names, y=[r["noisy_false"], 0], marker_color=c["false"])
                fig.update_layout(barmode="stack")
                ui.plot(fig, "vc_rule", 280)
                ui.html('<div class="cv-small">Stored per-rule counts; use <b>Rescore alerts</b> under Data sources to '
                        'compute every rule live.</div>')
        with right:
            noisy = r.get("noisy_rules") or ([r["noisy_rule"]] if r.get("noisy_rule") else [])
            if len(noisy) == 1:
                lead = (f"All <b>{r['noisy_false']} false test alerts come from one rule</b>, <code>{ui.esc(noisy[0])}</code> "
                        f"({r['noisy_false']} false, {r['noisy_real']} real). The other {r['other_rules']} rules produced "
                        f"{r['other_real']} real alerts and no false ones.")
                drop = f"Drop every <code>{ui.esc(noisy[0])}</code> alert"
            else:
                lead = (f"The {r['noisy_false']} false test alerts come from {len(noisy)} rules. The other "
                        f"{r['other_rules']} rules produced {r['other_real']} real alerts and no false ones.")
                drop = f"Drop every alert of those {len(noisy)} rules"
            ui.html(f'<p class="cv-desc" style="color:var(--cv-foreground)">{lead}</p>')
            ui.table(["Filter", "Real kept", "False kept"],
                     [[drop, r["rule_filter_real_kept"], 0], ["Classical verifier (System C)", r["verifier_real_kept"],
                                                              sc["false_kept"]]], right=(1, 2), mono=(1, 2))
            ui.html('<div class="cv-small" style="margin:.6rem 0">So the verifier is only slightly better than a '
                    'one-rule filter on Juliet. Real alerts, where false alarms come from many rules, are needed to '
                    'judge it.</div>')
            nf = a["false_kept"]
            with st.expander("Is precision 1.000 a sign of overconfidence?"):
                st.markdown(
                    f"No. Precision describes **decisions** at a threshold; overconfidence describes **scores** that claim "
                    f"more than the model delivers. In the middle range the scores were *underconfident* (see Confidence "
                    f"quality), and the high precision cost {a['real_kept'] - sc['real_kept']} real alerts.\n\n"
                    f"With {sc['false_kept']} of {nf} false alerts passing, the 95% upper bound on the share of false "
                    f"alerts that would slip through is about 3/{nf} ≈ {3 / nf:.1%} (rule of three), so precision is very "
                    "high on Juliet, not proven to be exactly 1.")
