"""T-03: context extractor returns the correct enclosing function."""
import shutil
import subprocess

import pytest

from codeverdict.context.extractor import extract_context, format_card


def _universal_ctags():
    if shutil.which("ctags") is None:
        return False
    out = subprocess.run(["ctags", "--version"], capture_output=True, text=True).stdout
    return "Universal Ctags" in out


pytestmark = pytest.mark.skipif(not _universal_ctags(), reason="universal-ctags needed")

SRC = """#include <stdio.h>
#define BUF_SIZE 10
typedef int myint;

void helper_bad(int *p)
{
    myint x = BUF_SIZE;
    *p = x;
}

static void goodG2B(void)
{
    int y = 0;
    printf("%d", y);
}
"""


@pytest.fixture
def src_root(tmp_path):
    (tmp_path / "t.c").write_text(SRC)
    return tmp_path


def _alert(line):
    return {"alert_id": "a1", "rule": "r", "cwe": [476], "message": "m",
            "file": "t.c", "line": line, "end_line": line, "trace": []}


def test_T03_enclosing_function_bad(src_root):
    rec = extract_context(_alert(8), src_root)
    assert rec["context_ok"] is True
    assert (rec["function_name"], rec["function_start"], rec["function_end"]) == ("helper_bad", 5, 9)
    assert "*p = x;" in rec["function_code"]
    assert set(rec["definitions"]) == {"BUF_SIZE", "myint"}


def test_T03_enclosing_function_good(src_root):
    rec = extract_context(_alert(13), src_root)
    assert (rec["function_name"], rec["function_start"], rec["function_end"]) == ("goodG2B", 11, 15)


def test_line_outside_any_function(src_root):
    rec = extract_context(_alert(2), src_root)
    assert rec["context_ok"] is False
    assert rec["function_name"] is None


def test_missing_file(tmp_path):
    rec = extract_context(_alert(3), tmp_path)
    assert rec["context_ok"] is False
    assert "file not found" in rec["context_error"]


def test_card_marks_alert_line(src_root):
    card = format_card(extract_context(_alert(8), src_root))
    assert "helper_bad" in card
    assert ">>     8 | " in card
