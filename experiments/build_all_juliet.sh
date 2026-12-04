#!/usr/bin/env bash
# Build + analyze CodeQL databases for every Juliet folder used (CWE-121, 122, 416, 476).
# Needs Juliet C/C++ 1.3 in data/raw/juliet and codeql on PATH. Takes roughly 30-60 minutes.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$ROOT/data/raw/juliet/C/testcases"
S="$ROOT/experiments/build_juliet_db.sh"
"$S" "$T/CWE416_Use_After_Free" cwe416 || echo "FAILED: cwe416"
"$S" "$T/CWE476_NULL_Pointer_Dereference" cwe476 || echo "FAILED: cwe476"
for d in "$T"/CWE121_Stack_Based_Buffer_Overflow/s*/ "$T"/CWE122_Heap_Based_Buffer_Overflow/s*/; do
  d=${d%/}
  n=$(basename "$(dirname "$d")" | cut -d_ -f1 | tr 'A-Z' 'a-z')_$(basename "$d")
  "$S" "$d" "$n" || echo "FAILED: $n"
done
echo "ALL BUILDS DONE"