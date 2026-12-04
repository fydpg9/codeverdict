"""Scan pipeline: SARIF -> alerts -> context -> masked fields -> score -> decision."""
from codeverdict.analyzer.sarif_parser import parse_sarif
from codeverdict.context.extractor import extract_context
from codeverdict.data.masking import mask_record
from codeverdict.report.builder import decide


def score_alerts(sarif, src_root, verifier, project=""):
    out = []
    for alert in parse_sarif(sarif, project=project):
        rec = extract_context(alert, src_root)
        rec.update(mask_record(rec))                 # the verifier sees masked fields only
        rec["trace_len"] = len(rec.get("trace", []))
        score, error = None, None
        if not rec.get("context_ok"):
            error = rec.get("context_error", "no context")
        else:
            try:
                score = verifier.score(rec)
            except Exception as exc:                 # fail-safe: never dismiss on failure
                error = f"verifier failed: {exc!r}"
        rec.update(score=score, error=error, decision=decide(score, failed=error is not None))
        out.append(rec)
    return out