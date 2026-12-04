"""CodeVerdict command line.

    codeverdict scan PROJECT_DIR --build "make" --out report/
    codeverdict scan --sarif existing.sarif --src SOURCE_DIR --out report/
"""
import argparse
import collections
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from codeverdict.pipeline import score_alerts
from codeverdict.report.builder import THRESHOLD, write_html, write_json
from codeverdict.verifiers.classical import ClassicalVerifier

DEFAULT_MODEL = "data/processed/models/classical_v1.joblib"


def cmd_scan(args):
    t0 = time.time()
    if args.sarif:
        sarif, src = Path(args.sarif), Path(args.src)
    else:
        from codeverdict.analyzer.codeql_runner import run_codeql
        src = Path(args.project).resolve()
        sarif = run_codeql(src, args.build, Path(args.out) / "codeql")
    verifier = ClassicalVerifier.load(args.model)
    recs = score_alerts(sarif, src, verifier, project=src.name)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    meta = {"sarif": sarif, "source": src, "model": args.model, "threshold": THRESHOLD,
            "generated (UTC)": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            "seconds": round(time.time() - t0, 1)}
    write_json(recs, out / "alerts.json")
    write_html(recs, out / "report.html", meta)
    c = collections.Counter(r["decision"] for r in recs)
    print(f"{len(recs)} alerts: keep={c['keep']} human_review={c['human_review']} "
          f"dismiss={c['dismiss']} ({meta['seconds']}s)")
    print(f"-> {out / 'alerts.json'}\n-> {out / 'report.html'}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="codeverdict")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="scan a C/C++ project or an existing SARIF file")
    s.add_argument("project", nargs="?", help="project folder (runs CodeQL)")
    s.add_argument("--build", default="make", help="build command for CodeQL")
    s.add_argument("--sarif", help="existing SARIF file (skips CodeQL)")
    s.add_argument("--src", help="source folder the SARIF paths are relative to")
    s.add_argument("--out", default="report")
    s.add_argument("--model", default=DEFAULT_MODEL)
    args = ap.parse_args(argv)
    if args.sarif and not args.src:
        ap.error("--sarif needs --src")
    if not args.sarif and not args.project:
        ap.error("give PROJECT_DIR, or --sarif with --src")
    return cmd_scan(args)


if __name__ == "__main__":
    sys.exit(main())