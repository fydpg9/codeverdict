#!/usr/bin/env bash
# Re-analyze every Juliet CodeQL database with the System A query set:
# cpp-security-extended suite + 4 CodeQL NULL-dereference queries (see docs/decisions.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DB_DIR="${CODEVERDICT_DB:-$HOME/db}"
OUT_DIR="$ROOT/data/processed/sarif_A"
mkdir -p "$OUT_DIR"
EXTRA=("codeql/cpp-queries:Critical/MissingNullTest.ql"
       "codeql/cpp-queries:Critical/InconsistentNullnessTesting.ql"
       "codeql/cpp-queries:Likely Bugs/InconsistentCheckReturnNull.ql"
       "codeql/cpp-queries:experimental/Likely Bugs/DerefNullResult.ql")
for db in "$DB_DIR"/juliet_*/; do
  name=$(basename "$db")
  case "$name" in juliet_cwe369*) continue ;; esac
  echo "== $name"
  codeql database analyze "$db" codeql/cpp-queries:codeql-suites/cpp-security-extended.qls \
    "${EXTRA[@]}" --format=sarif-latest --output="$OUT_DIR/$name.sarif"
done
echo "ALL DONE"