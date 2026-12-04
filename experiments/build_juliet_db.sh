#!/usr/bin/env bash
# Build a CodeQL database for one Juliet folder, analyze it (security-extended), count alerts.
# Usage: experiments/build_juliet_db.sh <absolute_juliet_folder> <short_name>
# Databases go to $CODEVERDICT_DB (default ~/db).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$1"; NAME="$2"
DB_DIR="${CODEVERDICT_DB:-$HOME/db}"
DB="$DB_DIR/juliet_$NAME"
OUT="$ROOT/data/processed/sarif/juliet_$NAME.sarif"
mkdir -p "$DB_DIR" "$(dirname "$OUT")"
cd "$SRC"
make clean > /dev/null
codeql database create "$DB" --overwrite --language=cpp --command="make -j4" --source-root="$SRC"
codeql database analyze "$DB" codeql/cpp-queries:codeql-suites/cpp-security-extended.qls \
  --format=sarif-latest --output="$OUT"
python3 - "$OUT" <<'PY'
import json, sys, collections
d = json.load(open(sys.argv[1]))
r = d["runs"][0]["results"]
print(sys.argv[1], "alerts:", len(r))
for rule, n in collections.Counter(x["ruleId"] for x in r).most_common():
    print(f"  {n:5d}  {rule}")
