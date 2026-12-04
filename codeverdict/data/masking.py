"""Masking (S11, pack 5.7): remove label give-aways from what a verifier sees.

1. Comments are removed (Juliet comments say FLAW / FIX / POTENTIAL FLAW).
   Line count is kept, so line numbers stay valid.
2. Every word that contains bad / good / flaw / fix (any case) is renamed to
   masked_1, masked_2, ... consistently within one alert record.
"""
import re

LEAK = re.compile(r"bad|good|flaw|fix", re.IGNORECASE)
BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)   # /* ... */ (may span lines)
LINE_COMMENT = re.compile(r"//[^\n]*")                # // ... to end of line
WORD = re.compile(r"\w+")                             # letters, digits, underscore


def strip_comments(code):
    """Remove /* */ and // comments; a removed block keeps its newlines."""
    code = BLOCK_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), code)
    return LINE_COMMENT.sub("", code)


class Masker:
    """Renames leaking words consistently: the same word always gets the same name."""

    def __init__(self):
        self.names = {}

    def _rename(self, match):
        word = match.group(0)
        if not LEAK.search(word):
            return word
        if word not in self.names:
            self.names[word] = f"masked_{len(self.names) + 1}"
        return self.names[word]

    def text(self, s):
        return WORD.sub(self._rename, s or "")

    def code(self, s):
        return self.text(strip_comments(s or ""))


def mask_record(rec):
    """Masked copies of the fields a verifier may see. One Masker per alert."""
    m = Masker()
    return {
        "function_name_m": m.text(rec.get("function_name") or ""),
        "function_code_m": m.code(rec.get("function_code")),
        "message_m": m.text(rec.get("message")),
        "definitions_m": {m.text(k): m.code(v)
                          for k, v in (rec.get("definitions") or {}).items()},
        "trace_m": [{**s, "msg": m.text(s.get("msg", ""))}
                    for s in rec.get("trace", [])],
    }