"""T-05: masked context contains no bad/good/flaw/fix (any case)."""
import json
import re

from codeverdict.data.masking import Masker, mask_record, strip_comments

CODE = """void CWE476_x__char_03_bad()
{
    /* FLAW: Set data to NULL
       second line */
    char * data = NULL; // POTENTIAL FLAW
    goodG2BSink(data);
    printLine("Benign, fixed string");
}"""


def test_T05_no_leak_words_remain():
    rec = {"function_name": "CWE476_x__char_03_bad", "function_code": CODE,
           "message": "call to goodG2BSink",
           "definitions": {"BAD_SIZE": "#define BAD_SIZE 10 /* Fix later */"},
           "trace": [{"file": "a.c", "line": 1, "msg": "badSource"}]}
    m = mask_record(rec)
    blob = " ".join([m["function_name_m"], m["function_code_m"], m["message_m"],
                     json.dumps(m["definitions_m"]), json.dumps(m["trace_m"])])
    assert not re.search(r"bad|good|flaw|fix", blob, re.IGNORECASE)


def test_line_count_preserved():
    assert strip_comments(CODE).count("\n") == CODE.count("\n")


def test_comments_removed():
    out = strip_comments(CODE)
    assert "FLAW" not in out and "/*" not in out and "//" not in out


def test_consistent_renaming():
    m = Masker()
    assert m.text("goodG2BSink(x); goodG2BSink(y); badSink(z);") == \
        "masked_1(x); masked_1(y); masked_2(z);"