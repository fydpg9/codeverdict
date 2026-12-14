import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from common import decide, load_scores, load_summary, underconfident

NAMES = {"test": "Test", "validation": "Validation"}


def _set_90(t_star: float) -> None:
    lo, hi = st.session_state.get("cf_thr", (0.5, 0.5))
    st.session_state["cf_thr"] = (t_star, max(t_star, hi))


def _reset() -> None:
    st.session_state["cf_thr"] = (0.5, 0.5)


def render():
    s = load_summary()
    c = ui.colors()
    cal = s["calibration"]
    te, va = cal["test"], cal["validation"]

    ui.page_header("Confidence · Raw scores", "Confidence quality",
                   "Are the verifier's raw scores honest probabilities? A score of 0.3 should mean about 30% of such "
                   "alerts are real. No calibration is applied yet; this measures how far the raw scores are from honest.",
                   badge="measured")
    ui.kpis([
        ("ECE · test", f"{te['ece']:.3f}", "expected calibration error", None),
        ("Brier score · test", f"{te['brier']:.3f}", "mean squared error of scores", None),
        ("Scores ≥ 0.99", f"{te['share_099']:.0%}", "of test alerts, all of them real", None),
        ("ECE · validation", f"{va['ece']:.3f}", f"Brier {va['brier']:.3f}", None),
    ])

    u = underconfident(te["bins"])
    left, right = st.columns([1.2, 1], gap="medium")
    with left, ui.panel("cf_rel"):
        h1, h2 = st.columns([1.3, 1], vertical_alignment="top")
        with h1:
            ui.ptitle("Reliability diagram", "Mean score per bin vs share of real alerts; marker size = alerts in bin")
        with h2:
            show = st.segmented_control("Split", ["Test", "Validation", "Both"], default="Both", key="cf_show",
                                        label_visibility="collapsed") or "Both"
        fig = go.Figure()
        fig.add_scatter(x=[0, 1], y=[0, 1], mode="lines", name="Perfect calibration",
                        line=dict(color=c["muted"], dash="dash", width=1))
        for key, col, sym in (("validation", c["false"], "circle"), ("test", c["teal"], "square")):
            if show not in ("Both", NAMES[key]):
                continue
            b = cal[key]["bins"]
            fig.add_scatter(x=[x[1] for x in b], y=[x[2] for x in b], mode="lines+markers",
                            name=f"{NAMES[key]} (ECE {cal[key]['ece']:.3f})", line=dict(color=col, width=1.6),
                            marker=dict(size=[7 + math.sqrt(x[0]) * 1.9 for x in b], color=col, symbol=sym,
                                        opacity=.9, line=dict(color=ui.T()["card"], width=1)),
                            customdata=[x[0] for x in b],
                            hovertemplate="score %{x:.3f}<br>share real %{y:.3f}<br>%{customdata} alerts<extra></extra>")
        if u and show in ("Both", "Test"):
            fig.add_vrect(x0=u["lo"] - .03, x1=u["hi"] + .03, fillcolor=c["amber"], opacity=.13, line_width=0)
            fig.add_annotation(x=(u["lo"] + u["hi"]) / 2, y=u["share"], ax=110, ay=90, showarrow=True,
                               arrowcolor=c["amber"], font=dict(color=c["amber"], size=11),
                               text=f"{u['n']} alerts scored ~{(u['lo'] + u['hi']) / 2:.1f}<br>were {u['share']:.0%} real")
        fig.update_layout(xaxis=dict(title="Mean verifier score in bin", range=[0, 1.02]),
                          yaxis=dict(title="Share of real alerts", range=[-.03, 1.05]))
        ui.plot(fig, "cf_rel", 400)

    with right, ui.panel("cf_bins"):
        ui.ptitle("Bins on the test split", "Gap = share real − mean score")
        rows = []
        for n, conf, acc in te["bins"]:
            gap = acc - conf
            kind, text = (("neutral", "too few") if n < 10 else ("review", "underconfident") if gap > .1
                          else ("real", "overconfident") if gap < -.1 else ("keep", "about right"))
            rows.append([n, f"{conf:.3f}", f"{acc:.3f}", f"{gap:+.3f}", ui.badge_html(kind, text)])
        ui.table(["Alerts", "Mean score", "Share real", "Gap", "Reading"], rows, right=(0, 1, 2, 3), mono=(0, 1, 2, 3))
        if u:
            ui.html('<div style="height:.6rem"></div>')
            ui.callout(f"<b>The small ECE hides the problem.</b> The large, well-calibrated top bin pulls the average "
                       f"down. In the middle, {u['n']} alerts with mean scores {u['lo']:.2f} to {u['hi']:.2f} were "
                       f"{u['share']:.0%} real, yet all fell below 0.5 and were dismissed. That is where System C loses "
                       "its real alerts.")

    with ui.panel("cf_thr_panel"):
        ui.ptitle("Threshold explorer", "Preview of the planned three-way triage on raw scores",
                  ui.badge_html("planned", "FYDP II preview"))
        scores = load_scores()
        if scores is None:
            st.info("Needs the per-alert scores. Run `python dashboard/export_scores.py` in the project (or **Rescore alerts** under **Data sources**) and commit `dashboard/data/alert_scores.csv`.")
            return
        splits = [x for x in ("test", "validation") if x in set(scores["split"])]
        if not splits:
            st.warning("The scores file has no test or validation rows.")
            return
        a1, a2, a3 = st.columns([1, 2.6, 1.2], vertical_alignment="bottom")
        with a1:
            split = st.segmented_control("Split", splits, default=splits[0], format_func=NAMES.get, key="cf_split") \
                or splits[0]
        df = scores[scores["split"] == split]
        real = np.sort(df.loc[df["label"] == 1, "score"].to_numpy())
        allowed = int(math.floor(0.1 * len(real)))
        t_star = math.floor(real[allowed] * 100) / 100 if allowed < len(real) else 1.0
        st.session_state.setdefault("cf_thr", (0.5, 0.5))
        with a2:
            t_d, t_k = st.slider("T_dismiss and T_keep (raw score)", 0.0, 1.0, step=0.01, key="cf_thr",
                                 help="Below T_dismiss: dismiss. At or above T_keep: keep. Between: human review.")
        with a3:
            b1, b2 = st.columns(2)
            b1.button(f"90% retention", on_click=_set_90, args=(t_star,), type="primary",
                      help=f"Sets T_dismiss to {t_star:.2f}, the largest value that keeps at least 90% of real alerts")
            b2.button("System C", on_click=_reset, help="Both thresholds at 0.5")

        dec = df["score"].apply(lambda v: decide(v, t_d, t_k))
        tab = pd.crosstab(dec, df["label"].map({1: "Real", 0: "False"})).reindex(
            index=["Keep", "Human review", "Dismiss"], columns=["Real", "False"], fill_value=0)
        n_real = int((df["label"] == 1).sum())
        retention = 1 - tab.loc["Dismiss", "Real"] / n_real if n_real else float("nan")
        kept = int(tab.loc["Keep"].sum())
        prec = tab.loc["Keep", "Real"] / kept if kept else float("nan")
        ui.kpis([
            ("Keep", f"{kept}", f"{tab.loc['Keep', 'Real']} real · {tab.loc['Keep', 'False']} false", "primary"),
            ("Human review", f"{int(tab.loc['Human review'].sum())}",
             f"{tab.loc['Human review', 'Real']} real · {tab.loc['Human review', 'False']} false", "planned"),
            ("Dismiss", f"{int(tab.loc['Dismiss'].sum())}",
             f"{tab.loc['Dismiss', 'Real']} real lost · {tab.loc['Dismiss', 'False']} false", "real"),
            ("Retention of real bugs", f"{retention:.1%}", "target ≥ 90%", "success" if retention >= .9 else "real"),
            ("Precision of kept", "n/a" if math.isnan(prec) else f"{prec:.3f}", "", None),
        ])
        fig = go.Figure()
        bins = dict(start=0, end=1.0001, size=0.025)
        fig.add_histogram(x=df.loc[df["label"] == 1, "score"], name="Real", marker_color=c["real"], xbins=bins)
        fig.add_histogram(x=df.loc[df["label"] == 0, "score"], name="False", marker_color=c["false"], xbins=bins)
        fig.add_vrect(x0=t_d, x1=t_k, fillcolor=c["amber"], opacity=.14, line_width=0)
        fig.add_vline(x=t_d, line=dict(color=c["amber"], width=2), annotation_text="T_dismiss",
                      annotation_font_color=c["amber"], annotation_position="top left")
        fig.add_vline(x=t_k, line=dict(color=c["teal"], width=2), annotation_text="T_keep",
                      annotation_font_color=c["teal"], annotation_position="top right")
        fig.update_layout(barmode="stack", bargap=.05, xaxis=dict(title="Raw verifier score", range=[0, 1.01]),
                          yaxis=dict(title="Alerts"))
        ui.plot(fig, "cf_hist", 320)
        ui.html('<div class="cv-small">Illustration on raw, uncalibrated scores. In FYDP II the thresholds act on '
                'calibrated probabilities and T_dismiss is chosen on validation data, never on the test split. With both '
                'thresholds at 0.5 this is exactly System C.</div>')
