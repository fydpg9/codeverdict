#!/usr/bin/env bash
# Re-analyze every Juliet CodeQL database with the System A query set:
# cpp-security-extended suite + 4 CodeQL NULL-dereference queries (see docs/decisions.md).
set -euo pipefail
OUT_DIR="$HOME/codeverdict/data/processed/sarif_A"
mkdir -p "$OUT_DIR"
QDIR=$(dirname "$(find "$HOME/tools/codeql/qlpacks/codeql/cpp-queries" -maxdepth 2 -name qlpack.yml | head -1)")
EXTRA=("$QDIR/Critical/MissingNullTest.ql"
       "$QDIR/Critical/InconsistentNullnessTesting.ql"
       "$QDIR/Likely Bugs/InconsistentCheckReturnNull.ql"
       "$QDIR/experimental/Likely Bugs/DerefNullResult.ql")
for db in "$HOME"/db/juliet_*/; do
  name=$(basename "$db")
  case "$name" in juliet_cwe369*) continue ;; esac
  echo "== $name"
  codeql database analyze "$db" codeql/cpp-queries:codeql-suites/cpp-security-extended.qls \
    "${EXTRA[@]}" --format=sarif-latest --output="$OUT_DIR/$name.sarif"
done
echo "ALL DONE"