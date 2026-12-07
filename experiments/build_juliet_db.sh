#!/usr/bin/env bash
# Build a CodeQL database for one Juliet folder, analyze it, count alerts.
# Usage: experiments/build_juliet_db.sh <absolute_juliet_folder> <short_name>
set -euo pipefail
SRC="$1"; NAME="$2"
DB="$HOME/db/juliet_$NAME"
OUT="$HOME/codeverdict/data/processed/sarif/juliet_$NAME.sarif"
mkdir -p "$HOME/db" "$(dirname "$OUT")"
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
PY
