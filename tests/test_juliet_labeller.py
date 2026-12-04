"""T-04: Juliet labeller."""
from codeverdict.data.juliet_labeller import function_side, label_alert, parse_juliet_file

CWE_MAP = {476: {476}, 121: {119, 120, 121, 122, 787}}


def test_parse_file_names():
    a = parse_juliet_file("CWE476_NULL_Pointer_Dereference__binary_if_01.c")
    assert a == {"juliet_cwe": 476, "flow": "01",
                 "family": "CWE476_NULL_Pointer_Dereference__binary_if"}
    b = parse_juliet_file("x/CWE121_Stack_Based_Buffer_Overflow__CWE129_connect_socket_54a.c")
    assert (b["juliet_cwe"], b["flow"]) == (121, "54a")
    assert b["family"] == "CWE121_Stack_Based_Buffer_Overflow__CWE129_connect_socket"
    c = parse_juliet_file("CWE416_Use_After_Free__new_delete_class_81_bad.cpp")
    assert (c["juliet_cwe"], c["flow"]) == (416, "81")
    assert c["family"] == "CWE416_Use_After_Free__new_delete_class"
    d = parse_juliet_file("CWE416_Use_After_Free__new_delete_class_81_goodG2B.cpp")
    assert d["family"] == c["family"]
    assert parse_juliet_file("main_linux.cpp") is None


def test_function_side():
    assert function_side("CWE476_NULL_Pointer_Dereference__char_03_bad") == "bad"
    assert function_side("CWE476_NULL_Pointer_Dereference__char_54b_badSink") == "bad"
    assert function_side("good1") == "good"
    assert function_side("goodG2BSink") == "good"
    assert function_side("main") == "other"
    assert function_side(None) == "none"


def _rec(fn, cwe=(476,), file="CWE476_NULL_Pointer_Dereference__char_03.c", ok=True):
    return {"file": file, "cwe": list(cwe), "function_name": fn, "context_ok": ok}


def test_T04_bad_function_matching_cwe_is_real():
    r = label_alert(_rec("CWE476_NULL_Pointer_Dereference__char_03_bad"), CWE_MAP)
    assert (r["label"], r["label_reason"]) == (1, "bad_function_cwe_match")
    assert r["family"] == "CWE476_NULL_Pointer_Dereference__char"


def test_T04_good_function_is_false():
    assert label_alert(_rec("good1"), CWE_MAP)["label"] == 0


def test_T04_left_out_cases():
    assert label_alert(_rec("CWE476_x__char_03_bad", cwe=(252,)), CWE_MAP)["label_reason"] == "cwe_mismatch"
    assert label_alert(_rec("main"), CWE_MAP)["label_reason"] == "not_bad_or_good_function"
    assert label_alert(_rec(None, ok=False), CWE_MAP)["label_reason"] == "no_enclosing_function"
    assert label_alert(_rec("bad", file="io.c"), CWE_MAP)["label_reason"] == "not_juliet_testcase_file"