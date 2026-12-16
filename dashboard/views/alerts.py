import os
import re
from pathlib import Path

import pandas as pd
import streamlit as st

import ui
from common import ROOT, load_scores, load_summary

CLASS_NAMES = {
    "CWE-121": "Stack based buffer overflow",
    "CWE-122": "Heap based buffer overflow",
    "CWE-416": "Use after free",
    "CWE-476": "NULL pointer dereference",
}
SPLIT_ORDER = {"train": 0, "validation": 1, "test": 2}
PER_PAGE = 20


SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "results", "dashboard"}
SRC_EXT = (".c", ".cpp", ".h", ".hpp")


def _search_roots():
    roots = [os.environ.get("JULIET_DIR"), ROOT / "data" / "raw", ROOT / "data", ROOT]
    return [Path(r) for r in roots if r and Path(r).is_dir()]


@st.cache_resource(show_spinner="Indexing Juliet source files (first time only)...")
def _source_index() -> dict:
    """Map each C/C++ file name to its path, so alerts can be matched to their source file."""
    index = {}
    for root in _search_roots():
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith("db")]
            for fn in filenames:
                if fn.endswith(SRC_EXT) and fn not in index:
                    index[fn] = Path(dirpath) / fn
        if index:
            break
    return index


def find_source(path) -> Path | None:
    p = Path(str(path).replace("file://", ""))
    for cand in (p, ROOT / p):
        if cand.is_file():
            return cand
    return _source_index().get(p.name)


@st.cache_data(show_spinner=False)
def read_lines(path: str) -> list:
    return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()


def enclosing_function(lines: list, line: int):
    """Return (start, end) line numbers (1 based) of the function around `line`, or None."""
    i = min(max(line - 1, 0), len(lines) - 1)
    open_at = None
    for k in range(i, -1, -1):  # opening brace of the function sits at column 0 in Juliet
        t = lines[k]
        if t.startswith("{"):
            open_at = k
            break
        if t.startswith("}") and k != i:
            return None
    if open_at is None:
        return None
    start = open_at
    for k in range(open_at - 1, max(open_at - 6, -1), -1):  # function header lines above the brace
        t = lines[k]
        if not t.strip() or t.rstrip().endswith((";", "}", "*/")) or t.startswith("#"):
            break
        start = k
    depth, end = 0, None
    for k in range(open_at, len(lines)):
        depth += lines[k].count("{") - lines[k].count("}")
        if depth == 0:
            end = k
            break
    if end is None or end < i:
        return None
    return start + 1, end + 1


def function_name(lines: list, span) -> str:
    """Name of the function whose header starts at span[0], e.g. CWE476_..._char_03_bad."""
    header = " ".join(lines[span[0] - 1:span[0] + 3])
    m = re.search(r"([A-Za-z_][A-Za-z0-9_:~]*)\s*\(", header)
    return m.group(1) if m else ""


def short_file(path) -> str:
    """CWE121_Stack_Based_Buffer_Overflow__CWE131_loop_01.c -> CWE131_loop_01.c"""
    name = str(path).split("/")[-1]
    return name.split("__", 1)[1] if "__" in name else name


def short_id(alert_id) -> str:
    return str(alert_id).split("_")[-1]


def render():
    ui.page_header("Dataset · Alerts by class", "Dataset alerts",
                   "Every labelled CodeQL alert in the dataset, grouped by weakness class, with the code it points to.")
    scores = load_scores()
    if scores is None:
        st.info("Needs the per-alert file. Run `python dashboard/export_scores.py` in the project and commit "
                "`dashboard/data/alert_scores.csv`.")
        return

    df = scores.copy()
    df["truth"] = df["label"].map({1: "Real", 0: "False"})
    classes = [c for c in CLASS_NAMES if c in set(df["cwe"])] + sorted(set(df["cwe"]) - set(CLASS_NAMES))

    with ui.panel("al_class"):
        cwe = st.radio("Weakness class", classes, horizontal=True, key="al_cwe",
                       format_func=lambda c: f"{c} · {CLASS_NAMES.get(c, '')}".rstrip(" ·"))
    v_all = df[df["cwe"] == cwe]

    ui.kpis([
        ("Alerts in class", f"{len(v_all):,}", CLASS_NAMES.get(cwe, ""), None),
        ("Real", f"{int(v_all['label'].sum()):,}", "label from Juliet", "real"),
        ("False", f"{int((v_all['label'] == 0).sum()):,}", "label from Juliet", None),
        ("Rules", f"{v_all['rule'].nunique()}", "CodeQL queries that fired", None),
    ])
    ui.html('<div style="height:.9rem"></div>')

    left, right = st.columns([1, 1.4], gap="medium")
    with left, ui.panel("al_splits"):
        ui.ptitle("Alerts per split", cwe)
        rows = []
        for sp in sorted(v_all["split"].unique(), key=lambda x: SPLIT_ORDER.get(x, 9)):
            s = v_all[v_all["split"] == sp]
            rows.append([sp.capitalize(), f"{len(s):,}", f"{int(s['label'].sum()):,}", f"{int((s['label'] == 0).sum()):,}"])
        ui.table(["Split", "Alerts", "Real", "False"], rows, right=(1, 2, 3), mono=(1, 2, 3),
                 total=["Total", f"{len(v_all):,}", f"{int(v_all['label'].sum()):,}",
                        f"{int((v_all['label'] == 0).sum()):,}"])
    with right, ui.panel("al_rules"):
        ui.ptitle("Alerts per CodeQL rule", cwe)
        g = v_all.groupby("rule")["label"].agg(["count", "sum"]).sort_values("count", ascending=False)
        rows = [[f"<code>{ui.esc(str(r).replace('cpp/', ''))}</code>", f"{int(n):,}", f"{int(k):,}", f"{int(n - k):,}"]
                for r, (n, k) in g.iterrows()]
        ui.table(["Rule", "Alerts", "Real", "False"], rows, right=(1, 2, 3), mono=(1, 2, 3), max_height=260)

    with ui.panel("al_filters"):
        ui.ptitle("Find an alert", "Search by alert ID, file or test case name, rule, or text inside the code "
                  "(for example a function call such as strncpy or memcpy)")
        f = st.columns([2.4, 1, 1, 1.1], vertical_alignment="bottom")
        q = f[0].text_input("Search", placeholder="e.g. s01-00018, CWE131_loop_01, strncpy, badly-bounded-write",
                            key="al_q")
        splits = ["All"] + sorted(v_all["split"].unique(), key=lambda x: SPLIT_ORDER.get(x, 9))
        split = f[1].selectbox("Split", splits, key="al_split")
        truth = f[2].selectbox("Label", ["All", "Real", "False"], key="al_truth")
        in_code = f[3].checkbox("Search inside code", value=True, key="al_incode",
                                disabled="context" not in v_all.columns)
    v = v_all
    if split != "All":
        v = v[v["split"] == split]
    if truth != "All":
        v = v[v["truth"] == truth]
    if q:
        cols = [c for c in ("alert_id", "file", "rule", "family", "message") if c in v.columns]
        if in_code and "context" in v.columns:
            cols.append("context")
        m = pd.Series(False, index=v.index)
        for c in cols:
            m |= v[c].astype(str).str.contains(q.strip(), case=False, regex=False)
        v = v[m]
    if v.empty:
        st.info("No alert matches these filters.")
        return

    v = v.sort_values(["split", "file", "line"])
    with ui.panel("al_list"):
        n_pages = max(1, -(-len(v) // PER_PAGE))
        h = st.columns([3, 1], vertical_alignment="bottom")
        with h[0]:
            ui.ptitle("Alerts with their code", f"{len(v):,} alerts · {PER_PAGE} per page · "
                      "click a function name to open its code")
        page = h[1].number_input(f"Page (of {n_pages})", 1, n_pages, 1, key=f"al_page_{cwe}_{split}_{truth}_{q}_{len(v)}")
        part = v.iloc[(page - 1) * PER_PAGE: page * PER_PAGE]
        open_all = len(part) == 1
        for r in part.itertuples():
            alert_card(r, expanded=open_all)


def alert_card(r, expanded: bool = False) -> None:
    line = int(r.line)
    msg = getattr(r, "message", None)
    ui.html(f'<div class="cv-alert-head"><div style="display:flex;gap:.4rem;align-items:center;flex-wrap:wrap">'
            f'{ui.badge_html("real" if r.label else "false", r.truth)}'
            f'<span class="cv-chip">{ui.esc(str(r.split).capitalize())}</span>'
            f'<span class="cv-chip">{ui.esc(str(r.rule).replace("cpp/", ""))}</span>'
            f'<span class="cv-mono cv-small">{ui.esc(r.alert_id)}</span></div>'
            f'<div style="font-size:1.05rem;margin-top:.35rem">{ui.esc(str(r.file).replace(chr(92), "/").split("/")[-1])}:{line}</div>'
            + (f'<div class="cv-small" style="margin-top:.15rem">{ui.esc(msg)}</div>'
               if msg is not None and pd.notna(msg) else "") + "</div>")
    src = find_source(r.file)
    if src is not None:
        lines = read_lines(str(src))
        span = enclosing_function(lines, line)
        if span is None:
            span = (max(1, line - 12), min(len(lines), line + 12))
            title = f"Code around line {line}"
        else:
            title = function_name(lines, span) or f"Function at line {span[0]}"
        with st.expander(title, expanded=expanded):
            ui.code_view("\n".join(lines[span[0] - 1:span[1]]), span[0], line)
    elif getattr(r, "context", None) is not None and pd.notna(r.context):
        start = int(r.context_start) if pd.notna(getattr(r, "context_start", None)) else line
        with st.expander("Function code (masked)", expanded=expanded):
            ui.code_view(r.context, start, line)
    else:
        ui.html('<div class="cv-small">Source file not found. Keep the Juliet test cases under <code>data/raw/</code> '
                'in the project, or set <code>JULIET_DIR</code> to their folder.</div>')
    ui.html('<div style="height:.9rem"></div>')
