import datetime as dt
import re
import subprocess
import sys

import streamlit as st

import ui
from common import CAN_TEST, ROOT, load_summary

LEVEL_KIND = {"Unit": "measured", "Integration": "review", "System": "keep"}


def run_pytest() -> None:
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, capture_output=True, text=True, timeout=900)
    out = (r.stdout + "\n" + r.stderr).strip()

    def count(word):
        m = re.search(rf"(\d+) {word}", out)
        return int(m.group(1)) if m else 0

    secs = re.search(r"in ([\d.]+)s", out)
    st.session_state["pytest"] = {"passed": count("passed"), "failed": count("failed") + count("error"),
                                  "skipped": count("skipped"), "code": r.returncode, "output": out,
                                  "time": dt.datetime.now().strftime("%H:%M:%S"),
                                  "secs": float(secs.group(1)) if secs else None}


def render():
    s = load_summary()
    p, cc, demo = s["pipeline"], s["clean_clone"], s["demo_run"]

    ui.page_header("Quality · Tests", "Tests & reproducibility",
                   "Every module is written together with its tests, and every reported number is produced by a script "
                   "and checked by a clean-clone rerun.")

    top = st.columns([1, 4], vertical_alignment="center")
    with top[0]:
        if st.button("Run all tests now", icon=":material/play_arrow:", type="primary", key="run_tests",
                     disabled=not CAN_TEST):
            with st.spinner("Running pytest -q ..."):
                run_pytest()
    live = st.session_state.get("pytest")
    with top[1]:
        if live:
            ui.html(f'<div class="cv-small">Last live run at {live["time"]}'
                    + (f' in {live["secs"]:.1f} s' if live["secs"] else "") + "</div>")
        else:
            ui.html('<div class="cv-small">Runs <code>pytest -q</code> in the repository and shows the live result.</div>'
                    if CAN_TEST else '<div class="cv-small">Live test runs are available when the dashboard runs '
                    'locally in the project environment; the last recorded result is shown here.</div>')

    if live:
        total = live["passed"] + live["failed"] + live["skipped"]
        first = ("Tests passing", f"{live['passed']}/{total}",
                 f"{live['failed']} failed" + (f" · {live['skipped']} skipped" if live["skipped"] else ""),
                 "success" if not live["failed"] else "real")
    else:
        first = ("Tests passing (last recorded)", f"{p['tests_passed']}/{p['tests_total']}",
                 f"about {p['test_runtime_s']} s", "success")
    ui.kpis([
        first,
        ("Planned test cases", f"{len(s['tests'])}", "T-01 to T-13", None),
        ("Result files reproduced", f"{cc['files_identical']}/{cc['files_checked']}", "identical after a clean clone", "success"),
        ("CodeQL databases rebuilt", f"{cc['databases_rebuilt']}", f"commit {cc['commit']}", None),
    ])
    if live:
        with st.expander("pytest output", expanded=live["code"] != 0):
            st.code(live["output"][-5000:] or "(no output)")

    left, right = st.columns([2.1, 1], gap="medium")
    with left, ui.panel("ts_table"):
        ui.ptitle("Test cases", "Each test function name starts with its ID, so results trace back to this plan")
        rows = [[f'<b class="cv-mono">{t[0]}</b>', ui.esc(t[1]), ui.badge_html(LEVEL_KIND.get(t[2], "neutral"), t[2]),
                 f'<code>{ui.esc(t[3])}</code>', ui.badge_html("pass", t[4])] for t in s["tests"]]
        ui.table(["ID", "What it checks", "Level", "Module", "Status"], rows)
    with right:
        with ui.panel("ts_clone"):
            ui.ptitle("Clean-clone reproduction (T-13)", cc["date"], ui.badge_html("pass", "passed"))
            steps = [f"Fresh clone at commit <code>{cc['commit']}</code>", "New Python environment",
                     "Juliet unpacked from the original archive", f"All {cc['databases_rebuilt']} CodeQL databases rebuilt",
                     "Full chain run following REPRODUCE.md"]
            ui.html('<div class="cv-small" style="line-height:1.9">' + "<br>".join(f"✓ {x}" for x in steps) + "</div>")
            ui.table(["Result file", "Identical"], [[ui.esc(f), "✓"] for f in cc["files"]], right=(1,))
        with ui.panel("ts_demo"):
            ui.ptitle("Prototype run", "codeverdict scan")
            ui.kpis([("Alerts scored", f"{demo['alerts']}", f"{demo['sarif']} SARIF", None),
                     ("Time", f"{demo['seconds']} s", "", None)], cols=2)
            ui.html('<div style="height:.6rem"></div>')
            ui.kpis([("Keep", f"{demo['keep']}", "", "primary"), ("Dismiss", f"{demo['dismiss']}", "", "real"),
                     ("Review", f"{demo['review']}", "", "planned")], cols=3)
            ui.html('<div class="cv-small" style="margin-top:.6rem">This run includes training-split alerts, so it shows '
                    'how the tool works; measured performance is reported on the test split only. Open its output under '
                    '<b>Alert reports</b>.</div>')
