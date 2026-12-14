"""Look and feel of the CodeVerdict dashboard: light/dark themes, layout pieces and chart styling."""

import html as _html

import plotly.graph_objects as go
import streamlit as st

THEMES = {
    "light": {
        "background": "#F7FBFC", "foreground": "#101C25", "card": "#FFFFFF", "primary": "#007B76",
        "primary-foreground": "#FCFCFC", "secondary": "#E8F0F3", "muted": "#EBF1F4", "muted-foreground": "#576570",
        "accent": "#DDF0EF", "accent-foreground": "#032729", "border": "#D8DFE3", "real": "#CB473D",
        "false": "#718391", "measured": "#007B76", "planned": "#D98B09", "planned-soft": "#FEF0D4",
        "success": "#0E9254", "code-bg": "#F2F6F8", "sidebar": "#0D1A23", "sidebar-foreground": "#DEE6EA",
        "sidebar-primary": "#39BAB4", "sidebar-accent": "#1B2B36", "sidebar-border": "#223039",
        "measured-soft": "#E6F3F2", "real-soft": "#FBECEA", "highlight": "#FFF4D6", "grid": "#E6ECEF",
    },
    "dark": {
        "background": "#081016", "foreground": "#E3E9EC", "card": "#101A21", "primary": "#41C1BA",
        "primary-foreground": "#071117", "secondary": "#1B252D", "muted": "#19232A", "muted-foreground": "#8D9BA3",
        "accent": "#0B2F31", "accent-foreground": "#E3E9EC", "border": "rgba(255,255,255,0.10)", "real": "#F17260",
        "false": "#768997", "measured": "#41C1BA", "planned": "#F2AF48", "planned-soft": "#342611",
        "success": "#4EBE7D", "code-bg": "#040A0F", "sidebar": "#040A0F", "sidebar-foreground": "#D8DFE3",
        "sidebar-primary": "#41C1BA", "sidebar-accent": "#121C23", "sidebar-border": "rgba(255,255,255,0.08)",
        "measured-soft": "#0C2A2B", "real-soft": "#2E1714", "highlight": "#3A2C10", "grid": "rgba(255,255,255,0.07)",
    },
}

FOOTER = ("<b>CodeVerdict</b> v0.1 · Measured results in teal, planned work in amber with dashed outlines.")


def theme_name() -> str:
    return st.session_state.setdefault("theme", "light")


def T() -> dict:
    return THEMES[theme_name()]


def esc(x) -> str:
    return _html.escape(str(x))


# ----------------------------------------------------------------------------- global CSS

def inject_css() -> None:
    t = T()
    vars_ = "".join(f"--cv-{k}:{v};" for k, v in t.items())
    st.markdown(
        f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
:root {{ {vars_} }}
html, body, .stApp, [data-testid="stAppViewContainer"] {{ background: var(--cv-background) !important; color: var(--cv-foreground); }}
.stApp, .stApp p, .stApp li, .stApp label, .stApp span, .stApp div, .stApp button, .stApp input {{
  font-family: 'IBM Plex Sans', ui-sans-serif, system-ui, sans-serif; }}
.stApp code, .cv-mono {{ font-family: 'JetBrains Mono', ui-monospace, monospace !important; }}
[data-testid="stIconMaterial"], span[class*="material-symbols"], .material-symbols-rounded, .material-icons {{
  font-family: 'Material Symbols Rounded' !important; font-weight: normal !important; font-style: normal !important;
  letter-spacing: normal !important; text-transform: none !important; white-space: nowrap !important;
  font-feature-settings: 'liga' !important; -webkit-font-feature-settings: 'liga' !important; }}
div[data-testid="stElementContainer"]:has(> div > div > style), div[data-testid="stElementContainer"]:has(style) {{ display: none; }}
header[data-testid="stHeader"] {{ display: none; }}
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"] {{ display: none; }}
[data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {{ display: none; }}
.block-container, [data-testid="stMainBlockContainer"] {{ padding: 1rem 2.2rem 1rem 2.2rem !important; max-width: 1320px; }}
[data-testid="stSidebarUserContent"] {{ padding-top: 1rem !important; }}
.stApp p, .stApp li {{ color: var(--cv-foreground); }}
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] {{ color: var(--cv-muted-foreground) !important; font-size: .8rem !important; }}
div[data-testid="stVerticalBlock"] {{ gap: .9rem; }}

/* sidebar */
section[data-testid="stSidebar"] {{ background: var(--cv-sidebar) !important; border-right: 1px solid var(--cv-sidebar-border); width: 260px !important; }}
section[data-testid="stSidebar"] > div {{ background: var(--cv-sidebar) !important; }}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] {{ height: .6rem; min-height: .6rem; padding: 0; }}
section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] {{ gap: .15rem; }}
section[data-testid="stSidebar"] a {{ border-radius: 7px; padding: .38rem .6rem !important; }}
section[data-testid="stSidebar"] a span, section[data-testid="stSidebar"] a p {{ color: var(--cv-sidebar-foreground) !important; font-size: .86rem; }}
section[data-testid="stSidebar"] a:hover {{ background: var(--cv-sidebar-accent) !important; }}
.cv-brand {{ display:flex; align-items:center; gap:.65rem; padding:.25rem .4rem .9rem .4rem; border-bottom:1px solid var(--cv-sidebar-border); margin-bottom:.6rem; }}
.cv-logo {{ width:34px; height:34px; border-radius:8px; background:var(--cv-sidebar-primary); color:#062024; display:flex; align-items:center; justify-content:center; font-family:'JetBrains Mono'; font-weight:700; font-size:.82rem; }}
.cv-brand-name {{ color:#fff; font-weight:700; font-size:1.02rem; line-height:1.1; }}
.cv-brand-sub {{ color:var(--cv-sidebar-primary); font-family:'JetBrains Mono'; font-size:.62rem; letter-spacing:.14em; }}
.cv-side-foot {{ border-top:1px solid var(--cv-sidebar-border); margin-top:.8rem; padding:.8rem .4rem; color:#93A3AD; font-size:.74rem; line-height:1.45; }}
.cv-side-foot .cv-mono {{ font-size:.66rem; color:#7F8E98; display:block; margin-top:.35rem; }}

/* page header */
.cv-eyebrow {{ font-family:'JetBrains Mono'; color:var(--cv-primary); font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; margin:.2rem 0 .1rem 0; }}
.cv-h1 {{ font-size:1.75rem; font-weight:700; color:var(--cv-foreground); line-height:1.25; margin:.1rem 0 .45rem 0; }}
.cv-desc {{ color:var(--cv-muted-foreground); font-size:.9rem; line-height:1.6; margin:0 0 .3rem 0; max-width: 1000px; }}

/* top bar */
.cv-chips {{ display:flex; flex-wrap:wrap; gap:.35rem; padding-top:.35rem; }}
.cv-chip {{ font-family:'JetBrains Mono'; font-size:.68rem; color:var(--cv-muted-foreground); background:var(--cv-muted); border:1px solid var(--cv-border); border-radius:5px; padding:.12rem .45rem; }}
.cv-topline {{ border-bottom:1px solid var(--cv-border); margin:.3rem -2.2rem 1rem -2.2rem; }}

/* cards / panels */
[class*="st-key-panel"] {{ background:var(--cv-card); border:1px solid var(--cv-border); border-radius:10px; padding:1rem 1.1rem 1rem 1.1rem; }}
.cv-kpis {{ display:grid; gap:.8rem; }}
.cv-kpi {{ background:var(--cv-card); border:1px solid var(--cv-border); border-radius:10px; padding:.85rem 1rem; }}
.cv-kpi-label {{ color:var(--cv-muted-foreground); font-size:.76rem; }}
.cv-kpi-value {{ font-family:'JetBrains Mono'; font-size:1.55rem; font-weight:600; color:var(--cv-foreground); margin:.2rem 0 .1rem 0; }}
.cv-kpi-sub {{ color:var(--cv-muted-foreground); font-size:.72rem; }}
.cv-tone-real {{ color:var(--cv-real) !important; }} .cv-tone-success {{ color:var(--cv-success) !important; }}
.cv-tone-primary {{ color:var(--cv-primary) !important; }} .cv-tone-planned {{ color:var(--cv-planned) !important; }}
.cv-ptitle {{ display:flex; justify-content:space-between; align-items:flex-start; gap:1rem; margin-bottom:.2rem; }}
.cv-ptitle b {{ font-size:.92rem; color:var(--cv-foreground); }}
.cv-psub {{ color:var(--cv-muted-foreground); font-size:.75rem; margin-top:.1rem; }}

/* badges */
.cv-badge {{ font-family:'JetBrains Mono'; font-size:.6rem; letter-spacing:.08em; text-transform:uppercase; padding:.12rem .4rem; border-radius:4px; border:1px solid; white-space:nowrap; display:inline-block; }}
.cv-b-measured, .cv-b-built {{ color:var(--cv-measured); background:var(--cv-measured-soft); border-color:var(--cv-measured); }}
.cv-b-planned {{ color:var(--cv-planned); background:var(--cv-planned-soft); border-color:var(--cv-planned); border-style:dashed; }}
.cv-b-real, .cv-b-dismiss, .cv-b-fail {{ color:var(--cv-real); background:var(--cv-real-soft); border-color:var(--cv-real); }}
.cv-b-false, .cv-b-neutral {{ color:var(--cv-muted-foreground); background:var(--cv-muted); border-color:var(--cv-border); }}
.cv-b-keep, .cv-b-pass, .cv-b-done {{ color:var(--cv-success); background:transparent; border-color:var(--cv-success); }}
.cv-b-review, .cv-b-partial {{ color:var(--cv-planned); background:var(--cv-planned-soft); border-color:var(--cv-planned); }}

/* pipeline */
.cv-flowlabel {{ font-family:'JetBrains Mono'; font-size:.66rem; letter-spacing:.12em; color:var(--cv-muted-foreground); text-transform:uppercase; margin:.8rem 0 .4rem 0; }}
.cv-flow {{ display:flex; flex-wrap:wrap; align-items:center; gap:.45rem; }}
.cv-node {{ font-size:.76rem; padding:.35rem .65rem; border-radius:6px; border:1px solid var(--cv-measured); background:var(--cv-measured-soft); color:var(--cv-foreground); }}
.cv-node.planned {{ border:1px dashed var(--cv-planned); background:var(--cv-planned-soft); }}
.cv-arrow {{ color:var(--cv-muted-foreground); font-size:.8rem; }}

/* system cards, info cards */
.cv-grid {{ display:grid; gap:.8rem; }}
.cv-sys {{ border:1px solid var(--cv-measured); background:var(--cv-measured-soft); border-radius:9px; padding:.8rem .9rem; min-height:112px; }}
.cv-sys.planned {{ border:1px dashed var(--cv-planned); background:transparent; }}
.cv-sys-top {{ display:flex; justify-content:space-between; align-items:center; }}
.cv-sys-letter {{ font-family:'JetBrains Mono'; font-size:1.35rem; font-weight:600; color:var(--cv-foreground); }}
.cv-sys b {{ display:block; font-size:.84rem; margin:.45rem 0 .15rem 0; color:var(--cv-foreground); }}
.cv-sys span, .cv-info span {{ color:var(--cv-muted-foreground); font-size:.76rem; line-height:1.5; }}
.cv-info {{ border:1px solid var(--cv-border); background:var(--cv-background); border-radius:9px; padding:.85rem .95rem; }}
.cv-info .cv-ic {{ color:var(--cv-primary); font-size:1rem; }}
.cv-info b {{ display:block; font-size:.84rem; margin:.4rem 0 .2rem 0; color:var(--cv-foreground); }}
.cv-info code, .cv-desc code, .cv-callout code, .cv-table code {{ background:var(--cv-muted); color:var(--cv-foreground); padding:.05rem .3rem; border-radius:4px; font-size:.8em; }}

/* callouts */
.cv-callout {{ display:flex; gap:.6rem; border:1px solid var(--cv-planned); background:var(--cv-planned-soft); border-radius:8px; padding:.65rem .85rem; color:var(--cv-foreground); font-size:.8rem; line-height:1.55; }}
.cv-callout.teal {{ border-color:var(--cv-measured); background:var(--cv-measured-soft); }}
.cv-callout.red {{ border-color:var(--cv-real); background:var(--cv-real-soft); }}
.cv-callout .cv-ic {{ font-size:.95rem; }}

/* tables */
.cv-tablewrap {{ overflow:auto; border-radius:8px; }}
.cv-table {{ width:100%; border-collapse:collapse; font-size:.8rem; color:var(--cv-foreground); }}
.cv-table th {{ text-align:left; font-weight:500; color:var(--cv-muted-foreground); font-size:.75rem; padding:.5rem .55rem; border-bottom:1px solid var(--cv-border); position:sticky; top:0; background:var(--cv-card); }}
.cv-table td {{ padding:.5rem .55rem; border-bottom:1px solid var(--cv-border); vertical-align:middle; }}
.cv-table td.r, .cv-table th.r {{ text-align:right; }}
.cv-table td.m {{ font-family:'JetBrains Mono'; font-size:.76rem; }}
.cv-table tr.total td {{ font-weight:600; border-bottom:none; }}
.cv-table tr.hl td {{ background:var(--cv-accent); }}
.cv-small {{ color:var(--cv-muted-foreground); font-size:.75rem; line-height:1.5; }}

/* code view */
.cv-code {{ background:var(--cv-code-bg); border:1px solid var(--cv-border); border-radius:8px; padding:.6rem 0; overflow:auto; max-height:430px;
  font-family:'JetBrains Mono'; font-size:.76rem; line-height:1.55; color:var(--cv-foreground); }}
.cv-code div {{ white-space:pre; padding:0 .8rem; }}
.cv-code .ln {{ color:var(--cv-muted-foreground); display:inline-block; width:3.2em; user-select:none; }}
.cv-code .hit {{ background:var(--cv-highlight); border-left:3px solid var(--cv-planned); }}

/* footer */
.cv-footer {{ border-top:1px solid var(--cv-border); margin:1.6rem -2.2rem 0 -2.2rem; padding:.9rem 2.2rem; color:var(--cv-muted-foreground); font-size:.74rem; }}
.cv-footer b {{ color:var(--cv-foreground); }}

/* widgets in both themes */
.stButton button, .stDownloadButton button {{ background:var(--cv-card) !important; color:var(--cv-foreground) !important; border:1px solid var(--cv-border) !important; border-radius:7px !important; font-size:.8rem !important; }}
.stButton button:hover, .stDownloadButton button:hover {{ border-color:var(--cv-primary) !important; color:var(--cv-primary) !important; }}
.stButton button[kind="primary"] {{ background:var(--cv-primary) !important; color:var(--cv-primary-foreground) !important; border-color:var(--cv-primary) !important; }}
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div, .stTextInput input, .stNumberInput input {{ background:var(--cv-card) !important; color:var(--cv-foreground) !important; border-color:var(--cv-border) !important; }}
div[data-baseweb="select"] span, div[data-baseweb="select"] div {{ color:var(--cv-foreground); }}
div[data-baseweb="popover"] ul, div[data-baseweb="popover"] li, div[data-baseweb="menu"] {{ background:var(--cv-card) !important; color:var(--cv-foreground) !important; }}
div[data-baseweb="popover"] li:hover {{ background:var(--cv-muted) !important; }}
div[data-baseweb="tag"] {{ background:var(--cv-accent) !important; color:var(--cv-foreground) !important; }}
[data-testid="stSliderThumbValue"], [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {{ color:var(--cv-muted-foreground) !important; font-family:'JetBrains Mono'; }}
div[data-testid="stSlider"] div[role="slider"] {{ background:var(--cv-primary) !important; }}
[data-testid="stExpander"] details {{ background:var(--cv-card); border:1px solid var(--cv-border) !important; border-radius:8px; }}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p {{ color:var(--cv-foreground) !important; font-size:.82rem; }}
[data-testid="stFileUploaderDropzone"] {{ background:var(--cv-muted) !important; border:1px dashed var(--cv-border) !important; }}
[data-testid="stFileUploaderDropzone"] * {{ color:var(--cv-muted-foreground) !important; }}
div[role="dialog"] {{ background:var(--cv-card) !important; color:var(--cv-foreground) !important; }}
div[role="dialog"] h2, div[role="dialog"] p {{ color:var(--cv-foreground) !important; }}
[data-testid="stBaseButton-segmented_control"] {{ background:var(--cv-card) !important; color:var(--cv-muted-foreground) !important; border-color:var(--cv-border) !important; font-family:'JetBrains Mono'; font-size:.72rem !important; }}
[data-testid="stBaseButton-segmented_controlActive"] {{ background:var(--cv-accent) !important; color:var(--cv-primary) !important; border-color:var(--cv-primary) !important; font-family:'JetBrains Mono'; font-size:.72rem !important; }}
div[role="radiogroup"] label p {{ color:var(--cv-foreground) !important; font-size:.8rem; }}
.stAlert {{ background:var(--cv-muted); border-radius:8px; }}
.stAlert p {{ color:var(--cv-foreground) !important; }}
iframe {{ border-radius:8px; }}
button[role="tab"] p {{ color:var(--cv-muted-foreground) !important; font-size:.85rem; }}
button[role="tab"][aria-selected="true"] p {{ color:var(--cv-primary) !important; font-weight:600; }}
div[data-baseweb="tab-highlight"] {{ background:var(--cv-primary) !important; }}
div[data-baseweb="tab-border"] {{ background:var(--cv-border) !important; }}
[data-testid="stCode"] pre, .stCodeBlock pre {{ background:var(--cv-code-bg) !important; border:1px solid var(--cv-border); }}
[data-testid="stCode"] code {{ color:var(--cv-foreground) !important; }}
[data-testid="stJson"] {{ background:var(--cv-code-bg) !important; border-radius:8px; padding:.4rem; }}
[data-testid="stSpinner"] p {{ color:var(--cv-muted-foreground) !important; }}
[data-testid="stCaptionContainer"] p {{ color:var(--cv-muted-foreground) !important; }}
</style>
""",
        unsafe_allow_html=True,
    )


def nav_css(active_index: int) -> None:
    st.markdown(
        f"""<style>
.st-key-nav_{active_index} a {{ background: var(--cv-sidebar-accent) !important; }}
.st-key-nav_{active_index} a span, .st-key-nav_{active_index} a p {{ color:#FFFFFF !important; font-weight:600; }}
</style>""",
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------------------- building blocks

def html(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def page_header(eyebrow: str, title: str, desc: str = "", badge: str | None = None) -> None:
    b = f" {badge_html(badge)}" if badge else ""
    html(f'<div class="cv-eyebrow">{esc(eyebrow)}</div><div class="cv-h1">{esc(title)}</div>'
         + (f'<p class="cv-desc">{desc}{b}</p>' if desc else ""))


def badge_html(kind: str, text: str | None = None) -> str:
    return f'<span class="cv-badge cv-b-{kind.lower().replace(" ", "")}">{esc(text or kind)}</span>'


def kpis(items, cols: int | None = None) -> None:
    """items: list of (label, value, sub, tone) with tone in None, real, success, primary, planned."""
    n = cols or len(items)
    cards = []
    for label, value, sub, tone in items:
        tcls = f" cv-tone-{tone}" if tone else ""
        cards.append(f'<div class="cv-kpi"><div class="cv-kpi-label">{esc(label)}</div>'
                     f'<div class="cv-kpi-value{tcls}">{esc(value)}</div>'
                     f'<div class="cv-kpi-sub">{sub or "&nbsp;"}</div></div>')
    html(f'<div class="cv-kpis" style="grid-template-columns:repeat({n},minmax(0,1fr))">{"".join(cards)}</div>')


def panel(key: str):
    return st.container(key=f"panel_{key}")


def ptitle(title: str, sub: str = "", right: str = "") -> None:
    html(f'<div class="cv-ptitle"><div><b>{esc(title)}</b>'
         + (f'<div class="cv-psub">{sub}</div>' if sub else "") + f'</div><div>{right}</div></div>')


def callout(text: str, kind: str = "amber", icon: str = "⚠") -> None:
    cls = "" if kind == "amber" else kind
    html(f'<div class="cv-callout {cls}"><span class="cv-ic">{icon}</span><div>{text}</div></div>')


def table(columns, rows, right=(), mono=(), total=None, highlight=None, max_height: int | None = None) -> None:
    """columns: list of header strings; rows: list of lists (cells may contain HTML)."""
    def cell(i, v, tag="td"):
        cls = " ".join(c for c, on in (("r", i in right), ("m", i in mono)) if on)
        return f'<{tag} class="{cls}">{v}</{tag}>'
    head = "".join(cell(i, esc(c), "th") for i, c in enumerate(columns))
    body = []
    for k, r in enumerate(rows):
        cls = ' class="hl"' if highlight is not None and k == highlight else ""
        body.append(f"<tr{cls}>" + "".join(cell(i, v) for i, v in enumerate(r)) + "</tr>")
    if total:
        body.append('<tr class="total">' + "".join(cell(i, v) for i, v in enumerate(total)) + "</tr>")
    style = f' style="max-height:{max_height}px"' if max_height else ""
    html(f'<div class="cv-tablewrap"{style}><table class="cv-table"><thead><tr>{head}</tr></thead>'
         f'<tbody>{"".join(body)}</tbody></table></div>')


def flow(nodes, planned: bool = False, arrows: bool = True) -> str:
    cls = "cv-node planned" if planned else "cv-node"
    sep = '<span class="cv-arrow">→</span>' if arrows else ""
    spans = [f'<span class="{cls}">{esc(n)}</span>' for n in nodes]
    return f'<div class="cv-flow">{sep.join(spans)}</div>'


def code_view(code: str, start: int, hit: int | None) -> None:
    lines = str(code).splitlines() or [""]
    out = []
    for i, text in enumerate(lines):
        n = start + i
        cls = ' class="hit"' if hit is not None and n == hit else ""
        out.append(f'<div{cls}><span class="ln">{n}</span>{esc(text)}</div>')
    html(f'<div class="cv-code">{"".join(out)}</div>')


def footer() -> None:
    html(f'<div class="cv-footer">{FOOTER}</div>')


# ----------------------------------------------------------------------------- charts

def colors() -> dict:
    t = T()
    return {"teal": t["primary"], "real": t["real"], "amber": t["planned"], "false": t["false"],
            "success": t["success"], "muted": t["muted-foreground"], "fg": t["foreground"], "grid": t["grid"]}


def plot(fig: go.Figure, key: str, height: int = 320, legend: bool = True) -> None:
    c = colors()
    fig.update_layout(
        height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Sans, sans-serif", color=c["muted"], size=12),
        margin=dict(l=8, r=8, t=10, b=8), bargap=0.28,
        hoverlabel=dict(bgcolor=T()["card"], font_color=c["fg"], bordercolor=T()["border"]),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="top", y=-0.14, x=0.5, xanchor="center", bgcolor="rgba(0,0,0,0)",
                    font=dict(color=c["muted"], size=11)),
    )
    fig.update_xaxes(gridcolor=c["grid"], zerolinecolor=c["grid"], linecolor=c["grid"], tickfont=dict(color=c["muted"]))
    fig.update_yaxes(gridcolor=c["grid"], zerolinecolor=c["grid"], linecolor=c["grid"], tickfont=dict(color=c["muted"]))
    st.plotly_chart(fig, key=key, theme=None, config={"displayModeBar": False})
