"""Builds a PDF of a codeverdict scan report (alerts.json) with no extra packages."""

from datetime import datetime

import pandas as pd

PAGE_W, PAGE_H = 842, 595  # A4 landscape, points
MARGIN = 36
COLS = [("Alert", 70), ("Decision", 80), ("Score", 45), ("Class", 60), ("Rule", 150), ("Location", 315)]
ROW_H = 15
DEC_ORDER = ["Keep", "Human review", "Dismiss"]


def _txt(s) -> str:
    s = "" if s is None or (isinstance(s, float) and pd.isna(s)) else str(s)
    s = s.encode("latin-1", "replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _fit(s, width, size) -> str:
    s = "" if s is None or (isinstance(s, float) and pd.isna(s)) else str(s)
    max_chars = int(width / (size * 0.5))
    return s if len(s) <= max_chars else "..." + s[-(max_chars - 3):]


class _Page:
    def __init__(self):
        self.ops = []

    def text(self, x, y, s, size=9, bold=False, color=(0, 0, 0)):
        self.ops.append(f"{color[0]} {color[1]} {color[2]} rg BT /{'F2' if bold else 'F1'} {size} Tf "
                        f"{x} {y} Td ({_txt(s)}) Tj ET")

    def line(self, x1, y1, x2, y2, w=0.5):
        self.ops.append(f"0 0 0 RG {w} w {x1} {y1} m {x2} {y2} l S")

    def stream(self) -> bytes:
        return "\n".join(self.ops).encode("latin-1")


def build_pdf(df: pd.DataFrame, name: str = "", meta: dict | None = None) -> bytes:
    pages = []
    counts = df["decision"].value_counts() if "decision" in df else pd.Series(dtype=int)
    sc = df["score"].dropna() if "score" in df else pd.Series(dtype=float)

    def new_page(first=False):
        p = _Page()
        y = PAGE_H - MARGIN
        if first:
            p.text(MARGIN, y - 14, "CodeVerdict scan report", 18, bold=True)
            y -= 34
            p.text(MARGIN, y, f"Report: {name}    Generated: {datetime.now():%d %b %Y %H:%M}", 9)
            y -= 14
            if meta:
                p.text(MARGIN, y, _fit("   ".join(f"{k}: {v}" for k, v in list(meta.items())[:6]), PAGE_W - 2 * MARGIN, 9), 9)
                y -= 14
            summary = (f"Alerts: {len(df)}    Keep: {counts.get('Keep', 0)}    Human review: {counts.get('Human review', 0)}"
                       f"    Dismiss: {counts.get('Dismiss', 0)}    Mean score: {sc.mean():.3f}" if len(sc) else
                       f"Alerts: {len(df)}")
            p.text(MARGIN, y, summary, 10, bold=True)
            y -= 22
        x = MARGIN
        for title, w in COLS:
            p.text(x + 2, y - 11, title, 9, bold=True)
            x += w
        p.line(MARGIN, y, PAGE_W - MARGIN, y, 0.8)
        p.line(MARGIN, y - ROW_H, PAGE_W - MARGIN, y - ROW_H, 0.8)
        pages.append(p)
        return p, y - ROW_H

    page, y = new_page(first=True)
    order = {d: i for i, d in enumerate(DEC_ORDER)}
    v = df.assign(_o=df["decision"].map(order).fillna(9)).sort_values(["_o", "score"], na_position="first")
    for r in v.itertuples():
        if y - ROW_H < MARGIN + 20:
            page, y = new_page()
        fname = str(r.file).replace("\\", "/").split("/")[-1]
        loc = f"{fname}:{int(r.line)}" if pd.notna(getattr(r, "line", None)) else fname
        func = getattr(r, "function", None)
        if func is not None and pd.notna(func) and str(func):
            loc += f"  ({func})"
        score = f"{r.score:.3f}" if r.score is not None and pd.notna(r.score) else "n/a"
        vals = [r.alert_id, r.decision, score, r.cwe, str(r.rule).replace("cpp/", ""), loc]
        x = MARGIN
        for (title, w), val in zip(COLS, vals):
            page.text(x + 2, y - 11, _fit(val, w - 4, 8), 8)
            x += w
        y -= ROW_H
        page.line(MARGIN, y, PAGE_W - MARGIN, y, 0.2)

    for i, p in enumerate(pages):
        p.text(PAGE_W - MARGIN - 60, MARGIN - 14, f"Page {i + 1} of {len(pages)}", 8, color=(0.4, 0.4, 0.4))

    # assemble the PDF file
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", None,
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    kids = []
    for p in pages:
        data = p.stream()
        objs.append(b"<< /Length %d >>\nstream\n" % len(data) + data + b"\nendstream")
        objs.append(None)
        kids.append(len(objs))
        objs[-1] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                    f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {len(objs) - 1} 0 R >>").encode()
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode()
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)
